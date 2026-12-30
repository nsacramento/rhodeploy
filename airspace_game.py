"""
Rho — Airspace: fly a side view of real airspace, then answer the checkride question
"from 18,000 ft to the ground, name each airspace and what it needs".

slice_airspace() cuts the FAA's airspace shapes along a straight track through an airport, so
every shelf has its real floor, ceiling and position. RULES is the one place the requirements
are written (14 CFR 91.126 to 91.135, 91.155, 91.215, 91.225, 61.95).
"""

import json
import math
import os
import random
import re

import requests
import streamlit as st
from shapely.geometry import LineString, Point, Polygon

from rho.modules import taxi_map
from rho.modules.airport import get_airport
from rho.modules.airspace_game_js import CSS, JS
from rho.modules.metar_game_js import CSS as QUIZ_CSS

_URL = "https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/Class_Airspace/FeatureServer/0/query"
_BUNDLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "airspace_ktpa.json")
FEATURED = ["KTPA", "KSRQ", "KSPG", "KMCO", "KMIA", "KATL", "KCLT", "KBOS", "KJFK", "KDCA", "KORD", "KDFW", "KDEN", "KPHX", "KLAS", "KLAX", "KSFO", "KSEA"]
HALF_NM = 30
REACH_NM = 26          # how far from the airport a checkride spot can be
TOP = 19500

_152 = "500 ft below, 1,000 ft above, 2,000 ft to the side"
_HIGH = "1,000 ft below, 1,000 ft above, 1 statute mile to the side"
# key: name, how to enter, why, day weather, night weather, equipment, cloud box in feet [below, above, side]
RULES = {
    "A": {"name": "Class A", "enter": "An IFR flight plan and clearance, flown by an instrument-rated pilot", "why": "Class A runs from 18,000 ft MSL to FL600. VFR isn't allowed, so stay below 18,000.",
          "day": "None: VFR isn't allowed here", "night": "None: VFR isn't allowed here", "gear": "Two-way radio, transponder with altitude (Mode C) and ADS-B Out. Altimeter set to 29.92", "box": [0, 0, 0], "boxn": [0, 0, 0]},
    "B": {"name": "Class B", "enter": "A clearance: you must hear \u201ccleared into the Class Bravo\u201d", "why": "Being answered with your call sign is not enough here. A student also needs training and an endorsement for that airspace (61.95).",
          "day": "3 miles, clear of clouds", "night": "3 miles, clear of clouds", "gear": "Two-way radio, Mode C and ADS-B Out (also within 30 NM of the main airport, up to 10,000 ft)", "box": [0, 0, 0], "boxn": [0, 0, 0]},
    "C": {"name": "Class C", "enter": "Two-way radio contact: approach answers with your call sign", "why": "No clearance is needed. \u201cSkyhawk 123, stand by\u201d counts as contact. \u201cAircraft calling, stand by\u201d does not.",
          "day": f"3 miles; {_152}", "night": f"3 miles; {_152}", "gear": "Two-way radio, Mode C and ADS-B Out, inside it and above it", "box": [500, 1000, 2000], "boxn": [500, 1000, 2000]},
    "D": {"name": "Class D", "enter": "Two-way radio contact: the tower answers with your call sign", "why": "Same rule as Class C, but you talk to the tower. When the tower closes, Class D becomes E or G.",
          "day": f"3 miles; {_152}", "night": f"3 miles; {_152}", "gear": "Two-way radio. No transponder needed for Class D itself", "box": [500, 1000, 2000], "boxn": [500, 1000, 2000]},
    "E": {"name": "Class E", "enter": "Nothing for VFR: no clearance and no radio call", "why": "Class E is controlled airspace, but the control is for IFR traffic. VFR pilots only need the weather.",
          "day": f"3 miles; {_152}", "night": f"3 miles; {_152}", "gear": "None below 10,000 ft MSL, unless you're within 30 NM of a Class B airport or above Class C", "box": [500, 1000, 2000], "boxn": [500, 1000, 2000]},
    "EH": {"name": "Class E, 10,000 ft and up", "enter": "Nothing for VFR: no clearance and no radio call", "why": "Entry is the same as lower Class E. What changes is the weather, because traffic up here is allowed to fly faster than 250 knots.",
           "day": f"5 miles; {_HIGH}", "night": f"5 miles; {_HIGH}", "gear": "Mode C and ADS-B Out", "box": [1000, 1000, 5280], "boxn": [1000, 1000, 5280]},
    "G": {"name": "Class G", "enter": "Nothing: it's uncontrolled", "why": "No clearance or radio is required, and air traffic control doesn't separate anyone here.",
          "day": "1 mile, clear of clouds", "night": f"3 miles; {_152}", "gear": "None", "box": [0, 0, 0], "boxn": [500, 1000, 2000]},
    "GH": {"name": "Class G, above 1,200 ft AGL", "enter": "Nothing: it's uncontrolled", "why": "Higher Class G needs more room from clouds than Class G near the ground.",
           "day": f"1 mile; {_152}", "night": f"3 miles; {_152}", "gear": "None below 10,000 ft MSL", "box": [500, 1000, 2000], "boxn": [500, 1000, 2000]},
}
_RANK = "GEDCBA"


