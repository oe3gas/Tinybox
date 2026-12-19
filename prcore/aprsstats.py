"""APRS statistics of the channel (CR61).

Every APRS frame the monitor hears becomes one small record. The records of
the last days are kept in memory and - if a file is given - in a SQLite
database, so a restart does not lose them. report() sums up a time window:

    totals      frames, stations, frames per minute, bytes, estimated air time
    heard       the stations the radio actually received (last digipeater with
                '*', or the sender directly)
    senders     who sent the packets; third-party packets count for the station
                inside (from the internet), the iGate is listed under igates
    devices     the device list entry (tocall or Mic-E) per frame and station
    types       position, Mic-E, weather, telemetry, objects ...
    digis       every digipeater that relayed (all calls with '*'), chains, hops
    igates      third-party packets (internet -> radio) per iGate
    range       distances from the own locator, the farthest stations
    countries   by call prefix
    timeline    frames per time slot
    sins        airtime improvement (CR145): hints where the channel could be quieter -
                only stations with a real share of the air time

Shared by the client and (later) the TinyBox; no web code here.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import sqlite3
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

log = logging.getLogger(__name__)

MAX_RECORDS = 250_000         # CR103: the last 250,000 frames are kept, however many days that is
TRIM_SLACK = 2_500            # CR103: trim only this far over the limit - no copy per frame
PRUNE_SEC = 3600              # CR64: tidy the file this often while running
GRAPH_MAX_STATIONS = 80       # CR79: the network graph shows the busiest senders only
GRAPH_BUCKETS = 24            # CR79 stage 2: time axis of the graph, buckets over the window
REPEAT_KINDS = ("unchanged repeat", "too often")   # CR79 stage 2: frames the channel did not need
# CR145 airtime improvement: when a station is listed at all
HINT_MIN_AIR_PCT = 2.0        # at least this share of the estimated air time in the window
STILL_DEG = 0.001             # positions within ~100 m: standing
STILL_SETTLE_SEC = 1800       # standing: judged only after 30 min (decay after a stop is wanted)
STILL_MIN_SEC = 300           # standing: a hint below one position per 5 min (WB4APR: 10-30 min)
MOVE_MIN_SEC = 10             # moving: below the SmartBeaconing minimum of the devices (10 s)
MOVE_MIN_M = 50               # moving: fast rate (< 60 s) with less than this between positions
REPEAT_MIN_SEC = 540          # the same packet: a hint below 9 min (10 min beacons with jitter are fine)


def _once(recs: list[dict]) -> list[dict]:
    """The same frame heard over several digipeaters counts once (same hash < 30 s apart)."""
    out, last = [], {}
    for r in recs:
        if r["t"] - last.get(r["h"], -1e9) >= 30:
            out.append(r)
        last[r["h"]] = r["t"]
    return out


def hop_type(req: int, flags: list) -> str:
    """CR79 stage 2: how far a frame asked to be digipeated (req = sum of the n of its
    WIDEn-N / xxn-N aliases): 'direct' (no alias), 'wide1' (WIDE1-1, fill-in digis),
    'wide2' (WIDE2-1, WIDE1-1,WIDE2-1, WIDE2-2), 'flood' (more, or a long path)."""
    if "longpath" in flags or req >= 4:
        return "flood"
    if req >= 2:
        return "wide2"
    return "wide1" if req == 1 else "direct"
BAUD = 1200
TXDELAY_SEC = 0.3             # assumed key-up time per frame (air time estimate)

# ---------------------------------------------------------------- call prefixes

_PREFIXES = [  # longest first wins; (prefix regex, country)
    (r"OE", "Austria"), (r"O[KL]", "Czechia"), (r"OM", "Slovakia"), (r"S5", "Slovenia"),
    (r"H[AG]", "Hungary"), (r"S[N-R]|3Z|HF", "Poland"), (r"9A", "Croatia"), (r"D[A-R]", "Germany"),
    (r"HB0", "Liechtenstein"), (r"HB", "Switzerland"), (r"I", "Italy"), (r"Y[T-U]|YZ", "Serbia"),
    (r"E7", "Bosnia and Herzegovina"), (r"Z3", "North Macedonia"), (r"4O", "Montenegro"),
    (r"ZA", "Albania"), (r"Y[O-R]", "Romania"), (r"LZ", "Bulgaria"), (r"S[V-Z]|J4", "Greece"),
    (r"T[A-C]", "Turkey"), (r"U[R-Z]|E[M-O]", "Ukraine"), (r"EW", "Belarus"), (r"ER", "Moldova"),
    (r"LY", "Lithuania"), (r"YL", "Latvia"), (r"ES", "Estonia"), (r"OH", "Finland"),
    (r"S[A-M]|7S|8S", "Sweden"), (r"L[A-N]", "Norway"), (r"O[U-Z]|5[PQ]", "Denmark"),
    (r"P[A-I]", "Netherlands"), (r"O[N-T]", "Belgium"), (r"LX", "Luxembourg"),
    (r"F|T[MOK]", "France"), (r"[GM]|2[EIMW]", "United Kingdom"), (r"E[I-J]", "Ireland"),
    (r"E[A-H]", "Spain"), (r"C[T-U]", "Portugal"), (r"9H", "Malta"), (r"R|U[A-I]", "Russia"),
    (r"K|N|W|A[A-K]", "USA"), (r"V[A-G]|VO|VY", "Canada"),
]
_PREFIX_RE = [(re.compile(p), c) for p, c in _PREFIXES]


def country(call: str) -> str:
    base = call.split("-")[0].upper()
    if "/" in base:                                  # OE3GAS/P -> OE3GAS, DL/OE3GAS -> DL
        parts = base.split("/")
        base = parts[0] if len(parts[0]) >= len(parts[1]) or parts[1] in ("P", "M", "MM", "A") else parts[1]
    best, n = "other", 0
    for rx, c in _PREFIX_RE:
        m = rx.match(base)
        if m and m.end() > n:
            best, n = c, m.end()
    return best


# ---------------------------------------------------------------- helpers

_TS = re.compile(r"^([/@])\d{6}[zh/]")
_OBJ_TS = re.compile(r"^(;.{9}[*_])\d{6}[zh/]")


def _norm(info: str) -> str:
    """The content without the timestamp: is it the same packet again?"""
    info = _TS.sub(r"\1", info)
    info = _OBJ_TS.sub(r"\1", info)
    m = re.match(r"^(\}[^:]*:)(.*)$", info)          # third party: the inner packet
    if m:
        return _norm(m.group(2))
    return info.rstrip(" \r\n")


def airtime(nbytes: int) -> float:
    """Seconds on the air at 1200 Bd: key-up + flags + frame + FCS, ~5 % bit stuffing."""
    return TXDELAY_SEC + (nbytes + 4) * 8 * 1.05 / BAUD


def _fmt_interval(sec: float) -> str:
    return f"{sec:.0f} s" if sec < 120 else f"{sec / 60:.0f} min"


MAX_KMH = 1000.0      # CR116: a jump between two positions faster than this is a wrong fix


def _dist(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return 2 * 6371.0 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 +
                                            math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


# ---------------------------------------------------------------- the store

FIELDS = ("t", "src", "origin", "gate", "heard", "digis", "dev", "cat", "nbytes", "lat", "lon",
          "flags", "h", "req")


class AprsStats:
    def __init__(self, path: Path | None = None, home: tuple[float, float] | None = None) -> None:
        self.path = path
        self.home = home
        self.recs: list[dict] = []
        self.since = time.time()                     # counting since (start or reset)
        self._db: sqlite3.Connection | None = None
        self._pruned = time.time()                   # CR64: the file is tidied every hour
        if path is not None:
            self._open()

    # --- storage ------------------------------------------------------------------
    def _open(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._db = sqlite3.connect(str(self.path), check_same_thread=False)
            self._db.execute("CREATE TABLE IF NOT EXISTS rec (t REAL, j TEXT)")
            self._db.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
            self._db.execute("CREATE INDEX IF NOT EXISTS rec_t ON rec (t)")
            self._prune(time.time())
            self._db.commit()
            for (j,) in self._db.execute("SELECT j FROM (SELECT t, j FROM rec ORDER BY t DESC LIMIT ?) ORDER BY t",
                                         (MAX_RECORDS,)):
                try:
                    self.recs.append(json.loads(j))
                except ValueError:
                    pass
            row = self._db.execute("SELECT v FROM meta WHERE k = 'since'").fetchone()
            if row:
                self.since = float(row[0])
            elif self.recs:
                self.since = self.recs[0]["t"]
        except sqlite3.Error as exc:
            log.warning("APRS statistics not stored: %s", exc)
            self._db = None

    def _save(self, rec: dict) -> None:
        if self._db is None:
            return
        try:
            self._db.execute("INSERT INTO rec VALUES (?, ?)", (rec["t"], json.dumps(rec, separators=(",", ":"))))
            if rec["t"] - self._pruned >= PRUNE_SEC:     # CR64: not only at the start
                self._prune(rec["t"])
            self._db.commit()
        except sqlite3.Error as exc:
            log.warning("APRS statistics: %s", exc)

    def _prune(self, now: float) -> None:
        """CR103: keep only the newest MAX_RECORDS in the file (no age limit any more)."""
        self._pruned = now
        row = self._db.execute("SELECT t FROM rec ORDER BY t DESC LIMIT 1 OFFSET ?", (MAX_RECORDS - 1,)).fetchone()
        if row:                                      # the oldest record that stays
            self._db.execute("DELETE FROM rec WHERE t < ?", (row[0],))

    def reset(self) -> None:
        self.recs = []                               # CR103: a running evaluation keeps its copy
        self.since = time.time()
        if self._db is not None:
            try:
                self._db.execute("DELETE FROM rec")
                self._db.execute("INSERT OR REPLACE INTO meta VALUES ('since', ?)", (str(self.since),))
                self._db.commit()
            except sqlite3.Error as exc:
                log.warning("APRS statistics: %s", exc)

    def close(self) -> None:
        if self._db is not None:
            self._db.close()
            self._db = None

    # --- input --------------------------------------------------------------------
    @staticmethod
    def _at(r: dict) -> bool:
        """CR116: the frame tells where the station itself is. Objects and items carry the place
        of something else (a repeater, an event) - not a position of the sender."""
        return r["lat"] is not None and r["cat"] != "object"

    def add(self, src: str, path: list[str], repeated: list[bool], info: bytes, nbytes: int,
            aprs: dict, now: float | None = None) -> dict:
        """One APRS frame heard (aprs = prcore.aprs.decode() of it)."""
        now = time.time() if now is None else now
        origin = (aprs.get("origin") or {}).get("call") or src
        gate = (aprs.get("origin") or {}).get("gate") or ""
        dev = (aprs.get("origin") or {}).get("device") if aprs.get("origin") else aprs["dest"].get("device", "")
        req = 0
        for c in path:                                  # hops asked for (WIDEn-N: n)
            m = re.match(r"^(?:WIDE|[A-Z]{2})(\d)(?:-\d{1,2})?$", c)
            if m:
                req += int(m.group(1))
        rec = {"t": round(now, 1), "src": src, "origin": origin, "gate": gate,
               "heard": aprs["heard"]["call"], "digis": [c["call"] for c in aprs.get("chain", [])[1:]
                                                       if c["call"] != "?"],
               "dev": dev or "", "cat": aprs.get("cat", "other"), "nbytes": nbytes,
               "lat": aprs.get("lat"), "lon": aprs.get("lon"), "flags": aprs.get("flags", []),
               "h": hashlib.blake2s(_norm(info.decode("latin-1")).encode("latin-1"), digest_size=6).hexdigest(),
               "req": req, "sym": aprs.get("symbol", ""),          # CR65: for the station page
               "spd": aprs.get("speed"), "alt": aprs.get("alt")}
        self.recs.append(rec)
        if len(self.recs) > MAX_RECORDS + TRIM_SLACK:   # CR103: a new list, readers keep the old one
            self.recs = self.recs[-MAX_RECORDS:]
        self._save(rec)
        return rec

    def _snap(self) -> tuple[list[dict], float]:
        """CR103: the records for one evaluation (it may run in a thread while add() goes on)
        and the start of "everything kept": the last reset - or, once the limit has dropped
        older frames, the oldest record still kept."""
        recs = self.recs[-MAX_RECORDS:]                  # a copy; slicing is atomic
        kept = max(self.since, recs[0]["t"]) if len(recs) >= MAX_RECORDS else self.since
        return recs, kept

    def _kept(self, recs: list[dict], kept: float) -> dict:
        """CR103: what "All" covers, for the label "last ... days"."""
        return {"kept_from": kept, "kept_frames": len(recs), "kept_max": MAX_RECORDS,
                "kept_full": len(recs) >= MAX_RECORDS}

    # --- output -------------------------------------------------------------------
    def report(self, window: int = 0, now: float | None = None) -> dict:
        """Sums of the last window seconds (0 = everything kept)."""
        now = time.time() if now is None else now
        snap, kept = self._snap()
        start = max(kept, now - window) if window else kept
        recs = [r for r in snap if r["t"] >= start]
        span = max(60.0, now - (recs[0]["t"] if recs and not window else start))
        n = len(recs)
        air = sum(airtime(r["nbytes"]) for r in recs)

        def top(counter: Counter, k: int = 50) -> list:
            return counter.most_common(k)

        heard = Counter(r["heard"] or "?" for r in recs)
        last_heard: dict[str, float] = {}
        for r in recs:
            last_heard[r["heard"] or "?"] = r["t"]

        senders: dict[str, dict] = {}
        for r in recs:
            s = senders.setdefault(r["origin"], {"call": r["origin"], "n": 0, "cats": Counter(),
                                                 "last": 0, "dev": r["dev"], "inet": 0, "dist": None})
            s["n"] += 1
            s["cats"][r["cat"]] += 1
            s["last"] = r["t"]
            s["dev"] = r["dev"] or s["dev"]
            if r["gate"]:
                s["inet"] += 1
            if self.home and self._at(r):
                s["dist"] = round(_dist(self.home, (r["lat"], r["lon"])))
        times = defaultdict(list)
        for r in recs:
            times[r["origin"]].append(r["t"])
        for c, s in senders.items():
            ts = times[c]
            gaps = [b - a for a, b in zip(ts, ts[1:]) if b - a > 30]      # bursts (PARM, UNIT ...) count once
            s["every"] = round(statistics.median(gaps)) if len(gaps) >= 2 else None
            s["cats"] = ", ".join(f"{k} {v}" for k, v in s["cats"].most_common())

        dev_frames = Counter(r["dev"] or "(unknown)" for r in recs)
        dev_stations: dict[str, set] = defaultdict(set)
        for r in recs:
            dev_stations[r["dev"] or "(unknown)"].add(r["origin"])

        digis = Counter(d for r in recs for d in r["digis"])
        chains = Counter(" → ".join(r["digis"]) for r in recs if r["digis"])
        hops = Counter(len(r["digis"]) for r in recs)

        igates: dict[str, dict] = {}
        for r in recs:
            if r["gate"]:
                g = igates.setdefault(r["gate"], {"call": r["gate"], "n": 0, "stations": set()})
                g["n"] += 1
                g["stations"].add(r["origin"])

        ctry = Counter(country(r["origin"]) for r in recs)
        ctry_st: dict[str, set] = defaultdict(set)
        for r in recs:
            ctry_st[country(r["origin"])].add(r["origin"])

        rng = {"have_home": bool(self.home)}
        if self.home:
            direct, via = None, None
            buckets = Counter()
            edges = [25, 50, 100, 200, 400]
            seen_d: dict[str, float] = {}
            for r in recs:
                if not self._at(r):
                    continue
                d = _dist(self.home, (r["lat"], r["lon"]))
                seen_d[r["origin"]] = d
                is_direct = r["heard"] == r["src"] and not r["gate"]
                cand = {"call": r["origin"], "km": round(d)}
                if is_direct and (direct is None or d > direct["km"]):
                    direct = cand
                if not is_direct and (via is None or d > via["km"]):
                    via = cand
            for d in seen_d.values():
                label = next((f"< {e} km" for e in edges if d < e), f"≥ {edges[-1]} km")
                buckets[label] += 1
            order = [f"< {e} km" for e in edges] + [f"≥ {edges[-1]} km"]
            rng.update({"farthest_direct": direct, "farthest_via": via,
                        "buckets": [[b, buckets.get(b, 0)] for b in order]})

        slot = 300 if window and window <= 3600 else 3600 if (window and window <= 86400) or span <= 2 * 86400 \
            else 6 * 3600
        t0 = recs[0]["t"] if recs and not window else start
        first = math.floor(t0 / slot) * slot
        nslots = max(1, math.ceil((now - first) / slot))
        tl = [0] * nslots
        for r in recs:
            i = int((r["t"] - first) // slot)
            if 0 <= i < nslots:
                tl[i] += 1

        return {
            "window": window, "since": start, "now": now, "kept_since": self.since, **self._kept(snap, kept),
            "totals": {"frames": n, "stations": len(senders), "heard": len(heard),
                       "per_min": round(n / (span / 60), 2), "bytes": sum(r["nbytes"] for r in recs),
                       "air_sec": round(air), "busy_pct": round(100 * air / span, 1),
                       "inet": sum(1 for r in recs if r["gate"])},
            "heard": [{"call": c, "n": k, "pct": round(100 * k / n, 1) if n else 0, "last": last_heard[c]}
                      for c, k in top(heard)],
            "senders": sorted(senders.values(), key=lambda s: -s["n"])[:100],
            "devices": [{"dev": d, "n": k, "stations": len(dev_stations[d])} for d, k in top(dev_frames)],
            "types": [{"cat": c, "n": k, "pct": round(100 * k / n, 1) if n else 0}
                      for c, k in Counter(r["cat"] for r in recs).most_common()],
            "digis": [{"call": c, "n": k} for c, k in top(digis, 30)],
            "chains": [{"chain": c, "n": k} for c, k in top(chains, 15)],
            "hops": [[h, hops[h]] for h in sorted(hops)],
            "igates": [{"call": g["call"], "n": g["n"], "stations": len(g["stations"]),
                        "pct": round(100 * g["n"] / n, 1) if n else 0}
                       for g in sorted(igates.values(), key=lambda g: -g["n"])],
            "range": rng,
            "countries": [{"country": c, "n": k, "stations": len(ctry_st[c])} for c, k in ctry.most_common()],
            "timeline": {"slot": slot, "first": first, "counts": tl},
            "sins": self._sins(recs, n, span),
        }

    # --- the network graph (CR79) -------------------------------------------------------
    def graph(self, window: int = 0, now: float | None = None, me: str = "") -> dict:
        """Who reaches us over whom: nodes (stations, digipeaters, iGates, us) and the ways.

        A way is sender [-> iGate] -> digipeater ... -> me; equal ways with the same packet
        type, device and hop type are summed, so the GUI can filter by type and device itself.
        Stage 2: each way has its frames per time bucket ("tb", GRAPH_BUCKETS over the
        window) and its hop type; a digipeater has the share of frames through it that the
        channel did not need ("rep", from stations with unchanged repeats / too many beacons)."""
        now = time.time() if now is None else now
        me = (me or "ME").upper()
        snap, kept = self._snap()
        start = max(kept, now - window) if window else kept
        recs = [r for r in snap if r["t"] >= start]
        bsec = max(1.0, (now - start) / GRAPH_BUCKETS)
        tbs: dict[tuple, list] = {}
        busiest = {c for c, _ in Counter(r["origin"] for r in recs).most_common(GRAPH_MAX_STATIONS)}
        pos: dict[str, tuple] = {}
        for r in snap:                               # last known position, also outside the window
            if self._at(r):
                pos[r["origin"]] = (r["lat"], r["lon"])
        ways: Counter = Counter()
        digis, gates, own = set(), set(), Counter()
        dev: dict[str, str] = {}
        spots: dict[str, list] = defaultdict(list)
        for r in recs:
            if r["origin"] not in busiest:
                continue
            chain = [r["origin"]]
            if r["gate"] and r["gate"] != r["origin"]:
                chain.append(r["gate"])
                gates.add(r["gate"])
            for d in r["digis"]:
                if d != chain[-1]:
                    chain.append(d)
                    digis.add(d)
            if chain[-1] != me:
                chain.append(me)
            if len(chain) < 2:
                continue                             # our own frame, heard directly
            key = (tuple(chain), r["cat"], r["dev"] or "(unknown)", bool(r["gate"]),
                   hop_type(r.get("req", 0), r.get("flags", [])))
            ways[key] += 1
            tb = tbs.setdefault(key, [0] * GRAPH_BUCKETS)
            tb[min(GRAPH_BUCKETS - 1, max(0, int((r["t"] - start) / bsec)))] += 1
            own[r["origin"]] += 1
            if r["dev"]:
                dev[r["origin"]] = r["dev"]
            if self._at(r):
                spots[r["origin"]].append((r["lat"], r["lon"]))
        calls = {c for (ch, *_rest) in ways for c in ch}
        # channel health: frames through a digipeater from stations that repeat unchanged
        # packets or beacon too often (the same judgement as the "sins" list)
        span = max(60.0, now - start)
        rep_calls = {x["call"] for x in self._sins(recs, len(recs), span) if x["kind"] in REPEAT_KINDS}
        through, rep, rep_from = Counter(), Counter(), defaultdict(Counter)
        for r in recs:
            for d in set(r["digis"]):
                through[d] += 1
                if r["origin"] in rep_calls:
                    rep[d] += 1
                    rep_from[d][r["origin"]] += 1
        nodes = []
        for c in sorted(calls):
            kind = "me" if c == me else "igate" if c in gates else "digi" if c in digis else "station"
            pts = spots.get(c, [])
            moving = len(pts) >= 2 and max(_dist(pts[0], p) for p in pts) > 1.0
            p = self.home if c == me else pos.get(c)
            node = {"call": c, "kind": kind, "frames": own.get(c, 0), "dev": dev.get(c, ""),
                    "moving": moving, "lat": p[0] if p else None, "lon": p[1] if p else None}
            if through.get(c):
                node["through"] = through[c]
                node["rep"] = round(rep[c] / through[c], 2)
                node["rep_n"] = rep[c]
                node["rep_calls"] = [x for x, _ in rep_from[c].most_common(5)]
            nodes.append(node)
        return {"window": window, "since": start, "now": now, "me": me, "have_home": bool(self.home),
                **self._kept(snap, kept),
                "buckets": GRAPH_BUCKETS, "bucket_sec": round(bsec, 1),
                "nodes": nodes,
                "ways": [{"chain": list(ch), "cat": cat, "dev": d, "inet": inet, "hop": hop, "n": k,
                          "tb": tbs[(ch, cat, d, inet, hop)]}
                         for (ch, cat, d, inet, hop), k in ways.most_common()]}

    # --- one station (CR65) -----------------------------------------------------------
    def station(self, call: str, window: int = 0, now: float | None = None) -> dict:
        """Everything about one call: as sender, as digipeater, as iGate."""
        now = time.time() if now is None else now
        call = call.upper().strip()
        snap, kept = self._snap()
        start = max(kept, now - window) if window else kept
        allrecs = [r for r in snap if r["t"] >= start]
        n_all = len(allrecs)
        air_all = sum(airtime(r["nbytes"]) for r in allrecs) or 1
        own = [r for r in allrecs if r["origin"] == call]
        relayed = [r for r in allrecs if call in r["digis"] and r["origin"] != call]
        gated = [r for r in allrecs if r["gate"] == call]
        heard_as = sum(1 for r in allrecs if r["heard"] == call)
        span = max(60.0, now - (allrecs[0]["t"] if allrecs and not window else start))

        out: dict = {"call": call, "window": window, "since": start, "now": now, **self._kept(snap, kept),
                     "frames": len(own), "country": country(call), "have_home": bool(self.home),
                     "relayed": len(relayed), "gated": len(gated), "heard_as": heard_as}
        if own:
            out["first"], out["last"] = own[0]["t"], own[-1]["t"]
            out["device"] = Counter(r["dev"] for r in own if r["dev"]).most_common(1)[0][0] \
                if any(r["dev"] for r in own) else ""
            out["symbol"] = next((r.get("sym") for r in reversed(own) if r.get("sym")), "")
        # last position, distance and direction
        pos = [r for r in own if self._at(r)]
        if pos:
            lp = pos[-1]
            out["pos"] = {"lat": lp["lat"], "lon": lp["lon"], "t": lp["t"]}
            if self.home:
                d = _dist(self.home, (lp["lat"], lp["lon"]))
                la1, lo1, la2, lo2 = map(math.radians, (self.home[0], self.home[1], lp["lat"], lp["lon"]))
                brg = (math.degrees(math.atan2(math.sin(lo2 - lo1) * math.cos(la2),
                       math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1))) + 360) % 360
                out["pos"].update({"km": round(d), "deg": round(brg) % 360})
        # 1) kinds of frames
        cats = Counter(r["cat"] for r in own)
        out["types"] = [{"cat": c, "n": k, "pct": round(100 * k / len(own), 1)} for c, k in cats.most_common()]
        # 2) frames per time slot (frames/h for 24 h and more)
        slot = 300 if window and window <= 3600 else 3600 if (window and window <= 86400) or span <= 2 * 86400 \
            else 6 * 3600
        t0 = allrecs[0]["t"] if allrecs and not window else start
        first = math.floor(t0 / slot) * slot
        nslots = max(1, math.ceil((now - first) / slot))
        tl = [0] * nslots
        for r in own:
            i = int((r["t"] - first) // slot)
            if 0 <= i < nslots:
                tl[i] += 1
        out["timeline"] = {"slot": slot, "first": first, "counts": tl}
        # 3) activity pattern: weekday x hour (local time), always over everything kept
        grid = [[0] * 24 for _ in range(7)]
        for r in snap:
            if r["origin"] == call:
                lt = time.localtime(r["t"])
                grid[lt.tm_wday][lt.tm_hour] += 1
        out["activity"] = grid
        # 4) beacon behaviour
        ts = [r["t"] for r in own]
        gaps = [b - a for a, b in zip(ts, ts[1:]) if b - a > 30]
        if gaps:
            edges = [(60, "< 1 min"), (300, "1–5 min"), (600, "5–10 min"), (1800, "10–30 min"),
                     (3600, "30–60 min"), (float("inf"), "≥ 1 h")]
            buckets = Counter(next(lbl for e, lbl in edges if g < e) for g in gaps)
            out["beacon"] = {"median": round(statistics.median(gaps)), "min": round(min(gaps)),
                             "max": round(max(gaps)), "buckets": [[lbl, buckets.get(lbl, 0)] for _, lbl in edges],
                             "regular": len(gaps) >= 4 and statistics.pstdev(gaps) < 0.15 * statistics.mean(gaps)}
        # 5) how it reaches you
        if own:
            direct = sum(1 for r in own if not r["digis"] and not r["gate"])
            out["ways"] = {"direct": direct, "via": len(own) - direct,
                           "chains": [{"chain": c, "n": k} for c, k in
                                      Counter(" → ".join([call] + r["digis"]) for r in own).most_common(8)],
                           "hops": [[h, k] for h, k in sorted(Counter(len(r["digis"]) for r in own).items())],
                           "asked": [[h, k] for h, k in sorted(Counter(r["req"] for r in own).items())],
                           "heard": [{"call": c, "n": k} for c, k in
                                     Counter(r["heard"] or "?" for r in own).most_common(8)]}
        # 6) as digipeater, 7) as iGate
        out["as_digi"] = [{"call": c, "n": k} for c, k in Counter(r["origin"] for r in relayed).most_common(20)]
        out["as_igate"] = [{"call": c, "n": k} for c, k in Counter(r["origin"] for r in gated).most_common(20)]
        # 8) share of the channel
        mine = own + gated                              # what this station puts on the air
        out["share"] = {"frames_pct": round(100 * len(own) / n_all, 1) if n_all else 0,
                        "air_pct": round(100 * sum(airtime(r["nbytes"]) for r in own) / air_all, 1),
                        "air_sec": round(sum(airtime(r["nbytes"]) for r in mine))}
        # 9) movement
        if len(pos) >= 2:
            km = 0.0
            fast = 0.0
            for a_, b_ in zip(pos, pos[1:]):
                d = _dist((a_["lat"], a_["lon"]), (b_["lat"], b_["lon"]))
                dt = b_["t"] - a_["t"]
                v = d / (dt / 3600) if dt > 0 else float("inf")
                # < 100 m: GPS jitter; > 50 km or faster than 1000 km/h: a wrong fix (CR116)
                if 0.1 <= d < 50 and v <= MAX_KMH:
                    km += d
                    if dt >= 20:
                        fast = max(fast, v)
            spd = [r["spd"] for r in pos if r.get("spd") is not None]
            alts = [r["alt"] for r in pos if r.get("alt") is not None]
            out["move"] = {"km": round(km, 1), "max_kmh": round(max(spd)) if spd else round(fast),
                           "alt_min": min(alts) if alts else None, "alt_max": max(alts) if alts else None,
                           "moving": max(_dist((pos[0]["lat"], pos[0]["lon"]), (r["lat"], r["lon"]))
                                         for r in pos) >= 1.0}
        # roles
        roles = []
        if relayed:
            roles.append("digipeater")
        if gated:
            roles.append("iGate")
        if cats.get("weather"):
            roles.append("weather station")
        if cats.get("object"):
            roles.append("objects (repeaters, events)")
        if cats.get("telemetry") or cats.get("tdef"):
            roles.append("telemetry")
        if out.get("move", {}).get("moving"):
            roles.insert(0, "mobile")
        elif pos:
            roles.insert(0, "fixed station")
        out["roles"] = roles
        # 10) sins
        out["sins"] = [x for x in self._sins(allrecs, n_all, span) if x["call"] == call]
        return out

    # --- airtime improvement (CR145, was "Sins") ----------------------------------------
    # Hints, not blame: a station is listed only when the channel would really be quieter
    # (HINT_MIN_AIR_PCT of the estimated air time) and its settings are outside what the
    # usual recommendations allow (SmartBeaconing, WB4APR net cycle 10-30 min, New-N).
    def _sins(self, recs: list[dict], n: int, span: float) -> list[dict]:
        sins: list[dict] = []
        by = defaultdict(list)
        for r in recs:
            by[r["origin"]].append(r)
        air_all = sum(airtime(r["nbytes"]) for r in recs) or 1.0
        digis = {d for r in recs for d in r["digis"]}

        def add(call, kind, text, count, weight):
            sins.append({"call": call, "kind": kind, "text": text, "count": count, "weight": weight})

        what = {"tdef": "telemetry definitions (PARM/UNIT/EQNS/BITS)", "status": "status", "position": "position report",
                "object": "object", "weather": "weather report"}
        for call, rs in by.items():
            if 100 * sum(airtime(r["nbytes"]) for r in rs) / air_all < HINT_MIN_AIR_PCT:
                continue                             # hardly any air time: nothing to gain
            often = False
            # 1) position rate. The same frame over several digis counts once (< 30 s apart).
            pos = _once([r for r in rs if r["cat"] in ("position", "mice", "weather") and r["lat"] is not None])
            still = bool(pos) and max(abs(r["lat"] - pos[0]["lat"]) + abs(r["lon"] - pos[0]["lon"])
                                      for r in pos) < STILL_DEG
            if still:
                # standing: judged only after STILL_SETTLE_SEC - a decaying rate after a stop
                # (1, 2, 4, 8 ... min, WB4APR) is wanted
                tail = [r for r in pos if r["t"] >= pos[0]["t"] + STILL_SETTLE_SEC]
                if len(tail) >= 3:
                    med = statistics.median(b["t"] - a["t"] for a, b in zip(tail, tail[1:]))
                    if med < STILL_MIN_SEC:
                        often = True
                        add(call, "too often", f"position every {_fmt_interval(med)} while standing "
                            f"still - every 10-30 min would do", len(tail), len(tail) * STILL_MIN_SEC / max(med, 1))
            elif len(pos) >= 3:
                # moving: SmartBeaconing may send every 10 s at speed (the devices allow
                # 10-180 s), corners add frames (median ignores them). A hint only below the
                # devices' minimum, or for a fast rate with hardly any distance between frames.
                pairs = [(b["t"] - a["t"], 1000 * _dist((a["lat"], a["lon"]), (b["lat"], b["lon"])))
                         for a, b in zip(pos, pos[1:])]
                med = statistics.median(dt for dt, _ in pairs)
                med_m = statistics.median(m for _, m in pairs)
                if med < MOVE_MIN_SEC or (med < 60 and med_m < MOVE_MIN_M):
                    often = True
                    add(call, "too often", f"position every {_fmt_interval(med)}, about {med_m:.0f} m apart "
                        f"- SmartBeaconing would send less often at this speed", len(pos),
                        len(pos) * 60 / max(med, 1))
            # 2) the same packet again and again (timestamps ignored). A digipeater's own
            # beacon without a path (every 10 min direct, New-N) is fine.
            same = defaultdict(list)
            cat_of = {}
            for r in rs:
                if r["cat"] in ("telemetry", "message") or (call in digis and not r.get("req")):
                    continue
                if still and r["cat"] in ("position", "mice", "weather"):
                    continue                         # standing: rule 1 decides (after 30 min)
                same[r["h"]].append(r["t"])
                cat_of[r["h"]] = r["cat"]
            worst = None
            for h, ts in same.items():
                gaps = [b - a for a, b in zip(ts, ts[1:]) if b - a > 30]     # < 30 s: heard twice
                if len(gaps) >= 2 and statistics.median(gaps) < REPEAT_MIN_SEC:
                    med = statistics.median(gaps)
                    if worst is None or len(ts) > worst[1]:
                        worst = (cat_of[h], len(ts), med)
            if worst and not (often and worst[0] in ("position", "mice", "weather")):
                cat, k, med = worst
                if cat == "tdef":
                    text = f"{what[cat]} every {_fmt_interval(med)} - once an hour would do"
                else:
                    text = (f"the same {what.get(cat, 'packet')} every {_fmt_interval(med)} "
                            f"- for unchanged data every 10-30 min would do")
                add(call, "unchanged repeat", text, k, k * 600 / max(med, 1) / 2)
            # 3) long path: WIDE3-3 is still fine for a fixed station (IARU R1 Cavtat 2008)
            lp = [r for r in rs if "longpath" in r["flags"]]
            moving = len(pos) >= 2 and not still
            lp = [r for r in lp if r["req"] >= 4 or (moving and r["req"] >= 3)]
            if lp:
                hops = max(r["req"] for r in lp)
                add(call, "long path", f"asks for {hops} hops - usually mobiles 2, fixed stations up to 2-3",
                    len(lp), len(lp) * hops)
            # 4) clock
            k = sum(1 for r in rs if "clock" in r["flags"])
            if k:
                add(call, "wrong clock", "timestamp far from the real time (no GPS time?)", k, k * 0.5)
            # 5) format
            k = sum(1 for r in rs if "malformed" in r["flags"])
            if k:
                add(call, "malformed", "fields the decoder does not recognise as APRS", k, k * 0.5)
        # 6) much internet traffic on the air
        gates = Counter(r["gate"] for r in recs if r["gate"])
        for g, k in gates.items():
            share = 100 * k / n if n else 0
            per_h = k * 3600 / span
            if share >= 5 or per_h >= 30:
                add(g, "internet → radio", f"gates {k} internet packets to the air ({share:.0f} % of the "
                    f"channel, {per_h:.0f}/h) - usually only messages for local stations go out", k, k)
        sins.sort(key=lambda s: -s["weight"])
        for s in sins:
            del s["weight"]
        return sins
