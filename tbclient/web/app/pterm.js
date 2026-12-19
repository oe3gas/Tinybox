// TBClient web GUI - packet terminal (CR152): any station - node, BBS, digi - as a plain
// terminal, with a transcript to download and quick commands of your own.
// Part of app.js, split by sections (Refactoring R11); index.html loads the parts in order.
"use strict";

const PTERM_DEFAULT = "MH, L, B, I, ?, NODES";
let ptermQuick = PTERM_DEFAULT;
try { ptermQuick = localStorage.getItem("tbc-pterm-quick") || PTERM_DEFAULT; } catch (e) { /* ok */ }

function openPacketTerm() {
  $("sheet").classList.add("hidden");
  // a channel that already is a plain terminal: there; else the first free channel
  const term = (S && S.channels || []).find((c) => c.n && !c.chat && !c.peer && c.state !== "offline");
  if (term) { switchCh(term.n); return; }
  const used = new Set((S && S.channels || []).map((c) => c.n));
  let n = 0;
  for (let x = 1; x <= ((S && S.max_ch) || 5) && !n; x++) if (!used.has(x)) n = x;
  if (!n) n = ((S && S.channels) || []).filter((c) => c.n && c.state === "offline").map((c) => c.n)[0] || 0;
  if (!n) return;
  switchCh(n);
  setTimeout(() => { const i = $("to-call"); if (i) { i.focus(); i.select(); } }, 0);
}

function ptermSend(cmd) {
  api("term", { text: cmd, ch: activeCh });
}

function renderPterm() {
  const bar = $("pterm-bar");
  if (!bar || !S) return;
  const c = curCh();
  const show = view === "term" && activeCh !== 0 && !c.chat && !c.peer;
  $("nav-pterm").classList.toggle("active", show);
  bar.classList.toggle("hidden", !show);
  if (!show) return;
  const key = `${activeCh}|${ptermQuick}|${c.state}`;
  if (bar.dataset.key === key) return;
  bar.dataset.key = key;
  const kids = [el("span", "small muted", "Quick:")];
  for (const q of ptermQuick.split(",").map((x) => x.trim()).filter(Boolean).slice(0, 12)) {
    const b = otaBtn(q, "ota-chip", () => ptermSend(q), `Sends “${q}”`);
    b.disabled = c.state !== "online";
    kids.push(b);
  }
  kids.push(otaBtn("Edit…", "ota-chip", () => {
    const v = prompt("Quick commands, comma separated (saved in this browser):", ptermQuick);
    if (v === null) return;
    ptermQuick = v.trim() || PTERM_DEFAULT;
    try { localStorage.setItem("tbc-pterm-quick", ptermQuick); } catch (e) { /* ok */ }
    renderPterm();
  }, "Change the quick commands"));
  const a = el("a", "ota-chip", "Save transcript");
  a.href = `/api/term.txt?ch=${activeCh}`;
  a.title = "The lines of this channel as a text file";
  kids.push(el("span", "sp"), a);
  bar.replaceChildren(...kids);
}