# ── Real airspace, cut along a line ───────────────────────────────────────────

def fetch(lat, lon):
    """Raw airspace shapes around a point: [[class, name, floor, floor code, top, rings]]"""
    d = (REACH_NM + 18) / 60
    k = max(0.3, math.cos(math.radians(lat)))
    r = requests.get(_URL, params={"where": "CLASS IN ('B','C','D','E')", "geometry": f"{lon - d / k},{lat - d},{lon + d / k},{lat + d}", "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326,
                                   "outFields": "NAME,CLASS,LOWER_VAL,LOWER_CODE,UPPER_VAL", "returnGeometry": "true", "maxAllowableOffset": 0.002, "geometryPrecision": 4, "f": "json"},
                     headers={"User-Agent": "Rho/1.0 student-pilot-copilot"}, timeout=20)
    r.raise_for_status()
    rows = [[f["attributes"]["CLASS"], f["attributes"]["NAME"] or "", f["attributes"]["LOWER_VAL"], f["attributes"]["LOWER_CODE"], f["attributes"]["UPPER_VAL"], f["geometry"]["rings"]]
            for f in r.json()["features"] if f.get("geometry")]
    if not rows:
        raise ValueError("no airspace found")
    return rows


def bundled():
    with open(_BUNDLED) as fh:
        return json.load(fh)


def _plain(name):
    n = re.sub(r"\bCLASS [B-E]\d?\b", "", name.upper())
    n = re.sub(r"\b(INTL|INTERNATIONAL|AIRPORT|MUNI|MUNICIPAL|RGNL|REGIONAL)\b", "", n)
    n = re.sub(r"\s+", " ", re.sub(r"[,(].*", "", n)).strip().title()
    return re.sub(r"\b(Afb|Nas|Aaf|Arb)\b", lambda m: m[0].upper(), n)


def _shape(rings, lat, lon):
    k = math.cos(math.radians(lat)) * 60
    g = None
    for ring in rings:                       # holes and separate parts both work out with "either, not both"
        p = Polygon([((x - lon) * k, (y - lat) * 60) for x, y in ring]).buffer(0) if len(ring) > 3 else None
        if p is not None and not p.is_empty:
            g = p if g is None else g.symmetric_difference(p)
    return g


def _shapes(rows, lat, lon, elev):
    """[(class, name, floor, ceiling, shape)] in NM around a point, heights in ft MSL."""
    ground = max(0, int(elev or 0))
    out = []
    for cls, name, lo, code, hi, rings in rows:
        g = _shape(rings, lat, lon)
        if g is None or g.is_empty:
            continue
        lo = float(lo or 0)
        lo = ground if lo <= 0 else ground + lo if str(code).upper() in ("SFC", "AGL") else lo
        hi = 18000 if hi is None or hi <= 0 else min(18000, float(hi))
        if hi > lo:
            out.append((cls, _plain(name), int(lo), int(hi), g))
    return out


