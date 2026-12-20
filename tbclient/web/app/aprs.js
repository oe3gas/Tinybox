// TBClient web GUI - the APRS program (CR152): messages, stations, bulletins, groups,
// services, own station, and APRS On The Air (ota.js) as one of its tabs.
// Part of app.js, split by sections (Refactoring R11); index.html loads the parts in order.
/* Everything heard is untrusted text: textContent only. Nothing here transmits except on a
 * button press; the server checks every input again. */
"use strict";

const APRS_TABS = [["msgs", "Messages"], ["stations", "Stations"], ["bln", "Bulletins"], ["groups", "Groups"],
                   ["services", "Services"], ["me", "My station"], ["ota", "APRS OTA"]];
let aprsTab = "msgs";
let aprsBuilt = false;
let aprsConv = "";               // the conversation shown
let aprsUnreadSeen = -1;         // for the alert: unread total last time
const aprsReadAt = {};           // "read" sent for a conversation (not again within 3 s)
try { aprsTab = localStorage.getItem("tbc-aprs-tab") || "msgs"; } catch (e) { /* ok */ }
if (!APRS_TABS.some(([k]) => k === aprsTab)) aprsTab = "msgs";

async function aprsPost(act, arg, text, extra, st) {
  let j = {}, ok = false;
  try {
    const r = await fetch("/api/aprs/app", {
      method: "POST", headers: { "Content-Type": "application/json", "X-TBClient": "1" },
      body: JSON.stringify({ act, arg: arg || "", text: text || "", extra: extra || {} }),
    });
    j = await r.json().catch(() => ({}));
    ok = r.ok;
  } catch (e) {
    j = { error: "client not reachable" };
  }
  if (st) otaStatus(st, ok, ok ? (j.text ? otaSentText(j, text) : "sent") : (j.error || "not sent"));
  renderAprs();
  return ok;
}

function aprsAgo(t) {
  if (!t) return "";
  const s = Math.max(0, Date.now() / 1000 - t);
  if (s < 60) return Math.round(s) + " s";
  if (s < 3600) return Math.round(s / 60) + " min";
  if (s < 86400) return Math.round(s / 3600) + " h";
  return Math.round(s / 86400) + " d";
}

function aprsInput(id, ph, cls, max) {
  const i = el("input", cls || "");
  i.id = id; i.placeholder = ph || ""; i.maxLength = max || 67; i.spellcheck = false; i.autocomplete = "off";
  i.setAttribute("aria-label", ph || id);
  return i;
}

function aprsForm(parts, onsubmit, label) {
  const f = el("form", "ota-form");
  f.autocomplete = "off";
  f.append(...parts);
  const b = el("button", "primary sm", label || "Send");
  b.type = "submit";
  f.append(b);
  f.onsubmit = (e) => { e.preventDefault(); onsubmit(); };
  return f;
}

function aprsCard(title, sub) {
  const c = el("section", "ota-card");
  const h = el("div", "ota-ch");
  h.append(el("h3", "", title), el("span", "small muted", sub || ""));
  c.append(h);
  return c;
}

function aprsOpenConv(call) {
  aprsConv = call.toUpperCase();
  aprsSetTab("msgs");
  aprsPost("read", aprsConv);
  setTimeout(() => { const t = $("aprs-msg-text"); if (t) t.focus(); }, 50);
}

function aprsSetTab(k) {
  aprsTab = k;
  try { localStorage.setItem("tbc-aprs-tab", k); } catch (e) { /* ok */ }
  renderAprs();
  const on = document.querySelector("#aprs-tabs .aprs-tab.on");      // CR157: phone - keep it in view
  if (on && on.scrollIntoView) on.scrollIntoView({ block: "nearest", inline: "nearest" });
}

