"""Web GUI of the client: static files + a small JSON API (standard library only).

Reachable in the LAN/WAN without login (decided, see PLANUNG.md 11/5).
What stays protected:
  * writes need Content-Type application/json and the header X-TBClient: 1.
    A foreign web page cannot send that without a CORS preflight, which we
    never answer -> no sending under your call from a malicious page.
  * strict Content-Security-Policy, the page only uses textContent
    (chat texts come from the air and are untrusted).

API:
  GET  /api/state?since=<version>   snapshot; waits up to 25 s for a change
  GET  /api/state?since=<version>&ch=<n>   ch = channel shown (its terminal lines; 0 = monitor)
  POST /api/connect {"target": "CALL", "ch": n} (both optional, CR42/CR45)
  POST /api/disconnect {"ch": n} | /api/leave | /api/channel/close {"ch": n}
  POST /api/term   {"text": "...", "ch": n}   a raw line from the terminal view (CR43)
  POST /api/peer/heard {"ch": n}             CR78: ask the TBClient there whom it hears
  POST /api/peer/fun  {"ch", "act", "arg"}   CR78: ping, speed, chess-new/move/resign/end/close,
                                              CR122: ct-new/place/random/ready/cq/resign/close
  POST /api/games     {"act", "arg"}          CR126: leaderboards (top [game], close)
  POST /api/prefix    {"act", "arg"}          CR123: Prefix raten (start "OM 12 10", join, tip "A", stop, close)
  POST /api/contest   {"act", "arg", "to"}    CR122: the same against the TinyBox (new/place/...),
                                              with "to": against that client, through the box
  POST /api/peer/clear {"ch": n}             CR78: delete the chat history with it (both sides)
  POST /api/peer/img   {"ch", "data", "blurhash", "caption"}  CR78: a picture to the TBClient
  POST /api/peer/imgget {"ch", "hash"}       CR78: fetch a picture from the TBClient that sent it
  POST /api/ui     {"dest": "CQ", "via": "OE3XBS-8,WIDE2-1", "text": "..."}   one UI frame
                   from the monitor (CR66) -> {"ok": true} or {"ok": false, "error": "..."}
  POST /api/join   {"board": n}
  POST /api/say    {"text": "..."}
  POST /api/react  {"seq": n, "emoji": ":+1"}
  POST /api/symbol {"symbol": "/-"}  ("" = none)
  POST /api/history  {"n": 10}   older history lines of the board (CR13)
  POST /api/histmode {"mode": "missed"|"none"|"10"|"20"}   history when joining

Mailbox (C3), all local - only "sync" goes on air:
  GET  /api/mail?folder=inbox|sent|outbox|b:<RUBRIC>   message list (no texts)
  POST /api/mail/open     {"id": n}          -> the message with text (marks it read)
  POST /api/mail/delete   {"id": n}
  POST /api/mail/save     {"oid": n|null, "type": "P"|"B", "to": "...", "subject": "...",
                           "body": "..."}   -> {"oid": n}  (into the outbox)
  POST /api/mail/discard  {"oid": n}
  POST /api/mail/subscribe {"rubric": "ALL", "on": true}
  POST /api/mail/sync {"scope": "mail"|"bulletins"|"login"}
  POST /api/mail/abort    orderly abort of the running sync or text fetch (CR40;
                          /api/mail/cancel is the old name)
  POST /api/mail/fetch {"id": n}   fetch this text now (CR40) -> {"ok": true} or
                          {"ok": false, "error": "not connected"} (forgotten, not queued)
  POST /api/mail/news   subscribe TBNEWS + fetch bulletins ("Read about new features")

Images in the chat (CR12):
  POST /api/image      {"data": <base64 WebP/JPEG>, "blurhash": "...", "caption": "...",
                        "quote": "~^CALL HHMM " | ""}  -> {"ok": true, "hash": "a1b2c3"}
                       upload, then the chat line goes out
  POST /api/image/get  {"hash": "a1b2c3"}     fetch an image someone posted
  POST /api/image/retry                       send a failed upload again
  POST /api/image/dismiss                     take the finished/failed upload off the GUI
  GET  /img/<hash>                            the image file (WebP or JPEG)
  GET  /file/<hash>/<name>                    CR78: a file from/for a TBClient (download)
  POST /api/peer/file  {"ch", "name", "data"}  CR78: offer a file (base64, max 64 KB)
  POST /api/peer/fileget {"ch", "hash"}      CR78: fetch a file from the TBClient that offered it
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import time
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from prcore import connlog                 # CSV and ADIF of the connection log (CR44)
from prcore import webguard                # CR100: who may use the web GUI
from prcore.text import isnum

from . import VERSION, peerfile
from .core import ClientCore

log = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parent / "web"
SHARED = Path(__file__).resolve().parent.parent / "tinybox" / "web"   # CR55: one copy for both GUIs
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".json": "application/json",
         ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp"}
FILES = {"/": "index.html", "/app.css": "app.css", "/app.js": "app.js",
         "/emoji.json": "emoji.json", "/aprs/symbols-0.png": "aprs/aprs-symbols-24-0@2x.png",
         "/aprs/symbols-1.png": "aprs/aprs-symbols-24-1@2x.png",
         "/aprs/names.json": "aprs/names.json", "/manifest.json": "manifest.json",
         "/logo.svg": "logo.svg", "/aprsstats.js": "aprsstats.js", "/aprsgraph.js": "aprsgraph.js",
         "/chess.js": "chess.js",
         "/contest.js": "contest.js",
         "/prefix.js": "prefix.js", "/prefix-map.jpg": "prefix-map.jpg",
         "/contest-room.jpg": "contest-room.jpg",
         "/aprsview.js": str(SHARED / "aprsview.js"), "/aprsview.css": str(SHARED / "aprsview.css")}
# CR42: the icons of the connection in the top bar
FILES.update({f"/conn/{p.name}": f"conn/{p.name}" for p in (STATIC / "conn").glob("*.png")})
FILES.update({f"/app/{p.name}": f"app/{p.name}" for p in (STATIC / "app").glob("*.js")})   # R11
# CR11: the sticker set (fixed files in the client, never sent over the air)
FILES.update({f"/stickers/{p.name}": f"stickers/{p.name}"
              for p in (STATIC / "stickers").glob("*") if p.suffix in (".webp", ".json")})
HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; script-src 'self'; style-src 'self'; "
                                "img-src 'self' data:; connect-src 'self'; "
                                "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}
REASONS = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found",
           405: "Method Not Allowed", 413: "Payload Too Large", 415: "Unsupported Media Type"}
CALL_AT_RE = re.compile(r"^[A-Z0-9]{1,6}(-\d{1,2})?(,[A-Z0-9]{1,6}(-\d{1,2})?){0,9}"
                        r"(@[A-Z0-9#.-]{1,40})?$")      # CR27: up to 10 recipients
RUBRIC_RE = re.compile(r"^[A-Z0-9]{1,6}$")
MAX_BODY = 131072        # a message for the outbox can be long
PEER = object()          # CR113: key for the address of the browser in headers
POLL_SEC = 25
APRS_CACHE_SEC = 10      # CR103: one evaluation serves all tabs for this long


class WebServer:
    def __init__(self, core: ClientCore) -> None:
        self.core = core
        self.allow = webguard.parse_allow(core.cfg.web_allow)     # CR100
        self.hosts = webguard.parse_hosts(core.cfg.web_hosts)
        self._refused: set[str] = set()                           # log each address once
        self._aprs: dict[tuple, tuple[float, asyncio.Task]] = {}  # CR103: evaluations by query

    async def _aprs_eval(self, kind: str, *args):
        """CR103: APRS statistics in a thread (with 250,000 frames "All" takes seconds - the
        client must not stand still meanwhile), the result kept APRS_CACHE_SEC; the same
        query while it runs waits for the same evaluation."""
        key = (kind, *args)
        now = time.monotonic()
        hit = self._aprs.get(key)
        if hit and (not hit[1].done() or now - hit[0] < APRS_CACHE_SEC):
            return await hit[1]
        st = self.core.aprs_stats
        fn = {"stats": st.report, "graph": lambda w, me: st.graph(w, me=me), "station": st.station}[kind]
        task = asyncio.ensure_future(asyncio.to_thread(fn, *args))
        for k in [k for k, (t, tk) in self._aprs.items() if tk.done() and now - t >= APRS_CACHE_SEC]:
            del self._aprs[k]
        self._aprs[key] = (now, task)
        try:
            return await task
        except Exception:
            self._aprs.pop(key, None)
            raise

    async def start(self) -> asyncio.base_events.Server:
        cfg = self.core.cfg
        server = await asyncio.start_server(self._client, cfg.web_host, cfg.web_port)
        log.debug("web server on %s:%s", cfg.web_host, cfg.web_port)
        return server

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        peer = writer.get_extra_info("peername")
        addr = peer[0] if isinstance(peer, tuple) and peer else None
        if not webguard.peer_allowed(addr, self.allow):              # CR100
            if addr not in self._refused and len(self._refused) < 1000:
                self._refused.add(addr)
                log.warning("web GUI: refused %s (not in [web] allow = %s)", addr,
                            self.core.cfg.web_allow)
            try:                       # read the request first, so the browser shows the answer
                await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 5)
                await self._send(writer, 403, {"error": "not from the own network"})
            except (asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError,
                    ConnectionError, OSError):
                pass
            writer.close()
            return
        try:
            while True:
                keep = await self._request(reader, writer)
                if not keep:
                    break
        except (asyncio.IncompleteReadError, ConnectionError, asyncio.LimitOverrunError,
                ValueError):
            pass
        except Exception:
            log.exception("web request failed")
        finally:
            writer.close()

    async def _request(self, reader, writer) -> bool:
        head = await reader.readuntil(b"\r\n\r\n")
        if len(head) > 16384:
            return False
        lines = head.decode("latin-1").split("\r\n")
        method, target, _ = (lines[0].split(" ") + ["", ""])[:3]
        headers = {}
        for h in lines[1:]:
            k, sep, v = h.partition(":")
            if sep:
                headers[k.strip().lower()] = v.strip()
        length = int(headers.get("content-length", "0") or 0)
        if length > MAX_BODY:
            await self._send(writer, 413, {"error": "too large"})
            return False
        body = await reader.readexactly(length) if length else b""
        url = urlsplit(target)
        if not webguard.host_allowed(headers.get("host"), self.hosts):   # CR100: DNS rebinding
            await self._send(writer, 403, {"error": "unknown host name, see [web] hosts"})
            return False
        if method == "POST" and not webguard.origin_allowed(headers.get("origin"),
                                                            headers.get("host")):
            await self._send(writer, 403, {"error": "foreign origin"})
            return False
        peer = writer.get_extra_info("peername")
        headers[PEER] = peer[0] if peer else ""          # CR113: who asks (not a header)
        res = await self._route(method, url.path, parse_qs(url.query), headers, body)
        status, payload, ctype = res[:3]
        await self._send(writer, status, payload, ctype, res[3] if len(res) > 3 else None)
        return headers.get("connection", "").lower() != "close"

    async def _route(self, method, path, query, headers, body):
        core = self.core
        if path.startswith("/api/"):
            if method == "GET" and path == "/api/state":
                since = int((query.get("since") or ["-1"])[0] or -1)
                ch = (query.get("ch") or [""])[0]            # CR45: the channel shown
                await core.wait_change(since, POLL_SEC)
                return 200, core.snapshot(int(ch) if isnum(ch) else None), None
            if method == "GET" and path == "/api/aprs/station":     # CR65: one call
                win = (query.get("win") or ["0"])[0]
                call = (query.get("call") or [""])[0]
                if not call:
                    return 400, {"error": "call"}, None
                res = await self._aprs_eval("station", call.upper().strip(), int(win) if isnum(win) else 0)
                lvl = core.levels.get(call.upper().strip())       # CR112: last audio level
                return 200, ({**res, "level": lvl} if isinstance(res, dict) and lvl else res), None
            if method == "GET" and path == "/api/aprs/graph":       # CR79: network graph
                win = (query.get("win") or ["0"])[0]
                return 200, await self._aprs_eval("graph", int(win) if isnum(win) else 0, core.cfg.mycall), None
            if method == "GET" and path == "/api/aprs/stats":       # CR61
                win = (query.get("win") or ["0"])[0]
                return 200, await self._aprs_eval("stats", int(win) if isnum(win) else 0), None
            if method == "GET" and path == "/api/term.txt":         # CR152: terminal transcript
                ch = (query.get("ch") or [""])[0]
                text = core.term_text(int(ch)) if isnum(ch) else None
                if text is None:
                    return 404, {"error": "no such channel"}, None
                name = f"tbclient-terminal-{ch}-{time.strftime('%Y%m%d-%H%M')}.txt"
                return 200, text.encode("utf-8"), "text/plain; charset=utf-8", \
                    {"Content-Disposition": f'attachment; filename="{name}"'}
            if method == "GET" and path == "/api/connlog":          # CR44
                return 200, core.logbook.rows(200), None
            if method == "GET" and path in ("/api/connlog.csv", "/api/connlog.adi"):
                return self._connlog_file(path)
            if method == "GET" and path == "/api/mail":
                folder = (query.get("folder") or ["inbox"])[0]
                if folder not in ("inbox", "sent", "outbox") and not folder.startswith(("b:", "s:")):
                    return 400, {"error": "folder"}, None
                return 200, {"folder": folder, "items": core.mailbox.folder(folder)}, None
            if method != "POST":
                return 405, {"error": "method"}, None
            if headers.get("x-tbclient") != "1":
                return 403, {"error": "X-TBClient header missing"}, None
            if not headers.get("content-type", "").startswith("application/json"):
                return 415, {"error": "json only"}, None
            try:
                data = json.loads(body or b"{}")
                if not isinstance(data, dict):
                    raise ValueError
            except ValueError:
                return 400, {"error": "bad json"}, None
            ok = True
            if path == "/api/connect":           # {"target": "OE3XBS-8", "ch": 2} (CR42/45)
                t, ch = data.get("target"), data.get("ch")
                ok = await core.connect(None if t is None else str(t),
                                        ch if isinstance(ch, int) else None)
            elif path == "/api/disconnect":      # {"ch": 2}; none = the chat channel
                ch = data.get("ch")
                core.disconnect(ch if isinstance(ch, int) else None)
            elif path == "/api/aprs/stats/reset":  # CR61
                core.aprs_stats.reset()
                self._aprs.clear()                   # CR103: no old numbers after a reset
            elif path == "/api/monitor/clear":    # CR50
                core.clear_monitor()
            elif path == "/api/ui":               # CR66: one UI frame from the monitor
                err = core.send_ui(str(data.get("dest", "")), str(data.get("via", "")),
                                   str(data.get("text", "")))
                return (200, {"ok": True}, None) if err is None \
                    else (400, {"ok": False, "error": err}, None)
            elif path == "/api/channel/close":   # CR45: an offline channel goes away
                ch = data.get("ch")
                ok = core.close_channel(ch if isinstance(ch, int) else 0)
            elif path == "/api/leave":
                core.leave()
            elif path == "/api/join":
                ok = core.join(int(data.get("board", 0)))
            elif path == "/api/freq":              # CR44: frequency of this session (MHz)
                ok = core.set_freq(str(data.get("freq", "")))
            elif path == "/api/term":              # CR43: a raw line from the terminal
                ch = data.get("ch")
                ok = core.send_raw(str(data.get("text", "")), ch if isinstance(ch, int) else None)
            elif path == "/api/peer/img":          # CR78: {"ch", "data", "blurhash", "caption"}
                try:
                    raw = base64.b64decode(str(data.get("data", "")), validate=True)
                except (ValueError, TypeError):
                    return 400, {"error": "bad data"}, None
                ch = data.get("ch")
                h = core.peer_image(ch if isinstance(ch, int) else 0, raw,
                                    str(data.get("blurhash", "")), str(data.get("caption", "")))
                return (200, {"ok": True, "hash": h}, None) if h else (400, {"ok": False}, None)
            elif path == "/api/peer/file":         # CR78: {"ch", "name", "data"} - offer a file
                try:
                    raw = base64.b64decode(str(data.get("data", "")), validate=True)
                except (ValueError, TypeError):
                    return 400, {"error": "bad data"}, None
                ch = data.get("ch")
                ok = core.peer_file(ch if isinstance(ch, int) else 0, str(data.get("name", "")), raw)
            elif path == "/api/peer/fileget":      # CR78: {"ch", "hash"} - fetch from the sender
                ch = data.get("ch")
                ok = core.peer_file_get(ch if isinstance(ch, int) else 0, str(data.get("hash", "")))
            elif path == "/api/peer/imgget":       # CR78: {"ch", "hash"} - fetch from the sender
                ch = data.get("ch")
                ok = core.peer_image_get(ch if isinstance(ch, int) else 0, str(data.get("hash", "")))
            elif path == "/api/peer/fun":          # CR78: {"ch", "act", "arg"} ping/speed/chess-*
                ch = data.get("ch")
                ok = core.peer_fun(ch if isinstance(ch, int) else 0, str(data.get("act", "")),
                                   str(data.get("arg", "")))
            elif path == "/api/contest":           # CR122: {"act", "arg"} CQ contest vs the box
                ok = core.contest_act(str(data.get("act", "")), str(data.get("arg", "")),
                                      str(data.get("to", ""))[:12])
            elif path == "/api/games":             # CR126: {"act": top|close, "arg": game} leaderboards
                ok = core.games_act(str(data.get("act", "")), str(data.get("arg", ""))[:20])
            elif path == "/api/aprs/app":          # CR152: {"act", "arg", "text", "extra"} APRS program
                hist = core.aprsmsg.history if core.aprsmsg is not None else []
                last = hist[-1] if hist else None
                extra = data.get("extra") if isinstance(data.get("extra"), dict) else {}
                err = core.aprs_act(str(data.get("act", ""))[:12], str(data.get("arg", ""))[:12],
                                    str(data.get("text", ""))[:120], extra)
                if err is not None:
                    return 400, {"ok": False, "error": err}, None
                hist = core.aprsmsg.history if core.aprsmsg is not None else []
                new = [h for h in hist[-3:] if h is not last and h["way"] == "out"]
                return 200, {"ok": True, "to": new[-1]["call"] if new else "",
                             "text": new[-1]["text"] if new else "", "num": new[-1]["num"] if new else ""}, None
            elif path == "/api/ota":               # CR148: {"act", "arg", "text"} APRS On The Air
                hist = core.aprsmsg.history if core.aprsmsg is not None else []
                last = hist[-1] if hist else None
                err = core.ota_act(str(data.get("act", ""))[:12], str(data.get("arg", ""))[:12],
                                   str(data.get("text", ""))[:120])
                if err is not None:
                    return 400, {"ok": False, "error": err}, None
                hist = core.aprsmsg.history if core.aprsmsg is not None else []
                new = [h for h in hist[-3:] if h is not last and h["way"] == "out"
                       and (last is None or h["at"] >= last["at"])]   # CR151: what really went out
                return 200, {"ok": True, "to": new[-1]["call"] if new else "",
                             "text": new[-1]["text"] if new else "", "num": new[-1]["num"] if new else ""}, None
            elif path == "/api/forecast":          # CR72: {"act": get|close, "loc"}
                ok = core.forecast_act(str(data.get("act", "")), str(data.get("loc", "")))
            elif path == "/api/prefix":            # CR123: {"act", "arg"} Prefix raten in the board
                ok = core.prefix_act(str(data.get("act", "")), str(data.get("arg", ""))[:40])
            elif path == "/api/peer/clear":        # CR78: {"ch": n} - delete the chat history
                ch = data.get("ch")
                ok = core.peer_clear(ch if isinstance(ch, int) else 0)
            elif path == "/api/peer/accept":       # CR99: {"ch": n} - take its new key
                ch = data.get("ch")
                ok = core.peer_accept(ch if isinstance(ch, int) else 0)
            elif path == "/api/peer/heard":        # CR78: {"ch": n} - whom it hears
                ch = data.get("ch")
                ok = core.peer_heard(ch if isinstance(ch, int) else 0)
            elif path == "/api/adm":               # CR94: {"line": "STATUS"} - sysop, signed
                ok = core.admin(str(data.get("line", "")), str(data.get("refresh", "")))
            elif path == "/api/say":
                ok = core.say(str(data.get("text", "")))
            elif path == "/api/react":
                ok = core.react(int(data.get("seq", -1)), str(data.get("emoji", "")))
            elif path == "/api/symbol":
                ok = core.set_symbol(str(data.get("symbol", "")))
            elif path == "/api/profile":           # CR73: {"name", "loc", "home"}
                err = core.profiles.set(str(data.get("name", "")), str(data.get("loc", "")),
                                        str(data.get("home", "")))
                return (200, {"ok": True}, None) if not err \
                    else (400, {"ok": False, "error": err}, None)
            elif path == "/api/profile/later":     # CR73: "Later" on the invitation
                core.profiles.later()
            elif path == "/api/history":
                ok = core.load_history(int(data.get("n", 10)))
            elif path == "/api/histmode":
                ok = core.set_history_mode(str(data.get("mode", "")))
            elif path == "/api/image":
                try:
                    raw = base64.b64decode(str(data.get("data", "")), validate=True)
                except (ValueError, TypeError):
                    return 400, {"error": "bad data"}, None
                h = core.send_image(raw, str(data.get("blurhash", "")),
                                    str(data.get("caption", "")), str(data.get("quote", "")))
                return (200, {"ok": True, "hash": h}, None) if h else (400, {"ok": False}, None)
            elif path == "/api/bfile":             # CR86: {"name", "data", "quote"} into the board
                try:
                    raw = base64.b64decode(str(data.get("data", "")), validate=True)
                except (ValueError, TypeError):
                    return 400, {"error": "bad data"}, None
                h = core.send_board_file(str(data.get("name", "")), raw, str(data.get("quote", "")))
                return (200, {"ok": True, "hash": h}, None) if h else (400, {"ok": False}, None)
            elif path == "/api/lotw":              # CR113: {"data" .p12 base64, "password"}
                # only from this PC: the .p12 and its password never cross the network
                if headers.get(PEER) not in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
                    return 403, {"ok": False, "error": "only in the browser on this PC "
                                                       "(http://127.0.0.1:7744/)"}, None
                from prcore import lotw
                try:
                    raw = base64.b64decode(str(data.get("data", "")), validate=True)
                    st = core.lotw_sign(raw, str(data.get("password", "")))
                except lotw.LotwError as exc:      # (a ValueError too - first)
                    return 400, {"ok": False, "error": str(exc)}, None
                except (ValueError, TypeError):
                    return 400, {"ok": False, "error": "bad data"}, None
                return 200, {"ok": True, "lotw": st}, None
            elif path == "/api/lotw/forget":
                core.lotw_forget()
            elif path == "/api/bfile/get":         # CR86: {"hash", "name"}
                ok = core.fetch_board_file(str(data.get("hash", "")), str(data.get("name", "")))
            elif path == "/api/bfile/retry":
                ok = core.bfiles.retry()
            elif path == "/api/bfile/dismiss":
                core.bfiles.dismiss_upload()
            elif path == "/api/image/get":
                ok = core.fetch_image(str(data.get("hash", "")))
            elif path == "/api/image/retry":
                ok = core.images.retry()
            elif path == "/api/image/dismiss":
                core.images.dismiss_upload()
            elif path.startswith("/api/mail/"):
                return self._mail(path[10:], data)
            else:
                return 404, {"error": "unknown"}, None
            return (200 if ok else 400), {"ok": ok}, None
        if method != "GET":
            return 405, {"error": "method"}, None
        if path.startswith("/file/"):                # CR78: /file/<hash>/<name> - download
            h, _, name = path[6:].partition("/")
            data = core.files.get(h)
            if data is None:
                return 404, {"error": "not found"}, None
            fname = peerfile.safe_name(unquote(name))
            return 200, data, "application/octet-stream", {
                "Content-Disposition": f'attachment; filename="{fname}"',
                "X-Content-Type-Options": "nosniff"}
        if path.startswith("/img/"):                 # CR12: a fetched or sent image
            data = core.images.store.get(path[5:])
            if data is None:
                return 404, {"error": "not found"}, None
            return 200, data, "image/webp" if data[:4] == b"RIFF" else "image/jpeg"
        name = FILES.get(path)
        if name is None or not (STATIC / name).is_file():
            return 404, {"error": "not found"}, None
        data = (STATIC / name).read_bytes()
        if name == "index.html":                 # the page knows its version (CR18)
            data = data.replace(b"__TBC_VERSION__", VERSION.encode())
        return 200, data, TYPES.get(Path(name).suffix, "application/octet-stream")

    def _connlog_file(self, path: str):
        """The whole connection log as CSV (all, failed connects too) or ADIF
        (connections only, oldest first - as logbook programs expect it)."""
        cfg = self.core.cfg
        name = f"tbclient-connlog-{cfg.mycall}-{time.strftime('%Y%m%d')}{path[-4:]}"
        disp = {"Content-Disposition": f'attachment; filename="{name}"'}
        if path.endswith(".csv"):
            data = connlog.to_csv(self.core.logbook.rows()).encode("utf-8")
            return 200, data, "text/csv; charset=utf-8", disp
        rows = list(reversed(self.core.logbook.rows(connected_only=True)))
        data = connlog.to_adif(rows, cfg.mycall, "TBClient", VERSION, locator=cfg.locator,
                               operator=cfg.mycall, names=self.core.callbook_names()).encode("utf-8")
        return 200, data, "text/plain; charset=us-ascii", disp

    def _mail(self, action: str, data: dict):
        core, box = self.core, self.core.mailbox
        try:
            if action == "open":
                m = box.open(int(data.get("id", 0)))
                core.changed()
                return (200, m, None) if m else (404, {"error": "not found"}, None)
            if action == "delete":
                ok = box.delete(int(data.get("id", 0)))
            elif action == "save":
                kind = str(data.get("type", "P")).upper()
                to = str(data.get("to", "")).strip().upper().replace(" ", "")
                subject = " ".join(str(data.get("subject", "")).split())[:60]
                body = str(data.get("body", "")).replace("\r\n", "\n")
                if kind not in ("P", "B") or not CALL_AT_RE.match(to):
                    return 400, {"error": "address"}, None
                oid = box.save_out(int(data.get("oid") or 0) or None, kind, to, subject, body)
                waits = core.send_outbox()          # CR47: out at once
                if waits:
                    core.sync._notice(f"The mail waits in the outbox: {waits}.")
                core.changed()
                return 200, {"ok": True, "oid": oid, "waits": waits}, None
            elif action == "discard":
                ok = box.discard_out(int(data.get("oid", 0)))
            elif action == "subscribe":
                rubric = str(data.get("rubric", "")).upper()
                if not RUBRIC_RE.match(rubric):
                    return 400, {"error": "rubric"}, None
                box.subscribe(rubric, bool(data.get("on")))
                ok = True
            elif action == "sync":
                ok = core.sync.start(str(data.get("scope", "mail")))
            elif action == "news":
                ok = core.open_news()
            elif action in ("abort", "cancel"):
                core.sync.abort()
                ok = True
            elif action == "fetch":
                err = core.sync.fetch(int(data.get("id", 0)))
                core.changed()
                return (200, {"ok": True}, None) if not err else (200, {"ok": False, "error": err}, None)
            else:
                return 404, {"error": "unknown"}, None
        except (TypeError, ValueError):
            return 400, {"error": "bad value"}, None
        core.changed()
        return (200 if ok else 400), {"ok": ok}, None

    async def _send(self, writer, status, payload, ctype=None, extra=None) -> None:
        if isinstance(payload, (bytes, bytearray)):
            data = bytes(payload)
        else:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            ctype = "application/json; charset=utf-8"
        head = [f"HTTP/1.1 {status} {REASONS.get(status, '')}",
                f"Content-Type: {ctype}", f"Content-Length: {len(data)}",
                "Cache-Control: no-store"] + [f"{k}: {v}" for k, v in HEADERS.items()] \
            + [f"{k}: {v}" for k, v in (extra or {}).items()]
        writer.write(("\r\n".join(head) + "\r\n\r\n").encode("latin-1") + data)
        await writer.drain()
