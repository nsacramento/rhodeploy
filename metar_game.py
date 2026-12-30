"""
Rho — Crack the METAR: a live weather report becomes a decoding game.

build_game() splits a raw report into pieces and writes a question for each one it fully
understands. A piece it doesn't understand is shown and explained as "extra", never guessed.
"""

import html
import math
import random
import re
import time

import streamlit as st

from rho.modules import weather
from rho.modules.airport import get_airport_full
from rho.modules.insights import _assess_wx, _derive_category, _go_nogo
from rho.modules.magvar import mag_var_west
from rho.modules import wx_code
from rho.modules.metar_game_js import CSS, JS

# Used only when the weather service can't be reached. Made up for practice.
PRACTICE = [
    ("KXYZ 121753Z 09008KT 10SM FEW045 28/21 A3002", "Practice field"),
    ("KXYZ 121453Z 24015G24KT 6SM HZ SCT030 BKN050 31/24 A2991", "Practice field"),
    ("KXYZ 121153Z 00000KT 1/2SM FG VV002 14/14 A3010", "Practice field"),
    ("KXYZ 122053Z 21018G32KT 2SM +TSRA BKN012 OVC030CB 23/21 A2978", "Practice field"),
    ("KXYZ 121653Z AUTO 33012KT 10SM CLR M02/M11 A3034", "Practice field"),
    ("KXYZ 121353Z 13005KT 4SM BR BKN008 OVC015 18/17 A2996", "Practice field"),
    ("KXYZ 121953Z VRB04KT 10SM SCT250 26/12 A3015", "Practice field"),
    ("KXYZ 121253Z 02014KT 3SM -SN OVC011 M03/M05 A2969", "Practice field"),
]

_DIRS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]
_COVER = {"FEW": ("Few clouds", "1 to 2 eighths of the sky"), "SCT": ("Scattered clouds", "3 to 4 eighths of the sky"),
          "BKN": ("Broken clouds", "5 to 7 eighths of the sky"), "OVC": ("Overcast", "the whole sky")}
_DESC = {"MI": "shallow", "PR": "partial", "BC": "patches of", "DR": "low drifting", "BL": "blowing", "SH": "showers of", "FZ": "freezing"}
_WX = {"DZ": "drizzle", "RA": "rain", "SN": "snow", "SG": "snow grains", "IC": "ice crystals", "PL": "ice pellets", "GR": "hail",
       "GS": "small hail or snow pellets", "UP": "unknown precipitation", "BR": "mist", "FG": "fog", "FU": "smoke", "VA": "volcanic ash",
       "DU": "dust", "SA": "sand", "HZ": "haze", "PO": "dust whirls", "SQ": "squalls", "FC": "funnel cloud", "SS": "sandstorm", "DS": "dust storm"}
_WX_RE = re.compile(r"^(\+|-|VC)?(TS|MI|PR|BC|DR|BL|SH|FZ)?((?:%s)*)$" % "|".join(_WX))


def _compass(deg):
    return _DIRS[int((deg + 22.5) / 45) % 8]


def _wx_words(tok):
    """'+TSRA' -> 'thunderstorm with heavy rain'. None if not a weather group."""
    m = _WX_RE.match(tok)
    if not m or not (m[2] or m[3]):
        return None
    sign, desc, body = m[1], m[2], [_WX[m[3][i:i + 2]] for i in range(0, len(m[3]), 2)]
    what = " and ".join(body)
    level = {"+": "heavy ", "-": "light "}.get(sign, "")
    if desc == "TS":
        out = "thunderstorm" + (f" with {level}{what}" if what else "")
    elif desc:
        out = f"{level}{_DESC[desc]} {what}" if what else f"{level}showers"
    else:
        out = level + what
    return out + (" in the vicinity, within about 5 to 10 miles" if sign == "VC" else "")


def _cap(s):
    return s[:1].upper() + s[1:]


def _question(rng, prompt, right, wrong, explain):
    """Shuffle one right and up to three distinct wrong answers."""
    opts = []
    for w in wrong:
        if w and w != right and w not in opts:
            opts.append(w)
    opts = opts[:3] + [right]
    rng.shuffle(opts)
    return {"q": prompt, "options": opts, "answer": opts.index(right), "explain": explain}