// ---------------------------------------------------------------- the skeleton (once)
function buildAprs() {
  const root = $("aprsview");
  root.replaceChildren();
  const head = el("div", "ota-head");
  const tt = el("div", "ota-tt");
  tt.append(el("h2", "", "APRS"));
  const sub = el("span", "small muted", "");
  sub.id = "aprs-sub";
  tt.append(sub);
  const tools = el("div", "ota-tools");
  tools.append(otaBtn("Back", "sm", () => setView(backView())));
  head.append(tt, tools);
  const tabs = el("nav", "aprs-tabs");
  tabs.id = "aprs-tabs";
  tabs.setAttribute("aria-label", "APRS");
  for (const [k, label] of APRS_TABS) {
    const b = otaBtn(label, "aprs-tab", () => aprsSetTab(k));
    b.dataset.tab = k;
    tabs.append(b);
  }
  const panes = el("div", "aprs-panes");
  for (const [k] of APRS_TABS) {
    const p = el("div", "aprs-pane" + (k === "ota" ? " otaview" : ""));
    p.id = k === "ota" ? "otaview" : "aprs-p-" + k;
    panes.append(p);
  }
  root.append(head, tabs, panes);
  buildMsgs($("aprs-p-msgs"));
  buildStations($("aprs-p-stations"));
  buildBln($("aprs-p-bln"));
  buildGroups($("aprs-p-groups"));
  buildServices($("aprs-p-services"));
  buildMe($("aprs-p-me"));
  aprsBuilt = true;
}

// ---------------------------------------------------------------- A: messages
function buildMsgs(p) {
  const cols = el("div", "aprs-msgcols");
  const list = el("div", "ota-card aprs-convlist");
  const nf = aprsForm([aprsInput("aprs-new-call", "New: call", "mono call", 9)],
    () => { const c = $("aprs-new-call").value.trim(); if (c) { $("aprs-new-call").value = ""; aprsOpenConv(c); } }, "Open");
  const ul = el("ul", "aprs-convs");
  ul.id = "aprs-convs";
  list.append(nf, ul);
  const th = el("section", "ota-card aprs-thread");
  const hh = el("div", "ota-ch");
  const ht = el("h3", "", "");
  ht.id = "aprs-th-title";
  const hq = el("span", "ota-row");
  hq.id = "aprs-th-q";
  hh.append(ht, hq);
  const qa = el("div", "aprs-qa hidden");
  qa.id = "aprs-th-qa";
  const ol = el("ol", "ota-msgs aprs-msgs");
  ol.id = "aprs-th-msgs";
  const f = aprsForm([aprsInput("aprs-msg-text", "Message (up to 67 characters)", "", 120)], () => {
    if (!aprsConv) return;
    aprsPost("msg", aprsConv, $("aprs-msg-text").value, {}, "aprs-st-msg").then((ok) => { if (ok) $("aprs-msg-text").value = ""; });
  });
  f.classList.add("ota-send");
  th.append(hh, qa, ol, f, otaStLine("aprs-st-msg"));
  cols.append(list, th);
  p.append(cols);
}

function renderMsgs(a) {
  const ul = $("aprs-convs");
  const items = a.conversations.map((c) => {
    const li = el("li", "aprs-conv" + (c.call === aprsConv ? " on" : ""));
    const b = el("button", "aprs-convbtn");
    b.type = "button";
    const top = el("span", "aprs-convtop");
    top.append(el("b", "mono", c.call), cbSpan(c.call));
    if (c.unread) top.append(el("span", "cnt", String(c.unread)));
    b.append(top, el("span", "small muted aprs-convtext", c.text + " · " + aprsAgo(c.last)));
    b.onclick = () => aprsOpenConv(c.call);
    li.append(b);
    return li;
  });
  if (!items.length) items.push(el("li", "small muted pad", "No messages yet - open one with a call above, or from Stations."));
  ul.replaceChildren(...items);
  const title = $("aprs-th-title");
  const q = $("aprs-th-q");
  const ol = $("aprs-th-msgs");
  if (!aprsConv) {
    title.textContent = "Choose a conversation";
    q.replaceChildren();
    ol.replaceChildren(el("li", "ota-m note", "Messages to you are acked and shown here."));
    $("aprs-th-qa").classList.add("hidden");
    return;
  }
  title.replaceChildren(el("span", "mono", aprsConv), cbSpan(aprsConv));
  const bot = a.services.some((s) => s.call === aprsConv) || aprsConv === "ANSRVR";
  q.replaceChildren();
  if (!bot) {
    for (const k of ["?APRSP", "?APRSS", "?APRSD", "?APRSL"]) {
      q.append(otaBtn(k.slice(1), "ota-chip", () => aprsPost("query", aprsConv, k, {}, "aprs-st-msg"),
                      `Ask ${aprsConv}: ${a.query_names[k]}`));
    }
  }
  const qa = $("aprs-th-qa");
  const qq = a.queries[aprsConv];
  qa.classList.toggle("hidden", !qq);
  if (qq) {
    qa.replaceChildren(el("b", "", `${qq.q} · ${otaTime(qq.at)}: `),
      document.createTextNode(qq.answer ? `${qq.answer.kind} - ${qq.answer.text}` : "waiting for the answer (up to 3 min) …"));
  }
  const atEnd = ol.scrollTop + ol.clientHeight >= ol.scrollHeight - 20;
  const hist = a.history.filter((h) => h.call === aprsConv);
  ol.replaceChildren(...(hist.length ? hist.map(aprsLine) : [el("li", "ota-m note", "Nothing yet.")]));
  if (atEnd) ol.scrollTop = ol.scrollHeight;
  const conv = a.conversations.find((c) => c.call === aprsConv);
  if (conv && conv.unread && view === "aprs" && aprsTab === "msgs" && !document.hidden
      && Date.now() - (aprsReadAt[aprsConv] || 0) > 3000) {
    aprsReadAt[aprsConv] = Date.now();
    aprsPost("read", aprsConv);
  }
}