def _column(here, ground):
    """Layers from the ground up at one place. here: [(class, name, floor, ceiling)] of every shape over it."""
    floor = min([sp[2] for sp in here if sp[0] == "E"], default=ground + 1200)
    here = [sp for sp in here if sp[0] != "E"]
    cuts = sorted({ground, 10000, 18000, TOP, max(ground, floor), ground + 1200} | {h for sp in here for h in sp[2:4]})
    col = []
    for lo, hi in zip(cuts, cuts[1:]):
        mid = (lo + hi) / 2
        top = max([sp for sp in here if sp[2] <= mid < sp[3]], key=lambda sp: _RANK.index(sp[0]), default=None)
        cls, name = ("A", "") if mid >= 18000 else (top[0], top[1]) if top else ("E", "") if mid >= floor else ("G", "")
        key = "EH" if cls == "E" and mid >= 10000 else "GH" if cls == "G" and mid > ground + 1200 else cls
        if col and (col[-1]["key"], col[-1]["name"]) == (key, name):
            col[-1]["hi"] = hi
        else:
            col.append({"cls": cls, "key": key, "lo": lo, "hi": hi, "name": name})
    return col


def slice_airspace(rows, lat, lon, elev, track=None, half=HALF_NM):
    """
    Cut along a track through (lat, lon). Without a track, picks the one that crosses the most.
    {"track", "cells": [{"x0", "x1", "col": [{"cls", "key", "lo", "hi", "name"}] ground up}]}   (x in NM, heights in ft MSL)
    """
    ground = max(0, int(elev or 0))
    shapes = _shapes(rows, lat, lon, elev)

    def cut(deg):
        s, c = math.sin(math.radians(deg)), math.cos(math.radians(deg))
        line = LineString([(-half * s, -half * c), (half * s, half * c)])
        spans = []
        for cls, name, lo, hi, g in shapes:
            part = g.intersection(line)
            for seg in getattr(part, "geoms", [part]):
                if seg.geom_type == "LineString" and seg.length > 0.4:
                    x = sorted(p[0] * s + p[1] * c for p in seg.coords)
                    spans.append((round(x[0], 1), round(x[-1], 1), cls, name, lo, hi))
        return spans

    options = [track] if track is not None else list(range(0, 180, 15))
    best = max(options, key=lambda d: (len({x[2] for x in cut(d)}), len({x[2:4] for x in cut(d) if x[2] != "E"}), len(cut(d))))
    spans = cut(best)
    xs = sorted({-half, half} | {x for sp in spans for x in sp[:2]})
    keep = [xs[0]]
    for x in xs[1:]:                         # slivers under 0.3 NM are map noise
        if x - keep[-1] >= 0.3:
            keep.append(x)
    keep[-1] = half
    cells = []
    for x0, x1 in zip(keep, keep[1:]):
        m = (x0 + x1) / 2
        col = _column([sp[2:] for sp in spans if sp[0] <= m <= sp[1]], ground)
        if cells and cells[-1]["col"] == col:
            cells[-1]["x1"] = x1
        else:
            cells.append({"x0": x0, "x1": x1, "col": col})
    return {"track": best, "cells": cells}


# ── A spot on the chart ───────────────────────────────────────────────────────

def spot_column(shapes, x, y, ground):
    p = Point(x, y)
    return _column([sp[:4] for sp in shapes if sp[4].covers(p)], ground)


def random_spot(shapes, ground, rng):
    """
    Anywhere within reach, not only over airports. Every kind of layer stack is equally likely,
    so simple spots (just E and G) come up as often as the middle of a Class B.
    """
    kinds = {}
    for _ in range(140):
        d, a = REACH_NM * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
        x, y = d * math.sin(a), d * math.cos(a)
        edge = min((sp[4].boundary.distance(Point(x, y)) for sp in shapes if sp[0] != "E" or sp[2] <= ground + 700), default=9)
        if edge > 1.2:                        # not so close to a line that it's hard to tell
            kinds.setdefault(tuple(l["key"] for l in spot_column(shapes, x, y, ground)), []).append((x, y))
    return rng.choice(kinds[rng.choice(sorted(kinds))]) if kinds else (0.0, 0.0)