def parse(raw):
    """Raw report -> [{"tok", "kind", ...values}]. Stops at remarks."""
    body, _, rmk = re.sub(r"^(METAR|SPECI)\s+", "", raw.strip().rstrip("=")).partition(" RMK")
    toks, out, i = body.split(), [], 0
    while i < len(toks):
        t = toks[i]
        p = {"tok": t, "kind": "other"}
        m = re.match(r"^(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT$", t)
        if i == 0:
            p["kind"] = "station"
        elif re.match(r"^\d{6}Z$", t):
            p.update(kind="time", day=int(t[:2]), hh=t[2:4], mm=t[4:6])
        elif t in ("AUTO", "COR"):
            p["kind"] = t.lower()
        elif m:
            p.update(kind="wind", dir=None if m[1] == "VRB" else int(m[1]), spd=int(m[2]), gust=int(m[3]) if m[3] else None)
        elif re.match(r"^\d{3}V\d{3}$", t):
            p["kind"] = "windvar"
        elif re.match(r"^\d$", t) and i + 1 < len(toks) and re.match(r"^\d/\d{1,2}SM$", toks[i + 1]):
            a, b = toks[i + 1][:-2].split("/")
            p.update(tok=f"{t} {toks[i + 1]}", kind="vis", miles=int(t) + int(a) / int(b), text=f"{t} {a}/{b}", less=False)
            i += 1
        elif re.match(r"^[MP]?\d+(/\d+)?SM$", t):
            v = t[:-2].lstrip("MP")
            miles = (int(v.split("/")[0]) / int(v.split("/")[1])) if "/" in v else int(v)
            p.update(kind="vis", miles=miles, text=v, less=t[0] == "M", more=t[0] == "P")
        elif re.match(r"^R\d{2}[LCR]?/", t):
            p["kind"] = "rvr"
        elif re.match(r"^(FEW|SCT|BKN|OVC|VV)\d{3}(CB|TCU)?$", t):
            c = "VV" if t.startswith("VV") else t[:3]
            p.update(kind="cloud", cover=c, ft=int(t[len(c):len(c) + 3]) * 100, tower=t[len(c) + 3:])
        elif t in ("CLR", "SKC"):
            p["kind"] = "clear"
        elif re.match(r"^M?\d{2}/M?\d{2}$", t):
            a, b = [int(x.replace("M", "-")) for x in t.split("/")]
            p.update(kind="temp", t=a, d=b)
        elif re.match(r"^A\d{4}$", t):
            p.update(kind="alt", inhg=f"{t[1:3]}.{t[3:]}")
        elif _wx_words(t):
            p.update(kind="wx", words=_wx_words(t))
        out.append(p)
        i += 1
    if rmk.strip():
        out.append({"tok": "RMK" + rmk, "kind": "remarks"})
    return out


def playable(raw):
    """Has the core pieces, so the game makes sense."""
    kinds = [p["kind"] for p in parse(raw)]
    return all(k in kinds for k in ("time", "wind", "vis", "temp", "alt")) and ("cloud" in kinds or "clear" in kinds)


def tricky(raw):
    ps = parse(raw)
    return any(p["kind"] in ("wx", "rvr") or (p["kind"] == "wind" and p["gust"]) or (p["kind"] == "vis" and p["miles"] < 5)
               or (p["kind"] == "cloud" and p["cover"] in ("BKN", "OVC", "VV") and p["ft"] < 3000) for p in ps)


