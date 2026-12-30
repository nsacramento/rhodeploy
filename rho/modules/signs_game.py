"""
Rho — Airport Signs: taxi a real airport from the cockpit, one decision at a time.

The pavement, taxiway names and runways are the FAA's. The signs and hold lines are placed by
Rho following the FAA's rules for signs, because their exact positions aren't published.
"""

import math
import random

import streamlit as st
from shapely.geometry import LineString, Point

from rho.modules import taxi_map
from rho.modules.comms import get_comms
from rho.modules.metar_game_js import CSS as QUIZ_CSS
from rho.modules.signs_game_js import CSS, JS
from rho.modules.taxi_map import _dist, _hdg, _midline, smooth, turn

_ICAO = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "Alpha Bravo Charlie Delta Echo Foxtrot Golf Hotel India Juliett Kilo Lima Mike November Oscar Papa "
                 "Quebec Romeo Sierra Tango Uniform Victor Whiskey X-ray Yankee Zulu".split()))
_NUM = dict(zip("0123456789", "zero one two three four five six seven eight niner".split()))
_SIDE = {"L": "left", "C": "center", "R": "right"}


def say_taxiway(n):
    return " ".join(_ICAO.get(c) or _NUM.get(c) or c for c in n.upper())


def say_runway(r):
    r = r.lstrip("0")
    return " ".join(_NUM.get(c) or _SIDE.get(c) or c for c in r)


def _short(r):
    return r.lstrip("0")                    # US signs and speech drop the leading zero


def _lead(piece, gate, neighbor):
    """Heading of the painted line as it enters this piece through a gate."""
    if neighbor is not None:
        far = [q for q in list(neighbor.links.values()) + list(neighbor.rwy.values()) if _dist(q, gate) > 12]
        if len(far) == 1 or (far and len(neighbor.links) == 2):
            return _hdg(min(far, key=lambda q: _dist(q, gate)), gate)
    c = piece.poly.representative_point()
    return _hdg(gate, (c.x, c.y))


def _curve(a, ha, b, hb):
    """A smooth curve from a to b that starts along ha and ends against hb."""
    k = _dist(a, b) * 0.4
    p1 = (a[0] + math.sin(math.radians(ha)) * k, a[1] + math.cos(math.radians(ha)) * k)
    p2 = (b[0] + math.sin(math.radians(hb)) * k, b[1] + math.cos(math.radians(hb)) * k)
    n = max(4, int(_dist(a, b) / 5))
    out = []
    for i in range(n + 1):
        t = i / n
        c = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3)
        out.append(tuple(sum(w * q[j] for w, q in zip(c, (a, p1, p2, b))) for j in (0, 1)))
    return out


def _paint(field, piece, a, b):
    """The painted centerline between two gates of a piece: straight or bending with a taxiway, curved across a junction."""
    def owner(g):
        return next((field.pieces[j] for j, pt in piece.links.items() if pt == g), None)
    if len(piece.links) + len(piece.rwy) <= 2:
        return smooth(_midline(piece.poly, a, b), step=9)
    if a not in piece.links.values() and a not in piece.rwy.values():      # starting on the ramp
        return smooth([a, b], step=9)
    return _curve(a, _lead(piece, a, owner(a)), b, _lead(piece, b, owner(b)))


def _names(field, route):
    """The taxiway name you're on for each step of the route."""
    ps, out = [field.pieces[s["piece"]] for s in route], []
    for i, p in enumerate(ps):
        if len(p.names) == 1:
            out.append(p.names[0])
            continue
        nxt = set(ps[i + 1].names) if i + 1 < len(ps) else set()
        prv = {out[-1]} if out else set()
        both = [n for n in p.names if n in nxt and n in prv] or [n for n in p.names if n in nxt] or [n for n in p.names if n in prv] or p.names
        out.append(both[0])
    return out


def _via(names):
    out = []
    for n in names:
        if not out or out[-1] != n:
            out.append(n)
    return out


def _hold_point(piece, k, came_from=None):
    """Where the hold line goes on this piece, and the heading toward the runway."""
    rp = piece.rwy[k]
    froms = [came_from] if came_from else sorted(piece.links.values(), key=lambda q: _dist(q, rp))
    if not froms:
        return None
    line = LineString(_midline(piece.poly, froms[0], rp))
    back = min(45.0, max(2.0, line.length - 5))
    at, near = line.interpolate(line.length - back), line.interpolate(min(line.length, line.length - back + 4))
    if at.distance(near) < 0.5:
        return None
    return (at.x, at.y), _hdg((at.x, at.y), (near.x, near.y))