function aprsLine(h) {
  const li = el("li", "ota-m " + (h.way === "out" ? "out" : "in"));
  li.append(el("div", "mono", (h.kind === "query" ? "query " : "") + h.text));
  let meta;
  if (h.way === "out") {
    const st = { sent: h.tries > 1 ? `sent ${h.tries}×` : "sent", acked: "acked ✓✓", rejected: "rejected", failed: "no ack",
                 restart: "no ack (restart)", once: "sent (no ack expected)" }[h.state] || h.state;
    meta = `${otaTime(h.at)}${h.num ? " · {" + h.num + "}" : ""} · ${st}`;
  } else {
    meta = `${otaTime(h.at)} · ${h.gate ? "on the air via iGate " + h.gate : h.via_is ? "internet" : "heard on the air"}${h.num ? " · ack sent" : ""}`;
  }
  li.append(el("div", "ota-meta", meta));
  if (h.way === "out" && (h.state === "failed" || h.state === "restart")) li.classList.add("failed");
  return li;
}

// ---------------------------------------------------------------- A: stations
function buildStations(p) {
  const c = aprsCard("Stations heard", "newest first · ✉ = takes messages");
  const f = el("div", "ota-row");
  const q = aprsInput("aprs-st-q", "Filter: call or text", "", 20);
  q.oninput = () => renderAprs();
  const lab = el("label", "small");
  const cb = el("input");
  cb.type = "checkbox"; cb.id = "aprs-st-msgonly";
  cb.onchange = () => renderAprs();
  lab.append(cb, " only stations that take messages");
  f.append(q, lab);
  const wrap = el("div", "aprs-tablewrap");
  const t = el("table", "aprs-table");
  const thead = el("thead");
  const tr = el("tr");
  for (const h of ["Station", "Heard", "Via", "km", "✉", "Status / device", ""]) tr.append(el("th", "", h));
  thead.append(tr);
  const tb = el("tbody");
  tb.id = "aprs-st-body";
  t.append(thead, tb);
  wrap.append(t);
  c.append(f, wrap);
  p.append(c);
}

function renderStations(a) {
  const q = ($("aprs-st-q").value || "").toUpperCase();
  const only = $("aprs-st-msgonly").checked;
  const rows = a.stations.filter((s) => (!only || s.msg) &&
    (!q || s.call.includes(q) || (s.status || "").toUpperCase().includes(q) || (s.dev || "").toUpperCase().includes(q)))
    .slice(0, 120).map((s) => {
      const tr = el("tr");
      const c1 = el("td");
      c1.append(el("b", "mono", s.call), cbSpan(s.call));
      const act = el("td", "aprs-acts");
      act.append(otaBtn("✉ Message", "ota-chip", () => aprsOpenConv(s.call), `Message to ${s.call}`));
      const sel = el("select", "aprs-qsel");
      sel.setAttribute("aria-label", `Query ${s.call}`);
      sel.append(new Option("Query…", ""));
      for (const [k, v] of Object.entries(a.query_names)) sel.append(new Option(`${k} – ${v}`, k));
      sel.onchange = () => { if (sel.value) { aprsConv = s.call; aprsPost("query", s.call, sel.value); aprsSetTab("msgs"); } };
      act.append(sel);
      tr.append(c1, el("td", "small", aprsAgo(s.last)), el("td", "small mono", s.via || ""),
                el("td", "small", s.km !== undefined && s.km !== null ? String(s.km) : ""),
                el("td", "", s.msg ? "✉" : s.msg === false ? "–" : "?"),
                el("td", "small", s.status || s.dev || ""), act);
      return tr;
    });
  if (!rows.length) {
    const tr = el("tr");
    const td = el("td", "small muted", "No stations heard yet (radio link only).");
    td.colSpan = 7;
    tr.append(td);
    rows.push(tr);
  }
  $("aprs-st-body").replaceChildren(...rows);
}

