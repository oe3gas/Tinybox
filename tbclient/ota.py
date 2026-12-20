"""APRS On The Air (aprsota.org) in the client (CR148).

The OTA bot is an APRS-IS station named OTA; everything goes as APRS messages to it
(prcore.aprsmsg). This module keeps what the GUI shows - the ops on the air (CQ), the
ping result, the chase and the own op - and sends the position report the bot asks for.

Safety: a message "from OTA" can come from anyone on APRS-IS. So a reply never makes the
client transmit by itself, except the ONE position report right after the user's own
Host or Chase, within ARM_SEC, and only once per press. Bot texts are shown as text.
The bot's command limits (handbook) are kept here, so no button sends too often.
"""

from __future__ import annotations

import re
import time
from collections import deque
from typing import Callable

from prcore.aprsmsg import Messenger, Msg, check_text, to_ascii

BOT = "OTA"
WORKED_MAX = 200
STATE_VERSION = 1
ARM_SEC = 330                    # 5 min for the position report, plus a little
CQ_ANSWER_SEC = 180              # a list of calls is the CQ answer only this soon after CQ
SITE = "https://aprsota.org/"
_CALL = re.compile(r"^[A-Z0-9]{1,3}[0-9][A-Z0-9]{0,4}(?:-[0-9]{1,2})?$")
_LINK = re.compile(r"\baprsota\.org/([A-Za-z0-9/_.-]{1,80})")

# handbook: per callsign (any SSID); (seconds, at most) pairs
LIMITS = {"PING": ((60, 2), (600, 5)), "CQ": ((180, 1), (900, 3)),
          "HOST": ((60, 2), (600, 3)), "CHASE": ((60, 4), (600, 8)),
          "CHASERS": ((180, 1), (900, 3)), "INFO": ((180, 1), (900, 3)),
          "TIME": ((180, 1), (900, 3)), "STAY": ((180, 1), (900, 3)),
          "BLAST": ((600, 3),), "QSL": ((60, 6),), "DONE": ((60, 3),), "HELP": ((180, 1),),
          "PLAN": ((180, 2),), "UNPLAN": ((180, 2),)}
_SYNONYM = {"QRV": "HOST", "QST": "BLAST", "QRT": "DONE", "QRX": "PLAN", "CANCEL": "UNPLAN",
            "QRT?": "TIME"}