def _ask(rng, q, right, wrong, explain, whys=None):
    opts = [(right, "")]
    for i, w in enumerate(wrong):
        if w not in [o for o, _ in opts]:
            opts.append((w, (whys or {}).get(w, "")))
    opts = opts[:1] + opts[1:4]
    rng.shuffle(opts)
    return {"q": q, "options": [o for o, _ in opts], "whys": [w for _, w in opts], "answer": [o for o, _ in opts].index(right), "explain": explain}


def _word(name, a, straightest=True):
    side = "right" if a > 0 else "left"
    if abs(a) < 28:
        return f"Continue straight on {name}" if straightest else f"Bear {side} onto {name}"
    return f"{'Turn sharp' if abs(a) > 115 else 'Turn'} {side} onto {name}"


def _rwy_sign(field, k, at, hdg):
    """Both numbers, each on the side where that runway end is."""
    a, b = field.runways[k]["ends"]
    left, right = (a, b) if turn(hdg, _hdg(at, a["at"])) < 0 else (b, a)
    return f"{_short(left['id'])}-{_short(right['id'])}"


def build_mission(field, start, end_id, tower=True, ctaf=None, seed=0):
    """Everything the screen needs for one taxi, or None if there's no sensible route."""
    route = field.route(start, end_id)
    if not route or len(route) < 4:
        return None
    rng = random.Random(f"{seed}{start}{end_id}")
    names = _names(field, route)
    via = _via(names)
    goal_k = next(e["rwy"] for r in field.runways for e in r["ends"] if e["id"] == end_id)
    crossings = [s["cross"] for s in route if s["cross"] is not None]

    # ── The path the airplane drives ──────────────────────────────────────────
    pts, marks = [], []                                      # marks: where each piece begins, as an index into pts
    for i, s in enumerate(route):
        p = field.pieces[s["piece"]]
        leg = _paint(field, p, s["in"], s["out"])            # the airplane follows the same lines that are painted
        marks.append(max(0, len(pts) - 1))
        pts += leg[0 if not pts else 1:]
        if s["cross"] is not None:
            pts.append(field.cross[s["piece"]][route[i + 1]["piece"]][2])
    line = LineString(smooth(pts, reach=4.0, slack=0.4))
    n_pts = max(2, round(line.length / 3))
    path = [line.interpolate(i / n_pts, normalized=True).coords[0] for i in range(n_pts + 1)]      # evenly spaced: the screen counts on it
    line = LineString(path)
    raw_at = [0.0]
    for a, b in zip(pts, pts[1:]):
        raw_at.append(raw_at[-1] + _dist(a, b))
    path_at = [0.0]
    for a, b in zip(path, path[1:]):
        path_at.append(path_at[-1] + _dist(a, b))
    scale = path_at[-1] / raw_at[-1]

    def along(pt, i):
        """Distance along the path to a point on piece i. Only looks near that piece, so it can't jump ahead."""
        lo = raw_at[marks[i]] * scale - 30
        hi = (raw_at[marks[i + 1]] if i + 1 < len(marks) else raw_at[-1]) * scale + 30
        near_ = [j for j, d in enumerate(path_at) if lo <= d <= hi] or [len(path) - 1]
        return path_at[min(near_, key=lambda j: _dist(path[j], pt))]

    ground = "Ground" if tower else None
    cs = "Skyhawk one two three"
    end_say = say_runway(end_id)
    route_say = ", ".join(say_taxiway(v) for v in via)
    hold = ""
    if crossings:
        first_x = next(i for i, s in enumerate(route) if s["cross"] is not None)
        hold = f"hold short of runway {say_runway(field.runways[crossings[0]]['ends'][1]['id'])} at {say_taxiway(names[first_x])}"
    if tower:
        radio = {"who": "Ground control", "text": f"{cs}, runway {end_say}, taxi via {route_say}{', ' + hold if hold else ''}."}
        flip = say_runway(next(e["id"] for r in field.runways for e in r["ends"] if e["rwy"] == goal_k and e["id"] != end_id))
        tail = f", {hold}" if hold else ""
        right = f"\u201cRunway {end_say}, taxi via {route_say}{tail}, {cs}.\u201d"
        whys = {f"\u201cRunway {flip}, taxi via {route_say}{tail}, {cs}.\u201d": "That's the other end of the runway. Listen for the runway number first."}
        if hold:
            whys[f"\u201cRunway {end_say}, taxi via {route_say}, {cs}.\u201d"] = "The hold short is missing. Ground must hear you say it, and will ask again until you do."
        if len(via) > 1:
            mixed = ", ".join(say_taxiway(v) for v in [via[1], via[0]] + via[2:])
            whys[f"\u201cRunway {end_say}, taxi via {mixed}{tail}, {cs}.\u201d"] = "Two taxiways are swapped. Write the route down as you hear it."
        whys[f"\u201cRoger, taxi via {route_say}{tail}, {cs}.\u201d"] = "The runway is missing. Always read back the runway you were given."
        first = _ask(rng, "What do you read back?", right, list(whys), "Read back the runway, the route and every hold short, with your call sign. Then check the route on the map before you move.", whys)
    else:
        radio = {"who": "Your plan", "text": f"No control tower here. You plan to taxi to runway {_short(end_id)} via {', '.join(via)}, and say so on the radio."}
        first = _ask(rng, "No tower is working here. Who clears you to taxi?", "Nobody. You look out, give way, and announce what you're doing", ["Ground control", "The nearest approach control", "The FBO at the ramp"],
                     f"At a non-towered airport you decide. Announce on the common frequency{f' ({ctaf})' if ctaf else ''}, keep looking, and still stop at every hold line.")
    first.update(s=0.0, title=f"{names[0]} ramp", signs=[], radio=radio)
    stops, straights = [first], []

    # ── Decisions along the way ───────────────────────────────────────────────
    asked_cross = 0
    for i, s in enumerate(route):
        p, cur = field.pieces[s["piece"]], names[i]
        prev_name = names[i - 1] if i else cur
        s_in = along(s["in"], i)
        if i and len(p.links) + len(p.rwy) > 2 and i + 1 < len(route):
            back = [q for q, d in zip(path, path_at) if d <= max(3.0, s_in - 30)][-1]
            inbound = _hdg(back, s["in"]) if _dist(back, s["in"]) > 4 else _hdg(path[0], path[min(4, len(path) - 1)])
            c = p.poly.representative_point()
            exits = {}
            for j, pt in p.links.items():
                q = field.pieces[j]
                if j == route[i - 1]["piece"] or not q.names or _dist(pt, s["in"]) < 6:
                    continue
                name = q.names[0] if len(q.names) == 1 else next((n for n in q.names if n in p.names), q.names[0])
                h = _hdg((c.x, c.y), pt) if _dist((c.x, c.y), pt) > 6 else _hdg(s["in"], pt)
                a = turn(inbound, h)
                go = j == route[i + 1]["piece"]
                key = (name, "s" if abs(a) < 28 else "r" if a > 0 else "l")
                if key not in exits or go:
                    exits[key] = {"name": name, "a": a, "go": go, "rwy": bool(q.rwy)}
            ex = sorted(exits.values(), key=lambda e: e["a"])
            right = next((e for e in ex if e["go"]), None)
            if right and s["cross"] is None and len(ex) > 1:
                panels, placed = [], False
                for e in ex:
                    if abs(e["a"]) < 28 and e["name"] == prev_name:
                        continue                         # straight ahead on the same taxiway needs no direction sign
                    if e["a"] > -28 and not placed:
                        panels.append({"k": "loc", "t": prev_name})
                        placed = True
                    panels.append({"k": "dir", "t": e["name"], "a": round(e["a"])})
                if not placed:
                    panels.append({"k": "loc", "t": prev_name})
                top = min(abs(e["a"]) for e in ex)
                ans = _word(right["name"], right["a"], abs(right["a"]) == top)
                wrong, whys = [], {}
                for e in ex:
                    if e is right:
                        continue
                    w = _word(e["name"], e["a"], abs(e["a"]) == top)
                    wrong.append(w)
                    whys[w] = (f"{e['name']} leads onto a runway. Going there without a clearance is a runway incursion." if e["rwy"] and tower else
                               f"{e['name']} leads onto a runway you don't need." if e["rwy"] else f"{e['name']} isn't on your route.")
                flip = _word(right["name"], -right["a"]) if abs(right["a"]) >= 28 else f"Turn {rng.choice(['left', 'right'])} onto {right['name']}"
                wrong.append(flip)
                whys[flip] = "Right taxiway, wrong direction. Check the arrow on the sign and your position on the map."
                stay = "Stop and wait for another clearance" if tower else "Stop here and wait"
                wrong.append(stay)
                whys[stay] = "You don't need one here: your route already covers this. If you're ever unsure where you are, though, stopping to ask is right."
                straight = abs(right["a"]) < 28 and right["name"] == prev_name
                sg = "The black sign with yellow letters shows the taxiway you're on. " + ("Yellow signs with arrows show where the others go." if len(panels) > 1 else "")
                q = _ask(rng, "Your next move?", ans, wrong, (f"Your route stays on {right['name']}. " if straight else f"Your route turns onto {right['name']} here. ") + sg, whys)
                q.update(s=max(0.0, s_in - 26), title=f"On {prev_name}", signs=[{"ahead": 21, "side": -1, "panels": panels}], radio=None)
                stops.append(q)
                if straight:
                    straights.append(q)
        if s["cross"] is not None or i + 1 == len(route):
            k = s["cross"] if s["cross"] is not None else goal_k
            hp = _hold_point(p, k, s["in"] if _dist(s["in"], p.rwy[k]) > 8 else None) or (s["in"], _hdg(s["in"], s["out"]))
            at_hold = along(hp[0], i)
            red = _rwy_sign(field, k, hp[0], hp[1])
            rid = "/".join(_short(e["id"]) for e in field.runways[k]["ends"])
            final = s["cross"] is None
            if final and _dist(p.rwy[k], next(e for e in field.runways[k]["ends"] if e["id"] == end_id)["at"]) < 100:
                red = _short(end_id)
            pair = [{"ahead": 13, "side": -1, "panels": [{"k": "loc", "t": cur}, {"k": "red", "t": red}]}, {"ahead": 13, "side": 1, "panels": [{"k": "red", "t": red}]}]
            stop_s = max(0.0, at_hold - 12)
            if not final:
                say = say_runway(field.runways[k]["ends"][1]["id"])
                q = _ask(rng, f"A red sign and yellow lines are ahead. Your route crosses runway {rid}. What now?" if asked_cross else "A red sign and four yellow lines are ahead. What do you do?",
                         "Stop with the whole airplane behind the solid lines" + (" and wait for a crossing clearance" if tower else ", then look and announce before crossing"),
                         ["Keep moving: the taxi clearance already covers it" if tower else "Keep moving: there's no tower to stop you", "Stop on top of the dashed lines", "Roll slowly over the lines to look for traffic"],
                         f"Red signs mean stop: a runway is ahead. The solid lines are on your side, so you {'need a clearance for every single runway you cross' if tower else 'stop, look both ways, and announce first'}.")
                q.update(s=stop_s, title=f"Hold short, runway {rid}", signs=pair, radio=None)
                stops.append(q)
                q2 = (_ask(rng, "What do you say, and then do?", f"\u201cCross runway {say} at {say_taxiway(cur)}, {cs}.\u201d Look both ways, then cross without stopping",
                           [f"\u201cRoger, {cs}.\u201d Look both ways, then cross without stopping", f"\u201cCross runway {say} at {say_taxiway(cur)}, {cs}.\u201d Stop halfway to look for traffic", f"\u201cHold short of runway {say} at {say_taxiway(cur)}, {cs}.\u201d Stay where you are"],
                           f"Say back the crossing and the runway, with your call sign. \u201cRoger\u201d isn't enough. Check the final approach and the runway itself, lights on, and don't stop until you're across.") if tower else
                      _ask(rng, "The runway and final are clear. What next?", f"Announce that you're crossing runway {rid}, then cross without stopping", ["Cross quietly, since nobody is there", "Wait for someone to clear you", "Turn onto the runway and taxi along it"],
                           "Say where you are and what you're doing, look again, and keep moving until you're across."))
                q2.update(s=stop_s, title=f"Crossing runway {rid}", signs=pair, radio={"who": "Ground control", "text": f"{cs}, cross runway {say} at {say_taxiway(cur)}."} if tower else None)
                stops.append(q2)
                if not asked_cross:
                    nxt = route[i + 1]
                    nh = _hold_point(field.pieces[nxt["piece"]], k, nxt["out"] if _dist(nxt["out"], field.pieces[nxt["piece"]].rwy[k]) > 8 else None)
                    if nh:
                        q3 = _ask(rng, "You've crossed. When are you clear of the runway?", "When every part of the airplane is past the lines, tail included", ["As soon as the nose leaves the runway", "When the wheels touch the dashed lines", "When you turn onto the next taxiway"],
                                  "Coming off a runway, the dashed lines are on your side, so you may cross them. You're only clear once the whole airplane is past all four.")
                        q3.update(s=max(stop_s + 5, along(nh[0], i + 1) - 12), title="Leaving the runway", signs=[], radio=None)
                        stops.append(q3)
                asked_cross += 1
            else:
                q = _ask(rng, "What does this red sign tell you?", f"Runway {_short(end_id)} is right ahead: hold here", [f"You are on runway {_short(end_id)} now", f"Runway {_short(end_id)} is to the left and right, and you may enter", f"Taxiway {_short(end_id)} starts here"],
                         ("Only one number is shown because this is the start of the runway. " if "-" not in red else "The two numbers match the two directions: each runway end is on the side its number is on. ") + "White on red always means: don't pass without permission.")
                q.update(s=stop_s, title=f"Runway {_short(end_id)}", signs=pair, radio=None)
                stops.append(q)
                if tower:
                    other = say_runway(next(e["id"] for e in field.runways[k]["ends"] if e["id"] != end_id))
                    q = _ask(rng, "What do you read back?", f"\u201cRunway {end_say}, line up and wait, {cs}.\u201d", [f"\u201cRunway {end_say}, cleared for takeoff, {cs}.\u201d", f"\u201cRunway {other}, line up and wait, {cs}.\u201d", f"\u201cRoger, lining up, {cs}.\u201d"],
                             "Say the runway, the exact instruction and your call sign.")
                    q.update(s=stop_s, title=f"Runway {_short(end_id)}", signs=pair, radio={"who": "Tower", "text": f"{cs}, runway {end_say}, line up and wait."})
                    stops.append(q)
                q = (_ask(rng, "What are you allowed to do?", "Taxi onto the runway, line up, and wait for a takeoff clearance", ["Take off when you're ready", "Stay behind the lines until the runway is clear", "Cross the runway and hold on the other side"],
                          "\u201cLine up and wait\u201d puts you on the runway, but it is not a takeoff clearance. Read it back with the runway number.") if tower else
                     _ask(rng, "Your run-up is done. Before you go?", "Check final and the runway, announce, then take off", ["Wait for a takeoff clearance", "Go quickly, before anyone calls", "Announce once you're in the air"],
                          "Look for traffic on final, on the runway and in the pattern, announce, and look again as you roll."))
                q.update(s=stop_s, title=f"Runway {_short(end_id)}", signs=pair, radio=None)
                stops.append(q)
    if len(straights) > 3:                                  # keep the turns, not ten "go straight"s
        drop = {id(q) for q in rng.sample(straights, len(straights) - 3)}
        stops = [q for q in stops if id(q) not in drop]

    for a, b in zip(stops, stops[1:]):
        b["s"] = max(a["s"], b["s"])                        # never back up

    # ── What the screen draws ─────────────────────────────────────────────────
    def r1(pts_):
        return [[round(x, 1), round(y, 1)] for x, y in pts_]

    near, holds, lines = [], [], []
    on_route = {s["piece"]: s for s in route}
    for p in field.pieces:
        if p.poly.distance(line) > 260:
            continue
        near.append(r1(p.poly.exterior.coords[:-1]))
        gates = [(pt, field.pieces[j]) for j, pt in p.links.items()] + [(pt, None) for pt in p.rwy.values()]
        for a in range(len(gates)):
            for b in range(a + 1, len(gates)):
                (ga, qa), (gb, qb) = gates[a], gates[b]
                if _dist(ga, gb) < 6 or len(lines) > 900:
                    continue
                if len(gates) > 2 and abs(turn(_lead(p, ga, qa), (_lead(p, gb, qb) + 180) % 360)) > 125:
                    continue                            # nobody paints a line for a U-turn
                lines.append(r1(_paint(field, p, ga, gb)))
        for k, x, y in field.cross.get(p.i, {}).values():
            lines.append(r1([x, y]))
        for k in p.rwy:
            src = on_route.get(p.i)
            hp = _hold_point(p, k, src["in"] if src and _dist(src["in"], p.rwy[k]) > 8 else None)
            if hp:
                cut = p.poly.intersection(LineString([(hp[0][0] - 60 * math.cos(math.radians(hp[1])), hp[0][1] + 60 * math.sin(math.radians(hp[1]))),
                                                      (hp[0][0] + 60 * math.cos(math.radians(hp[1])), hp[0][1] - 60 * math.sin(math.radians(hp[1])))]))
                part = min((g for g in getattr(cut, "geoms", [cut]) if g.length > 1), key=lambda g: g.distance(Point(hp[0])), default=None)
                holds.append([round(hp[0][0], 1), round(hp[0][1], 1), round(hp[1]), round(min(34, part.length if part is not None else 16), 1)])
    return {"id": f"{field.icao}{start}{end_id}{seed}", "airport": f"{taxi_map.airport_names().get(field.icao, field.name).split(' (')[0].rsplit(',', 1)[0]} ({field.icao})", "runway": _short(end_id), "via": via, "tower": tower,
            "path": [[round(x, 2), round(y, 2)] for x, y in path], "len": round(line.length, 1), "stops": [{**q, "s": round(q["s"], 1)} for q in stops], "near": near, "lines": lines, "holds": holds,
            "map": [["/".join(p.names), r1(p.poly.simplify(1.5).exterior.coords[:-1])] for p in field.pieces],
            "rwys": [{"poly": r1(r["poly"].simplify(1).exterior.coords[:-1]), "a": r1([r["a"]])[0], "b": r1([r["b"]])[0], "ids": [_short(e["id"]) for e in r["ends"]], "w": round(r["width"], 1)} for r in field.runways],
            "hot": field.hot}