def _runway_question(rng, apt, wind, icao):
    """Which runway end faces the wind? None unless there is one clear answer."""
    if not apt or wind["dir"] is None or wind["spd"] < 4:
        return None
    var_w = mag_var_west(apt.get("lat"), apt.get("lon")) or 0
    ends = {}
    for r in apt.get("runways") or []:
        for e in (r.get("designator") or "").split("/"):
            m = re.match(r"^(\d{1,2})[LCR]?$", e.strip())
            if m and 1 <= int(m[1]) <= 36:
                n = int(m[1])
                off = abs((wind["dir"] - (n * 10 - var_w) + 180) % 360 - 180)
                ends[f"{n:02d}"] = off
    order = sorted(ends, key=ends.get)
    if len(order) < 2 or ends[order[1]] - ends[order[0]] < 15:
        return None
    best = order[0]
    hw, xw = wind["spd"] * math.cos(math.radians(ends[best])), wind["spd"] * math.sin(math.radians(ends[best]))
    return _question(rng, "Which runway lets you take off and land most into the wind?", f"Runway {best}", [f"Runway {e}" for e in reversed(order[1:])],
                     f"Runway {best} points closest to the wind: about {hw:.0f} kt of headwind and {abs(xw):.0f} kt of crosswind. METAR wind is measured from true "
                     "north and runway numbers from magnetic north, so allow for variation. At a towered field, the tower decides.")