// ---------------------------------------------------------------- B: bulletins
function buildBln(p) {
  const board = aprsCard("Bulletin board", "BLN0-9 general · BLNA-Z announcements · BLN + line + group");
  const ul = el("ul", "aprs-bln");
  ul.id = "aprs-bln-list";
  board.append(ul);
  const own = aprsCard("Own bulletin", "repeated with a decaying rate: 1, 2, 4, 8 … min, then every 30 min until it ends");
  const line = aprsInput("aprs-bln-line", "Line 0-9 or 1WX", "mono call", 6);
  line.value = "0";
  const hours = el("select");
  hours.id = "aprs-bln-hours";
  hours.setAttribute("aria-label", "Duration");
  for (const h of [1, 2, 4]) hours.append(new Option(`${h} h`, String(h), h === 2, h === 2));
  own.append(aprsForm([line, aprsInput("aprs-bln-text", "Bulletin text (up to 67 characters)", "", 120), hours],
    () => aprsPost("bln", $("aprs-bln-line").value, $("aprs-bln-text").value, { hours: +$("aprs-bln-hours").value }, "aprs-st-bln")
      .then((ok) => { if (ok) $("aprs-bln-text").value = ""; }), "Start"), otaStLine("aprs-st-bln"));
  const ol = el("ul", "aprs-bln");
  ol.id = "aprs-bln-own";
  own.append(ol);
  p.append(board, own);
}

function renderBln(a) {
  const kindName = { general: "general", announcement: "announcement", group: "group" };
  const items = a.bulletins.map((b) => {
    const li = el("li", "");
    li.append(el("b", "mono", b.to), el("span", "small muted", ` ${kindName[b.kind] || b.kind}${b.group ? " " + b.group : ""} · `),
              el("b", "mono", b.src), cbSpan(b.src),
              el("span", "small muted", ` · ${aprsAgo(b.last)}${b.n > 1 ? " · " + b.n + "×" : ""}`),
              el("div", "aprs-blntext", b.text));
    return li;
  });
  if (!items.length) items.push(el("li", "small muted", "No bulletins heard yet."));
  $("aprs-bln-list").replaceChildren(...items);
  $("aprs-bln-own").replaceChildren(...a.own_bln.slice().reverse().map((b) => {
    const li = el("li", "");
    li.append(el("b", "mono", b.to + " "), el("span", "", b.text),
      el("span", "small muted", b.stopped ? ` · ended · sent ${b.sent}×` : ` · sent ${b.sent}× · ends in ${Math.round(b.left / 60)} min `));
    if (!b.stopped) li.append(otaBtn("Stop", "ota-chip", () => aprsPost("bln_stop", b.id)));
    return li;
  }));
}

