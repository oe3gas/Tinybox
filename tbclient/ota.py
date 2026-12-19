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

from prcore.aprsmsg import Messenger, Msg, check_text

BOT = "OTA"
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
        self.ops_note = ""
        self.ping: dict | None = None            # {"text", "rf", "at", "gate"}
        self.chase: dict | None = None           # {"call", "state", "at", "until", "grid", "link", "qsl"}
        self.host: dict | None = None            # {"state", "desc", "at", "until"}
        self.notes: list[dict] = []              # what the client did by itself (beacon)
        self._armed: dict | None = None          # {"kind", "until"} after the own Host/Chase
        self._cq_at = 0.0
        self.beacon_at: float | None = None

    # --- the user's commands ---------------------------------------------------------
    def command(self, act: str, arg: str = "", text: str = "") -> str | None:
        """One button or the free text field. None = sent, else why not."""
        act = act.strip().lower()
        arg = arg.strip().upper()
        text = " ".join(text.split())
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
                self.chase = {"call": arg, "state": "requested", "at": now, "until": now + ARM_SEC,
                              "grid": "", "link": "", "qsl": ""}
                self._armed = {"kind": "chase", "until": now + ARM_SEC}
            return err
        if act == "host":
            err = self._send("HOST", f"HOST {text}".strip(), now)
            if err is None:
                self.host = {"state": "requested", "desc": text, "at": now, "until": now + ARM_SEC}
                self._armed = {"kind": "host", "until": now + ARM_SEC}
            return err
        if act == "qsl":
            if not _CALL.match(arg):
                return f"not a callsign: {arg or '(empty)'}"
            return self._send("QSL", f"QSL {arg} {text}".strip(), now)
        if act == "cancel":                      # forget the chase here (the bot times out)
            self.chase = None
            self._armed = None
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
            armed = self._armed
            kind = "host" if "go on the air" in t else "chase"
            if armed and armed["kind"] == kind and now <= armed["until"]:
                self._armed = None                   # once per press
                if self._send_beacon(now, f"OTA asked for it after your {kind.capitalize()}") is None:
                    if kind == "chase" and self.chase:
                        self.chase["state"] = "beacon"
                        self.chase["until"] = now + 300
                    elif self.host:
                        self.host["state"] = "beacon"
                        self.host["until"] = now + 300
        elif t.startswith("Now chasing"):
            if self.chase:
                self.chase["state"] = "chasing"
                g = re.match(r"Now chasing \S+ ([A-R]{2}[0-9]{2}(?:[a-x]{2})?)", t)
                self.chase["grid"] = g.group(1) if g else ""
                self.chase["link"] = self._link(t)
        elif re.match(r"DE \S+ QSL", t):
            if self.chase:
                self.chase["state"] = "qsl"
                self.chase["qsl"] = t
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
            calls = t.split()
            if calls and all(_CALL.match(c) for c in calls):
                self.ops, self.ops_at, self.ops_note = calls, now, ""
        return True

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
        for st in (self.chase, self.host):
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
        return {"ops": self.ops, "ops_at": self.ops_at, "ops_note": self.ops_note,
                "ping": self.ping, "chase": self._left(self.chase, now),
                "host": self._left(self.host, now), "conv": conv[-60:], "others": others[-40:],
                "armed": bool(self._armed), "wait": {c: self._wait(c, now) for c in LIMITS}}

    @staticmethod
    def _left(st: dict | None, now: float) -> dict | None:
        if not st:
            return None
        return {**st, "left": max(0, round(st["until"] - now))}