def build_game(raw, name, icao, apt=None):
    """Everything the screen needs: pieces with questions, final questions, plain-English summary."""
    rng = random.Random(raw)
    ps, pieces, plain = parse(raw), [], []
    layers = [p for p in ps if p["kind"] == "cloud"]
    ceils = [p for p in layers if p["cover"] in ("BKN", "OVC", "VV")]
    ceiling = min((p["ft"] for p in ceils), default=None)
    ask_clouds = {id(p) for p in (layers[:1] + [p for p in ceils if p["ft"] == ceiling][:1])}
    asked_wx = 0
    wind = vis = None

    for p in ps:
        k, q, note = p["kind"], None, ""
        if k == "station":
            note = f"The airport: {name}. US codes in the lower 48 start with K."
        elif k == "time":
            right = f"The {p['day']}{'th' if 10 < p['day'] < 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(p['day'] % 10, 'th')} at {p['hh']}:{p['mm']} Zulu (UTC)"
            q = _question(rng, "When was this observed?", right, [right.replace("Zulu (UTC)", "local time"), f"It is valid until {p['hh']}:{p['mm']} Zulu", f"{p['day']} minutes past {p['hh']}:00 Zulu"],
                          "The first two digits are the day of the month, then the hour and minute. Z means Zulu, the same time everywhere.")
            plain.append(f"Observed on day {p['day']} at {p['hh']}:{p['mm']}Z.")
        elif k == "auto":
            note = "AUTO: a machine made this report, with no person checking it."
        elif k == "cor":
            note = "COR: a correction to an earlier report."
        elif k == "wind":
            wind = p
            g = f", gusting to {p['gust']}" if p["gust"] else ""
            if p["spd"] == 0:
                q = _question(rng, "What is the wind doing?", "Calm", ["Missing: the sensor is broken", "From the north, speed unknown", "Variable and light"], "00000KT means calm.")
                plain.append("Wind calm.")
            elif p["dir"] is None:
                right = f"Direction keeps changing, {p['spd']} knots{g}"
                q = _question(rng, "What is the wind doing?", right, [f"Very rough, {p['spd']} knots{g}", f"From {p['spd'] * 10:03d}\u00b0, speed keeps changing", f"Direction keeps changing, {p['spd']} miles per hour{g}"],
                              "VRB means variable. The two digits are the speed in knots.")
                plain.append(f"Wind variable at {p['spd']} knots{g}.")
            else:
                right = f"From {p['dir']:03d}\u00b0 ({_compass(p['dir'])}) at {p['spd']} knots{g}"
                q = _question(rng, "What is the wind doing?", right,
                              [f"Toward {p['dir']:03d}\u00b0 ({_compass(p['dir'])}) at {p['spd']} knots{g}",
                               f"From {(p['spd'] * 10) % 360 or 360:03d}\u00b0 ({_compass(p['spd'] * 10 % 360)}) at {p['dir'] // 10} knots" if not g else f"From {p['dir']:03d}\u00b0 ({_compass(p['dir'])}) at {p['gust']} knots, dropping to {p['spd']}",
                               f"From {(p['dir'] + 180) % 360 or 360:03d}\u00b0 ({_compass((p['dir'] + 180) % 360)}) at {p['spd']} knots{g}"],
                              "Three digits for where the wind comes FROM (true north), then the speed in knots." + (" G is the gust." if g else ""))
                plain.append(f"Wind from {p['dir']:03d}\u00b0 at {p['spd']} knots{g}.")
        elif k == "windvar":
            note = f"The wind direction is swinging between {p['tok'][:3]}\u00b0 and {p['tok'][4:]}\u00b0."
        elif k == "vis":
            vis = p["miles"]
            unit = "statute mile" if vis <= 1 else "statute miles"
            lead = "less than " if p["less"] else "more than " if p.get("more") else ""
            right = f"{lead}{p['text']} {unit}" + (" or more" if vis >= 10 else "")
            q = _question(rng, "How far can you see?", _cap(right), [_cap(f"{lead}{p['text']} nautical {unit.split()[1]}"), "The runway is " + p["text"] + " miles away", f"{p['text']},000 feet" if "/" not in p["text"] else f"{p['text']} of the runway"],
                          "SM is statute miles, the same miles as on a road sign." + (" 10SM is the most that is usually reported." if vis >= 10 else " Student pilots can't fly solo with less than 3." if vis < 3 else ""))
            plain.append(f"Visibility {right}.")
        elif k == "rvr":
            note = "Runway visual range: how far you can see down that runway, in feet."
        elif k == "wx":
            plain.append(_cap(p["words"]) + ".")
            if asked_wx < 2:
                asked_wx += 1
                pool = [_wx_words(x) for x in ("-RA", "+RA", "RA", "BR", "HZ", "FG", "-SN", "TSRA", "+TSRA", "VCTS", "FZRA", "-DZ", "SHRA", "FU") if x != p["tok"]]
                near = [w for w in pool if w != p["words"] and set(w.split()) & set(p["words"].split()) - {"with", "in", "the"}]
                rest = [w for w in pool if w not in near and w != p["words"]]
                rng.shuffle(near), rng.shuffle(rest)
                tips = {"BR": "BR comes from the French word brume. HZ is haze, FG is fog.", "FG": "FG is fog: visibility under 5/8 of a mile. BR is mist.", "HZ": "HZ is haze. BR is mist."}
                q = _question(rng, "What weather is this?", _cap(p["words"]), [_cap(w) for w in near[:2] + rest],
                              tips.get(p["tok"], "A minus sign is light, a plus sign is heavy, and no sign is moderate. TS is thunderstorm, SH showers, FZ freezing."))
            else:
                note = _cap(p["words"]) + "."
        elif k == "cloud":
            c, ft = p["cover"], p["ft"]
            tower = {"CB": " with thunderstorm cloud (CB)", "TCU": " with towering cumulus (TCU)"}.get(p["tower"], "")
            if c == "VV":
                right = f"The sky is hidden. You can see {ft:,} ft straight up" if ft else "The sky is hidden and you can't see up at all"
                q = _question(rng, "What is the sky doing?", right, ["Very good vertical visibility: no clouds", f"Clouds {ft or 100:,} ft thick", f"Two layers of cloud at {ft or 100:,} ft"], "VV is vertical visibility. It counts as a ceiling.")
                plain.append(f"Sky hidden, vertical visibility {ft:,} ft.")
            else:
                word, how = _COVER[c]
                right = f"{word}{tower} at {ft:,} ft above the airport"
                other = _COVER["SCT" if c == "BKN" else "BKN" if c in ("SCT", "OVC") else "OVC"][0]
                plain.append(f"{word}{tower} at {ft:,} ft.")
                if id(p) in ask_clouds:
                    q = _question(rng, "What is the sky doing?", right,
                                  [f"{word}{tower} at {ft // 100:,} ft above the airport" if ft >= 1000 else f"{word}{tower} at {ft * 10:,} ft above the airport", f"{word}{tower} at {ft:,} ft above sea level", f"{other}{tower} at {ft:,} ft above the airport"],
                                  f"{c} covers {how}. Add two zeros to the number for the height in feet above the airport." + (" This is a ceiling." if c in ("BKN", "OVC") else " Few and scattered layers are not a ceiling."))
                else:
                    note = right + "."
        elif k == "clear":
            auto = p["tok"] == "CLR"
            right = "No clouds seen below 12,000 ft" if auto else "Clear sky"
            q = _question(rng, "What is the sky doing?", right, ["Clear sky at every height, guaranteed" if auto else "The clouds are lifting", "The ceiling is unlimited, so no need to check further", "The cloud sensor is broken"],
                          "CLR comes from an automatic station that only looks up to 12,000 ft. There can be cloud above that." if auto else "SKC means sky clear, reported by a person.")
            plain.append(right + ".")
        elif k == "temp":
            t, d = p["t"], p["d"]
            right = f"Temperature {t}\u00b0C, dew point {d}\u00b0C"
            wrong = [f"Temperature {t}\u00b0F, dew point {d}\u00b0F", f"High of {t}\u00b0C, low of {d}\u00b0C today", f"Temperature {d}\u00b0C, dew point {t}\u00b0C"]
            if t < 0 or d < 0:
                wrong[1] = f"Temperature {abs(t)}\u00b0C, dew point {abs(d)}\u00b0C"
            q = _question(rng, "What are these two numbers?", right, wrong,
                          f"Temperature first, then dew point, in Celsius." + (" M means minus." if t < 0 or d < 0 or "M" in p["tok"] else "") + f" They are {t - d}\u00b0 apart." + (" That close, watch for fog or low cloud." if t - d <= 2 else ""))
            plain.append(f"Temperature {t}\u00b0C, dew point {d}\u00b0C.")
        elif k == "alt":
            q = _question(rng, "What do you do with this?", f"Set {p['inhg']} in the altimeter", [f"Expect a density altitude of {int(p['tok'][1:]):,} ft", f"Climb to {int(p['tok'][1:]):,} ft", f"Set {p['tok'][1:]} in the transponder"], "A is for altimeter: the pressure in inches of mercury. Put the point after the second digit.")
            plain.append(f"Altimeter {p['inhg']}.")
        elif k == "remarks":
            pieces.append({"tok": "RMK", "note": "Remarks start here: extra detail from the station.", "question": None})
            found = wx_code.remarks(p["tok"][3:])
            asks = [x for x in found if x["ask"]]
            chosen = {id(x) for x in rng.sample(asks, min(3, len(asks)))}      # three is plenty: the rest are explained
            for x in found:
                a = x["ask"]
                pieces.append({"tok": x["tok"], "note": x["note"] or f"{a[1]}. {a[3]}", "question": _question(rng, *a) if id(x) in chosen else None})
            continue
        else:
            note = "An extra group that Rho doesn't decode. Look it up in the Aeronautical Information Manual, chapter 7."
        pieces.append({"tok": p["tok"], "note": note, "question": q})

    finals = []
    if vis is not None and ceiling != 3000 and vis != 5:
        cat = _derive_category(ceiling, vis)
        rule = {"VFR": "ceiling above 3,000 ft (or none) and more than 5 miles", "MVFR": "ceiling 1,000 to 3,000 ft or 3 to 5 miles",
                "IFR": "ceiling 500 to under 1,000 ft or 1 to under 3 miles", "LIFR": "ceiling under 500 ft or under 1 mile"}
        why = f"Ceiling: {f'{ceiling:,} ft' if ceiling is not None else 'none'}. Visibility: {vis:g} miles. {cat} means {rule[cat]}. The worse of the two decides."
        qq = {"q": "What flight category is this?", "options": ["VFR", "MVFR (marginal)", "IFR", "LIFR (low IFR)"], "answer": ["VFR", "MVFR", "IFR", "LIFR"].index(cat), "explain": why}
        finals.append(qq)
        plain.append(f"Flight category: {cat}.")
    if wind:
        rq = _runway_question(rng, apt, wind, icao)
        if rq:
            finals.append(rq)
        sky = [{"cover": p["cover"], "base": p["ft"]} for p in layers]
        temp = next((p for p in ps if p["kind"] == "temp"), {})
        a = _assess_wx({"metar": {"raw": raw, "visibility": vis, "clouds": sky, "wind_dir": wind["dir"], "wind_kt": wind["spd"], "wind_gust_kt": wind["gust"],
                                  "wx_string": " ".join(p["tok"] for p in ps if p["kind"] == "wx"), "temp_c": temp.get("t"), "dewpoint_c": temp.get("d")}}, apt)
        rec, _, factors = _go_nogo(a, a, icao, icao)
        why = list(dict.fromkeys(f["short"] for f in factors if f["level"] == rec))
        opts = ["GO: nothing in this report breaks the limits", "CAUTION: talk it over with your CFI", "NO-GO: stay on the ground"]
        finals.append({"q": "By Rho's student limits, what's the call at this airport?", "options": opts, "answer": ["GO", "CAUTION", "NO-GO"].index(rec),
                       "explain": ("Because of: " + "; ".join(why) + ". " if why else "Ceiling, visibility, wind and weather are all inside the limits. ")
                       + "The limits: 3,000 ft ceiling, 5 miles, 15 kt of wind, 10 kt of crosswind. A real decision also needs the forecast, TFRs, NOTAMs and your CFI's limits."})
    return {"raw": raw, "pieces": pieces, "finals": finals, "plain": " ".join(plain), "ceiling": ceiling, "vis": vis}