_WINDS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


def chart_lines(shapes, ground):
    """The same lines a sectional draws, for the plain view: [kind, label, label spot, outlines]"""
    out = []
    for cls, name, lo, hi, g in shapes:
        kind = cls if cls != "E" else "E0" if lo <= ground else "E7" if lo == ground + 700 else None
        if kind is None:
            continue
        f = "SFC" if lo <= ground else f"{lo / 100:g}"
        label = {"B": f"{hi / 100:g}/{f}", "C": f"{hi / 100:g}/{f}", "D": f"[{hi / 100:g}]"}.get(kind, "")
        g = g.simplify(0.08)
        parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 0.3]
        if parts:
            c = max(parts, key=lambda p: p.area).representative_point()
            out.append([kind, label, [round(c.x, 1), round(c.y, 1)], [[[round(x, 2), round(y, 2)] for x, y in ring.coords] for p in parts for ring in (p.exterior, *p.interiors)]])
    return out


# ── The checkride drill ───────────────────────────────────────────────────────

def _alt(ft, ground, name=True):
    if ft <= ground:
        return "the ground"
    if ft in (ground + 700, ground + 1200):
        return f"{ft - ground:,} ft AGL"
    return f"{ft:,} ft MSL"


def _opts(rng, right, wrong):
    o = [right] + [w for i, w in enumerate(wrong) if w != right and w not in wrong[:i]][:3]
    rng.shuffle(o)
    return {"options": o, "answer": o.index(right)}


def enter_question(rng, key):
    r = RULES[key]
    return {**_opts(rng, r["enter"], rng.sample([RULES[k]["enter"] for k in "ABCD" if k != key] + ["Nothing for VFR: no clearance and no radio call"] * (key[0] not in "EG"), 3)),
            "explain": r["why"] + " Equipment: " + r["gear"].rstrip(".") + "."}


def weather_question(rng, key, night=False):
    r, when = RULES[key], "night" if night else "day"
    pool = list(dict.fromkeys(["3 miles, clear of clouds", f"3 miles; {_152}", f"5 miles; {_HIGH}", "1 mile, clear of clouds", f"1 mile; {_152}"]))
    rng.shuffle(pool)
    tip = {"B": "Controllers separate everyone in Class B, so you only need to stay out of clouds.", "EH": "Remember 5 miles and 1-1-1: a thousand, a thousand, and a mile.",
           "G": "By day near the ground it's the least of any airspace. At night it goes up to 3 miles and 5-1-2." if not night else "Night rule. One exception: in the pattern within half a mile of the runway, 1 mile and clear of clouds.",
           "A": "Everyone in Class A is on an IFR clearance."}.get(key, "Remember 3-152: 3 miles, 1,000 above, 500 below, 2,000 to the side.")
    return {**_opts(rng, r[when], pool), "explain": tip}


