"""
Rho — TFR (Temporary Flight Restriction) module

Reads the active TFR areas from the FAA's TFR map service and keeps the ones near the
route. The service gives the area, place and type, but NOT altitudes or times, so the
pilot must always open the TFR itself.

get_tfrs_near_route() RAISES when the FAA can't be reached. Never turn that into an
empty list: "couldn't check" and "no TFRs" are very different answers.
"""

import requests
from shapely.affinity import scale
from shapely.geometry import LineString, Point, shape

import math

TFR_SITE = "https://tfr.faa.gov"
_TFR_URL = "https://tfr.faa.gov/geoserver/TFR/ows"
_PARAMS = {
    "service": "WFS", "version": "1.1.0", "request": "GetFeature",
    "typeName": "TFR:V_TFR_LOC", "maxFeatures": 1000,
    "outputFormat": "application/json", "srsname": "EPSG:4326",     # coordinates as lon, lat
}
_TIMEOUT = 15


def _fetch():
    last = None
    for _ in range(2):
        try:
            resp = requests.get(_TFR_URL, params=_PARAMS, timeout=_TIMEOUT,
                                headers={"User-Agent": "Rho/1.0 student-pilot-copilot"})
            resp.raise_for_status()
            return resp.json()
        except (requests.exceptions.RequestException, ValueError) as e:
            last = e
    raise last


def get_tfrs_near_route(lat1, lon1, lat2, lon2, flight_rules="VFR", pad_nm=30):
    """
    Active TFRs whose area comes within pad_nm of the straight route, nearest first.

    Returns a list of {notam_id, tfr_type, place, state, distance_nm, url}.
    Raises if the FAA service fails or answers with something unexpected.
    """
    data = _fetch()
    feats = data.get("features") if isinstance(data, dict) else None
    if feats is None:
        raise ValueError("Unexpected answer from the FAA TFR service")

    kx, ky = 60 * math.cos(math.radians((lat1 + lat2) / 2)), 60     # degrees -> nm
    route = (Point(lon1, lat1) if (lat1, lon1) == (lat2, lon2)
             else LineString([(lon1, lat1), (lon2, lat2)]))
    flat = lambda g: scale(g, kx, ky, origin=(0, 0))
    route = flat(route)

    best = {}
    for f in feats:
        p = f.get("properties") or {}
        notam = str(p.get("NOTAM_KEY") or f.get("id") or "").replace("V_TFR_LOC.", "").split("-")[0] or "UNKNOWN"
        try:
            dist = route.distance(flat(shape(f["geometry"])))
        except Exception:
            continue
        if dist <= pad_nm and (notam not in best or dist < best[notam]["distance_nm"]):
            best[notam] = {
                "notam_id": notam,
                "tfr_type": str(p.get("LEGAL") or "TFR").upper().replace("SECURITY", "security").replace("HAZARDS", "hazards"),
                "place": str(p.get("TITLE") or "").strip(),
                "state": p.get("STATE"),
                "distance_nm": round(dist, 1),
                "url": TFR_SITE,
            }
    return sorted(best.values(), key=lambda t: t["distance_nm"])
