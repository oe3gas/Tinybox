"""APRS messages (APRS 1.01 chapter 14, CR148): send with a number, wait for the ack,
repeat; receive messages to us, ack them, drop duplicates. A position report on demand.

    Messenger(mycall, send)          send(info: bytes) puts one UI frame on the air
      .send(to, text) -> Out         queued at once; repeated after RETRY_SEC until acked
      .heard(src, info, now)         every UI frame heard; returns the Msg if it was for us
      .tick(now)                     repeats that are due (call it every few seconds)
      .history                       the last messages both ways, for the GUI

Third-party packets (}SRC>DEST,PATH:payload, from an iGate) are unwrapped: a message
from the internet counts for the station inside. Everything heard is untrusted text: it
is parsed strictly, cut to the APRS lengths and never acted on here - the caller decides.
Shared by the client and (later) the TinyBox; no radio code here.
"""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass, field
from typing import Callable

RETRY_SEC = (30, 60, 120)        # after the first try: 3 more, then "failed"
TEXT_MAX = 67                    # APRS 1.01: message text up to 67 characters
DUP_SEC = 1800                   # the same message number from the same station: once
ACK_AGAIN_SEC = 20               # a copy over another digi within this: no second ack
HISTORY_MAX = 200
RESUME_SEC = 300                 # after a restart, unacked messages younger than this go on
_TEXT_OK = re.compile(r"^[\x20-\x7e]{1,67}$")      # printable ASCII; | ~ { not allowed
_ADDR = re.compile(r"^[A-Z0-9]{1,6}(?:-[0-9A-Z]{1,2})?$")
_INNER = re.compile(r"^([A-Z0-9-]{1,9})>([A-Z0-9-]{1,9})((?:,[A-Z0-9*-]{1,10})*):(.*)$", re.S)


@dataclass
class Msg:
    """One message as heard."""
    src: str                     # the station that wrote it (the inner one if third-party)
    to: str                      # addressee, without the padding
    text: str                    # the text, or for ack/rej the number
    kind: str = "msg"            # msg | ack | rej
    num: str = ""                # message number ({xx}), "" = no ack wanted
    via_is: bool = False         # came from the internet (third-party, TCPIP in the path)
    gate: str = ""               # the iGate that put it on the air
    replyack: str = ""           # reply-ack piggyback ({MM}AA): AA acknowledges our MM


@dataclass
class Out:
    """One message we send."""
    to: str
    text: str
    num: str
    sent_at: float
    tries: int = 1
    state: str = "sent"          # sent | acked | rejected | failed
    next_at: float = 0.0
    acked_at: float | None = None


