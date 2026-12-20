"""The APRS program of the client (CR152): conversations, heard stations, bulletins,
ANSRVR groups, directed queries, own position / status / objects on demand and the
APRS-IS services that answer messages (MPAD, EMAIL-2, WHO-IS, SMSGTE, WXBOT, WLNK-1).

Everything here transmits only on a button press: no beacon on a timer, no answer to
queries of others. The one exception is an own bulletin, which the user starts with a
decaying repeat and an end (or Stop). What is heard is untrusted text: parsed strictly,
cut short, shown as text - an answer from the internet never makes the client send.
Messages themselves (number, ack, repeat) are prcore.aprsmsg.
"""

from __future__ import annotations

import math
import re
import time
from typing import Callable

from prcore.aprsmsg import Messenger, Msg, check_text, encode, to_ascii

STATIONS_MAX = 300
BULLETINS_MAX = 200
QUERY_SEC = 180                 # an answer within this after the query belongs to it
BLN_STEPS = (0, 60, 180, 420, 900, 1800)   # own bulletin: then every 30 min until it ends
BLN_EVERY = 1800
BLN_HOURS = (1, 2, 4)
GROUP_HOURS = 12                # ANSRVR keeps a member 12 h unless renewed (K, J or CQ)
_CALL = re.compile(r"^[A-Z0-9]{1,6}(?:-[0-9]{1,2})?$")
_GROUP = re.compile(r"^[A-Z0-9]{1,20}$")
_FREQ = re.compile(r"^[0-9]{2,4}\.[0-9]{1,3}$")
_OBJ = re.compile(r"^[A-Za-z0-9 ._/-]{1,9}$")

QUERIES = {"?APRSP": "position", "?APRSS": "status", "?APRSD": "stations heard directly",
           "?APRSL": "stations heard locally (30 min, 2 hops)", "?APRSH": "heard statistics",
           "?APRSO": "its objects", "?APRSV": "software version", "?APRS?": "queries it knows"}

OBJ_SYMBOLS = {"/E": "event", "/r": "repeater / frequency", "/n": "node", "/;": "camp / field day",
               "/-": "house", "/'": "small aircraft", "\\a": "ARES / emergency"}

# APRS-IS services that answer messages. Texts are help only; nothing is sent by itself.
SERVICES = [
    {"call": "MPAD", "name": "MPAD - Multi-Purpose APRS Daemon",
     "desc": "Weather, METAR/TAF, satellite passes and frequencies, nearest repeater, positions, DAPNET pager messages.",
     "note": "Weather for 'your position' uses where APRS-IS last saw you - send a position report first.",
     "templates": [["Weather JN88", "wx jn88"], ["Weather tomorrow", "wx tomorrow"], ["METAR Vienna", "metar loww"],
                   ["ISS pass", "satpass iss"], ["ISS frequencies", "satfreq iss"], ["Where am I", "whereami"]],
     "ping": "satfreq iss"},
    {"call": "EMAIL-2", "name": "EMAIL-2 - e-mail gateway",
     "desc": "An e-mail from APRS: the address first, then the text. Shortcuts and Winlink addresses work too.",
     "note": "Sends a real e-mail - no test ping. 67 characters including the address.",
     "templates": [["E-mail", "name@example.org Text"]], "ping": ""},
    {"call": "WHO-IS", "name": "WHO-IS - callbook",
     "desc": "Send a callsign, get name and QTH back - over the air, without internet on this PC.",
     "note": "", "templates": [["Look up", "DL7PJ"]], "ping": "OE3GAS"},
    {"call": "SMSGTE", "name": "SMSGTE - SMS gateway",
     "desc": "SMS both ways between APRS and mobile phones.",
     "note": "Needs a one-time sign-up with your number (see smsgte.org); may not reach every country.",
     "templates": [["SMS", "@+43664xxxxxxx Text"]], "ping": ""},
    {"call": "WXBOT", "name": "WXBOT - weather forecast",
     "desc": "Forecast for your position or a place.",
     "note": "Mostly US places - in Europe MPAD is the better choice.",
     "templates": [["Today", "today"], ["Tomorrow", "tomorrow"]], "ping": "today"},
    {"call": "WLNK-1", "name": "WLNK-1 - Winlink (APRSLink)",
     "desc": "Winlink mail over APRS: list, read and send short messages.",
     "note": "Needs a Winlink account for your callsign.",
     "templates": [["List", "L"], ["Read no. 1", "R 1"], ["Send", "SP name@example.org Text"]], "ping": ""},
]
SERVICE_CALLS = {s["call"] for s in SERVICES}
BOT_CALLS = SERVICE_CALLS | {"OTA", "ANSRVR"}