// ---------------------------------------------------------------- B: ANSRVR groups
function buildGroups(p) {
  const c = aprsCard("ANSRVR groups", "group messages over APRS-IS · membership lasts 12 h, Renew (K) keeps it quietly");
  c.append(aprsForm([aprsInput("aprs-grp-name", "Group, e.g. APRSATS", "mono call aprs-grpin", 20)],
    () => aprsPost("join", $("aprs-grp-name").value, "", {}, "aprs-st-grp").then((ok) => { if (ok) $("aprs-grp-name").value = ""; }), "Join"));
  const tools = el("div", "ota-row");
  tools.append(otaBtn("My groups (L)", "sm", () => aprsPost("mine", "", "", {}, "aprs-st-grp")),
               otaBtn("Descriptions (D)", "sm", () => aprsPost("describe", "", "", {}, "aprs-st-grp")),
               otaBtn("Renew all (K)", "sm", () => aprsPost("keep", "", "", {}, "aprs-st-grp")),
               otaBtn("Conversation with ANSRVR", "sm", () => aprsOpenConv("ANSRVR")));
  const mine = el("div", "small muted aprs-grp-mine");
  mine.id = "aprs-grp-mine";
  c.append(tools, otaStLine("aprs-st-grp"), mine);
  const list = el("div", "aprs-groups");
  list.id = "aprs-grp-list";
  // CR156: what ANSRVR answered, sorted into this tab (all of it stays in Messages too)
  const dir = aprsCard("Groups on ANSRVR", "from Descriptions (D), Members and My groups");
  const flt = aprsInput("aprs-dir-filter", "Filter, e.g. ISS or EMCOMM", "", 30);
  flt.oninput = () => renderGroups(S.aprs);
  const dl = el("ul", "aprs-dir");
  dl.id = "aprs-dir";
  dir.append(flt, dl);
  const log = aprsCard("Answers from ANSRVR", "latest first");
  const ll = el("ul", "aprs-dir aprs-anslog");
  ll.id = "aprs-anslog";
  log.append(ll);
  p.append(c, list, dir, log);
}

function renderGroupDir(a) {
  const mine = a.ansrvr || {};
  $("aprs-grp-mine").textContent = mine.mine_at
    ? "ANSRVR, " + otaTime(mine.mine_at) + ": " + (mine.mine.length ? "member of " + mine.mine.join(", ") : "no memberships")
    : "";
  const q = ($("aprs-dir-filter").value || "").trim().toUpperCase();
  const joined = new Set(a.groups.map((g) => g.name));
  const rows = a.directory.filter((e) => !q || (e.name + " " + (e.desc || "") + " " + (e.owner || "")).toUpperCase().includes(q))
    .map((e) => {
      const li = el("li", "aprs-dir-row");
      const t = el("div", "");
      t.append(el("b", "mono", e.name), el("span", "muted", e.members != null ? ` (${e.members})` : ""),
               el("span", "", e.desc ? " " + e.desc : ""), el("span", "small muted", e.owner ? " · Own: " + e.owner : ""));
      const b = el("div", "ota-row");
      if (joined.has(e.name)) b.append(el("span", "small ota-ok", "joined"));
      else b.append(otaBtn("Join", "ota-chip", () => aprsPost("join", e.name, "", {}, "aprs-st-grp")));
      b.append(otaBtn("Members", "ota-chip", () => aprsPost("members", e.name, "", {}, "aprs-st-grp")));
      li.append(t, b);
      return li;
    });
  $("aprs-dir").replaceChildren(...(rows.length ? rows
    : [el("li", "small muted", a.directory.length ? "No group matches the filter." : "Nothing yet - press Descriptions (D).")]));
  const log = (mine.log || []).slice().reverse();
  $("aprs-anslog").replaceChildren(...(log.length ? log.map((l) => {
    const li = el("li", "aprs-dir-row");
    li.append(el("span", "mono", l.text), el("span", "small muted", otaTime(l.at)));
    return li;
  }) : [el("li", "small muted", "No answer yet.")]));
}

