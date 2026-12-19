// TBClient web GUI - APRS On The Air (CR148, aprsota.org).
// Part of app.js, split by sections (Refactoring R11); index.html loads the parts in order.
/* Everything the bot says is untrusted text: textContent only; the only link shown is
 * the one the server built to aprsota.org. The server keeps the bot's limits and sends
 * the position report only after the user's own Host / Chase. */
"use strict";

let otaBuilt = false;
let otaMsg = "";                 // last error or note under the buttons
let otaMsgAt = 0;

// st: id of the status line under the form that sent it (CR151) - else the line at the top
async function otaPost(act, arg, text, st) {
  let j = {}, ok = false;
  try {
    const r = await fetch("/api/ota", {
      method: "POST", headers: { "Content-Type": "application/json", "X-TBClient": "1" },
      body: JSON.stringify({ act, arg: arg || "", text: text || "" }),
    });
    j = await r.json().catch(() => ({}));
    ok = r.ok;
  } catch (e) {
    j = { error: "client not reachable" };
  }
  if (st) {
    otaStatus(st, ok, ok ? otaSentText(j, text) : (j.error || "not sent"));
  } else {
    otaMsg = ok ? "" : (j.error || "not sent");
    otaMsgAt = Date.now();
  }
  renderOta();
  return ok;
}

// CR151: what went out - and how it was changed for APRS (ü -> ue)
function otaSentText(j, typed) {
  if (!j.text) return "sent";
  const changed = typed && j.text !== typed.trim().replace(/\s+/g, " ") && !j.text.endsWith(typed.trim());
  return `sent to ${j.to}: \u201c${j.text}\u201d` + (j.num ? ` {${j.num}}` : "") +
    " - waiting for the ack" + (changed ? " (written in plain ASCII as APRS needs it)" : "");
}

function otaStatus(id, ok, text) {
  const e = $(id);
  if (!e) return;
  e.className = "ota-st " + (ok ? "ok" : "err");
  e.textContent = (ok ? "\u2713 " : "\u2717 ") + text;
  clearTimeout(e._t);
  e._t = setTimeout(() => { e.textContent = ""; e.className = "ota-st"; }, ok ? 20000 : 30000);
}

function otaStLine(id) {
  const e = el("div", "ota-st");
  e.id = id;
  e.setAttribute("role", "status");
  return e;
}

function otaBtn(label, cls, onclick, title) {
  const b = el("button", cls || "", label);
  b.type = "button";
  if (title) b.title = title;
  b.onclick = onclick;
  return b;
}