# ── Sign school ───────────────────────────────────────────────────────────────

SCHOOL = [
    ("red", "15-33", "Runway 15-33 is ahead. Stop and hold short", ["You are on runway 15-33", "Runway 15-33 is closed", "Turn here for runway 15-33"], "White on red is mandatory. The left number is the runway end to your left."),
    ("loc", "B", "You are on taxiway B", ["Taxiway B is ahead", "Turn here for taxiway B", "Taxiway B is closed"], "Black with yellow letters says where you are: \u201cblack square, you're there.\u201d"),
    ("dir", "C", "Turn right here for taxiway C", ["You are on taxiway C", "Taxiway C is closed", "Hold short of taxiway C"], "Yellow with black letters and an arrow points the way: \u201cyellow array points the way.\u201d", 90),
    ("rloc", "22", "You are on runway 22", ["Runway 22 is ahead", "2,200 ft of runway are left", "Exit here for runway 22"], "Black with a yellow border and a number: the runway you're on, matching your compass."),
    ("dist", "3", "3,000 ft of runway remain", ["You are on runway 3", "3 miles to the terminal", "Exit 3 is ahead"], "White numbers on black beside a runway count down in thousands of feet."),
    ("red", "15-APCH", "Hold short of the approach area for runway 15", ["Contact approach control on 15", "Runway 15 is approaching: keep going", "This is the approach end, for landing only"], "This taxiway passes through the approach path of runway 15. Hold if ATC tells you to."),
    ("red", "ILS", "Hold here when the ILS critical area is protected", ["The ILS transmitter is broken", "Tune the ILS now", "Instrument training area"], "An airplane past this point can bend the signal that others are following down in the clouds. Hold here when ATC says so."),
    ("noentry", "", "Do not enter", ["Runway ends here", "Vehicles only, airplanes may pass", "Stop, then go when clear"], "Often at one-way taxiways, or where a road meets a taxiway."),
    ("dir", "27", "Follow this way to runway 27", ["You are on runway 27", "Hold short of runway 27", "Runway 27 is closed"], "A yellow sign with a runway number and an arrow is a destination sign.", 90),
    ("bound", "", "You're leaving the runway area. Past this sign, you're clear", ["A runway is ahead: stop", "The taxiway is ending", "Four runways meet here"], "It faces you as you exit a runway, and matches the painted lines next to it."),
    ("stripes", "", "The taxiway ends here. Turn, don't go straight", ["Construction: slow down", "Runway ahead", "Parking area"], "Yellow and black diagonal stripes mark the end of a taxiway at an intersection."),
    ("solid", "", "Stop: don't cross without permission", ["You may cross freely", "This is where you park", "Slow down, then continue"], "Two solid lines on your side: hold. At a towered airport you need a clearance."),
    ("dashed", "", "Keep going until the whole airplane is past", ["Stop: a runway is ahead", "Stop on the lines and wait", "Turn around"], "Dashed lines on your side mean you're coming off the runway. Dashes: dash across."),
    ("ilsline", "", "The hold line for the ILS critical area", ["The runway hold line", "A crosswalk to the terminal", "The end of the taxiway"], "It looks like a ladder lying on its side. Hold here when told to hold short of the ILS critical area."),
    ("twline", "", "A hold line between two taxiways", ["The runway hold line", "The edge of the ramp", "A closed taxiway"], "One dashed yellow line. Stop here when ATC says to hold short of the crossing taxiway."),
    ("enhanced", "", "A runway hold line is close: 150 ft or less", ["This taxiway is for jets only", "Passing is allowed here", "The taxiway is about to end"], "Dashes on both sides of the centerline are a warning that a runway hold line is coming up."),
    ("closed", "", "Closed: don't use it", ["Helicopters land here", "Aim here when landing", "Run-up area"], "A yellow X marks a closed runway or taxiway."),
]