class OtaSession:
    def __init__(self, messenger: Messenger, beacon: Callable[[], str | None],
                 now: Callable[[], float] = time.time) -> None:
        self.msg = messenger
        self.beacon = beacon                     # sends the position report; None or why not
        self.now = now
        self._sent: dict[str, deque] = {}
        self.ops: list[str] = []
        self.ops_at: float | None = None
        self._cq_parts: dict = {}                  # CR158: parts of a long CQ answer
        self.ops_note = ""
        self.ping: dict | None = None            # {"text", "rf", "at", "gate"}
        # CR149: several chases at once, one per host: call -> {"call", "state", "at",
        # "until", "grid", "link", "qsl", "qsl_at"}; state requested | beacon | chasing | qsl | timeout
        self.chases: dict[str, dict] = {}
        # CR150: QSOs with QSL, kept apart - a new chase of the same host never touches them
        self.worked: list[dict] = []             # {"call", "at", "qsl", "link", "grid"}
        self.restored: dict | None = None        # {"at", "unacked"} after load()
        self.host: dict | None = None            # {"state", "desc", "at", "until"}
        self.notes: list[dict] = []              # what the client did by itself (beacon)
        self._armed: dict | None = None          # {"until"} after the own Host (chases: per chase)
        self._cq_at = 0.0
        self.beacon_at: float | None = None

    # --- the user's commands ---------------------------------------------------------
    def command(self, act: str, arg: str = "", text: str = "") -> str | None:
        """One button or the free text field. None = sent, else why not."""
        act = act.strip().lower()
        arg = arg.strip().upper()
        text = to_ascii(text)                    # CR151: ü -> ue, as APRS needs it
        now = self.now()
        if act == "beacon":                      # "Send position now" - the user's own press
            return self._send_beacon(now, "by hand")
        if act == "send":                        # free text to OTA
            if not text:
                return "no text"
            word = text.split()[0].upper()
            return self._send(_SYNONYM.get(word, word), text, now)
        if act == "chase":
            if not _CALL.match(arg):
                return f"not a callsign: {arg or '(empty)'}"
            err = self._send("CHASE", f"CHASE {arg} {text}".strip(), now)
            if err is None:
                old = self._find(arg)
                if old is not None:
                    del self.chases[old]
                self.chases[arg] = {"call": arg, "state": "requested", "at": now, "until": now + ARM_SEC,
                                    "grid": "", "link": "", "qsl": "", "qsl_at": None, "armed": True}
                if len(self.chases) > 40:            # forget the oldest
                    del self.chases[min(self.chases, key=lambda c: self.chases[c]["at"])]
            return err
        if act == "host":
            err = self._send("HOST", f"HOST {text}".strip(), now)
            if err is None:
                self.host = {"state": "requested", "desc": text, "at": now, "until": now + ARM_SEC}
                self._armed = {"until": now + ARM_SEC}
            return err
        if act == "qsl":
            if not _CALL.match(arg):
                return f"not a callsign: {arg or '(empty)'}"
            return self._send("QSL", f"QSL {arg} {text}".strip(), now)
        if act == "cancel":                      # forget a chase here (the bot times out by itself)
            key = self._find(arg)
            if key is not None:
                del self.chases[key]
            return None
        cmd = act.upper()
        if cmd in ("PING", "CQ", "CHASERS", "INFO", "TIME", "STAY", "DONE", "HELP"):
            err = self._send(cmd, cmd, now)
            if err is None and cmd == "CQ":
                self._cq_at = now
            return err
        return "unknown command"

    def _send(self, cmd: str, text: str, now: float) -> str | None:
        try:
            check_text(text)
        except ValueError as exc:
            return str(exc)
        wait = self._wait(cmd, now)
        if wait:
            return f"{cmd}: the OTA bot allows it again in {wait} s"
        try:
            self.msg.send(BOT, text)
        except ValueError as exc:
            return str(exc)
        self._sent.setdefault(cmd, deque(maxlen=20)).append(now)
        if cmd == "CQ":
            self._cq_at = now
        return None

    def _wait(self, cmd: str, now: float) -> int:
        """Seconds until the bot's limit allows cmd again (0 = now)."""
        sent = self._sent.get(cmd, ())
        wait = 0.0
        for span, most in LIMITS.get(cmd, ((60, 6),)):
            inside = [t for t in sent if now - t < span]
            if len(inside) >= most:
                wait = max(wait, inside[-most] + span - now)
        return int(wait + 0.999)

    def _send_beacon(self, now: float, why: str) -> str | None:
        if self.beacon_at is not None and now - self.beacon_at < 20:
            return "a position report went out less than 20 s ago"
        err = self.beacon()
        if err is None:
            self.beacon_at = now
            self.notes.append({"at": now, "text": f"position report sent ({why})"})
            del self.notes[:-20]
        return err

    # --- what the bot says -----------------------------------------------------------
    def heard(self, m: Msg) -> bool:
        """A message to us; True if it was the bot's. Never transmits except the one armed
        position report."""
        if m.src != BOT or m.kind != "msg":
            return False
        now, t = self.now(), m.text
        if t.startswith("PONG"):
            self.ping = {"text": t, "rf": "heard on RF" in t, "at": now, "gate": m.gate}
        elif "position report within 5 min" in t:
            if "go on the air" in t:
                armed = self._armed
                if armed and now <= armed["until"] and self.host:
                    self._armed = None               # once per press
                    if self._beacon_for(now, "your Host"):
                        self.host["state"] = "beacon"
                        self.host["until"] = now + 300
            else:
                m = re.search(r"to chase (\S+)", t)
                key = self._find(m.group(1)) if m else None
                c = self.chases.get(key) if key else None
                if c and c.get("armed") and c["state"] == "requested" and now <= c["until"]:
                    c["armed"] = False               # once per press
                    if self._beacon_for(now, f"your Chase {c['call']}"):
                        c["state"] = "beacon"
                        c["until"] = now + 300
        elif t.startswith("Now chasing"):
            m = re.match(r"Now chasing (\S+)(?: ([A-R]{2}[0-9]{2}(?:[a-x]{2})?))?", t)
            key = self._find(m.group(1).rstrip(".")) if m else None
            if key:
                c = self.chases[key]
                if c["state"] != "qsl":
                    c["state"] = "chasing"
                c["grid"] = m.group(2) or c["grid"]
                c["link"] = self._link(t) or c["link"]
        elif re.match(r"DE \S+ QSL", t):
            call = t.split()[1].upper()
            if not _CALL.match(call):
                return True
            key = self._find(call)
            if key is None:                          # a QSL without a chase here (restart): keep it
                key = call
                self.chases[key] = {"call": call, "state": "chasing", "at": now, "until": now, "grid": "",
                                    "link": "", "qsl": "", "qsl_at": None, "armed": False}
            c = self.chases.pop(key)
            self.worked.insert(0, {"call": c["call"], "at": now, "qsl": t, "link": c["link"],
                                   "grid": c["grid"]})
            del self.worked[WORKED_MAX:]
        elif " is on the air" in t:
            if self.host:
                self.host["state"] = "on_air"
                self.host["link"] = self._link(t)
        elif t.startswith("Op complete"):
            if self.host:
                self.host["state"] = "done"
        elif t.startswith("No ops on the air"):
            self.ops, self.ops_at, self.ops_note = [], now, t
        elif now - self._cq_at < CQ_ANSWER_SEC:
            part = re.match(r"^\((\d+)/(\d+)\)\s*(.*)$", t)      # CR158: a long list comes as "(1/2) ..." "(2/2) ..."
            calls = (part.group(3) if part else t).split()
            if calls and all(_CALL.match(c) for c in calls):
                if part:
                    k, n = int(part.group(1)), int(part.group(2))
                    if k == 1 or self._cq_parts.get("n") != n or self._cq_parts.get("at", 0) < self._cq_at:
                        self._cq_parts = {"n": n, "at": now, "parts": {}}
                    self._cq_parts["parts"][k] = calls
                    calls = [c for i in sorted(self._cq_parts["parts"]) for c in self._cq_parts["parts"][i]]
                    got = len(self._cq_parts["parts"])
                    note = "" if got >= n else f"part {got} of {n} so far"
                else:
                    note = ""
                self.ops, self.ops_at, self.ops_note = list(dict.fromkeys(calls)), now, note
        return True

    def _find(self, call: str) -> str | None:
        """The chase of this host: the same call, else the same call without SSID (the bot
        finds one op per call, CHASE K7ABC = CHASE K7ABC-6)."""
        call = call.upper()
        if call in self.chases:
            return call
        base = call.split("-")[0]
        same = [k for k in self.chases if k.split("-")[0] == base]
        return max(same, key=lambda k: self.chases[k]["at"]) if same else None

    def _beacon_for(self, now: float, why: str) -> bool:
        """The position report the bot asked for. One sent less than a minute ago serves
        for a second chase too (the bot only needs to hear it)."""
        if self.beacon_at is not None and now - self.beacon_at < 60:
            self.notes.append({"at": now, "text": f"position report of {self._hhmm(self.beacon_at)} "
                                                  f"also serves for {why}"})
            del self.notes[:-20]
            return True
        return self._send_beacon(now, f"OTA asked for it after {why}") is None

    @staticmethod
    def _hhmm(t: float) -> str:
        return time.strftime("%H:%M", time.localtime(t))

    @staticmethod
    def _link(text: str) -> str:
        """Only a link to aprsota.org - never one from the text to elsewhere."""
        m = _LINK.search(text)
        return SITE + m.group(1) if m else ""

    def tick(self, now: float | None = None) -> bool:
        now = self.now() if now is None else now
        changed = False
        if self._armed and now > self._armed["until"]:
            self._armed = None
            changed = True
        for st in [*self.chases.values(), self.host]:
            if st and st["state"] in ("requested", "beacon") and now > st["until"]:
                st["state"] = "timeout"
                changed = True
        return changed

    # --- for the GUI -------------------------------------------------------------------
    def snapshot(self) -> dict:
        now = self.now()
        conv = [h for h in self.msg.history if h["call"] == BOT]
        conv += [{"way": "note", "text": n["text"], "at": n["at"]} for n in self.notes]
        conv.sort(key=lambda h: h["at"])
        others = [h for h in self.msg.history if h["call"] != BOT]
        chases = sorted(self.chases.values(), key=lambda c: -c["at"])
        return {"ops": self.ops, "ops_at": self.ops_at, "ops_note": self.ops_note,
                "ping": self.ping, "restored": self.restored,
                "chases": [self._left(c, now) for c in chases],
                "worked": self.worked,
                "host": self._left(self.host, now), "conv": conv[-60:], "others": others[-40:],
                "armed": bool(self._armed), "wait": {c: self._wait(c, now) for c in LIMITS}}

    # --- CR150: keep the state over a restart ---------------------------------------------
    def dump(self) -> dict:
        return {"v": STATE_VERSION, "at": self.now(), "ops": self.ops, "ops_at": self.ops_at,
                "ops_note": self.ops_note, "ping": self.ping, "chases": self.chases,
                "worked": self.worked, "host": self.host, "notes": self.notes,
                "msg": self.msg.dump()}

    def load(self, data: dict) -> None:
        """A saved state (untrusted file: only the known keys, checked types). Nothing is
        armed after a restart - the automatic position report needs a new press."""
        if not isinstance(data, dict) or data.get("v") != STATE_VERSION:
            return
        now = self.now()
        lst = lambda k: data.get(k) if isinstance(data.get(k), list) else []
        self.ops = [c for c in lst("ops") if isinstance(c, str) and _CALL.match(c)][:50]
        self.ops_at = data.get("ops_at") if isinstance(data.get("ops_at"), (int, float)) else None
        self.ops_note = str(data.get("ops_note") or "")[:80]
        self.ping = data.get("ping") if isinstance(data.get("ping"), dict) else None
        ch = data.get("chases") if isinstance(data.get("chases"), dict) else {}
        self.chases = {}
        for k, c in list(ch.items())[:40]:
            if isinstance(c, dict) and isinstance(k, str) and _CALL.match(k.split()[0]):
                c = {**c, "armed": False}
                if c.get("state") in ("requested", "beacon") and now > float(c.get("until") or 0):
                    c["state"] = "timeout"
                self.chases[k] = c
        self.worked = [w for w in lst("worked") if isinstance(w, dict) and isinstance(w.get("call"), str)][:WORKED_MAX]
        h = data.get("host")
        self.host = h if isinstance(h, dict) else None
        if self.host and self.host.get("state") in ("requested", "beacon") and now > float(self.host.get("until") or 0):
            self.host["state"] = "timeout"
        self.notes = [n for n in lst("notes") if isinstance(n, dict)][-20:]
        unacked = self.msg.load(data.get("msg") if isinstance(data.get("msg"), dict) else {})
        at = data.get("at") if isinstance(data.get("at"), (int, float)) else None
        self.restored = {"at": at, "unacked": unacked}

    @staticmethod
    def _left(st: dict | None, now: float) -> dict | None:
        if not st:
            return None
        return {**st, "left": max(0, round(st["until"] - now))}