function buildOta() {
  const root = $("otaview");
  root.replaceChildren();
  const head = el("div", "ota-head");
  const tt = el("div", "ota-tt");
  tt.append(el("h2", "", "APRS On The Air"));
  const sub = el("span", "small muted", "");
  sub.id = "ota-sub";
  tt.append(sub);
  const tools = el("div", "ota-tools");
  tools.append(otaBtn("Ping", "sm", () => otaPost("ping"), "Tests the way to the OTA bot: heard on RF or via the internet"),
               otaBtn("Refresh ops (CQ)", "sm", () => otaPost("cq"), "Asks the bot which ops are on the air"),
               otaBtn("Send position now", "sm", () => otaPost("beacon"), "One position report now (at most every 20 s)"),
               otaBtn("Back", "sm", () => setView(backView())));
  head.append(tt, tools);
  const ping = el("div", "ota-ping hidden");
  ping.id = "ota-ping";
  const msg = el("div", "hint hidden");
  msg.id = "ota-msg";
  const restored = el("div", "small muted hidden");
  restored.id = "ota-restored";

  const cols = el("div", "ota-cols");
  const left = el("div", "ota-col");
  // ops on the air
  const ops = el("section", "ota-card");
  const oh = el("div", "ota-ch");
  oh.append(el("h3", "", "Ops on the air"), el("span", "small muted", ""));
  oh.lastChild.id = "ota-ops-at";
  const ol = el("div", "ota-ops");
  ol.id = "ota-ops";
  const chaseForm = el("form", "ota-form");
  chaseForm.autocomplete = "off";
  const cl = el("label", "small", "Chase");
  const ci = el("input", "mono call");
  ci.id = "ota-chase-call"; ci.maxLength = 9; ci.placeholder = "Call"; ci.spellcheck = false;
  cl.htmlFor = ci.id;
  const cg = el("input", "");
  cg.id = "ota-chase-text"; cg.maxLength = 50; cg.placeholder = "Greeting, e.g. Hello from JN88";
  cg.setAttribute("aria-label", "Greeting");
  const cb = el("button", "primary sm", "Chase");
  cb.type = "submit";
  chaseForm.append(cl, ci, cg, cb);
  chaseForm.onsubmit = (e) => { e.preventDefault(); otaChase(ci.value, cg.value); };
  ops.append(oh, ol, chaseForm, otaStLine("ota-st-chase"));
  // the chases (CR149: one per host) and the stations worked
  const ch = el("section", "ota-card hidden");
  ch.id = "ota-chase";
  const wk = el("section", "ota-card hidden");
  wk.id = "ota-worked";
  // my op
  const my = el("section", "ota-card");
  const mh = el("div", "ota-ch");
  mh.append(el("h3", "", "My op"), el("span", "small muted", "not on the air"));
  mh.lastChild.id = "ota-host-st";
  const hf = el("form", "ota-form");
  hf.autocomplete = "off";
  const hl = el("label", "small", "Description");
  const hi = el("input", "");
  hi.id = "ota-host-text"; hi.maxLength = 60; hi.placeholder = "e.g. POTA OE-0123 or where you are";
  hl.htmlFor = hi.id;
  const hb = el("button", "primary sm", "Host");
  hb.type = "submit";
  hf.append(hl, hi, hb);
  hf.onsubmit = (e) => { e.preventDefault(); otaPost("host", "", hi.value, "ota-st-host"); };
  const hbtns = el("div", "ota-row");
  hbtns.id = "ota-host-btns";
  for (const [a, label, t] of [["chasers", "Chasers", "Who waits for your QSL"], ["info", "Info", "Grid, QSOs, points, minutes left"],
                               ["stay", "Stay +30 min", "Up to 120 minutes in all"], ["done", "Done", "Ends your op"]]) {
    hbtns.append(otaBtn(label, "sm", () => otaPost(a), t));
  }
  const hpos = otaBtn("Send position now", "sm", () => otaPost("beacon"), "If OTA did not hear the report after Host");
  hpos.dataset.always = "1";
  hbtns.append(hpos);
  const qf = el("form", "ota-form");
  qf.autocomplete = "off";
  const ql = el("label", "small", "QSL to");
  const qi = el("input", "mono call");
  qi.id = "ota-qsl-call"; qi.maxLength = 9; qi.placeholder = "Chaser"; qi.spellcheck = false;
  ql.htmlFor = qi.id;
  const qt = el("input", "");
  qt.id = "ota-qsl-text"; qt.maxLength = 40; qt.placeholder = "e.g. 73 Gerhard";
  qt.setAttribute("aria-label", "QSL text");
  const qb = el("button", "sm", "QSL");
  qb.type = "submit";
  qf.append(ql, qi, qt, qb);
  qf.onsubmit = (e) => { e.preventDefault(); otaPost("qsl", qi.value, qt.value, "ota-st-host").then((ok) => { if (ok) { qi.value = ""; qt.value = ""; } }); };
  my.append(mh, hf, hbtns, qf, otaStLine("ota-st-host"));
  left.append(ops, ch, wk, my);

  const right = el("div", "ota-col");
  const conv = el("section", "ota-card ota-conv");
  const vh = el("div", "ota-ch");
  vh.append(el("h3", "", "Conversation with OTA"), el("span", "small muted", "the bot is on the internet - an iGate puts its replies on the air"));
  const vl = el("ol", "ota-msgs");
  vl.id = "ota-msgs";
  const vf = el("form", "ota-form ota-send");
  vf.autocomplete = "off";
  const vi = el("input", "mono");
  vi.id = "ota-free"; vi.maxLength = 67; vi.placeholder = "Message to OTA, e.g. TIME or PLAN 2026-12-20T09:00"; vi.spellcheck = false;
  vi.setAttribute("aria-label", "Message to OTA");
  const vb = el("button", "primary sm", "Send");
  vb.type = "submit";
  vf.append(vi, vb);
  vf.onsubmit = (e) => { e.preventDefault(); otaPost("send", "", vi.value, "ota-st-free").then((ok) => { if (ok) vi.value = ""; }); };
  conv.append(vh, vl, vf, otaStLine("ota-st-free"));
  // other APRS messages to us
  const oth = el("section", "ota-card");
  const th = el("div", "ota-ch");
  th.append(el("h3", "", "Other APRS messages"), el("span", "small muted", "to and from other stations"));
  const tl = el("ol", "ota-msgs ota-others");
  tl.id = "ota-others";
  const tf = el("form", "ota-form");
  tf.autocomplete = "off";
  const tc = el("input", "mono call");
  tc.id = "ota-msg-call"; tc.maxLength = 9; tc.placeholder = "To"; tc.spellcheck = false;
  tc.setAttribute("aria-label", "To");
  const tx = el("input", "");
  tx.id = "ota-msg-text"; tx.maxLength = 67; tx.placeholder = "Text (up to 67 characters)";
  tx.setAttribute("aria-label", "Text");
  const tb = el("button", "sm", "Send");
  tb.type = "submit";
  tf.append(tc, tx, tb);
  tf.onsubmit = (e) => { e.preventDefault(); otaPost("msg", tc.value, tx.value, "ota-st-msg").then((ok) => { if (ok) tx.value = ""; }); };
  oth.append(th, tl, tf, otaStLine("ota-st-msg"));
  right.append(conv, oth);
  cols.append(left, right);

  const foot = el("p", "small muted ota-foot",
    "Position reports go out only after your own Host or Chase (once, within its 5 minutes) or with \u201cSend position now\u201d. " +
    "A message is repeated at most 3 times (30 / 60 / 120 s) until the ack comes. The bot's command limits are kept here. ");
  const a = el("a", "", "aprsota.org");
  a.href = "https://aprsota.org/"; a.target = "_blank"; a.rel = "noopener";
  foot.append(a);
  const cbf = el("p", "small muted ota-foot", "");
  cbf.id = "ota-cbfoot";
  root.append(head, restored, ping, msg, cols, foot, cbf);
  otaBuilt = true;
}

