"""
Rho — where the data comes from, and a live check of every source.

SOURCES is what pilots see on the Data Sources page. check_all() makes one real request per
source, from the server Rho runs on, so it tests exactly what users get. Results are shared
and kept for 10 minutes, so opening the page often doesn't load the sources.
"""

import io
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests

_HEADERS = {"User-Agent": "Rho/1.0 student-pilot-copilot"}
_KEEP_S = 600
_last = {"at": 0, "rows": None}

OFFICIAL, OTHER, YOU = "Official", "Not official", "You enter it"

# (group, [(data, source, link, status, how current, what governs)])
SOURCES = [
    ("Weather and airspace alerts", [
        ("METAR, TAF, SIGMET, G-AIRMET, pilot reports", "NOAA Aviation Weather Center", "https://aviationweather.gov", OFFICIAL,
         "Live, when you make a brief", "An official briefing: 1-800-WX-BRIEF"),
        ("TFRs", "FAA TFR map", "https://tfr.faa.gov", OFFICIAL,
         "Live, when you make a brief. Area and place only", "The TFR's own NOTAM, for altitudes and times"),
        ("NOTAMs", "Not in Rho yet", "https://notams.aim.faa.gov/notamSearch/", YOU, "Check them yourself before every flight", "FAA NOTAM Search"),
        ("Winds aloft", "You read them from the NOAA winds map (GFA)", "https://aviationweather.gov/gfa/#winds", YOU,
         "As current as what you type", "The GFA map"),
    ]),
    ("Airports and airspace", [
        ("Airports, runways, elevation, Class B, C, D and E", "FAA Aeronautical Data (ADDS)", "https://adds-faa.opendata.arcgis.com", OFFICIAL,
         "FAA updates it on a 28 or 56 day cycle", "Current sectional and Chart Supplement"),
        ("Radio frequencies and tower hours", "FAA NASR data", "https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/", OFFICIAL,
         "A new FAA file every 28 days. Each brief shows the date of the one it used", "Chart Supplement and NOTAMs"),
        ("Taxi maps and airspace slices in the games", "FAA Aeronautical Data (ADDS)", "https://adds-faa.opendata.arcgis.com", OFFICIAL,
         "Checked once a day. Signs and hold lines are placed by Rho", "FAA airport diagram, sectional and NOTAMs"),
        ("Runway drawings", "OurAirports positions with FAA runway names", "https://ourairports.com", OTHER, "No set schedule", "FAA airport diagram"),
        ("Magnetic variation", "NOAA World Magnetic Model 2025", "https://www.ncei.noaa.gov/products/world-magnetic-model", OFFICIAL,
         "Valid 2025 to 2030", "Isogonic lines on your sectional"),
        ("Route map background", "USGS National Map", "https://www.usgs.gov/programs/national-geospatial-program/national-map", OFFICIAL,
         "For orientation only", "Current sectional"),
    ]),
    ("Your airplane", [
        ("V-speeds, weights, fuel and performance", "Typical published figures for each model, typed into Rho", None, OTHER,
         "Fixed. They don't update by themselves", "The POH/AFM in your airplane, by serial number"),
        ("Weight and balance limits", "Simplified from typical published figures", None, OTHER, "Fixed", "Your airplane's own weight and balance record"),
    ]),
    ("Rules and training", [
        ("VFR weather minimums", "14 CFR 91.155", "https://www.ecfr.gov/current/title-14/section-91.155", OFFICIAL,
         "Typed into Rho. Checked when we update the app", "The current regulation"),
        ("Checkride tasks", "FAA Private Pilot ACS", "https://www.faa.gov/training_testing/testing/acs", OFFICIAL,
         "Typed into Rho. Checked when we update the app", "The current ACS"),
        ("Procedures, techniques and study cards", "FAA handbooks and flight school notes, in Rho's own words",
         "https://www.faa.gov/regulations_policies/handbooks_manuals/aviation", OTHER, "Each card lists its source", "Your POH and your CFI"),
        ("Go / no-go limits", "Rho's own student limits: 3,000 ft, 5 miles, 15 kt wind, 10 kt crosswind", None, OTHER, "Fixed", "Your CFI's limits for you"),
    ]),
]


# ── Live checks: each returns a short "what I saw", or raises ─────────────────

def _awc(endpoint, **params):
    # A busy answer (429 or 5xx) gets two more tries, so a brief hiccup isn't reported as an outage
    for wait in (2, 5, None):
        r = requests.get(f"https://aviationweather.gov/api/data/{endpoint}", params={**params, "format": "json"},
                         headers=_HEADERS, timeout=15)
        if r.status_code != 429 and r.status_code < 500:
            break
        if wait is None:
            raise ValueError(f"the weather service answered with error {r.status_code}, three times in a row")
        time.sleep(wait)
    r.raise_for_status()
    return [] if r.status_code == 204 else r.json()