function renderGroups(a) {
  const cards = a.groups.map((g) => {
    const an = a.ansrvr || {};
    const notListed = an.mine_at && g.joined_at && an.mine_at > g.joined_at && !an.mine.includes(g.name);
    const c = aprsCard(g.name, notListed ? "not a member according to ANSRVR (L) - Join again"
      : (g.expires ? `member until ${otaTime(g.expires)}` : "") + (g.confirmed ? " · confirmed by ANSRVR" : ""));
    const tools = el("div", "ota-row");
    tools.append(otaBtn("Renew", "ota-chip", () => aprsPost("keep", g.name, "", {}, "aprs-st-grp")),
                 otaBtn("Members", "ota-chip", () => aprsPost("members", g.name, "", {}, "aprs-st-grp")),
                 otaBtn("Leave", "ota-chip", () => aprsPost("leave", g.name, "", {}, "aprs-st-grp")));
    const ol = el("ol", "ota-msgs");
    ol.replaceChildren(...(g.msgs.length ? g.msgs.map((m) => {
      const li = el("li", "ota-m " + (m.own ? "out" : "in"));
      li.append(el("div", "mono", (m.own ? "" : m.call + ": ") + m.text), el("div", "ota-meta", otaTime(m.at)));
      return li;
    }) : [el("li", "ota-m note", "No group messages yet.")]));
    const id = "aprs-cq-" + g.name;
    const f = aprsForm([aprsInput(id, `CQ ${g.name}: text to all members`, "", 60)],
      () => aprsPost("cq", g.name, $(id).value, {}, "aprs-st-grp").then((ok) => { if (ok) $(id).value = ""; }));
    c.append(tools, ol, f);
    return c;
  });
  const list = $("aprs-grp-list");
  const focus = document.activeElement && document.activeElement.id && document.activeElement.id.startsWith("aprs-cq-")
    ? [document.activeElement.id, document.activeElement.value] : null;
  list.replaceChildren(...(cards.length ? cards : [el("p", "small muted", "Not in a group yet - join one above.")]));
  if (focus && $(focus[0])) { $(focus[0]).value = focus[1]; $(focus[0]).focus(); }
  renderGroupDir(a);
}

// ---------------------------------------------------------------- E: services
function buildServices(p) {
  const grid = el("div", "aprs-services");
  grid.id = "aprs-svc";
  p.append(el("p", "small muted", "APRS-IS services answer APRS messages. Answers come back over an iGate - check the way with Ping. " +
    "Which services are up: services.aprslive.com"), grid);
}

function renderServices(a) {
  const grid = $("aprs-svc");
  if (grid.childElementCount !== a.services.length) {
    grid.replaceChildren(...a.services.map((s) => {
      const c = aprsCard(s.name, s.call);
      c.dataset.call = s.call;
      c.append(el("p", "small", s.desc));
      if (s.note) c.append(el("p", "small muted", s.note));
      const id = "aprs-svc-" + s.call;
      const chips = el("div", "ota-row");
      for (const [label, text] of s.templates) {
        chips.append(otaBtn(label, "ota-chip", () => { $(id).value = text; $(id).focus(); }, text));
      }
      if (s.ping) chips.append(otaBtn("Ping", "ota-chip", () => aprsPost("msg", s.call, s.ping, {}, id + "-st"), `Sends “${s.ping}”`));
      const f = aprsForm([aprsInput(id, `Message to ${s.call}`, "mono", 120)],
        () => aprsPost("msg", s.call, $(id).value, {}, id + "-st").then((ok) => { if (ok) $(id).value = ""; }));
      const ol = el("ol", "ota-msgs aprs-svcmsgs");
      ol.id = id + "-msgs";
      c.append(chips, f, otaStLine(id + "-st"), ol);
      return c;
    }));
  }
  for (const s of a.services) {
    const ol = $("aprs-svc-" + s.call + "-msgs");
    const hist = a.history.filter((h) => h.call === s.call).slice(-6);
    ol.replaceChildren(...hist.map(aprsLine));
  }
}

// ---------------------------------------------------------------- D: own station
function buildMe(p) {
  const pos = aprsCard("Position", "one report now, with comment and the frequency you are QRV on");
  pos.append(aprsForm([aprsInput("aprs-me-freq", "QRV MHz, e.g. 145.500", "mono", 8),
                       aprsInput("aprs-me-cmt", "Comment, e.g. Gerhard, TinyBox Client", "", 43)],
    () => aprsPost("position", "", $("aprs-me-cmt").value, { freq: $("aprs-me-freq").value }, "aprs-st-pos"), "Send position"),
    otaStLine("aprs-st-pos"));
  const st = aprsCard("Status", "a status report now (up to 62 characters)");
  st.append(aprsForm([aprsInput("aprs-me-status", "e.g. QRV 145.500 FM - call me", "", 62)],
    () => aprsPost("status", "", $("aprs-me-status").value, {}, "aprs-st-status"), "Send status"), otaStLine("aprs-st-status"));
  const ob = aprsCard("Objects", "a place on the map: event, field day, frequency - Delete takes it off again");
  const sym = el("select");
  sym.id = "aprs-obj-sym";
  sym.setAttribute("aria-label", "Symbol");
  ob.append(aprsForm([aprsInput("aprs-obj-name", "Name (9)", "mono", 9), sym,
                      aprsInput("aprs-obj-cmt", "Comment", "", 43),
                      aprsInput("aprs-obj-lat", "lat (empty = here)", "mono", 10), aprsInput("aprs-obj-lon", "lon", "mono", 11)],
    () => aprsPost("object", $("aprs-obj-name").value, $("aprs-obj-cmt").value,
                   { sym: $("aprs-obj-sym").value, lat: $("aprs-obj-lat").value, lon: $("aprs-obj-lon").value }, "aprs-st-obj"), "Set"),
    otaStLine("aprs-st-obj"));
  const ul = el("ul", "aprs-bln");
  ul.id = "aprs-obj-list";
  ob.append(ul);
  p.append(pos, st, ob);
}