@dataclass
class Messenger:
    mycall: str
    send_info: Callable[[bytes], str | None]       # returns None or why it did not go out
    now: Callable[[], float] = time.time
    history: list[dict] = field(default_factory=list)
    out: dict[str, Out] = field(default_factory=dict)
    _seen: dict[tuple, float] = field(default_factory=dict)
    _acked: dict[tuple, float] = field(default_factory=dict)
    _num: int = 0

    def __post_init__(self) -> None:
        self.mycall = self.mycall.upper()
        self._num = int(self.now()) % 900 + 1        # a restart does not reuse old numbers soon

    # --- sending ---------------------------------------------------------------------
    def _next_num(self) -> str:
        self._num = self._num % 99999 + 1
        return str(self._num)

    def send(self, to: str, text: str) -> Out:
        """Queue a message and send it now. ValueError for a bad addressee or text."""
        to, text = to.strip().upper(), to_ascii(text)
        if not _ADDR.match(to):
            raise ValueError(f"not a callsign: {to or '(empty)'}")
        check_text(text)
        num = self._next_num()
        now = self.now()
        o = Out(to, text, num, now, next_at=now + RETRY_SEC[0])
        err = self.send_info(encode(to, text, num))
        if err:
            raise ValueError(err)
        self.out[num] = o
        self._log("out", to, text, num, now)
        if len(self.out) > HISTORY_MAX:
            for k in sorted(self.out, key=lambda k: self.out[k].sent_at)[:len(self.out) - HISTORY_MAX]:
                del self.out[k]
        return o

    def send_plain(self, to: str, text: str, kind: str = "query") -> str:
        """CR152: a message without number (directed query ?APRSP, bulletin BLN1, object
        kill ...): sent once, no ack expected; logged as kind. Returns the text sent."""
        to, text = to.strip().upper(), to_ascii(text)
        if not _ADDR.match(to) and not re.match(r"^BLN[0-9A-Z][A-Z0-9]{0,5}$", to):
            raise ValueError(f"not a callsign: {to or '(empty)'}")
        check_text(text)
        err = self.send_info(encode(to, text, ""))
        if err:
            raise ValueError(err)
        self._log("out", to, text, "", self.now(), kind=kind, state="once")
        return text

    def tick(self, now: float | None = None) -> bool:
        """Repeat what is due; True if anything changed."""
        now = self.now() if now is None else now
        changed = False
        for o in self.out.values():
            if o.state != "sent" or now < o.next_at:
                continue
            if o.tries > len(RETRY_SEC):
                o.state = "failed"
                self._set_state(o.num, "failed")
                changed = True
                continue
            if self.send_info(encode(o.to, o.text, o.num)) is None:
                o.tries += 1
            o.next_at = now + RETRY_SEC[min(o.tries - 1, len(RETRY_SEC) - 1)]
            self._set_state(o.num, "sent", o.tries)
            changed = True
        return changed

    # --- receiving -------------------------------------------------------------------
    def heard(self, src: str, info: bytes, path: list[str] | None = None,
              now: float | None = None) -> Msg | None:
        """A UI frame heard. Returns the message if it is new and for us (acks included),
        else None. Our acks go out from here."""
        now = self.now() if now is None else now
        m = parse(src, info, path)
        if m is None or m.to != self.mycall or m.src == self.mycall:
            return None
        if m.kind in ("ack", "rej"):
            return m if self._answer(m.text, m.kind, now) else None
        if m.replyack:
            self._answer(m.replyack, "ack", now)
        key = (m.src, m.num or m.text)
        if m.num:                                  # ack every copy - but not every digi's echo
            if now - self._acked.get(key, -1e9) >= ACK_AGAIN_SEC:
                self._acked[key] = now
                self.send_info(encode(m.src, "ack" + m.num, ""))
        if now - self._seen.get(key, -1e9) < DUP_SEC:
            return None                            # already shown
        self._seen[key] = now
        if len(self._seen) > 500:
            for k in sorted(self._seen, key=self._seen.get)[:100]:
                del self._seen[k]
                self._acked.pop(k, None)
        self._log("in", m.src, m.text, m.num, now, via_is=m.via_is, gate=m.gate)
        return m

    def _answer(self, num: str, kind: str, now: float) -> bool:
        o = self.out.get(num)
        if o is None or o.state in ("acked", "rejected"):
            return False
        o.state = "acked" if kind == "ack" else "rejected"
        o.acked_at = now
        self._set_state(num, o.state)
        return True

    # --- keep over a restart (CR150) ----------------------------------------------------
    def dump(self) -> dict:
        return {"num": self._num, "history": self.history,
                "out": {k: vars(o) for k, o in self.out.items()},
                "seen": [[list(k), v] for k, v in self._seen.items()]}

    def load(self, data: dict) -> int:
        """A saved state. Unacked messages younger than RESUME_SEC are sent on, older ones
        become "no ack (restart)". Returns how many were still unacked."""
        now = self.now()
        if isinstance(data.get("num"), int):
            self._num = max(self._num, data["num"] % 99999)
        self.history = [h for h in data.get("history", []) if isinstance(h, dict)][-HISTORY_MAX:]
        unacked = 0
        for k, o in (data.get("out") or {}).items():
            try:
                o = Out(**{f: o[f] for f in ("to", "text", "num", "sent_at", "tries", "state",
                                             "next_at", "acked_at") if f in o})
            except (TypeError, KeyError):
                continue
            if o.state == "sent":
                unacked += 1
                if now - o.sent_at < RESUME_SEC:
                    o.next_at = min(o.next_at, now + 5)
                else:
                    o.state = "failed"
                    self._set_state(o.num, "restart")
            self.out[str(k)] = o
        for item in data.get("seen", [])[-500:]:
            try:
                (src, key), at = item
                self._seen[(str(src), str(key))] = float(at)
            except (TypeError, ValueError):
                continue
        return unacked

    # --- history for the GUI -----------------------------------------------------------
    def _log(self, way: str, call: str, text: str, num: str, at: float, **extra) -> None:
        self.history.append({"way": way, "call": call, "text": text, "num": num, "at": at,
                             "state": "sent" if way == "out" else "", "tries": 1, **extra})
        # CR152: kind (query/bulletin ...) and state "once" (no ack expected) may come in extra
        del self.history[:-HISTORY_MAX]

    def _set_state(self, num: str, state: str, tries: int | None = None) -> None:
        for h in reversed(self.history):
            if h["way"] == "out" and h["num"] == num:
                h["state"] = state
                if tries is not None:
                    h["tries"] = tries
                return