# ── Choosing a report ─────────────────────────────────────────────────────────

def reports_for(states):
    """Live, playable reports for a list of states: [{icao, name, raw, time}], by airport code."""
    rows = weather._get("metar", {"ids": ",".join("@" + s for s in states)}) or []
    best = {}
    for m in rows:
        raw, icao, t = m.get("rawOb") or "", m.get("icaoId") or "", m.get("obsTime") or 0
        if time.time() - t < 3 * 3600 and (icao not in best or t > best[icao]["time"]) and playable(raw):
            best[icao] = {"icao": icao, "name": re.sub(r", US$", "", m.get("name") or icao), "raw": raw, "time": t}
    return [best[k] for k in sorted(best)]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _airport(icao):
    try:
        return get_airport_full(icao)
    except Exception:
        return None


@st.cache_resource
def _component():
    return st.components.v2.component("rho_metar_game", css=CSS, js=JS)


def tafs_for(states):
    rows = weather._get("taf", {"ids": ",".join("@" + s for s in states)}) or []
    out = {}
    for m in rows:
        raw, icao = " ".join((m.get("rawTAF") or "").split()), m.get("icaoId") or ""
        raw = raw if raw.startswith("TAF") else "TAF " + raw
        if icao and wx_code.taf_ok(raw):
            out[icao] = {"icao": icao, "name": re.sub(r", US$", "", m.get("name") or icao), "raw": raw, "time": time.time()}
    return [out[k] for k in sorted(out)]