def build_drill(col, where, ground, night, rng):
    """One spot, from 18,000 ft to the ground: a question for each layer, then the full answer."""
    layers = list(reversed(col))
    qs = []
    for i, l in enumerate(layers):
        r = RULES[l["key"]]
        base = r["name"].split(",")[0]
        if l["key"] == "A":
            right, wrong = "Class A, from 18,000 ft MSL up", ["Class A, from 10,000 ft MSL up", "Class E, up to FL600", "Class B, from 18,000 ft MSL up"]
        else:
            top = "18,000 ft MSL" if l["hi"] == 18000 else _alt(l["hi"], ground)
            right = f"{base}, {top} down to {_alt(l['lo'], ground)}"
            others = [k for k in "BCDEG" if k != l["cls"]]
            rng.shuffle(others)
            lower = [ll for ll in layers[i + 1:]] or [None]
            wrong = [f"Class {others[0]}, {top} down to {_alt(l['lo'], ground)}", f"Class {others[1]}, {top} down to {_alt(l['lo'], ground)}",
                     f"{base}, {top} down to {_alt(lower[0]['lo'], ground)}" if lower[0] and l["lo"] > ground else f"Class {others[2]}, {top} down to the ground"]
        lo_, hi_ = "SFC" if l["lo"] <= ground else f"{l['lo'] / 100:g}", f"{l['hi'] / 100:g}"
        why = {"A": "Class A isn't drawn on the chart. It covers the whole country from 18,000 ft MSL.",
               "EH": "It isn't labeled on the chart. Class E is what's left between everything else and 18,000 ft. Say this part separately, because the weather rules change at 10,000 ft.",
               "E": ("No label, so it's Class E, down to where the next airspace starts." if l["lo"] > ground + 1200 else "Inside the soft magenta shading, Class E starts at 700 ft above the ground." if l["lo"] == ground + 700
                     else "Outside the magenta shading, Class E usually starts at 1,200 ft above the ground." if l["lo"] == ground + 1200 else "Here Class E sits just above the next airspace down." if l["lo"] > ground else "A dashed magenta line means Class E goes all the way to the ground."),
               "G": "What's left at the bottom is Class G. Inside the soft magenta shading it stops at 700 ft above the ground. Outside it, usually 1,200 ft.",
               "GH": "Class G reaches higher here than usual.",
               "B": f"Solid blue lines. The label is ceiling over floor, in hundreds of feet: look for {hi_} over {lo_}.",
               "C": f"Solid magenta lines. The label is ceiling over floor, in hundreds of feet: look for {hi_} over {lo_}. A T for the ceiling means it goes up to the Class B above.",
               "D": "A dashed blue line. The number in the small dashed box is the ceiling in hundreds of feet. A minus sign means up to, but not including, that height."}[l["key"]]
        qs.append({"layer": i, "q": "You're at 18,000 ft. Which airspace are you in?" if i == 0 else "Going down. What's the next airspace?", **_opts(rng, right, wrong), "explain": why})
        if l["key"] not in ("GH",):
            qs.append({"layer": i, "q": f"What do you need to enter {r['name']}?", **enter_question(rng, l["key"])})
        if l["key"] != "A":
            qs.append({"layer": i, "q": f"VFR weather in {r['name']}, by {'night' if night else 'day'}?", **weather_question(rng, l["key"], night)})
    return {"x": 0, "where": where, "layers": [{**l, "title": RULES[l["key"]]["name"], "range": "18,000 ft MSL and up" if l["cls"] == "A" else f"{_alt(l['hi'], ground)} to {_alt(l['lo'], ground)}",
            "enter": RULES[l["key"]]["enter"], "wx": RULES[l["key"]]["night" if night else "day"], "gear": RULES[l["key"]]["gear"]} for l in layers], "qs": qs}


# ── The page ──────────────────────────────────────────────────────────────────

@st.cache_data(ttl=24 * 3600, max_entries=60, show_spinner=False)
def _area(icao):
    """Raw airspace around an airport: {name, lat, lon, elev, rows}"""
    a = get_airport(icao)
    return {"name": (a["name"] or icao).title(), "lat": a["lat"], "lon": a["lon"], "elev": a["elevation_ft"] or 0, "rows": fetch(a["lat"], a["lon"])}


@st.cache_data(max_entries=60, show_spinner=False)
def _slice(icao, _b):
    return {"name": _b["name"], "elev": _b["elev"], **slice_airspace(_b["rows"], _b["lat"], _b["lon"], _b["elev"])}


@st.cache_resource(max_entries=20, show_spinner=False)
def _shapes_for(icao, _b):
    return _shapes(_b["rows"], _b["lat"], _b["lon"], _b["elev"])


@st.cache_resource
def _component():
    return st.components.v2.component("rho_airspace_game", css=QUIZ_CSS + CSS, js=JS)


def _base(icao, name, ground, mode, night, seed, rng):
    return {"id": f"{icao}{mode}{night}{seed}", "mode": mode, "icao": icao, "name": name, "ground": ground, "night": night, "seed": rng.randrange(10**6), "half": HALF_NM,
            "rules": {k: {"name": r["name"], "box": r["boxn" if night else "box"], "enter": enter_question(rng, k), "wx": weather_question(rng, k, night)} for k, r in RULES.items()}}