# ---------------------------------------------------------------- the formats

_FOLD = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss",
         "{": "(", "}": ")", "|": "/", "~": "-", "€": "EUR", "°": " deg"}


def to_ascii(text: str) -> str:
    """APRS messages are ASCII (CR151): 'Danke für die Punkte' -> 'Danke fuer die Punkte';
    other accents lose them (é -> e), { | ~ become ( / -, the rest is dropped."""
    import unicodedata
    t = "".join(_FOLD.get(c, c) for c in text)
    t = unicodedata.normalize("NFKD", t)
    return " ".join("".join(c for c in t if " " <= c <= "~").split())


def check_text(text: str) -> None:
    if not _TEXT_OK.match(text) or any(c in text for c in "|~{"):
        raise ValueError(f"message text: 1 to {TEXT_MAX} plain characters, no | ~ {{")


def encode(to: str, text: str, num: str) -> bytes:
    """':ADDRESSEE:text{num' - the addressee padded to 9 characters."""
    return f":{to.upper():<9}:{text}".encode("ascii") + (f"{{{num}".encode("ascii") if num else b"")


def parse(src: str, info: bytes, path: list[str] | None = None) -> Msg | None:
    """A message, ack or rej in this UI frame's info field (third-party unwrapped)."""
    try:
        text = info.decode("ascii")
    except UnicodeDecodeError:
        text = info.decode("latin-1")
    text = text.rstrip("\r\n")
    via_is, gate = False, ""
    if text.startswith("}"):                       # third-party: a packet inside a packet
        m = _INNER.match(text[1:])
        if not m:
            return None
        gate, src = src, m.group(1)
        via_is = "TCPIP" in m.group(3) or "TCPXX" in m.group(3)
        text = m.group(4)
    elif path and any(p.rstrip("*") in ("TCPIP", "TCPXX") for p in path):
        via_is = True
    if len(text) < 11 or text[0] != ":" or text[10] != ":":
        return None
    to = text[1:10].strip().upper()
    body = text[11:]
    if not _ADDR.match(to):
        return None
    am = re.fullmatch(r"(ack|rej)([A-Za-z0-9]{1,5})\s*", body)
    if am:
        return Msg(src.upper(), to, am.group(2), am.group(1), via_is=via_is, gate=gate)
    num = replyack = ""
    nm = re.search(r"\{([A-Za-z0-9]{1,5})(?:\}([A-Za-z0-9]{0,5}))?\s*$", body)
    if nm:
        num, replyack = nm.group(1), nm.group(2) or ""
        body = body[:nm.start()]
    body = "".join(c for c in body if " " <= c <= "~")[:TEXT_MAX].strip()
    return Msg(src.upper(), to, body, "msg", num, via_is, gate, replyack)


def position(lat: float, lon: float, symbol: str = "/-", comment: str = "") -> bytes:
    """'=DDMM.mmN/DDDMM.mmE-comment': a position without timestamp; '=' tells the others
    that this station accepts messages."""
    def dm(v: float, deg_w: int, pos: str, neg: str) -> str:
        h = pos if v >= 0 else neg
        v = abs(v)
        d = int(v)
        m = round((v - d) * 60, 2)
        if m >= 60:
            d, m = d + 1, 0.0
        return f"{d:0{deg_w}d}{m:05.2f}{h}"
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or math.isnan(lat) or math.isnan(lon):
        raise ValueError("position out of range")
    tab, code = (symbol[0], symbol[1]) if len(symbol) == 2 else ("/", "-")
    c = "".join(ch for ch in comment if " " <= ch <= "~")[:43]
    return f"={dm(lat, 2, 'N', 'S')}{tab}{dm(lon, 3, 'E', 'W')}{code}{c}".encode("ascii")
