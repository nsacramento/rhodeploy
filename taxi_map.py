"""
Rho — taxi maps for the Airport Signs game.

Real taxiway and runway shapes from the FAA's Airport Mapping data (the shapes behind the
official airport diagrams). The FAA splits taxiways at every intersection and names each
piece ("A_B" is where A meets B), so the pieces form a network a taxi route can be found in.

    airports()              -> codes that have a map
    load(icao)              -> raw shapes (live, or the bundled Sarasota copy)
    Field(raw)              -> the network: .starts, .ends, .route(start, end)
"""

import gzip
import heapq
import json
import math
import os
import re

import requests
from shapely.geometry import LineString, Point, Polygon

_BASE = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/ArcGIS/rest/services/{}/FeatureServer/0/query"
_HEADERS = {"User-Agent": "Rho/1.0 student-pilot-copilot"}
_BUNDLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taxi_ksrq.json")

FEATURED = ["KSRQ", "KSPG", "KPIE", "KTPA", "KLAL", "KVRB", "KFXE", "KMCO", "KMIA", "KBOS", "KATL", "KLAX", "KJFK", "KDEN", "KORD"]


def _query(layer, **params):
    r = requests.get(_BASE.format(layer), params={"outSR": 4326, "f": "json", **params}, headers=_HEADERS, timeout=20)
    r.raise_for_status()
    d = r.json()
    if "features" not in d:
        raise ValueError(f"{layer}: unexpected answer")
    return d["features"]


_names = {}


def airport_names():
    """{'KTPA': 'Tampa International, FL', ...} for the lower 48, from the FAA's frequency file."""
    if not _names:
        try:
            with gzip.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "airport_names.json.gz"), "rt") as fh:
                _names.update(json.load(fh))
        except Exception as e:
            print(f"[Rho] Airport names: {e!r}")
    return _names


def label(icao):
    n = airport_names().get(icao)
    return f"{icao}: {n}" if n else icao


def airports():
    rows = _query("AM_Taxiway", where="ICAO_ID LIKE 'K%'", outFields="ICAO_ID", returnDistinctValues="true", returnGeometry="false")
    return sorted({f["attributes"]["ICAO_ID"].strip() for f in rows})


def bundled():
    with open(_BUNDLED) as fh:
        return json.load(fh)


def load(icao):
    icao = icao.upper().strip()
    if not re.match(r"^[A-Z0-9]{3,4}$", icao):
        raise ValueError("bad airport code")
    where = f"ICAO_ID='{icao}'"
    shape = {"where": where, "returnGeometry": "true", "maxAllowableOffset": 0.00001, "geometryPrecision": 6}

    def rings(f):
        return [ring for ring in (f.get("geometry") or {}).get("rings", [])[:1] if len(ring) > 3]

    twy = [[(f["attributes"]["DESIGNATOR"] or "UNK").strip(), ring] for f in _query("AM_Taxiway", outFields="DESIGNATOR,TWY_OPER", **shape)
           if f["attributes"].get("TWY_OPER") != "7" for ring in rings(f)]
    rwy = [[f["attributes"]["RWY_ID"].strip(), ring] for f in _query("AM_Runway", outFields="RWY_ID,RWY_OPER", **shape)
           if f["attributes"].get("RWY_ID") and str(f["attributes"].get("RWY_OPER")) not in ("1", "3", "4", "7") for ring in rings(f)]
    if not twy or not rwy:
        raise ValueError(f"no taxi map for {icao}")
    try:
        hot = [[f"HS {f['attributes']['HOT_ID']}", f["attributes"]["CS_TEXT"] or ""] for f in
               _query("AM_Hotspot", where=where, outFields="HOT_ID,CS_TEXT", returnGeometry="false")]
    except Exception:
        hot = None                       # couldn't check, which is not the same as none
    return {"icao": icao, "name": icao, "taxiways": twy, "runways": rwy, "hot": hot}


# ── Geometry helpers ──────────────────────────────────────────────────────────

