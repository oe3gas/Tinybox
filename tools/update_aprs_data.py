"""Bring the APRS device list in prcore/aprs_data.json up to date.

Source: aprs-deviceid (github.com/aprsorg/aprs-deviceid, tocalls.yaml, CC BY-SA 2.0).
Only the device tables (tocalls, mice, micelegacy) are rewritten; the symbol names
stay as they are. Run weekly by .github/workflows/aprs-data.yml, or by hand:

    python tools/update_aprs_data.py            write the file if the list changed
    python tools/update_aprs_data.py --check    only tell, exit code 1 if it changed

Needs PyYAML (pip install pyyaml). Exit codes: 0 ok / unchanged, 1 changed (--check),
2 error - the file is left alone.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO = "aprsorg/aprs-deviceid"
RAW = "https://raw.githubusercontent.com/" + REPO + "/{ref}/tocalls.yaml"
DATA = Path(__file__).resolve().parent.parent / "prcore" / "aprs_data.json"
MAX_BYTES = 2_000_000          # tocalls.yaml has ~100 kB; more is not the file we want
MIN_TOCALLS = 200              # fewer: a broken or wrong download, not a real list
TOCALL_RE = re.compile(r"^[A-Z0-9?*n]{2,6}$")
DEVICE_KEYS = ("tocalls", "mice", "micelegacy")


def head_sha() -> str:
    """The commit of aprs-deviceid's main branch (git ls-remote), 'main' without git."""
    try:
        out = subprocess.run(["git", "ls-remote", f"https://github.com/{REPO}", "refs/heads/main"],
                             capture_output=True, text=True, timeout=60, check=True).stdout
        sha = out.split()[0]
        if re.fullmatch(r"[0-9a-f]{40}", sha):
            return sha
    except (OSError, subprocess.SubprocessError, IndexError):
        pass
    return "main"


def download(ref: str) -> str:
    with urllib.request.urlopen(RAW.format(ref=ref), timeout=60) as r:
        raw = r.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"tocalls.yaml larger than {MAX_BYTES} bytes")
    return raw.decode("utf-8")


def name(e: dict) -> str:
    """'vendor model' as the client shows it."""
    return " ".join(str(e[k]).strip() for k in ("vendor", "model") if e.get(k))


def text(value, what: str, max_len: int = 200) -> str:
    if not isinstance(value, str) or len(value) > max_len or any(ord(c) < 32 for c in value):
        raise ValueError(f"unexpected {what}: {value!r}")
    return value


def convert(doc: dict) -> dict:
    """tocalls.yaml -> the three tables of aprs_data.json (checked strictly: this is
    data from the internet)."""
    if not isinstance(doc, dict) or not all(isinstance(doc.get(k), list) for k in DEVICE_KEYS):
        raise ValueError("tocalls.yaml: tocalls / mice / micelegacy missing")
    tocalls = []
    for e in doc["tocalls"]:
        tc = text(str(e.get("tocall", "")), "tocall", 6)
        if not TOCALL_RE.match(tc):
            raise ValueError(f"unexpected tocall: {tc!r}")
        tocalls.append([tc, text(name(e), f"name of {tc}")])
    if len(tocalls) < MIN_TOCALLS:
        raise ValueError(f"only {len(tocalls)} tocalls - not the real list")
    mice = [[text(e.get("suffix", ""), "Mic-E suffix", 2), text(name(e), "Mic-E name")]
            for e in doc["mice"]]
    legacy = [[text(e.get("prefix", ""), "Mic-E prefix", 2), text(e.get("suffix", ""), "Mic-E suffix", 2),
               text(name(e), "Mic-E name")] for e in doc["micelegacy"]]
    return {"tocalls": tocalls, "mice": mice, "micelegacy": legacy}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="only tell whether the list changed")
    args = ap.parse_args()
    try:
        import yaml
    except ImportError:
        print("PyYAML missing: pip install pyyaml", file=sys.stderr)
        return 2
    try:
        old = json.loads(DATA.read_text(encoding="utf-8"))
        ref = head_sha()
        new = convert(yaml.safe_load(download(ref)))
    except Exception as exc:                        # noqa: BLE001 - any failure: keep the file
        print(f"not updated: {exc}", file=sys.stderr)
        return 2
    if all(old.get(k) == new[k] for k in DEVICE_KEYS):
        print(f"APRS device list unchanged ({len(new['tocalls'])} tocalls)")
        return 0
    before = {p for p, _ in old.get("tocalls", [])}
    after = {p for p, _ in new["tocalls"]}
    print(f"APRS device list: {len(after)} tocalls, new {len(after - before)}, "
          f"gone {len(before - after)}")
    for p in sorted(after - before):
        print("  +", p)
    for p in sorted(before - after):
        print("  -", p)
    if args.check:
        return 1
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    src = old.get("_source", "")
    rest = src.split(" Symbol names:", 1)[1] if " Symbol names:" in src else ""
    out = {"_source": f"Device IDs: aprs-deviceid (github.com/{REPO}, {ref[:7]} {today}), "
                      "CC BY-SA 2.0." + (" Symbol names:" + rest if rest else ""),
           **new, **{k: v for k, v in old.items() if k not in ("_source", *DEVICE_KEYS)}}
    DATA.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"written: {DATA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
