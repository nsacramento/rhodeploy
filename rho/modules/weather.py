"""
Rho — weather module
Fetches METARs, TAFs, PIREPs, SIGMETs, and G-AIRMETs from aviationweather.gov.

All endpoints are free, no API key required.
Base URL: https://aviationweather.gov/api/data/

Note: CONUS text AIRMETs were discontinued January 2025. G-AIRMETs replace them.
"""

import time
from concurrent.futures import ThreadPoolExecutor

import requests
from datetime import datetime, timezone

_BASE = "https://aviationweather.gov/api/data"
_HEADERS = {"User-Agent": "Rho/1.0 student-pilot-copilot"}
_TIMEOUT = 12
_RETRIES = 3
_CACHE_S = 120
_cache = {}


def _get(endpoint, params):
    """
    GET one product; returns parsed JSON, or None when there is nothing to report (204).

    A timeout, dropped connection or 429/5xx answer is retried twice, then raised, so the
    caller can say "couldn't check" instead of treating silence as good news.
    Answers are reused for two minutes: both airports share the national products.
    """
    key = (endpoint, tuple(sorted(params.items())))
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < _CACHE_S:
        return hit[1]
    last_err = None
    for attempt in range(_RETRIES):
        if attempt:
            time.sleep(attempt)
        try:
            resp = requests.get(f"{_BASE}/{endpoint}", params={**params, "format": "json"},
                                headers=_HEADERS, timeout=_TIMEOUT)
            if resp.status_code == 429 or resp.status_code >= 500:
                last_err = requests.exceptions.HTTPError(f"{resp.status_code} from {endpoint}", response=resp)
                continue
            resp.raise_for_status()
            data = None if resp.status_code == 204 else resp.json()
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
            last_err = e
            continue
        if len(_cache) > 300:
            _cache.clear()
        _cache[key] = (time.time(), data)
        return data
    raise last_err


def _hpa_to_inhg(hpa):
    """Convert hectopascals to inches of mercury. API returns altim in hPa."""
    if hpa is None:
        return None
    try:
        return round(float(hpa) / 33.8639, 2)
    except (ValueError, TypeError):
        return None


# ── METAR ────────────────────────────────────────────────────────────────────

def get_metar(icao):
    """
    Fetch the latest METAR for a given ICAO identifier.

    Returns a dict with keys:
        icao, raw, temp_c, dewpoint_c, wind_dir, wind_kt,
        visibility, altimeter, flight_category, clouds, observed_utc,
        wind_gust_kt, wx_string
    Returns None if no METAR is available.
    """
    # NOTE: "mostRecent" was removed from the AWC API (Sept 2025 redevelopment);
    # undocumented params now return HTTP 400. With no "hours" param the API
    # returns the latest report; sort defensively anyway.
    data = _get("metar", {"ids": icao.upper()})
    if not data:
        return None

    m = max(data, key=lambda x: x.get("obsTime") or 0)
    return {
        "icao": m.get("icaoId"),
        "raw": m.get("rawOb"),
        "temp_c": m.get("temp"),
        "dewpoint_c": m.get("dewp"),
        "wind_dir": _wind_dir(m.get("wdir")),       # None when variable
        "wind_kt": m.get("wspd"),
        "visibility": m.get("visib"),
        "altimeter": _hpa_to_inhg(m.get("altim")),
        "flight_category": m.get("fltCat"),
        "clouds": m.get("clouds", []),
        "observed_utc": _epoch_to_iso(m.get("obsTime")),
        "wind_gust_kt": m.get("wgst"),
        "wx_string": m.get("wxString") or "",
    }


# ── TAF ──────────────────────────────────────────────────────────────────────

def get_taf(icao):
    """
    Fetch the latest TAF for a given ICAO identifier.

    Returns a dict with keys:
        icao, raw, issued_utc, valid_from_utc, valid_to_utc, forecasts
    Each forecast period in 'forecasts' contains:
        change_type, valid_from_utc, valid_to_utc, wind_dir, wind_kt,
        visibility, clouds
    Returns None if no TAF is available.
    """
    data = _get("taf", {"ids": icao.upper()})
    if not data:
        return None

    t = max(data, key=lambda x: str(x.get("issueTime") or ""))
    forecasts = []
    for f in t.get("fcsts", []):
        forecasts.append({
            "change_type": f.get("fcstChange"),
            "valid_from_utc": _epoch_to_iso(f.get("timeFrom")),
            "valid_to_utc": _epoch_to_iso(f.get("timeTo")),
            "wind_dir": f.get("wdir"),
            "wind_kt": f.get("wspd"),
            "wind_gust_kt": f.get("wgst"),
            "visibility": f.get("visib"),
            "wx_string": f.get("wxString"),
            "clouds": f.get("clouds", []),
        })

    return {
        "icao": t.get("icaoId"),
        "raw": t.get("rawTAF"),
        "issued_utc": t.get("issueTime"),
        "valid_from_utc": _epoch_to_iso(t.get("validTimeFrom")),
        "valid_to_utc": _epoch_to_iso(t.get("validTimeTo")),
        "forecasts": forecasts,
    }