def _hdg(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360


def turn(frm, to):
    """Signed turn in degrees, right positive."""
    return (to - frm + 180) % 360 - 180


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _midline(poly, a, b, depth=4):
    """A path from a to b along the middle of the pavement. Straight unless the pavement bends."""
    d = _dist(a, b)
    if d < 40 or depth == 0:
        return [a, b]
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ux, uy = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    cut = poly.intersection(LineString([(m[0] - ux * 200, m[1] - uy * 200), (m[0] + ux * 200, m[1] + uy * 200)]))
    parts = [g for g in getattr(cut, "geoms", [cut]) if g.geom_type == "LineString" and g.length > 6]
    if not parts:
        return [a, b]
    c = min(parts, key=lambda g: g.distance(Point(m)))
    mid = c.interpolate(0.5, normalized=True).coords[0]
    if c.length > 60 or _dist(mid, m) < 3.5:       # an open area, or already in the middle
        return [a, b]
    return _midline(poly, a, mid, depth - 1)[:-1] + _midline(poly, mid, b, depth - 1)


def smooth(pts, step=3.0, reach=11.0, slack=3.0):
    """Straighten small wobbles, then round the corners evenly. The ends stay put."""
    pts = [p for i, p in enumerate(pts) if i == 0 or _dist(p, pts[i - 1]) > 0.5]
    if len(pts) < 2:
        return pts
    line = LineString(pts).simplify(slack)
    if line.length < 6:
        return [line.coords[0], line.coords[-1]]
    n = max(2, round(line.length / 1.5))
    d = line.length / n
    raw = [line.interpolate(i * d).coords[0] for i in range(n + 1)]
    w = max(1, round(reach / d))
    for _ in range(3):                              # three moving averages are close to a bell curve
        pre_x, pre_y = [0.0], [0.0]
        for x, y in raw:
            pre_x.append(pre_x[-1] + x)
            pre_y.append(pre_y[-1] + y)
        out = []
        for i in range(n + 1):
            k = min(w, i, n - i)
            c = 2 * k + 1
            out.append(((pre_x[i + k + 1] - pre_x[i - k]) / c, (pre_y[i + k + 1] - pre_y[i - k]) / c))
        raw = out
    keep = max(1, round(step / d))
    return raw[:-1:keep] + [raw[-1]]


class Piece:
    def __init__(self, i, name, poly):
        self.i, self.poly = i, poly
        self.names = [n for n in name.split("_") if n and n != "UNK"]
        self.ramp = "UNK" in name.split("_")
        self.links = {}                  # other piece index -> crossing point
        self.rwy = {}                    # runway index -> point where it meets the runway


class Field:
    TOUCH = 3.0

    def __init__(self, raw):
        pts = [p for _, ring in raw["runways"] for p in ring]
        self.lon0, self.lat0 = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        kx, ky = 111320 * math.cos(math.radians(self.lat0)), 110950
        self.xy = lambda ring: [((p[0] - self.lon0) * kx, (p[1] - self.lat0) * ky) for p in ring]
        self.icao, self.name, self.hot = raw["icao"], raw["name"], raw["hot"]
        self.runways = self._runways(raw["runways"])
        self.pieces = []
        for name, ring in raw["taxiways"]:
            poly = Polygon(self.xy(ring)).buffer(0)
            if poly.geom_type == "MultiPolygon":
                poly = max(poly.geoms, key=lambda g: g.area)
            p = Piece(len(self.pieces), name, poly)
            if p.names and poly.area > 20:
                self.pieces.append(p)
        self._connect()
        self.ends = {e["id"]: self._end_piece(e) for r in self.runways for e in r["ends"]}
        self.ends = {k: v for k, v in self.ends.items() if v}
        ramps = [p.i for p in self.pieces if p.ramp and p.links]
        if not ramps:                    # no marked ramp: use dead ends that aren't runway exits
            ramps = [p.i for p in self.pieces if len(p.links) == 1 and not p.rwy]
        self.starts = ramps

    def _runways(self, rows):
        groups = {}
        for rid, ring in rows:
            groups.setdefault(rid, []).append(Polygon(self.xy(ring)).buffer(0))
        out = []
        for rid, polys in groups.items():
            poly = max(polys, key=lambda g: g.area)
            ids = [e.strip() for e in rid.split("/")]
            if len(ids) != 2 or not all(re.match(r"^\d{1,2}[LCR]?$", e) for e in ids):
                continue
            box = list(poly.minimum_rotated_rectangle.exterior.coords)[:4]
            sides = sorted(((box[i], box[(i + 1) % 4]) for i in range(4)), key=lambda s: _dist(*s))
            mids = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in sides[:2]]
            h = _hdg(mids[0], mids[1])
            if abs(turn(h, int(re.match(r"\d+", ids[0])[0]) * 10)) > 90:
                mids.reverse()
            out.append({"id": rid, "poly": poly, "a": mids[0], "b": mids[1], "line": LineString(mids), "width": _dist(*sides[0]),
                        "ends": [{"id": ids[0], "at": mids[0], "hdg": _hdg(mids[0], mids[1]), "rwy": len(out)},
                                 {"id": ids[1], "at": mids[1], "hdg": _hdg(mids[1], mids[0]), "rwy": len(out)}]})
        return out

    def _connect(self):
        ps, t = self.pieces, self.TOUCH
        fat = [p.poly.buffer(t) for p in ps]
        for i, p in enumerate(ps):
            for q in ps[i + 1:]:
                if p.poly.distance(q.poly) > t:
                    continue
                both = fat[i].intersection(fat[q.i])
                if both.is_empty:
                    continue
                area = max(getattr(both, "geoms", [both]), key=lambda g: g.area)
                if area.area > t * 2 * 7:          # a real shared edge, not a corner
                    c = (area.centroid.x, area.centroid.y)
                    p.links[q.i] = q.links[p.i] = c
            for k, r in enumerate(self.runways):
                if p.poly.distance(r["poly"]) <= t:
                    both = fat[i].intersection(r["poly"].buffer(t))
                    if both.area > t * 2 * 9:
                        p.rwy[k] = (both.centroid.x, both.centroid.y)
        # The same taxiway on both sides of a runway: a place to cross
        self.cross = {}
        for k, r in enumerate(self.runways):
            on = [p for p in ps if k in p.rwy]
            for i, p in enumerate(on):
                for q in on[i + 1:]:
                    a, b = p.rwy[k], q.rwy[k]
                    if set(p.names) & set(q.names) and LineString([a, b]).crosses(r["line"]) and _dist(a, b) < r["width"] + 90:
                        self.cross.setdefault(p.i, {})[q.i] = (k, a, b)
                        self.cross.setdefault(q.i, {})[p.i] = (k, b, a)

    def _end_piece(self, end):
        """Taxiway pieces that meet the runway at (or closest to) this end."""
        near = sorted((_dist(p.rwy[end["rwy"]], end["at"]), p.i) for p in self.pieces if end["rwy"] in p.rwy)
        return [i for d, i in near if d < min(150, near[0][0] + 45)] if near else []

    def route(self, start, end_id):
        """
        Best taxi route from a piece to a runway end, or None.
        [{"piece", "in", "out", "cross": runway index or None (crossed after this piece)}]
        """
        goal = self.ends.get(end_id)
        k = next(e["rwy"] for r in self.runways for e in r["ends"] if e["id"] == end_id)
        if not goal:
            return None
        c = self.pieces[start].poly.representative_point()
        first = (c.x, c.y)
        heap, seen, n = [(0.0, 0, start, None, first, None, ())], set(), 0
        while heap:
            cost, _, i, prev, at, hdg, path = heapq.heappop(heap)
            if (i, prev) in seen:
                continue
            seen.add((i, prev))
            p = self.pieces[i]
            if i in goal:
                return list(path) + [{"piece": i, "in": at, "out": p.rwy[k], "cross": None}]
            steps = [(j, pt, pt, None) for j, pt in p.links.items()] + [(j, a, b, kk) for j, (kk, a, b) in self.cross.get(i, {}).items()]
            for j, out, into, kk in steps:
                if j == prev or _dist(at, out) < 0.5:
                    continue
                h = _hdg(at, out)
                bend = abs(turn(hdg, h)) if hdg is not None else 0
                q = self.pieces[j]
                extra = (400 if bend > 115 else bend * 0.6) + (150 if kk is not None else 0) + (0 if set(p.names) & set(q.names) else 60)
                n += 1
                step = {"piece": i, "in": at, "out": out, "cross": kk}
                heapq.heappush(heap, (cost + _dist(at, out) + _dist(out, into) + extra, n, j, i, into, h, path + (step,)))
        return None