def _dist_km(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def _clean(v, n: int = 60) -> str:
    return " ".join("".join(c for c in str(v or "") if c.isprintable()).split())[:n]


def _dm(v: float, w: int, pos: str, neg: str) -> str:
    h = pos if v >= 0 else neg
    v = abs(v)
    d = int(v)
    m = round((v - d) * 60, 2)
    if m >= 60:
        d, m = d + 1, 0.0
    return f"{d:0{w}d}{m:05.2f}{h}"


class AprsApp:
    def __init__(self, messenger: Messenger, send_info: Callable[[bytes], str | None],
                 position: Callable[[], tuple[float, float] | None], symbol: str = "/-",
                 now: Callable[[], float] = time.time) -> None:
        self.msg = messenger
        self.send_info = send_info
        self.position = position
        self.symbol = symbol
        self.now = now
        self.stations: dict[str, dict] = {}
        self.bulletins: dict[str, dict] = {}       # "SRC>BLN1" -> {src, to, kind, group, line, text, first, last, n}
        self.own_bln: list[dict] = []              # {to, text, start, until, next, sent, stopped}
        self.groups: dict[str, dict] = {}          # ANSRVR: name -> {joined_at, msgs: [...]}
        self.directory: dict[str, dict] = {}       # CR156: groups ANSRVR told us of (D, ?, L): name -> {members, desc, owner, at}
        self.ansrvr: dict = {}                     # CR156: last answers {mine: [...]|None, mine_at, log: [...]}
        self._dir_last = ""                        # a description too long for one message: "Own:" follows alone
        self.queries: dict[str, dict] = {}         # call -> {q, at, answer}
        self.objects: dict[str, dict] = {}         # own objects: name -> {lat, lon, sym, comment, alive, at}
        self.read_at: dict[str, float] = {}        # conversation -> read until
        self.own: dict = {}                        # last own position / status sent

    # --- heard frames ------------------------------------------------------------------
    def heard(self, src: str, path: list[str], info: bytes, aprs: dict,
              home: tuple[float, float] | None) -> None:
        """Every decoded APRS frame (aprs = prcore.aprs.decode()): the station list, query
        answers, bulletins and group messages."""
        now = self.now()
        origin = aprs.get("origin") or {}
        call = (origin.get("call") or src).upper()
        if not _CALL.match(call) or call == self.msg.mycall:
            return
        raw = info
        if raw[:1] == b"}" and b":" in raw:                  # third party: the inner payload
            raw = raw.split(b":", 1)[1]
        st = self.stations.get(call) or {"call": call, "first": now, "msg": None, "frames": 0}
        st["last"], st["frames"] = now, st["frames"] + 1
        heard_by = (aprs.get("heard") or {}).get("call") or src
        st["via"] = "internet" if origin.get("gate") else ("direct" if heard_by == call else heard_by)
        st["path"] = ",".join(path)[:80]
        dti = raw[:1]
        if dti in (b"=", b"@", b":"):             # = @: says so; ':' sends messages itself
            st["msg"] = True
        elif dti in (b"!", b"/") and st["msg"] is None:
            st["msg"] = False
        dev = (aprs.get("dest") or {}).get("device") or origin.get("device") or ""
        if dev:
            st["dev"] = _clean(dev, 40)
        if aprs.get("lat") is not None and aprs.get("cat") != "object":
            st["lat"], st["lon"] = aprs["lat"], aprs["lon"]
            st["km"] = round(_dist_km(home, (st["lat"], st["lon"])), 1) if home else None
            st["pos_at"] = now
        if aprs.get("symbol"):
            st["sym"] = aprs["symbol"][:2]
        if dti == b">":
            st["status"] = _clean(raw[1:].decode("latin-1"), 62)
            st["status_at"] = now
        self.stations[call] = st
        if len(self.stations) > STATIONS_MAX:
            del self.stations[min(self.stations, key=lambda c: self.stations[c]["last"])]
        q = self.queries.get(call)
        if q and not q.get("answer") and now - q["at"] < QUERY_SEC:
            kind = aprs.get("cat") or "frame"
            text = st.get("status", "") if dti == b">" else \
                (f"position {st['lat']:.4f}, {st['lon']:.4f}" + (f" · {st['km']} km" if st.get("km") is not None else "")
                 if aprs.get("lat") is not None else _clean(aprs.get("title"), 60))
            q["answer"] = {"kind": kind, "text": text, "at": now}

    def message_seen(self, m: Msg) -> None:
        """Any message heard (also not to us): bulletins go to the board."""
        to = m.to.upper()
        if not to.startswith("BLN") or m.kind != "msg":
            return
        now = self.now()
        line, rest = to[3:4], to[4:]
        kind = "group" if rest else ("general" if line and line in "0123456789" else "announcement")
        key = f"{m.src}>{to}"
        b = self.bulletins.get(key) or {"src": m.src, "to": to, "kind": kind, "group": rest, "line": line,
                                        "first": now, "n": 0}
        b.update(text=_clean(m.text, 67), last=now, n=b["n"] + 1)
        self.bulletins[key] = b
        if len(self.bulletins) > BULLETINS_MAX:
            del self.bulletins[min(self.bulletins, key=lambda k: self.bulletins[k]["last"])]

    def message_to_us(self, m: Msg) -> None:
        """A message to us: answers to queries, ANSRVR group messages ("CQ GROUP text")."""
        now = self.now()
        q = self.queries.get(m.src)
        if q and not q.get("answer") and now - q["at"] < QUERY_SEC:
            q["answer"] = {"kind": "message", "text": m.text, "at": now}
        if m.src.upper() == "ANSRVR":
            self._ansrvr_answer(m.text, now)
        g = re.match(r"^CQ\s+([A-Z0-9]{1,20})\s+(.*)$", m.text, re.I)
        if g and g.group(1).upper() in self.groups:
            grp = self.groups[g.group(1).upper()]
            grp.setdefault("msgs", []).append({"call": m.src, "text": _clean(g.group(2), 67), "at": now})
            del grp["msgs"][:-100]

    def _ansrvr_answer(self, text: str, now: float) -> None:
        """CR156: sort ANSRVR's answers into the Groups tab (they stay in Messages too).
        Known forms: "NAME(3) description Own:CALL" (D), "Own:CALL" (rest of a long one),
        "14 Members In NAME" (? NAME), "Member Of A(15) B(9)" / "No Memberships" (L),
        "Now Monitoring NAME" (J/CQ), "Active Groups Query Disabled" (?)."""
        t = _clean(text, 200).strip()
        log = self.ansrvr.setdefault("log", [])
        log.append({"text": t, "at": now})
        del log[:-30]
        d = re.match(r"^([A-Z0-9]{1,20})\((\d+)\)\s*(.*?)\s*(?:Own:\s*([A-Z0-9/-]{3,12}))?$", t, re.I)
        if d and not t.lower().startswith("member of"):
            name = d.group(1).upper()
            desc = d.group(3).strip()
            e = self.directory.setdefault(name, {})
            e.update({"members": int(d.group(2)), "at": now})
            if desc and desc != "<Description>":
                e["desc"] = desc[:80]
            if d.group(4):
                e["owner"] = d.group(4).upper()
            self._dir_last = "" if d.group(4) else name
            self._trim_directory()
            return
        o = re.match(r"^Own:\s*([A-Z0-9/-]{3,12})$", t, re.I)
        if o:
            if self._dir_last in self.directory:
                self.directory[self._dir_last]["owner"] = o.group(1).upper()
            self._dir_last = ""
            return
        self._dir_last = ""
        c = re.match(r"^(\d+)\s+Members?\s+In\s+([A-Z0-9]{1,20})", t, re.I)
        if c:
            self.directory.setdefault(c.group(2).upper(), {}).update({"members": int(c.group(1)), "at": now})
            self._trim_directory()
            return
        if re.match(r"^No\s+Memberships", t, re.I):
            self.ansrvr["mine"], self.ansrvr["mine_at"] = [], now
            return
        mo = re.match(r"^Member\s+Of\s+(.*)$", t, re.I)
        if mo:
            mine = []
            for name, n in re.findall(r"([A-Z0-9]{1,20})\((\d+)\)", mo.group(1), re.I):
                mine.append(name.upper())
                self.directory.setdefault(name.upper(), {}).update({"members": int(n), "at": now})
            self.ansrvr["mine"], self.ansrvr["mine_at"] = mine, now
            self._trim_directory()
            return
        j = re.match(r"^Now\s+Monitoring\s+([A-Z0-9]{1,20})", t, re.I)
        if j:
            g = self.groups.setdefault(j.group(1).upper(), {"msgs": []})
            g["joined_at"], g["confirmed"] = g.get("joined_at") or now, now

    def _trim_directory(self) -> None:
        while len(self.directory) > 300:
            del self.directory[min(self.directory, key=lambda k: self.directory[k].get("at", 0))]

    # --- commands from the GUI ---------------------------------------------------------
    def command(self, act: str, arg: str, text: str, extra: dict) -> str | None:
        act = act.lower()
        now = self.now()
        try:
            if act == "read":                                   # conversation shown
                self.read_at[arg.upper()] = now
                return None
            if act == "msg":                                    # a message to any station or service
                self.msg.send(arg, text)
                return None
            if act == "query":
                call = arg.upper()
                q = text.upper().strip()
                if not _CALL.match(call):
                    return f"not a callsign: {call}"
                if q not in QUERIES:
                    return "unknown query"
                self.msg.send_plain(call, q, "query")
                self.queries[call] = {"q": q, "at": now, "answer": None}
                return None
            if act == "position":
                return self._position(text, str(extra.get("freq", "")))
            if act == "status":
                t = to_ascii(text)[:62]
                if not t:
                    return "no status text"
                err = self.send_info((">" + t).encode("ascii"))
                if err is None:
                    self.own["status"] = {"text": t, "at": now}
                return err
            if act == "object":
                return self._object(arg, text, extra)
            if act == "kill":
                return self._kill(arg)
            if act == "bln":
                return self._bulletin(arg, text, extra)
            if act == "bln_stop":
                for b in self.own_bln:
                    if b["id"] == arg:
                        b["stopped"] = True
                return None
            if act in ("join", "leave", "cq", "keep", "members", "mine", "describe"):
                return self._group(act, arg.upper(), text)
        except ValueError as exc:
            return str(exc)
        return "unknown command"

    def _position(self, comment: str, freq: str) -> str | None:
        pos = self.position()
        if pos is None:
            return "no position: set [station] locator or [aprs] lat/lon in tbclient.conf"
        freq = freq.strip().replace(",", ".")
        if freq and not _FREQ.match(freq):
            return "frequency as MHz, e.g. 145.500"
        c = to_ascii(comment)
        if freq:
            f = f"{float(freq):07.3f}MHz"              # APRS 1.2 frequency in the comment
            c = f + (" " + c if c else "")
        c = c[:43]
        tab, code = (self.symbol[0], self.symbol[1]) if len(self.symbol) == 2 else ("/", "-")
        info = f"={_dm(pos[0], 2, 'N', 'S')}{tab}{_dm(pos[1], 3, 'E', 'W')}{code}{c}"
        err = self.send_info(info.encode("ascii"))
        if err is None:
            self.own["position"] = {"text": c, "at": self.now()}
        return err

    def _obj_info(self, name: str, o: dict, alive: bool) -> bytes:
        ts = time.strftime("%d%H%Mz", time.gmtime(self.now()))
        sym = o["sym"]
        return (f";{name:<9}{'*' if alive else '_'}{ts}{_dm(o['lat'], 2, 'N', 'S')}{sym[0]}"
                f"{_dm(o['lon'], 3, 'E', 'W')}{sym[1]}{o['comment']}").encode("ascii")

    def _object(self, name: str, comment: str, extra: dict) -> str | None:
        name = to_ascii(name)[:9].strip()
        if not _OBJ.match(name):
            return "object name: 1 to 9 letters, digits, space . _ / -"
        sym = str(extra.get("sym", "/E"))
        if sym not in OBJ_SYMBOLS:
            return "unknown symbol"
        lat, lon = extra.get("lat"), extra.get("lon")
        if lat is None or lon is None or lat == "" or lon == "":
            pos = self.position()
            if pos is None:
                return "no position for the object"
            lat, lon = pos
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            return "lat/lon: degrees, e.g. 48.5641 / 16.0789"
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            return "lat/lon out of range"
        o = {"lat": lat, "lon": lon, "sym": sym, "comment": to_ascii(comment)[:43], "alive": True, "at": self.now()}
        err = self.send_info(self._obj_info(name, o, True))
        if err is None:
            self.objects[name] = o
        return err

    def _kill(self, name: str) -> str | None:
        o = self.objects.get(name)
        if o is None:
            return "no such object"
        err = self.send_info(self._obj_info(name, o, False))
        if err is None:
            o["alive"], o["at"] = False, self.now()
        return err

    def _bulletin(self, line: str, text: str, extra: dict) -> str | None:
        line = line.upper().strip()
        if re.fullmatch(r"[0-9]", line):
            to = "BLN" + line
        elif re.fullmatch(r"[0-9][A-Z0-9]{1,5}", line):     # group bulletin: BLN + line + group
            to = "BLN" + line
        else:
            return "bulletin: line 0-9, or line + group, e.g. 1WX"
        t = to_ascii(text)
        check_text(t)
        hours = int(extra.get("hours") or 2)
        if hours not in BLN_HOURS:
            return "duration: 1, 2 or 4 hours"
        now = self.now()
        self.msg.send_plain(to, t, "bulletin")
        self.own_bln.append({"id": f"{int(now)}{len(self.own_bln)}", "to": to, "text": t, "start": now,
                             "until": now + hours * 3600, "step": 1, "next": now + BLN_STEPS[1],
                             "sent": 1, "stopped": False})
        del self.own_bln[:-20]
        return None

    def _group(self, act: str, group: str, text: str) -> str | None:
        """ANSRVR commands. "?" alone (all groups) is switched off on the server, so it is not offered."""
        if act in ("join", "leave", "cq", "members") and not _GROUP.match(group):
            return "group name: letters and digits"
        now = self.now()
        if act == "join":
            self.msg.send("ANSRVR", f"J {group}")
            self.groups.setdefault(group, {"msgs": []})["joined_at"] = now
        elif act == "leave":
            self.msg.send("ANSRVR", f"U {group}")
            self.groups.pop(group, None)
        elif act == "cq":
            t = to_ascii(text)
            if not t:
                return "no text"
            self.msg.send("ANSRVR", f"CQ {group} {t}")
            g = self.groups.setdefault(group, {"msgs": []})
            g["joined_at"] = now
            g["msgs"].append({"call": self.msg.mycall, "text": t, "at": now, "own": True})
        elif act == "keep":                                     # quiet renewal: K G1 G2 ...
            names = [group] if group else sorted(self.groups)
            if not names or not all(_GROUP.match(n) for n in names):
                return "no group to renew" if not names else "group name: letters and digits"
            line = "K"
            for n in names:
                if len(line) + 1 + len(n) > 67:
                    self.msg.send("ANSRVR", line)
                    line = "K"
                line += " " + n
            self.msg.send("ANSRVR", line)
            for n in names:
                self.groups.setdefault(n, {"msgs": []})["joined_at"] = now
        elif act == "members":
            self.msg.send("ANSRVR", f"? {group}")
        elif act == "mine":
            self.msg.send("ANSRVR", "L")
        elif act == "describe":
            self.msg.send("ANSRVR", "D")
        return None

    def tick(self) -> bool:
        """Own bulletins: decaying repeat until their end or Stop."""
        now = self.now()
        changed = False
        for b in self.own_bln:
            if b["stopped"] or now < b["next"]:
                continue
            if now >= b["until"]:
                b["stopped"] = True
                changed = True
                continue
            if self.send_info(encode(b["to"], b["text"], "")) is None:
                b["sent"] += 1
            b["step"] += 1
            b["next"] = now + (BLN_STEPS[b["step"]] - BLN_STEPS[b["step"] - 1]
                               if b["step"] < len(BLN_STEPS) else BLN_EVERY)
            changed = True
        return changed

    # --- for the GUI -------------------------------------------------------------------
    def conversations(self) -> list[dict]:
        """One entry per partner (messages with numbers, queries, bots except OTA)."""
        conv: dict[str, dict] = {}
        for h in self.msg.history:
            c = h["call"]
            if c == "OTA" or c.startswith("BLN"):
                continue
            e = conv.setdefault(c, {"call": c, "last": 0, "unread": 0, "text": "",
                                    "bot": c in BOT_CALLS})
            e["last"], e["text"] = h["at"], h["text"]
            if h["way"] == "in" and h["at"] > self.read_at.get(c, 0):
                e["unread"] += 1
        return sorted(conv.values(), key=lambda e: -e["last"])

    def snapshot(self) -> dict:
        now = self.now()
        st = sorted(self.stations.values(), key=lambda s: -s["last"])[:150]
        return {
            "conversations": self.conversations(),
            "history": [h for h in self.msg.history if h["call"] != "OTA" and not h["call"].startswith("BLN")][-200:],
            "stations": st,
            "bulletins": sorted(self.bulletins.values(), key=lambda b: -b["last"]),
            "own_bln": [{**b, "left": max(0, round(b["until"] - now))} for b in self.own_bln],
            "groups": [{"name": n, "joined_at": g.get("joined_at"),
                        "expires": (g["joined_at"] + GROUP_HOURS * 3600) if g.get("joined_at") else None,
                        "confirmed": g.get("confirmed"),
                        "msgs": g.get("msgs", [])[-50:]} for n, g in sorted(self.groups.items())],
            "directory": [{"name": n, **e} for n, e in sorted(self.directory.items())],
            "ansrvr": {"mine": self.ansrvr.get("mine"), "mine_at": self.ansrvr.get("mine_at"),
                       "log": self.ansrvr.get("log", [])[-15:]},
            "queries": self.queries, "query_names": QUERIES,
            "objects": self.objects, "obj_symbols": OBJ_SYMBOLS, "own": self.own,
            "services": SERVICES, "bln_hours": BLN_HOURS,
            "unread": sum(e["unread"] for e in self.conversations()),
        }

    # --- keep over a restart -----------------------------------------------------------
    def dump(self) -> dict:
        return {"v": 1, "stations": self.stations, "bulletins": self.bulletins, "own_bln": self.own_bln,
                "groups": self.groups, "directory": self.directory, "ansrvr": self.ansrvr, "objects": self.objects, "read_at": self.read_at, "own": self.own}

    def load(self, d) -> None:
        if not isinstance(d, dict) or d.get("v") != 1:
            return
        dct = lambda k: d.get(k) if isinstance(d.get(k), dict) else {}
        self.stations = {k: v for k, v in dct("stations").items() if isinstance(v, dict) and _CALL.match(k)}
        self.bulletins = {k: v for k, v in dct("bulletins").items() if isinstance(v, dict)}
        self.own_bln = [b for b in (d.get("own_bln") or []) if isinstance(b, dict) and "id" in b]
        for b in self.own_bln:                    # nothing goes on by itself after a restart
            b["stopped"] = True
        self.groups = {k: v for k, v in dct("groups").items() if isinstance(v, dict) and _GROUP.match(k)}
        self.directory = {k: v for k, v in dct("directory").items() if isinstance(v, dict) and _GROUP.match(k)}
        self.ansrvr = dct("ansrvr")
        self.objects = {k: v for k, v in dct("objects").items() if isinstance(v, dict)}
        self.read_at = {k: v for k, v in dct("read_at").items() if isinstance(v, (int, float))}
        self.own = dct("own")