# ── PIREPs ───────────────────────────────────────────────────────────────────

def get_pireps(icao, distance_nm=100):
    """
    Fetch recent PIREPs within distance_nm nautical miles of a given airport.

    Returns a list of dicts, each with keys:
        raw, aircraft_type, altitude_ft, sky_cover,
        turbulence, icing, reported_utc, lat, lon
    Returns empty list if none available.
    """
    data = _get("pirep", {"id": icao.upper(), "distance": distance_nm})
    if not data:
        return []

    pireps = []
    for p in data:
        pireps.append({
            "raw": p.get("rawOb"),
            "aircraft_type": p.get("acType"),
            "altitude_ft": _fl_to_ft(p.get("fltLvl")),
            "sky_cover": p.get("clouds") or [],
            "turbulence": p.get("tbInt1"),
            "icing": p.get("icgInt1"),
            "reported_utc": _epoch_to_iso(p.get("obsTime")),
            "lat": p.get("lat"),
            "lon": p.get("lon"),
        })

    return pireps


# ── SIGMETs ──────────────────────────────────────────────────────────────────

def get_sigmets():
    """
    Fetch all active domestic SIGMETs.

    Returns a list of dicts, each with keys:
        hazard, raw, valid_from_utc, valid_to_utc, area_coords
    Returns empty list if none active.
    """
    data = _get("airsigmet", {})
    if not data:
        return []

    sigmets = []
    for s in data:
        sigmets.append({
            "hazard": s.get("hazard"),
            "raw": s.get("rawAirSigmet"),
            "valid_from_utc": _epoch_to_iso(s.get("validTimeFrom")),
            "valid_to_utc": _epoch_to_iso(s.get("validTimeTo")),
            "area_coords": s.get("coords", []),
        })

    return sigmets


# ── G-AIRMETs ────────────────────────────────────────────────────────────────

def get_gairmets(product="all"):
    """
    Fetch active G-AIRMETs (replaced text AIRMETs for CONUS in January 2025).

    product: "sierra" (IFR/mountain obscuration), "tango" (turbulence/winds),
             "zulu" (icing/freezing level), or "all" (default)

    Returns a list of dicts, each with keys:
        product, hazard, severity, due_to,
        valid_utc, expire_utc, top_ft, base_ft, area_coords
    Returns empty list if none active.
    """
    params = {} if product == "all" else {"type": product}
    data = _get("gairmet", params)
    if not data:
        return []

    gairmets = []
    for g in data:
        top = g.get("top")
        base = g.get("base")
        gairmets.append({
            "product": g.get("product"),
            "hazard": g.get("hazard"),
            "severity": g.get("severity"),
            "due_to": g.get("due_to"),
            "valid_utc": g.get("validTime"),
            "expire_utc": _epoch_to_iso(g.get("expireTime")),
            "top_ft": int(top) * 100 if str(top).isdigit() else top,
            "base_ft": int(base) * 100 if str(base).isdigit() else base,
            "area_coords": g.get("coords", []),
        })

    return gairmets


# ── Winds Aloft ──────────────────────────────────────────────────────────────
# The coded winds aloft tables ended on 2026-11-03 for the lower 48, Alaska and Hawaii.
# The official source is now the GFA map, which has no simple data feed, so the pilot
# reads the wind there and types it into the brief.
GFA_WINDS_URL = "https://aviationweather.gov/gfa/#winds"


# ── Convenience: full weather brief ──────────────────────────────────────────

def get_weather_brief(icao, pirep_radius_nm=100):
    """
    Fetch all weather products for a given airport in one call.

    Returns a dict with keys: metar, taf, pireps, sigmets, gairmets, unavailable.
    One failed product never stops the others: its value is empty and its name is
    listed in "unavailable", which the brief must show to the pilot.
    """
    products = (
        ("metar", "METAR", lambda: get_metar(icao), None),
        ("taf", "TAF", lambda: get_taf(icao), None),
        ("pireps", "Pilot reports", lambda: get_pireps(icao, pirep_radius_nm), []),
        ("sigmets", "SIGMETs", get_sigmets, []),
        ("gairmets", "G-AIRMETs", get_gairmets, []),
    )
    out = {"unavailable": []}
    with ThreadPoolExecutor(len(products)) as pool:      # side by side, so one slow feed doesn't hold up the rest
        jobs = [(key, name, pool.submit(fn), empty) for key, name, fn, empty in products]
    for key, name, job, empty in jobs:
        try:
            out[key] = job.result()
        except Exception as e:
            print(f"[Rho] {name} unavailable for {icao}: {e}")
            out[key] = empty
            out["unavailable"].append(name)
    return out


# ── Helpers ──────────────────────────────────────────────────────────────────

def _epoch_to_iso(epoch):
    """Convert a Unix epoch timestamp to an ISO 8601 UTC string."""
    if epoch is None:
        return None
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def _wind_dir(v):
    """Direction in degrees, or None for variable ("VRB") or missing."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _fl_to_ft(v):
    """Flight level in hundreds of feet -> feet."""
    try:
        return int(v) * 100
    except (TypeError, ValueError):
        return None
