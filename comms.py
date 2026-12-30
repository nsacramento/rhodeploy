"""
Rho — communications module: airport radio frequencies from the FAA.

Source: the FAA's 28-day NASR subscription, frequency group (FRQ.csv). Rho fetches the file
in force today, once per process. rho/modules/faa_freqs.json.gz is a copy of a recent one,
used until that works or if the FAA can't be reached. Only official data is ever shown, with
its effective date. To refresh the copy: python make_faa_freqs.py path/to/FRQ.csv

Returned comms dict:
    tower, ground, atis, clearance, unicom, ctaf     str or None (civil VHF)
    wx_label      "ATIS" | "AWOS" | "ASOS": what the atis frequency really is
    tower_all     [{freq, sector}], tower_hours  str or None (local time)
    approach      [{freq, use_code, use_label, facility, sector}]
    has_tower     bool
    effective     "2026-12-24", current  True if that is the cycle in force today
"""

import csv
import gzip
import io
import json
import os
import re
import threading
import time
import zipfile
from datetime import date, timedelta

import requests

# The FAA publishes this file every 28 days (NASR subscription, "FRQ" group).
_FAA_URL = "https://nfdc.faa.gov/webContent/28DaySub/extra/{d:%d_%b_%Y}_FRQ_CSV.zip"
_ANCHOR = date(2026, 12, 24)          # any past effective date; the cycle repeats every 28 days
_BUNDLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "faa_freqs.json.gz")
_RETRY_S = 6 * 3600

_lock = threading.Lock()
_data = {"effective": None, "airports": {}}
_next_try = 0.0

# What each FAA use code means to a VFR pilot, best match first
_USES = [
    ("tower", r"LCL/P"), ("ground", r"GND/P"), ("clearance", r"CD/P|CD PRE TAXI CLNC|CD/P .*"),
    ("atis", r"ATIS|D-ATIS"), ("ctaf", r"CTAF"), ("unicom", r"UNICOM"),
    ("class_bc", r"CLASS [BC](/P)?|TRSA"), ("approach", r"APCH/P( DEP/P)?|DEP/P"), ("approach2", r"APCH/S( DEP/S)?|CLASS [BC]/S"),
]


def current_cycle(today=None):
    """Effective date of the FAA data in force today."""
    today = today or date.today()
    return _ANCHOR + timedelta(days=(today - _ANCHOR).days // 28 * 28)


def parse_faa(text):
    """FAA FRQ.csv -> {"effective": "2026-12-24", "airports": {"SRQ": {...}}}. Civil VHF only."""
    airports, effective = {}, None
    for r in csv.DictReader(io.StringIO(text)):
        effective = effective or r["EFF_DATE"].replace("/", "-")
        ident = r["SERVICED_FACILITY"].strip().upper()
        m = re.match(r"\d{3}(\.\d+)?$", r["FREQ"].strip())
        if not ident or not m or not 118 <= float(m.group()) < 137:
            continue
        freq, use, site = m.group(), r["FREQ_USE"].strip().upper(), r["SERVICED_SITE_TYPE"].strip()
        if r["FACILITY_TYPE"] == "ASOS_AWOS":
            key = "wx"
        elif site in ("AIRPORT", "HELIPORT", "SEAPLANE BASE", "GLIDERPORT", "ULTRALIGHT", "BALLOONPORT"):
            key = next((k for k, rx in _USES if re.fullmatch(rx, use)), None)
        else:
            continue
        if not key:
            continue
        a = airports.setdefault(ident, {})
        if key == "tower" and r["TOWER_HRS"].strip():
            a["hours"] = r["TOWER_HRS"].strip()
        if key in ("class_bc", "approach", "approach2") and r["PRIMARY_APPROACH_RADIO_CALL"].strip():
            a["call"] = r["PRIMARY_APPROACH_RADIO_CALL"].strip().title()
        entry = [freq, "ASOS" if site == "ASOS" else "AWOS"] if key == "wx" else [freq, r["SECTORIZATION"].strip()]
        if entry not in a.setdefault(key, []):
            a[key].append(entry)
    return {"effective": effective, "airports": airports}


def _usable(d):
    """Refuse a file whose layout has changed: better old official data than wrong data."""
    ap = d.get("airports") or {}
    towers = sum(1 for a in ap.values() if a.get("tower"))
    return bool(d.get("effective")) and len(ap) > 5000 and towers > 350 and bool(ap.get("TPA", {}).get("tower"))


def _load():
    """Use the FAA file in force today. If it can't be fetched, use the copy that ships with Rho."""
    global _data, _next_try
    want = current_cycle().isoformat()
    if _data["effective"] == want or time.time() < _next_try:
        return
    with _lock:
        if _data["effective"] == want or time.time() < _next_try:
            return
        if not _data["effective"]:
            with gzip.open(_BUNDLED, "rt", encoding="utf-8") as f:
                _data = json.load(f)
            if _data["effective"] == want:
                return
        try:
            resp = requests.get(_FAA_URL.format(d=current_cycle()), timeout=20,
                                headers={"User-Agent": "Rho/1.0 student-pilot-copilot"})
            resp.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
                name = next(n for n in z.namelist() if n.upper().endswith("FRQ.CSV"))
                fresh = parse_faa(z.read(name).decode("latin-1"))
            if not _usable(fresh):
                raise ValueError("the FAA frequency file looks different from expected")
            _data = fresh
        except Exception as e:
            print(f"[Rho] FAA frequencies for {want} not loaded, using {_data['effective']}: {e}")
            _next_try = time.time() + _RETRY_S


def data_status():
    """(effective date, True if it is the cycle in force today)."""
    _load()
    return _data["effective"], _data["effective"] == current_cycle().isoformat()


def get_comms(icao):
    """
    Return communications dict for the given ICAO identifier.
    Always returns a dict (values may be None if data unavailable).
    """
    _load()
    icao = icao.upper().strip()
    ident = icao[1:] if len(icao) == 4 and icao[0] in "KP" and icao[1:] in _data["airports"] else icao
    a = _data["airports"].get(ident, {})

    def first(key):
        # An entry with no sector serves the whole airport, so it comes first
        rows = sorted(a.get(key) or [], key=lambda e: bool(e[1]))
        return rows[0][0] if rows else None

    out = {
        "icao": icao,
        "tower": first("tower"), "ground": first("ground"), "atis": first("atis"), "wx_label": "ATIS",
        "clearance": first("clearance"), "unicom": first("unicom"), "ctaf": first("ctaf"),
        "approach": [],
        "tower_all": [{"freq": f, "sector": s} for f, s in a.get("tower") or []],
        "tower_hours": a.get("hours"),
        "has_tower": bool(a.get("tower")),
        "effective": _data["effective"],
        "current": _data["effective"] == current_cycle().isoformat(),
    }

    seen = set()
    for key, label in (("class_bc", "Class B/C service"), ("approach", "Approach/Departure"), ("approach2", "Approach, secondary")):
        for freq, sector in a.get(key) or []:
            if freq not in seen:
                seen.add(freq)
                out["approach"].append({"freq": freq, "use_code": key, "use_label": label,
                                        "facility": a.get("call") or "", "sector": sector})

    if out["atis"] is None and a.get("wx"):
        out["atis"], out["wx_label"] = a["wx"][0]

    # Non-towered field with only a UNICOM listed: UNICOM is the CTAF
    if not out["has_tower"] and out["ctaf"] is None and out["unicom"]:
        out["ctaf"] = out["unicom"]
    return out