_HUBS = ["KTPA", "KATL", "KORD", "KDEN", "KDFW", "KJFK", "KLAX", "KSEA", "KMIA", "KBOS", "KPHX", "KMSP"]


def pireps_near(icao):
    rows = weather._get("pirep", {"id": icao, "distance": 200}) or []
    return [{"icao": icao, "name": f"near {icao}", "raw": " ".join(m["rawOb"].split()), "time": m.get("obsTime") or time.time()} for m in rows if wx_code.pirep_ok(m.get("rawOb") or "")]


def _pick_random(states, level, kind="METAR"):
    """A random live report, or a practice one if the service doesn't answer."""
    hard_fn = tricky if kind == "METAR" else wx_code.taf_tricky
    try:
        if kind == "PIREP":
            rows = [r for h in random.sample(_HUBS, 2) for r in pireps_near(h)]
        else:
            rows = (reports_for if kind == "METAR" else tafs_for)(random.sample(states, 4))
            pick = {"Easy": [r for r in rows if not hard_fn(r["raw"])], "Challenging": [r for r in rows if hard_fn(r["raw"])]}.get(level)
            rows = pick or rows
        if rows:
            return random.choice(rows)
    except Exception as e:
        print(f"[Rho] METAR game: no live {kind}: {e}")
    pool = {"METAR": PRACTICE, "TAF": wx_code.PRACTICE_TAF, "PIREP": wx_code.PRACTICE_PIREP}[kind]
    raw, name = random.choice([p for p in pool if kind != "METAR" or level == "Any" or tricky(p[0]) == (level == "Challenging")] or pool)
    return {"icao": "KXYZ", "name": name, "raw": raw, "time": None}