def payload(sl, icao, mode, night, seed):
    rng = random.Random(f"{seed}{icao}{mode}{night}")
    return {**_base(icao, sl["name"], max(0, int(sl["elev"])), "fly", night, seed, rng), "track": sl["track"], "cells": sl["cells"]}


def drill_payload(b, shapes, icao, night, seed, spot=None):
    """spot: (lat, lon) the pilot tapped on the chart, or None for a random one."""
    rng = random.Random(f"{seed}{icao}{night}{spot}")
    ground, k = max(0, int(b["elev"])), math.cos(math.radians(b["lat"])) * 60
    x, y = ((spot[1] - b["lon"]) * k, (spot[0] - b["lat"]) * 60) if spot else random_spot(shapes, ground, rng)
    lat, lon = b["lat"] + y / 60, b["lon"] + x / k
    d = math.hypot(x, y)
    where = f"right over {icao}" if d < 1 else f"{d:.0f} NM {_WINDS[int((math.degrees(math.atan2(x, y)) % 360 + 22.5) / 45) % 8]} of {icao}"
    out = _base(icao, b["name"], ground, "drill", night, f"{seed}{spot}", rng)
    out.update(half=14, cells=slice_airspace(b["rows"], lat, lon, b["elev"], half=14)["cells"], drill=build_drill(spot_column(shapes, x, y, ground), where, ground, night, rng),
               chart={"lat": b["lat"], "lon": b["lon"], "spot": [round(lat, 5), round(lon, 5)], "reach": REACH_NM, "lines": chart_lines(shapes, ground)},
               cheat=[[r["name"], r["enter"], r["night" if night else "day"], r["gear"]] for key, r in RULES.items() if key != "GH"])
    return out


def show_airspace_game():
    ss = st.session_state
    mode = st.segmented_control("Mode", ["Fly it", "Checkride question"], default="Fly it", key="ag_mode", label_visibility="collapsed") or "Fly it"
    names = taxi_map.airport_names()
    c1, c2, c3 = st.columns([2, 1, 1], vertical_alignment="bottom")
    icao = c1.selectbox("Airport" if mode == "Fly it" else "Chart around", FEATURED + [c for c in names if c not in FEATURED], format_func=taxi_map.label, key="ag_apt", help="Type a name or a code to search")
    night = (c2.segmented_control("Time", ["Day", "Night"], default="Day", key="ag_time") or "Day") == "Night"
    if c3.button("New flight" if mode == "Fly it" else "Random spot", key="ag_new", type="primary", use_container_width=True) or "ag_seed" not in ss:
        ss.ag_seed = random.randrange(10**6)
        ss.ag_spot = None
    try:
        with st.spinner("Loading the FAA's airspace..."):
            b = _area(icao)
    except Exception as e:
        print(f"[Rho] Airspace {icao}: {e!r}")
        st.info(f"Rho couldn't load the airspace around {taxi_map.label(icao)}, so here is Tampa from its saved copy.")
        icao, b = "KTPA", bundled()
    if mode == "Fly it":
        _component()(data=payload(_slice(icao, b), icao, "fly", night, ss.ag_seed), key="airspace_game")
        st.caption(f"A real slice of the FAA's airspace, 30 NM each side of {icao}. Distances are to scale, except beside clouds, where they're drawn 2.5 times wider so you can see them. "
                   "Heights are stretched near the ground, and the ground is drawn flat at the airport's elevation. Hours, TFRs and special use airspace aren't shown.")
        return
    shapes = _shapes_for(icao, b)
    spot = ss.get("ag_spot")
    spot = spot[1:] if spot and spot[0] == icao else None

    def picked():
        p = (ss.get("airspace_drill") or {}).get("spot")
        if p:
            ss.ag_spot = (icao, float(p["lat"]), float(p["lon"]))

    _component()(data=drill_payload(b, shapes, icao, night, ss.ag_seed, spot), key="airspace_drill", on_spot_change=picked)
    st.caption("The chart is the FAA's sectional, straight from its server. It can be one edition behind, and the answers come from the FAA's current airspace data. "
               "The ground is taken as the airport's elevation. Special use airspace and TFRs aren't asked about. Not for navigation.")