// CR150: name and QTH from the callbook (HamQTH / QRZ), if configured
function cbInfo(call) {
  const c = S && S.cb && S.cb.calls ? S.cb.calls[call.split("-")[0].split("/").sort((a, b) => b.length - a.length)[0]] : null;
  if (!c) return "";
  return [c.name, c.qth || c.country].filter(Boolean).join(" · ");
}
function cbSpan(call) {
  const t = cbInfo(call);
  return t ? el("span", "ota-cb", " " + t) : document.createTextNode("");
}

// CR150: a direct APRS message to a host or another station
function otaReply(call) {
  $("ota-msg-call").value = call;
  const st = $("ota-st-msg");
  if (st) { st.className = "ota-st"; st.textContent = `Reply to ${call} - type the text and press Send`; }
  const t = $("ota-msg-text");
  t.focus();
  t.scrollIntoView({ block: "center", behavior: "smooth" });
}

function otaChase(call, text) {
  otaPost("chase", call, text, "ota-st-chase").then((ok) => { if (ok) { $("ota-chase-call").value = ""; $("ota-chase-text").value = ""; } });
}

function otaTime(at) {
  return at ? hhmm(at) : "";
}

function otaLine(h) {
  const li = el("li", "ota-m " + (h.way === "out" ? "out" : h.way === "note" ? "note" : "in"));
  if (h.way === "note") { li.textContent = h.text + " · " + otaTime(h.at); return li; }
  const who = h.call === "OTA" ? "" : (h.way === "out" ? "→ " + h.call + ": " : h.call + ": ");
  const t = el("div", "mono", who + h.text);
  let meta;
  if (h.way === "out") {
    const st = { sent: h.tries > 1 ? `sent ${h.tries}×` : "sent", acked: "acked ✓✓", rejected: "rejected", failed: "no ack",
                 restart: "no ack (restart)" }[h.state] || h.state;
    meta = `${otaTime(h.at)} · {${h.num}} · ${st}`;
  } else {
    const way = h.gate ? `on the air via iGate ${h.gate}` : h.via_is ? "internet" : "heard on the air";
    meta = `${h.call === "OTA" ? "OTA · " : ""}${otaTime(h.at)} · ${way}${h.num ? " · ack sent" : ""}`;
  }
  const md = el("div", "ota-meta", meta);
  if (h.call !== "OTA") {
    const cb = cbInfo(h.call);
    if (cb) md.append(" · " + cb);
    if (h.way === "in") md.append(" ", otaBtn("\u21a9 Reply", "ota-chip", () => otaReply(h.call), `Reply to ${h.call}`));
  }
  li.append(t, md);
  if (h.way === "out" && (h.state === "failed" || h.state === "restart")) li.classList.add("failed");
  return li;
}