def _shorthand_page():
    text = st.text_input("Search", placeholder="Try BR, tempo, or wind shear", key="mg_find")
    groups = wx_code.find_shorthand(text)
    if not groups:
        st.info("Nothing matches. Try fewer letters.")
    for group, rows in groups:
        st.markdown(f"#### {group}")
        st.markdown("<div style='display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:0 22px;'>" + "".join(
            f"<div style='display:flex;gap:10px;padding:7px 2px;border-bottom:1px solid #dbe2ea;font-size:0.94rem;'><b style='font-family:ui-monospace,Menlo,monospace;min-width:74px;overflow-wrap:anywhere;'>{html.escape(a)}</b><span>{html.escape(b)}</span></div>"
            for a, b in rows) + "</div>", unsafe_allow_html=True)


def show_metar_game(states):
    ss = st.session_state
    tabs = {"METAR": "METAR", "TAF": "TAF", "Pilot report": "PIREP", "Shorthand list": "LIST"}
    kind = tabs[st.segmented_control("What to decode", list(tabs), default="METAR", key="mg_kind", label_visibility="collapsed") or "METAR"]
    if kind == "LIST":
        return _shorthand_page()
    word = {"METAR": "report", "TAF": "forecast", "PIREP": "pilot report"}[kind]
    how = "Random"
    if kind != "PIREP":
        how = st.segmented_control("Report", ["Random", "Pick an airport"], default="Random", key="mg_how", label_visibility="collapsed") or "Random"
    if how == "Random":
        c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
        level = "Any"
        if kind != "PIREP":
            level = c1.segmented_control("Level", ["Easy", "Any", "Challenging"], default="Any", key="mg_level") or "Any"
        else:
            c1.caption("Real reports from pilots in the last couple of hours.")
        again = c2.button(f"New {word}", key="mg_new", type="primary", use_container_width=True)
        if again or ss.get(f"mg_random_{kind}") is None or ss.get(f"mg_level_{kind}") != level:
            with st.spinner(f"Finding a live {word}..."):
                ss[f"mg_random_{kind}"], ss[f"mg_level_{kind}"] = _pick_random(states, level, kind), level
        report = ss[f"mg_random_{kind}"]
    else:
        c1, c2 = st.columns([1, 2])
        state = c1.selectbox("State", states, index=states.index("FL"), key="mg_state")
        try:
            rows = (reports_for if kind == "METAR" else tafs_for)([state])
        except Exception:
            st.warning("The weather service isn't answering right now. Try again in a minute, or play Random.")
            return
        if not rows:
            st.info(f"No airports in {state} have a complete {word} right now. Try another state.")
            return
        labels = {f"{r['icao']}: {r['name']}": r for r in rows}
        default = next((i for i, r in enumerate(rows) if r["icao"] == "KSRQ"), 0)
        report = labels[c2.selectbox(f"Airport with a live {word}", list(labels), index=default, key=f"mg_apt_{kind}_{state}")]

    if report["time"]:
        age = max(0, int((time.time() - report["time"]) / 60))
        st.caption(f"Live {word} from {report['name']}{f', {age} min old' if kind == 'METAR' else ''}. This is a game, not a weather briefing." if kind != "PIREP" else f"Live pilot report {report['name']}, {age} min old. This is a game, not a weather briefing.")
    else:
        st.caption(f"The weather service has nothing to show right now, so this is a made-up practice {word}. Not real weather.")
    if kind == "TAF":
        game = wx_code.build_taf(report["raw"], report["name"], lambda r: build_game(r, "", ""), _question, _derive_category)
    elif kind == "PIREP":
        game = wx_code.build_pirep(report["raw"], _question)
    else:
        game = build_game(report["raw"], report["name"], report["icao"], _airport(report["icao"]) if report["time"] else None)
    _component()(data=game, key=f"metar_game_{kind}")