function renderMe(a) {
  const sym = $("aprs-obj-sym");
  if (!sym.options.length) for (const [k, v] of Object.entries(a.obj_symbols)) sym.append(new Option(v, k));
  $("aprs-obj-list").replaceChildren(...Object.entries(a.objects).map(([name, o]) => {
    const li = el("li", "");
    li.append(el("b", "mono", name), el("span", "small", ` ${a.obj_symbols[o.sym] || o.sym} · ${o.lat.toFixed(4)}, ${o.lon.toFixed(4)} · ${o.comment || ""} · `),
              el("span", "small muted", (o.alive ? "on the map since " : "deleted ") + otaTime(o.at) + " "));
    if (o.alive) {
      li.append(otaBtn("Send again", "ota-chip", () => aprsPost("object", name, o.comment, { sym: o.sym, lat: o.lat, lon: o.lon }, "aprs-st-obj")),
                otaBtn("Delete", "ota-chip", () => aprsPost("kill", name, "", {}, "aprs-st-obj")));
    }
    return li;
  }));
}

// ---------------------------------------------------------------- render
function renderAprs() {
  const a = S && S.aprs;
  const nav = $("nav-ota");
  if (nav) {
    nav.classList.toggle("hidden", !(S && (S.aprs || S.ota)));
    nav.classList.toggle("active", view === "aprs");
    const n = $("nav-aprs-n");
    if (n) { n.textContent = a && a.unread ? String(a.unread) : ""; n.classList.toggle("hidden", !(a && a.unread)); }
  }
  if (a) aprsAlert(a);
  if (!S || view !== "aprs") return;
  if (!aprsBuilt) buildAprs();
  for (const b of $("aprs-tabs").children) {
    b.classList.toggle("on", b.dataset.tab === aprsTab);
    if (b.dataset.tab === aprsTab) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    if (b.dataset.tab === "msgs") b.textContent = "Messages" + (a && a.unread ? ` (${a.unread})` : "");
  }
  for (const [k] of APRS_TABS) $(k === "ota" ? "otaview" : "aprs-p-" + k).classList.toggle("hidden", k !== aprsTab);
  $("aprs-sub").textContent = a ? `as ${S.mycall} · nothing goes out by itself` : "APRS messages are off: [aprs] messages = no in tbclient.conf";
  if (!a) return;
  if (aprsTab === "msgs") renderMsgs(a);
  else if (aprsTab === "stations") renderStations(a);
  else if (aprsTab === "bln") renderBln(a);
  else if (aprsTab === "groups") renderGroups(a);
  else if (aprsTab === "services") renderServices(a);
  else if (aprsTab === "me") renderMe(a);
  else if (aprsTab === "ota") renderOta();
}

// a new message: BK tone / popup as for mentions in the chat (settings: Mention alert)
function aprsAlert(a) {
  if (aprsUnreadSeen < 0) { aprsUnreadSeen = a.unread; return; }
  if (a.unread > aprsUnreadSeen && typeof notifyCfg !== "undefined" && (notifyCfg.popup || notifyCfg.tone)) {
    const c = a.conversations.find((x) => x.unread);
    if (notifyCfg.tone && typeof playBK === "function") playBK();
    const away = document.hidden || !document.hasFocus();
    if (notifyCfg.popup && away && typeof canPopup === "function" && canPopup() && Notification.permission === "granted" && c) {
      showPopup(`APRS message from ${c.call}`, c.text, null);
    }
  }
  aprsUnreadSeen = a.unread;
}
