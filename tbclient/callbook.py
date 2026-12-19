"""Callbook lookup (CR150): first name, QTH, locator and country of a station, as logbook
programs do it - HamQTH.com (free, API key) or QRZ.com (XML, needs a subscription).

    Callbook(cfg, path)
      .get(call)        -> {"name", "qth", "grid", "country"} | None, from the cache only
      .want(call)       ask for it in the background (queued, one at a time)
      .run()            the background lookups (asyncio task)

Data protection: only these four fields are kept and shown - never address, e-mail,
birth year or biography, even when the service sends them. The cache holds them for
CACHE_DAYS (not found: MISS_DAYS). The key / password stays on this PC and goes only
over HTTPS to the service; it never goes on the air and never into the web GUI.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

log = logging.getLogger(__name__)

HAMQTH = "https://www.hamqth.com/api/v2/callbook/"
HAMQTH_LOGIN = "https://www.hamqth.com/api/v2/login"
QRZ = "https://xmldata.qrz.com/xml/current/"
CACHE_DAYS = 30
MISS_DAYS = 7
GAP_SEC = 2.0                   # between two lookups
MAX_BYTES = 200_000             # an answer larger than this is not a callbook record
TIMEOUT = 15
QUEUE_MAX = 50
FIELDS = ("name", "qth", "grid", "country")
_CALL = re.compile(r"^[A-Z0-9]{1,3}[0-9][A-Z0-9]{0,4}$")
_GRID = re.compile(r"^[A-R]{2}[0-9]{2}(?:[A-X]{2})?$", re.I)


def base(call: str) -> str:
    """The callbook knows OE3GAS, not OE3GAS-10 or OE3GAS/P."""
    c = call.upper().split("-")[0]
    parts = [p for p in c.split("/") if p]
    return max(parts, key=len) if parts else ""


def clean(v, n: int = 40) -> str:
    """Untrusted text from the internet: printable, short."""
    if not isinstance(v, str):
        return ""
    return " ".join("".join(ch for ch in v if ch.isprintable()).split())[:n]


class Callbook:
    def __init__(self, service: str, path: Path, *, key: str = "", user: str = "",
                 password: str = "", agent: str = "TBClient", now=time.time) -> None:
        self.service = service              # hamqth | qrz | "" (off)
        self.path = path
        self.key, self.user, self.password = key, user, password
        self.agent = agent
        self.now = now
        self.cache: dict[str, dict] = {}
        self.queue: list[str] = []
        self._event = asyncio.Event()
        self._token = ""                    # HamQTH login token / QRZ session key
        self._token_at = 0.0
        self.error = ""                     # last problem, for the settings
        self.lookups = 0
        self._dirty = False
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self.cache = {k: v for k, v in data.items()
                              if isinstance(k, str) and isinstance(v, dict)}
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            log.warning("%s not read: %s", path, exc)

    @property
    def on(self) -> bool:
        return bool(self.service)

    def get(self, call: str) -> dict | None:
        e = self.cache.get(base(call))
        if not e or e.get("miss"):
            return None
        return {k: e.get(k, "") for k in FIELDS}

    def want(self, call: str) -> None:
        b = base(call)
        if not self.on or not _CALL.match(b) or b in self.queue:
            return
        e = self.cache.get(b)
        if e and self.now() - e.get("at", 0) < 86400 * (MISS_DAYS if e.get("miss") else CACHE_DAYS):
            return
        if len(self.queue) < QUEUE_MAX:
            self.queue.append(b)
            self._event.set()

    async def run(self, on_change) -> None:
        while self.on:
            if not self.queue:
                self._event.clear()
                await self._event.wait()
                continue
            call = self.queue.pop(0)
            try:
                rec = await asyncio.to_thread(self._lookup, call)
                self.error = ""
            except Exception as exc:          # network, service down, bad key: try later
                self.error = str(exc)[:120]
                log.info("callbook %s: %s", call, self.error)
                await asyncio.sleep(60)
                continue
            self.lookups += 1
            self.cache[call] = {**(rec or {"miss": True}), "at": self.now()}
            self._save()
            on_change()
            await asyncio.sleep(GAP_SEC)

    # --- the services ----------------------------------------------------------------
    def _lookup(self, call: str) -> dict | None:
        return self._hamqth(call) if self.service == "hamqth" else self._qrz(call)

    def _http(self, url: str, data: bytes | None = None, headers: dict | None = None) -> tuple[int, bytes]:
        req = urllib.request.Request(url, data=data, headers={"User-Agent": self.agent, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.status, r.read(MAX_BYTES + 1)[:MAX_BYTES]
        except urllib.error.HTTPError as e:
            return e.code, e.read(4096)

    def _hamqth(self, call: str) -> dict | None:
        token = self.key
        if not token:                                  # callsign + password: a token for 1 h
            if not self._token or self.now() - self._token_at > 3000:
                code, body = self._http(HAMQTH_LOGIN, json.dumps(
                    {"callsign": self.user, "password": self.password}).encode(),
                    {"Content-Type": "application/json"})
                if code != 200:
                    raise RuntimeError(f"HamQTH login: HTTP {code}")
                self._token = str(json.loads(body).get("token", ""))
                self._token_at = self.now()
            token = self._token
        url = HAMQTH + urllib.parse.quote(call) + "?app=" + urllib.parse.quote(self.agent[:64])
        code, body = self._http(url, headers={"Authorization": f"Bearer {token}",
                                              "Accept": "application/json"})
        if code == 404:
            return None
        if code == 401 and not self.key:
            self._token = ""
        if code != 200:
            raise RuntimeError(f"HamQTH: HTTP {code}")
        return parse_hamqth(json.loads(body))

    def _qrz(self, call: str) -> dict | None:
        if not self._token or self.now() - self._token_at > 3000:
            q = urllib.parse.urlencode({"username": self.user, "password": self.password,
                                        "agent": self.agent})
            code, body = self._http(QRZ, q.encode(), {"Content-Type": "application/x-www-form-urlencoded"})
            key = _qrz_find(body, "Session/Key")
            if code != 200 or not key:
                raise RuntimeError("QRZ login: " + (_qrz_find(body, "Session/Error") or f"HTTP {code}"))
            self._token, self._token_at = key, self.now()
        code, body = self._http(QRZ + "?" + urllib.parse.urlencode({"s": self._token, "callsign": call}))
        err = _qrz_find(body, "Session/Error")
        if err and "not found" in err.lower():
            return None
        if err or code != 200:
            self._token = ""
            raise RuntimeError("QRZ: " + (err or f"HTTP {code}"))
        return parse_qrz(body)

    def _save(self) -> None:
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.cache, ensure_ascii=False, separators=(",", ":")),
                           encoding="utf-8")
            tmp.replace(self.path)
        except OSError as exc:
            log.warning("%s not written: %s", self.path, exc)


def parse_hamqth(d) -> dict | None:
    """HamQTH API v2 JSON -> the four fields. The nick is the first name most stations
    give; the full name only if the station shows it."""
    if not isinstance(d, dict):
        return None
    loc = d.get("location") if isinstance(d.get("location"), dict) else {}
    name = clean(d.get("nick")) or clean((d.get("name") or "").split(" ")[0] if isinstance(d.get("name"), str) else "")
    grid = clean(loc.get("grid"), 6)
    return {"name": name, "qth": clean(d.get("qth")), "grid": grid if _GRID.match(grid) else "",
            "country": clean(d.get("country"))}


def _qrz_find(body: bytes, path: str) -> str:
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return ""
    ns = {"q": root.tag[1:].split("}")[0]} if root.tag.startswith("{") else {}
    p = "/".join(("q:" + x) if ns else x for x in path.split("/"))
    e = root.find(p, ns)
    return (e.text or "").strip() if e is not None else ""


def parse_qrz(body: bytes) -> dict | None:
    """QRZ XML -> the four fields (nickname, else the first first name)."""
    name = _qrz_find(body, "Callsign/nickname") or _qrz_find(body, "Callsign/fname").split(" ")[0]
    if not (name or _qrz_find(body, "Callsign/call")):
        return None
    grid = clean(_qrz_find(body, "Callsign/grid"), 6)
    return {"name": clean(name.title() if name.isupper() else name), "qth": clean(_qrz_find(body, "Callsign/addr2")),
            "grid": grid if _GRID.match(grid) else "", "country": clean(_qrz_find(body, "Callsign/country"))}