def school_payload():
    out = []
    for row in SCHOOL:
        q = _ask(random.Random(row[2]), "What does it mean?", row[2], row[3], row[4])
        out.append({**q, "k": row[0], "t": row[1], "a": row[5] if len(row) > 5 else 0})
    return out


# ── The page ──────────────────────────────────────────────────────────────────

@st.cache_resource(ttl=24 * 3600, max_entries=20, show_spinner=False)
def _field(icao):
    return taxi_map.Field(taxi_map.load(icao))


@st.cache_resource(show_spinner=False)
def _field_backup():
    return taxi_map.Field(taxi_map.bundled())


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _codes():
    return taxi_map.airports()


@st.cache_resource
def _component():
    return st.components.v2.component("rho_signs_game", css=QUIZ_CSS + CSS, js=JS)


def pick_mission(field, runway, tower, ctaf, seed):
    rng = random.Random(seed)
    ends = [runway] if runway in field.ends else list(field.ends)
    pairs = [(s, e) for s in field.starts for e in ends]
    rng.shuffle(pairs)
    for s, e in pairs[:40]:
        m = build_mission(field, s, e, tower, ctaf, seed)
        if m and len(m["stops"]) >= 5:
            return m
    return None


def show_signs_game():
    ss = st.session_state
    mode = st.segmented_control("Mode", ["Taxi a real airport", "Sign school"], default="Taxi a real airport", key="sg_mode", label_visibility="collapsed") or "Taxi a real airport"
    if mode == "Sign school":
        st.caption("Seventeen signs and markings, one at a time. Learn these first, then go taxi.")
        _component()(data={"id": "school", "school": school_payload()}, key="sign_school")
        return
    try:
        codes = _codes()
    except Exception as e:
        print(f"[Rho] Taxi maps: no airport list: {e!r}")
        codes = []
    codes = [c for c in taxi_map.FEATURED if not codes or c in codes] + [c for c in codes if c not in taxi_map.FEATURED]
    c1, c2, c3 = st.columns([2, 1, 1], vertical_alignment="bottom")
    icao = c1.selectbox("Airport", codes, format_func=taxi_map.label, key="sg_apt", help="Airports with an official FAA taxi map. Type a name or a code to search.")
    live = True
    try:
        with st.spinner("Loading the FAA's taxi map..."):
            field = _field(icao)
    except Exception as e:
        print(f"[Rho] Taxi map {icao}: {e!r}")
        field, live = _field_backup(), False
    runway = c2.selectbox("Runway", ["Random"] + sorted(field.ends), key=f"sg_rwy_{field.icao}")
    if c3.button("New mission", key="sg_new", type="primary", use_container_width=True) or "sg_seed" not in ss:
        ss.sg_seed = random.randrange(10**6)
    try:
        c = get_comms(field.icao)
        tower, ctaf = bool(c.get("tower")), c.get("ctaf")
    except Exception:
        tower, ctaf = True, None
    if not live:
        st.info(f"Rho couldn't load the FAA map for {icao}, so here is Sarasota (KSRQ) from its saved copy.")
    mission = pick_mission(field, runway, tower, ctaf, ss.sg_seed)
    if mission is None:
        st.warning("Rho couldn't work out a clear taxi route here. Try another runway or airport.")
        return
    _component()(data=mission, key="signs_game")
    st.caption("Pavement, names and runways are the FAA's airport map. Signs and hold lines are placed by Rho following FAA rules, so real ones may stand elsewhere. "
               "For practice only: use the current airport diagram and NOTAMs to taxi for real.")