def _metar():
    m = max(_awc("metar", ids="KSRQ"), key=lambda x: x.get("obsTime") or 0)
    age = (time.time() - m["obsTime"]) / 60
    if age > 120:
        raise ValueError(f"newest KSRQ report is {age / 60:.0f} hours old")
    return f"KSRQ report from {age:.0f} min ago"


def _taf():
    t = _awc("taf", ids="KSRQ")[0]
    if not t.get("fcsts") or t["validTimeTo"] < time.time():
        raise ValueError("KSRQ forecast is missing or expired")
    return f"KSRQ, {len(t['fcsts'])} forecast periods"


def _listed(endpoint, need, **params):
    rows = _awc(endpoint, **params)
    if rows and need not in rows[0]:
        raise ValueError(f"the format changed: no '{need}' field")
    return f"{len(rows)} active" if rows else "answered, none active"


def _tfr():
    from rho.modules.tfr import _fetch
    feats = _fetch()["features"]
    if not feats or "NOTAM_KEY" not in feats[0]["properties"]:
        raise ValueError("no TFRs listed at all, which is unlikely, or the format changed")
    return f"{len(feats)} TFR areas nationwide"


def _airport():
    from rho.modules.airport import get_airport_full
    a = get_airport_full("KSRQ")
    if not a["runways"] or a["lat"] is None:
        raise ValueError("KSRQ came back without runways or a position")
    return f"KSRQ, elevation {a['elevation_ft']} ft, runways " + ", ".join(r["designator"] for r in a["runways"])


def _airspace():
    from rho.modules.routing import get_airspace_near
    n = [x for x in get_airspace_near(27.395, -82.554, radius_nm=10) if x["airspace_class"] == "C"]
    if not n:
        raise ValueError("KSRQ's Class C is missing")
    return f"KSRQ Class C found, {len(n)} parts"


def _freqs():
    from rho.modules.comms import get_comms
    c = get_comms("KSRQ")
    if not c["tower"]:
        raise ValueError("no KSRQ tower frequency")
    if not c["current"]:
        raise ValueError(f"using the FAA file from {c['effective']}, but a newer cycle is in force")
    return f"FAA file effective {c['effective']}. KSRQ tower {c['tower']}, ground {c['ground']}, ATIS {c['atis']}"


def _layout():
    from rho.modules.airport_diagram import get_airport_layout
    if not get_airport_layout("KSRQ"):
        raise ValueError("no KSRQ runway positions")
    return "KSRQ runway positions found"


def _taxi():
    from rho.modules.taxi_map import Field, load
    f = Field(load("KSRQ"))
    if len(f.pieces) < 60 or "14" not in f.ends or not f.starts:
        raise ValueError("the KSRQ taxi map changed: the Airport Signs game may not work")
    return f"KSRQ, {len(f.pieces)} taxiway pieces"


def _tiles():
    r = requests.get("https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/8/107/69", headers=_HEADERS, timeout=15)
    r.raise_for_status()
    from PIL import Image
    Image.open(io.BytesIO(r.content)).verify()
    return "map tile loaded"


def _signin():
    r = requests.get(os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/health",
                     headers={"apikey": os.environ["SUPABASE_ANON_KEY"]}, timeout=15)
    r.raise_for_status()
    return "answering"


CHECKS = [
    ("METAR", _metar), ("TAF", _taf),
    ("SIGMETs", lambda: _listed("airsigmet", "rawAirSigmet")),
    ("G-AIRMETs", lambda: _listed("gairmet", "hazard")),
    ("Pilot reports", lambda: _listed("pirep", "rawOb", id="KSRQ", distance=200)),
    ("TFRs", _tfr), ("FAA airports and runways", _airport), ("FAA airspace", _airspace),
    ("Radio frequencies", _freqs), ("Runway drawings", _layout), ("Taxi maps", _taxi), ("Map background", _tiles),
    ("Sign-in service", _signin),
]


def check_all():
    """[(name, ok, detail)], checked_utc. Runs at most once every 10 minutes."""
    if _last["rows"] is None or time.time() - _last["at"] > _KEEP_S:
        def run(item):
            name, fn = item
            try:
                return name, True, fn()
            except Exception as e:
                print(f"[Rho] Source check failed: {name}: {e!r}")
                # Only our own messages are shown; library errors can hold addresses
                return name, False, str(e) if type(e) is ValueError else f"no usable answer ({type(e).__name__})"
        with ThreadPoolExecutor(6) as pool:
            _last["rows"] = list(pool.map(run, CHECKS))
        _last["at"] = time.time()
    return _last["rows"], datetime.fromtimestamp(_last["at"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