function renderOta() {
  const nav = $("nav-ota");
  if (nav) {
    nav.classList.toggle("hidden", !(S && S.ota));
    nav.classList.toggle("active", view === "ota");
  }
  if (!S || view !== "ota") return;
  if (!otaBuilt) buildOta();
  const o = S.ota;
  if (!o) {
    $("ota-sub").textContent = "APRS messages are off: [aprs] messages = no in tbclient.conf";
    return;
  }
  $("ota-sub").textContent = `Messages to the OTA bot as ${S.mycall}` +
    (S.aprs_pos ? "" : " · no position: set [station] locator or [aprs] lat/lon");
  // ping
  const p = $("ota-ping");
  p.classList.toggle("hidden", !o.ping);
  if (o.ping) {
    p.className = "ota-ping " + (o.ping.rf ? "ok" : "is");
    p.replaceChildren(el("b", "", o.ping.text), document.createTextNode(` · ${otaTime(o.ping.at)}` +
      (o.ping.gate ? ` · replies reach you via iGate ${o.ping.gate}` : o.ping.rf ? "" : " · no iGate on the air for you")));
  }
  const rs = $("ota-restored");
  const r = o.restored;
  rs.classList.toggle("hidden", !r);
  if (r) rs.textContent = `State of ${r.at ? otaTime(r.at) : "the last session"} restored` +
    (r.unacked ? ` · ${r.unacked} message${r.unacked === 1 ? "" : "s"} without ack (shown as “no ack” or sent again)` : "");
  const cbf = $("ota-cbfoot");
  cbf.textContent = S.cb ? (S.cb.service === "hamqth" ? "Names and QTH: data provided by HamQTH.com" : "Names and QTH: QRZ.com")
    + (S.cb.error ? ` (now: ${S.cb.error})` : "") : "";
  const m = $("ota-msg");
  const showMsg = otaMsg && Date.now() - otaMsgAt < 15000;
  m.classList.toggle("hidden", !showMsg);
  m.textContent = showMsg ? otaMsg : "";
  // ops
  $("ota-ops-at").textContent = o.ops_at ? "from CQ · " + otaTime(o.ops_at) : "press Refresh ops (CQ)";
  const base = (c) => c.split("-")[0];
  const chasing = new Set(o.chases.filter((c) => c.state !== "timeout").map((c) => base(c.call)));
  const worked = new Set(o.worked.map((w) => base(w.call)));
  const rows = o.ops.map((c) => {
    const on = chasing.has(base(c)), done = worked.has(base(c));
    const r = el("div", "ota-op" + (on ? " on" : ""));
    const who = el("span", "");
    who.append(el("b", "mono", c), cbSpan(c));
    r.append(who);
    if (on) r.append(el("span", "ota-tag", "chasing"));
    else if (done) {
      const w = el("span", "ota-row");
      w.append(el("span", "ota-tag ota-ok", "worked ✓"),
               otaBtn("Chase again", "sm", () => otaChase(c, $("ota-chase-text").value),
                      "Already worked - a second QSO in the same op gives no new points (a new op does)"));
      r.append(w);
    } else r.append(otaBtn("Chase", "primary sm", () => otaChase(c, $("ota-chase-text").value), `Chase ${c}`));
    return r;
  });
  if (!rows.length) rows.push(el("p", "small muted pad", o.ops_note || (o.ops_at ? "No ops on the air." : "Not asked yet.")));
  $("ota-ops").replaceChildren(...rows);
  // the chases, one block per host (CR149)
  const cs = $("ota-chase");
  cs.classList.toggle("hidden", !o.chases.length);
  if (o.chases.length) {
    const h = el("div", "ota-ch");
    h.append(el("h3", "", o.chases.length > 1 ? `Chasing (${o.chases.length})` : "Chasing"),
             el("span", "small muted", "each host sends the QSL by hand"));
    const kids = [h];
    const order = { requested: 1, beacon: 2, chasing: 3, timeout: 0 };
    for (const c of o.chases) {
      const box = el("div", "ota-chase");
      const top = el("div", "ota-ch");
      const who = el("span", "");
      who.append(el("b", "mono", c.call + (c.grid ? " · " + c.grid : "")), cbSpan(c.call));
      top.append(who);
      top.append(otaBtn("Close", "sm", () => otaPost("cancel", c.call), `Stop showing the chase of ${c.call}`));
      const n = order[c.state] || 0;
      const step = (i, title, text) => {
        const d = el("div", "ota-step" + (n > i ? " done" : n === i ? " now" : ""));
        d.append(el("b", "", `${i} · ${title}`), el("span", "", text));
        return d;
      };
      const steps = el("div", "ota-steps");
      steps.append(step(1, "CHASE sent", c.state === "requested" ? `waiting for OTA · ${c.left} s` : n ? "acknowledged by OTA" : "-"),
                   step(2, "Position report", c.state === "beacon"
                     ? `sent · OTA must hear it within ${Math.floor(c.left / 60)}:${String(c.left % 60).padStart(2, "0")}`
                     : n > 2 ? "heard by OTA" : "sent when OTA asks"),
                   step(3, "Waiting for QSL", n === 3 ? "the host confirms by hand - this can take a while" : "-"));
      box.append(top, steps);
      if (c.state === "timeout") box.append(el("p", "hint", "No answer in time - press Chase again, or check the way with Ping."));
      if (c.link) {
        const a = el("a", "small", c.link.replace("https://", ""));
        a.href = c.link; a.target = "_blank"; a.rel = "noopener";
        box.append(a);
      }
      kids.push(box);
    }
    cs.replaceChildren(...kids);
  }
  const wk = $("ota-worked");
  wk.classList.toggle("hidden", !o.worked.length);
  if (o.worked.length) {
    const h = el("div", "ota-ch");
    h.append(el("h3", "", `Worked (${o.worked.length})`), el("span", "small muted", "QSL received"));
    const ul = el("ul", "ota-worked");
    for (const w of o.worked) {
      const li = el("li", "");
      li.append(el("b", "mono", w.call), cbSpan(w.call), el("span", "small muted", " · " + otaTime(w.at) + " · "),
                el("span", "small", w.qsl));
      const chips = el("span", "ota-chips");
      chips.append(otaBtn("\u21a9 Reply", "ota-chip", () => otaReply(w.call),
                          `A message straight to ${w.call}, e.g. tnx fer QSO`));
      if (w.link) {
        const a = el("a", "ota-chip", "op \u2197");
        a.href = w.link; a.target = "_blank"; a.rel = "noopener";
        a.title = "The op on aprsota.org";
        chips.append(a);
      }
      li.append(chips);
      ul.append(li);
    }
    wk.replaceChildren(h, ul);
  }
  // my op
  const hs = o.host ? o.host.state : "";
  $("ota-host-st").textContent = { requested: "waiting for OTA", beacon: "position report sent", on_air: "on the air",
                                   done: "op complete", timeout: "no answer in time" }[hs] || "not on the air";
  for (const b of $("ota-host-btns").children) b.disabled = hs !== "on_air" && b.textContent !== "Info" && !b.dataset.always;
  // conversation
  const ml = $("ota-msgs");
  const atEnd = ml.scrollTop + ml.clientHeight >= ml.scrollHeight - 20;
  ml.replaceChildren(...(o.conv.length ? o.conv.map(otaLine) : [el("li", "ota-m note", "Nothing yet - start with Ping.")]));
  if (atEnd) ml.scrollTop = ml.scrollHeight;
  $("ota-others").replaceChildren(...(o.others.length ? o.others.map(otaLine)
    : [el("li", "ota-m note", "No messages to or from other stations yet.")]));
}
