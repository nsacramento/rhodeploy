"""
Rho — the rest of the aviation weather code: METAR remarks, TAFs, pilot reports, shorthand.

    remarks(text)     -> pieces for everything after RMK
    build_taf(...)    -> a TAF as a decoding game (same shape as metar_game.build_game)
    build_pirep(...)  -> a pilot report as a decoding game
    SHORTHAND         -> searchable list for the Shorthand tab

Each piece is {"tok", "note"} or {"tok", "ask": (question, right, wrong answers, explanation)}.
A piece that isn't understood says so. Nothing is guessed.
"""

import random
import re

_COMPASS = {"N": "north", "NE": "northeast", "E": "east", "SE": "southeast", "S": "south", "SW": "southwest", "W": "west", "NW": "northwest"}
_PLACE = r"(?:(?:OHD|VC|DSNT|ALQDS|ALL QUADS|[NESW]{1,2}(?:-[NESW]{1,2})*|AND|-)\s*)+"
_WORDS = {"OHD": "overhead", "VC": "nearby, 5 to 10 miles", "DSNT": "far off, more than 10 miles", "ALQDS": "in all directions", "ALL QUADS": "in all directions", "AND": "and"}


def _place(t):
    out = []
    for w in re.sub("ALL QUADS", "ALQDS", t).split():
        out.append(" through ".join(_WORDS.get(x) or _COMPASS.get(x, x) for x in w.split("-")))
    return " ".join(out)


def _temp(s, tenth=True):
    v = int(s[1:]) / 10 * (-1 if s[0] == "1" else 1)
    return f"{v:.1f}\u00b0C" if tenth else f"{v:.0f}\u00b0C"


def _hhmm(s):
    return f"{s[-2:]} minutes past the hour" if len(s) == 2 else f"{s[:2]}:{s[2:]}Z"


_TREND = {"0": "rose, then fell", "1": "rose, then steadied", "2": "rose", "3": "fell, then rose", "4": "held steady", "5": "fell, then rose", "6": "fell, then steadied", "7": "fell", "8": "rose, then fell"}
_FLAGS = {
    "AO1": "An automatic station that can't tell rain from snow.", "AO2": None, "A01": "An automatic station that can't tell rain from snow.", "A02": None,
    "$": None, "SLPNO": "Sea level pressure isn't available.", "RVRNO": "Runway visual range should be reported here but isn't available.", "PWINO": "The precipitation type sensor isn't working.",
    "PNO": "The rain gauge isn't working.", "FZRANO": "The freezing rain sensor isn't working.", "TSNO": "The lightning sensor isn't working, so a thunderstorm might not be reported.",
    "NOSPECI": "This station doesn't send special reports between the hourly ones.", "PRESRR": "Pressure is rising rapidly.", "PRESFR": "Pressure is falling rapidly.", "FROPA": "A front just passed.",
    "LAST": "The last report until the station reopens.", "FIRST": "The first report since the station opened.",
}


def remarks(text):
    """Everything after RMK, piece by piece."""
    s, out = " ".join(text.split()), []

    def add(tok, note=None, ask=None):
        out.append({"tok": tok.strip(), "note": note or "", "ask": ask})

    rules = [
        (r"PK WND (\d{3})(\d{2,3})/(\d{2,4})\b", lambda m: add(m[0], ask=("What does this remark say?", f"The strongest wind was from {m[1]}\u00b0 at {int(m[2])} knots, at {_hhmm(m[3])}",
            [f"The strongest wind is forecast from {m[1]}\u00b0 at {int(m[2])} knots, at {_hhmm(m[3])}", f"Pick runway {m[1][:2]} for the next {int(m[2])} minutes", f"Wind at {m[1]}00 ft is {int(m[2])} knots"], "PK WND is peak wind since the last hourly report: direction, speed, then the time."))),
        (r"WSHFT (\d{2,4})( FROPA)?\b", lambda m: add(m[0], f"The wind shifted direction at {_hhmm(m[1])}" + (", as a front passed." if m[2] else "."))),
        (r"(TWR|SFC) VIS (\d+(?: \d/\d+)?|\d/\d+)", lambda m: add(m[0], f"Visibility seen from the {'tower' if m[1] == 'TWR' else 'surface'}: {m[2]} miles.")),
        (r"VIS (\S+(?: \d/\d)?)V(\d+(?: \d/\d)?)", lambda m: add(m[0], f"Visibility is changing between {m[1]} and {m[2]} miles.")),
        (r"VIS ([NESW]{1,2}) (\S+)", lambda m: add(m[0], f"Visibility to the {_COMPASS.get(m[1], m[1])} is {m[2]} miles.")),
        (r"VISNO(?: \S+)?", lambda m: add(m[0], "Visibility isn't available from a second sensor.")),
        (r"CHINO(?: \S+)?", lambda m: add(m[0], "Sky condition isn't available from a second sensor.")),
        (r"CIG (\d{3})V(\d{3})", lambda m: add(m[0], ask=("What is the ceiling doing?", f"Changing between {int(m[1]) * 100:,} and {int(m[2]) * 100:,} ft", [f"{int(m[1]) * 100:,} ft now, {int(m[2]) * 100:,} ft next hour", f"{int(m[2]) * 100 - int(m[1]) * 100:,} ft thick", f"{int(m[1]) * 100:,} ft for VFR, {int(m[2]) * 100:,} ft for IFR"], "V means variable. CIG is the ceiling, in hundreds of feet."))),
        (r"CIG (\d{3})( \S+)?", lambda m: add(m[0], f"Ceiling {int(m[1]) * 100:,} ft at another spot on the airport.")),
        (r"(OCNL |FRQ |CONS )?LTG((?:IC|CC|CG|CA)*) ?(" + _PLACE + ")?", lambda m: add(m[0], "Lightning" + {"OCNL ": ", now and then", "FRQ ": ", often", "CONS ": ", nonstop"}.get(m[1], "") + (": " + ", ".join({"IC": "inside clouds", "CC": "cloud to cloud", "CG": "cloud to ground", "CA": "cloud to air"}[m[2][i:i + 2]] for i in range(0, len(m[2]), 2)) if m[2] else "") + (f". Where: {_place(m[3])}." if m[3] else "."))),
        (r"(TS|CBMAM|CB|TCU|ACC|ACSL|CCSL|SCSL|VIRGA|FG|BR|SH|SHRA) (" + _PLACE + r")(?:MOV ([NESW]{1,2}|LTL)\b)?", lambda m: add(m[0], {"TS": "Thunderstorm", "CB": "Thunderstorm cloud (cumulonimbus)", "CBMAM": "Thunderstorm cloud with pouches underneath (mammatus)", "TCU": "Towering cumulus", "ACC": "Altocumulus castellanus: unstable air at middle heights", "ACSL": "Lenticular cloud: mountain wave, expect strong turbulence", "CCSL": "High lenticular cloud: mountain wave", "SCSL": "Low lenticular cloud: mountain wave",
             "VIRGA": "Virga (rain that evaporates on the way down, often with downdrafts)", "FG": "Fog", "BR": "Mist", "SH": "Showers", "SHRA": "Rain showers"}[m[1]] + f", {_place(m[2])}" + (f", moving {'very little' if m[3] == 'LTL' else _COMPASS.get(m[3], m[3])}" if m[3] else "") + ".")),
        (r"(?:(?:TS|SH|FZ)?(?:TS|RA|SN|DZ|UP|PL|GR|GS|SG|IC|BR|FG)?(?:[BE]\d{2,4})+)+\b", lambda m: add(m[0], "Weather that began (B) or ended (E): " + "; ".join(
            f"{ {'TS': 'thunderstorm', 'RA': 'rain', 'SN': 'snow', 'DZ': 'drizzle', 'UP': 'unknown precipitation', 'PL': 'ice pellets', 'GR': 'hail', 'GS': 'small hail', 'FG': 'fog', 'BR': 'mist', 'SHRA': 'rain showers', 'TSRA': 'thunderstorm with rain', 'FZRA': 'freezing rain', 'FZDZ': 'freezing drizzle', 'SHSN': 'snow showers'}.get(w, w)} " + " and ".join(f"{'began' if x[0] == 'B' else 'ended'} at {_hhmm(x[1:])}" for x in re.findall(r"[BE]\d{2,4}", ev))
            for w, ev in re.findall(r"([A-Z]{2,4}?)((?:[BE]\d{2,4})+)", m[0])) + ".")),
        (r"SLP(\d{3})\b", lambda m: (lambda v: add(m[0], ask=("What is this number?", f"Sea level pressure: {v:.1f} hectopascals (millibars)", [f"Set {m[1][0]}{m[1][1]}.{m[1][2]} in the altimeter", f"Runway slope: {int(m[1]) / 100:.1f}%", f"Sleet in the last {m[1]} minutes"], f"Put a 9 or a 10 in front, whichever lands closest to 1000, and a point before the last digit: SLP{m[1]} is {v:.1f}. Pilots set the altimeter from the A group instead.")))((1000 if int(m[1]) < 500 else 900) + int(m[1]) / 10)),
        (r"T([01]\d{3})([01]\d{3})\b", lambda m: add(m[0], ask=("What does this long number give you?", f"Exact temperature {_temp(m[1])} and dew point {_temp(m[2])}", [f"Exact temperature {_temp(m[2])} and dew point {_temp(m[1])}", f"High {_temp(m[1])} and low {_temp(m[2])} for the day", f"A transponder code of {m[1]}"] if m[1] != m[2] else [f"High and low of {_temp(m[1])} for the day", f"A transponder code of {m[1]}", "Time of the next report"],
            "T, then a sign digit (0 is plus, 1 is minus) and the value to a tenth of a degree. Temperature first, dew point second."))),
        (r"T([01]\d{3})\b", lambda m: add(m[0], f"Exact temperature {_temp(m[1])}. The dew point is missing.")),
        (r"4([01]\d{3})([01]\d{3})\b", lambda m: add(m[0], f"Over the last 24 hours: high {_temp(m[1])}, low {_temp(m[2])}.")),
        (r"4/(\d{3})\b", lambda m: add(m[0], f"Snow on the ground: {int(m[1])} inches.")),
        (r"([12])([01]\d{3})\b", lambda m: add(m[0], f"{'Highest' if m[1] == '1' else 'Lowest'} temperature in the last 6 hours: {_temp(m[2])}.")),
        (r"5([0-8])(\d{3})\b", lambda m: add(m[0], ask=("Pressure over the last 3 hours?", f"It {_TREND[m[1]]}: a change of {int(m[2]) / 10:.1f} hectopascals", [f"It {'fell' if _TREND[m[1]].startswith('rose') else 'rose'}: a change of {int(m[2])} hectopascals", f"5{m[1]} hectopascals exactly", "It hasn't been measured"], "5 means pressure tendency. The second digit is the pattern, and the last three are the change in tenths. Falling pressure often means worse weather is coming."))),
        (r"6(\d{4}|////)\b", lambda m: add(m[0], f"Rain (or melted snow) in the last 3 or 6 hours: {int(m[1]) / 100:.2f} inches." if m[1][0] != "/" else "Rain fell in the last few hours, but the amount is missing.")),
        (r"7(\d{4}|////)\b", lambda m: add(m[0], f"Rain (or melted snow) in the last 24 hours: {int(m[1]) / 100:.2f} inches." if m[1][0] != "/" else "Rain fell in the last 24 hours, but the amount is missing.")),
        (r"P(\d{4})\b", lambda m: add(m[0], ask=("What does this tell you?", "A trace of rain in the last hour" if m[1] == "0000" else f"{int(m[1]) / 100:.2f} inches of rain in the last hour", [f"Pressure is {m[1]}", f"Visibility is more than {int(m[1][-2:]) or 1} miles", f"A pilot report was filed at {m[1]}Z"], "P is precipitation since the last hourly report, in hundredths of an inch."))),
        (r"I([136])(\d{3})\b", lambda m: add(m[0], f"Ice built up in the last {m[1]} hour{'s' if m[1] != '1' else ''}: {int(m[2]) / 100:.2f} inches.")),
        (r"8/([\d/]{3})(?=\s|$)", lambda m: add(m[0], "Cloud types (low, middle, high), as codes for weather offices.")),
        (r"98(\d{3})\b", lambda m: add(m[0], f"Sunshine yesterday: {int(m[1])} minutes.")),
        (r"SNINCR (\d+)/(\d+)", lambda m: add(m[0], f"Snow is building fast: {m[1]} inches in the last hour, {m[2]} on the ground.")),
        (r"DENSITY ALT (-?\d+)(?:FT)?", lambda m: add(m[0], f"Density altitude is {int(m[1]):,} ft. That's the height your airplane performs as if it were at.")),
        (r"(?:AO|A0)2A?\b", lambda m: add(m[0], ask=("What does this say about the station?", "It's automatic, and can tell rain from snow", ["It's 2 miles from the airport", "Two people checked this report", "It's altimeter sensor number 2"], "AO2 stations have a sensor for the type of precipitation. AO1 stations don't."))),
        (r"\$", lambda m: add(m[0], ask=("What is the dollar sign for?", "The station needs maintenance", ["You pay to use this airport", "The report is more than an hour old", "The weather is below VFR"], "The report is still usable, but a sensor may be off. Look more carefully."))),
    ]
    while s:
        for pat, fn in rules:
            m = re.match(pat + r"(?=\s|$)" if not pat.endswith(r"\b") else pat, s) or (re.match(pat, s) if "_PLACE" in pat or pat.startswith("(OCNL") or pat.startswith("(TS|CB") else None)
            if m and m.end():
                fn(m)
                s = s[m.end():].strip()
                break
        else:
            w, _, s = s.partition(" ")
            s = s.strip()
            if _FLAGS.get(w):
                add(w, _FLAGS[w])
            elif out and out[-1].get("free"):
                out[-1]["tok"] += " " + w
            else:
                add(w, "A plain-language or local remark that Rho doesn't decode. The Aeronautical Information Manual, chapter 7, lists the standard ones.")
                out[-1]["free"] = True
    return out


# ── TAF ───────────────────────────────────────────────────────────────────────

PRACTICE_TAF = [
    ("TAF KXYZ 121130Z 1212/1312 09008KT P6SM FEW040 FM121600 13012G20KT P6SM SCT035 BKN060 TEMPO 1218/1222 3SM TSRA BKN020CB FM130000 11006KT P6SM SCT050 FM130700 00000KT 2SM BR SCT008", "Practice field"),
    ("TAF KXYZ 122330Z 1300/1324 25010KT 6SM -SHRA BKN025 FM130500 31014G24KT P6SM OVC015 PROB30 1306/1310 2SM SHRA BR OVC008 FM131400 33010KT P6SM SCT040 WS020/33045KT", "Practice field"),
    ("TAF AMD KXYZ 121415Z 1214/1312 VRB03KT 1/2SM FG VV002 FM121500 18005KT 3SM BR BKN010 FM121800 19010KT P6SM SCT040 FM130300 16005KT P6SM SKC", "Practice field"),
]


def _when(t):
    """'3006' -> 'day 30, 06:00Z'"""
    d, h = int(t[:2]), int(t[2:4])
    return f"the end of day {d}" if h == 24 else f"day {d}, {h:02d}:{t[4:6] if len(t) > 4 else '00'}Z"


def split_taf(raw):
    """(header tokens, [{"kind", "tok", "from", "to", "body"}])"""
    toks = raw.strip().rstrip("=").split()
    head = []
    while toks and not re.match(r"^\d{4}/\d{4}$", toks[0]):
        head.append(toks.pop(0))
    if not toks:
        return head, []
    a, b = toks[0].split("/")
    groups = [{"kind": "BASE", "tok": toks.pop(0), "from": a, "to": b, "end": b, "body": []}]
    i = 0
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if re.match(r"^FM\d{6}$", t):
            groups.append({"kind": "FM", "tok": t, "from": t[2:], "to": b, "body": []})
        elif t in ("TEMPO", "BECMG", "PROB30", "PROB40") and (re.match(r"^\d{4}/\d{4}$", nxt) or nxt == "TEMPO"):
            j = i + 1 if nxt != "TEMPO" else i + 2
            if j < len(toks) and re.match(r"^\d{4}/\d{4}$", toks[j]):
                x, y = toks[j].split("/")
                groups.append({"kind": t, "tok": " ".join(toks[i:j + 1]), "from": x, "to": y, "body": []})
                i = j
        else:
            groups[-1]["body"].append(t)
        i += 1
    last = None
    for g in groups:                         # an FM group runs until the next one starts
        if g["kind"] in ("BASE", "FM"):
            if last:
                last["to"] = g["from"]
            last = g
    return head, groups


def _clock(t):
    return int(t[:2]) * 24 + int(t[2:4]) + (int(t[4:6]) / 60 if len(t) > 4 else 0)


def taf_ok(raw):
    head, gs = split_taf(raw)
    return bool(gs) and "QNH" not in raw and bool(re.search(r"\b\d{6}Z\b", " ".join(head))) and re.search(r"KT\b", " ".join(gs[0]["body"])) is not None and re.search(r"SM\b", " ".join(gs[0]["body"])) is not None


def taf_tricky(raw):
    return len(split_taf(raw)[1]) > 2


def build_taf(raw, name, decode, ask, category):
    """decode: metar_game's element decoder. ask: metar_game._question. category: ceiling, miles -> flight category."""
    rng = random.Random(raw)
    head, groups = split_taf(raw)
    pieces, plain, conds = [], [], []

    def put(tok, note=None, q=None):
        pieces.append({"tok": tok, "note": note or "", "question": q})

    for t in head:
        if t == "TAF":
            put(t, "TAF: the forecast for within 5 miles of the airport. Usually issued four times a day, for 24 or 30 hours.")
        elif t in ("AMD", "COR"):
            put(t, "Amended: the forecast changed enough to replace the last one." if t == "AMD" else "Corrected.")
        elif re.match(r"^\d{6}Z$", t):
            put(t, f"Issued on {_when(t[:4] + t[4:6])}.")
        else:
            put(t, f"The airport: {name}.")
    seen = set()
    for n, g in enumerate(groups):
        a, b, k = _when(g["from"]), _when(g["to"]), g["kind"]
        if k == "BASE":
            q = ask(rng, "What do these eight digits mean?", f"Valid from {a} to {_when(g['end'])}", [f"Issued at {g['tok'][:2]}:{g['tok'][2:4]}Z, expires at {g['tok'][5:7]}:{g['tok'][7:]}Z", f"Runways {g['tok'][:2]} and {g['tok'][5:7]} are in use", f"Valid for {g['tok'][2:4]} hours"], "Day and hour it starts, then day and hour it ends, all in Zulu. An ending hour of 24 means midnight at the end of that day.")
        elif k == "FM":
            q = ask(rng, "What happens here?", f"From {a}, everything changes to what follows", [f"Until {a}, expect what follows", f"At {a}, conditions change for less than an hour", f"Flight may continue from {a}"], "FM means from: a quick, complete change at that time. It replaces the earlier line.")
        elif k == "TEMPO":
            q = ask(rng, "What does TEMPO promise?", f"Between {a} and {b}, this comes and goes, under an hour at a time", [f"From {a} on, this replaces the main forecast", f"Temperatures change between {a} and {b}", "This part of the forecast is only a draft"], "TEMPO is temporary: less than an hour at a time, and less than half of the period in total. Plan as if it will be there when you arrive.")
        elif k == "BECMG":
            q = ask(rng, "What does BECMG mean?", f"A gradual change, finished by {b}", [f"A sudden change at {a}", "It comes and goes", "A change that might not happen"], "BECMG is becoming: a slow change over the period, and then it stays.")
        else:
            pct = k[4:]
            q = ask(rng, "How likely is this?", f"{pct}% chance between {a} and {b}", [f"{100 - int(pct)}% chance between {a} and {b}", f"It lasts {pct} minutes", f"Probably at {pct} minutes past each hour"], "PROB30 is a 30% chance. Your go/no-go should allow for it.")
        lead = {"BASE": f"From {a}: ", "FM": f"From {a}: ", "TEMPO": f"At times between {a} and {b}: ", "BECMG": f"Gradually by {b}: "}.get(k, f"{k[4:]}% chance between {a} and {b}: ")
        put(g["tok"], None if k not in seen else lead.rstrip(": ") + ".", q if k not in seen else None)
        first = k not in seen
        seen.add(k)
        body, words, ceil, vis = [t for t in g["body"]], [], None, None
        sub = decode("KXXX " + " ".join(t for t in body if not re.match(r"^(WS\d|NSW|TX|TN|AMD|NIL)", t)))
        by = {}
        for p in sub["pieces"][1:]:
            by.setdefault(p["tok"].split()[0], p)
        i = 0
        while i < len(body):
            t = body[i]
            m = re.match(r"^WS(\d{3})/(\d{3})(\d{2,3})KT$", t)
            if m:
                put(t, None, ask(rng, "What is this warning?", f"Wind shear below {int(m[1]) * 100:,} ft: the wind there is {m[2]}\u00b0 at {int(m[3])} knots", [f"Wind gusts to {int(m[3])} knots on the ground", f"Weather station {int(m[1])}: wind {m[2]}\u00b0 at {int(m[3])}", f"Winds aloft at {int(m[1]) * 1000:,} ft"], "WS is low-level wind shear: height in hundreds of feet, then the wind at the top of it. Expect a sudden change in airspeed on climb or approach."))
                words.append(f"Wind shear below {int(m[1]) * 100:,} ft.")
            elif t == "NSW":
                put(t, "No significant weather: the rain, fog or other weather in the last line has ended.")
                words.append("The earlier weather ends.")
            elif t in by:
                p = by[t]
                i += len(p["tok"].split()) - 1
                qq = p["question"]
                keep = qq and (n == 0 or (first and re.search(r"TS|RA|SN|FG|BR|DZ|SM$", p["tok"]) and k != "BASE"))
                put(p["tok"], p["note"] or (None if keep else f"{qq['options'][qq['answer']]}." if qq else "An extra group that Rho doesn't decode."), qq if keep else None)
            else:
                put(t, "An extra group that Rho doesn't decode.")
            i += 1
        ceil, vis = sub["ceiling"], sub["vis"]
        text = (sub["plain"] + " " + " ".join(words)).strip()
        plain.append(lead + text)
        conds.append({"g": g, "text": text, "ceil": ceil, "vis": vis})

    finals = []
    main = [c for c in conds if c["g"]["kind"] in ("BASE", "FM") and _clock(c["g"]["to"]) - _clock(c["g"]["from"]) >= 1.5]
    if len({c["text"] for c in main}) >= 2:
        c = rng.choice(main[1:])
        h = int(_clock(c["g"]["from"])) + max(1, int((_clock(c["g"]["to"]) - _clock(c["g"]["from"])) / 2))
        at = f"day {h // 24}, {h % 24:02d}:00Z"
        others = [o["text"] for o in conds if o["text"] != c["text"]]
        finals.append(ask(rng, f"You plan to land at {at}. What's the main forecast then?", c["text"], others, f"Find the last FM time before {at}: that's {c['g']['tok']}. Then check whether a TEMPO or PROB line also covers that hour."))
        extra = next((o for o in conds if o["g"]["kind"] not in ("BASE", "FM") and _clock(o["g"]["from"]) <= h < _clock(o["g"]["to"])), None)
        if c["vis"] is not None and c["ceil"] != 3000 and c["vis"] != 5:
            cat = category(c["ceil"], c["vis"])
            finals.append({"q": f"What flight category is the main forecast at {at}?", "options": ["VFR", "MVFR (marginal)", "IFR", "LIFR (low IFR)"], "answer": ["VFR", "MVFR", "IFR", "LIFR"].index(cat),
                           "explain": f"Ceiling: {f'{c['ceil']:,} ft' if c['ceil'] is not None else 'none'}. Visibility: {'more than ' if c['vis'] > 6 else ''}{min(6, c['vis']):g} miles." + (f" But don't stop there: {extra['g']['tok']} also covers this hour, with {extra['text'][0].lower() + extra['text'][1:]}" if extra else "")})
    return {"raw": raw, "pieces": pieces, "finals": finals, "plain": " ".join(plain)}


# ── Pilot reports ─────────────────────────────────────────────────────────────

PRACTICE_PIREP = [
    ("XYZ UA /OV XYZ090015/TM 1522/FL065/TP C172/SK BKN045-TOP060/TA 12/WV 27025KT/TB LGT CHOP 040-060/RM SMOOTH ABOVE", "Practice field"),
    ("XYZ UUA /OV XYZ/TM 2140/FL030/TP PA28/TB SEV 020-040/RM LLWS +/-20 KT ON FINAL", "Practice field"),
    ("XYZ UA /OV XYZ270030/TM 0810/FL080/TP SR22/SK OVC050-TOP095/TA M06/IC LGT-MOD RIME 060-090", "Practice field"),
    ("XYZ UA /OV XYZ180010/TM 1745/FLDURC/TP C182/WX FV03SM HZ/TB NEG/RM BASES 022", "Practice field"),
]
_AMT = {"NEG": "none", "SMTH": "smooth", "LGT": "light", "MOD": "moderate", "SEV": "severe", "EXTRM": "extreme", "EXTM": "extreme", "TRACE": "trace", "TRC": "trace", "HVY": "heavy", "OCNL": "now and then", "INTMT": "on and off", "CONS": "constant", "COSN": "constant", "CONT": "constant",
        "CHOP": "chop", "CAT": "clear air turbulence", "RIME": "rime ice", "CLR": "clear ice", "MXD": "mixed ice", "MX": "mixed ice", "TURB": "turbulence", "MTN": "mountain", "WAVE": "wave", "BLO": "below", "ABV": "above", "ISOL": "isolated"}


def _amt(s):
    out = []
    for w in s.split():
        r = re.match(r"^(\d{3})-(\d{3})$", w)
        if r:
            out.append(f"from {int(r[1]) * 100:,} to {int(r[2]) * 100:,} ft")
        elif re.match(r"^\d{3}$", w):
            out.append(f"at {int(w) * 100:,} ft" if not out or out[-1] not in ("below", "above") else f"{int(w) * 100:,} ft")
        else:
            out.append(" to ".join(_AMT.get(x, x) for x in w.split("-")))
    return " ".join(out)


def build_pirep(raw, ask):
    rng = random.Random(raw)
    parts = [p.strip() for p in raw.strip().split("/")]
    # Slashes also appear inside remarks (+/-), so only split on known fields
    fields = re.split(r"\s*/(?=(?:OV|TM|FL|TP|SK|WX|TA|WV|TB|IC|RM)\b|FL\d|FLDUR|FLUNK)", raw.strip())
    pieces, plain = [], []

    def put(tok, note=None, q=None):
        pieces.append({"tok": tok, "note": note or "", "question": q})

    head = fields[0].split()
    urgent = "UUA" in head
    for t in head:
        if t in ("UA", "UUA"):
            put(t, None, ask(rng, "What kind of report is this?", "An urgent pilot report" if urgent else "A routine pilot report", ["An airport closure", "A forecast", "A routine pilot report" if urgent else "An urgent pilot report"], "UA is routine. UUA is urgent: severe turbulence or icing, hail, low-level wind shear, volcanic ash or a tornado."))
        else:
            put(t, "The station that passed the report on.")
    plain.append("Urgent pilot report." if urgent else "Routine pilot report.")
    for f in fields[1:]:
        k, v = f[:2], f[2:].strip()
        tok = "/" + f
        if k == "OV":
            m = re.match(r"^([A-Z]{3,4})\s?(\d{3})(\d{3})$", v)
            if m:
                right = f"{int(m[3])} NM from {m[1]}, on the {m[2]}\u00b0 radial"
                put(tok, None, ask(rng, "Where was the airplane?", right, [f"{int(m[2])} NM from {m[1]}, on the {m[3]}\u00b0 radial", f"Over {m[1]} at {int(m[2]) * 100:,} ft", f"Flying from {m[1]} on a heading of {m[2]}\u00b0"], "OV is over: a station, then three digits for direction (magnetic) and three for distance in nautical miles."))
                plain.append(right + ".")
            else:
                put(tok, f"Position: over {v}.")
                plain.append(f"Over {v}.")
        elif k == "TM":
            put(tok, f"Time of the report: {v[:2]}:{v[2:4]}Z.")
            plain.append(f"At {v[:2]}:{v[2:4]}Z.")
        elif k == "FL":
            if re.match(r"^\d{3}$", v):
                put(tok, None, ask(rng, "How high was it?", f"{int(v) * 100:,} ft MSL", [f"{int(v) * 1000:,} ft MSL", f"{int(v) * 100:,} ft above the ground", f"{int(v)} ft MSL"], "Height in hundreds of feet above sea level. PIREPs use FL even at low altitudes."))
                plain.append(f"At {int(v) * 100:,} ft.")
            else:
                put(tok, {"DURC": "During the climb.", "DURD": "During the descent.", "UNKN": "The height isn't known."}.get(v, f"Height: {v}."))
        elif k == "TP":
            put(tok, f"Type of airplane: {v}. Light turbulence for a jet can be moderate for a trainer.")
            plain.append(f"Airplane: {v}.")
        elif k == "SK":
            v = v.replace("SFC-", "SFC to ") if "SKC" in v else v
            m = re.findall(r"(FEW|SCT|BKN|OVC|SKC|CLR)(\d{3})?(?:-(\d{3}))?(?:-?TOPS?(\d{3}))?", v)
            word = {"FEW": "few clouds", "SCT": "scattered clouds", "BKN": "broken clouds", "OVC": "overcast", "SKC": "clear sky", "CLR": "clear sky"}
            txt = "; ".join(word[a] + (f", base {int(b) * 100:,} ft" if b else "") + (f", top {int(c or d) * 100:,} ft" if (c or d) else "") for a, b, c, d in m) or v
            if m and m[0][1] and (m[0][2] or m[0][3]):
                b, t = int(m[0][1]) * 100, int(m[0][2] or m[0][3]) * 100
                put(tok, None, ask(rng, "What did the pilot see?", f"{word[m[0][0]].capitalize()}: base {b:,} ft, top {t:,} ft MSL", [f"{word[m[0][0]].capitalize()}: base {b:,} ft, top {t:,} ft above the ground", f"{word[m[0][0]].capitalize()} {t - b:,} ft above the airplane", f"{word[m[0][0]].capitalize()}: base {t:,} ft, top {b:,} ft MSL"], "Bases and tops from a pilot are above sea level. A METAR's cloud heights are above the airport, and never show the tops."))
            else:
                put(tok, f"Sky: {txt}.")
            plain.append(f"Sky: {txt}.")
        elif k in ("TB", "IC"):
            what, txt = ("turbulence", _amt(v)) if k == "TB" else ("icing", _amt(v))
            none = txt.startswith("none")
            right = f"No {what}" if none else f"{what.capitalize()}: {txt}"
            other = "icing" if k == "TB" else "turbulence"
            alt = "severe" if "severe" not in txt else "light"
            put(tok, None, ask(rng, "What did the pilot report?", right, [f"{other.capitalize()}: {txt}" if not none else f"{what.capitalize()} wasn't checked", f"{what.capitalize()}: {alt}" if not none else f"{what.capitalize()}: moderate", f"{what.capitalize()} is forecast later" if not none else "The sensor is broken"],
                "NEG means none was found, which is useful too. " * none + ("Chop is quick, even bumps, like a rough road. Turbulence changes your height or attitude." if k == "TB" else "Rime is rough and milky. Clear ice is smooth, heavy and hard to see. A trainer isn't certified for either.")))
            plain.append(right + ".")
        elif k == "TA":
            c = int(re.sub(r"[^\d]", "", v) or 0) * (-1 if v.startswith("M") or v.startswith("-") else 1)
            put(tok, f"Air temperature: {c}\u00b0C." + (" At or below freezing: ice is possible in cloud." if c <= 0 else ""))
            plain.append(f"Temperature {c}\u00b0C.")
        elif k == "WV":
            m = re.match(r"^(\d{3})(\d{2,3})", v)
            put(tok, f"Wind at that height: from {m[1]}\u00b0 at {int(m[2])} knots." if m else f"Wind: {v}.")
            plain.append(f"Wind from {m[1]}\u00b0 at {int(m[2])} knots." if m else "")
        elif k == "WX":
            m = re.search(r"FV(\d{2})", v)
            put(tok, (f"Flight visibility {int(m[1])} miles. " if m else "") + "Weather the pilot saw: " + (re.sub(r"FV\d{2}(SM)?\s*", "", v) or "nothing else") + ".")
        elif k == "RM":
            put(tok, "Remarks, in the reporter's own shorthand. " + ("LLWS is low-level wind shear: airspeed jumped near the ground. " if "LLWS" in v else "") + ("Z and three letters is the air traffic center that passed it on." if re.search(r"\bZ[A-Z]{2}", v) else ""))
            plain.append(f"Remarks: {v}.")
        else:
            put(tok, "A part Rho doesn't decode.")
    return {"raw": raw, "pieces": pieces, "finals": [], "plain": " ".join(p for p in plain if p)}


def pirep_ok(raw):
    return bool(re.search(r"\bU?UA\b", raw)) and all(f"/{k}" in raw for k in ("OV", "TM", "FL", "TP")) and bool(re.search(r"/(TB|IC|SK)", raw))


# ── Shorthand ─────────────────────────────────────────────────────────────────

SHORTHAND = [
    ("Sky", "SKC:Sky clear, seen by a person|CLR:No clouds below 12,000 ft, seen by a machine|FEW:1 to 2 eighths of the sky|SCT:Scattered, 3 to 4 eighths|BKN:Broken, 5 to 7 eighths. A ceiling|OVC:Overcast, the whole sky. A ceiling|VV:Vertical visibility into a hidden sky. A ceiling|CB:Cumulonimbus, a thunderstorm cloud|TCU:Towering cumulus|CIG:Ceiling|AGL:Above ground level|MSL:Above mean sea level"),
    ("Weather", "RA:Rain|DZ:Drizzle|SN:Snow|SG:Snow grains|PL:Ice pellets|GR:Hail|GS:Small hail or snow pellets|IC:Ice crystals. In a PIREP, icing|UP:Unknown precipitation|BR:Mist|FG:Fog|HZ:Haze|FU:Smoke|DU:Widespread dust|SA:Sand|VA:Volcanic ash|SQ:Squall|FC:Funnel cloud. +FC is a tornado or waterspout|PO:Dust whirls|SS:Sandstorm|DS:Dust storm"),
    ("Describing the weather", "-:Light|+:Heavy|(no sign):Moderate|VC:In the vicinity, 5 to 10 miles away|TS:Thunderstorm|SH:Showers|FZ:Freezing|BL:Blowing, above 6 ft|DR:Low drifting, under 6 ft|MI:Shallow|BC:Patches|PR:Partial"),
    ("Report words", "METAR:Routine hourly weather report|SPECI:Special report, when the weather changes quickly|AUTO:Made by a machine alone|COR:Corrected|RMK:Remarks follow|AO1:Automatic, can't tell rain from snow|AO2:Automatic, can tell rain from snow|KT:Knots|G:Gusting to|VRB:Variable direction|SM:Statute miles|M:Minus, or less than|P:More than|R14/2000FT:Runway visual range on runway 14|A3002:Altimeter 30.02 inches|Q1016:Altimeter 1016 hectopascals, used outside the US|Z:Zulu, UTC time|$:Station needs maintenance"),
    ("Remarks", "SLP:Sea level pressure|PK WND:Peak wind|WSHFT:Wind shift|FROPA:Front passed|PRESRR:Pressure rising rapidly|PRESFR:Pressure falling rapidly|RAB15E30:Rain began at :15, ended at :30|LTG:Lightning|OCNL:Now and then|FRQ:Often|DSNT:Distant, more than 10 miles|OHD:Overhead|MOV:Moving|LTL:Little|T01560094:Exact temperature and dew point|P0003:Rain in the last hour, in hundredths of an inch|5xxxx:Pressure trend, last 3 hours|6xxxx:Rain, last 3 or 6 hours|7xxxx:Rain, last 24 hours|1xxxx:6-hour high temperature|2xxxx:6-hour low temperature|4xxxxxxxx:24-hour high and low|VIRGA:Rain that evaporates before the ground|ACSL:Lenticular cloud, mountain wave|SLPNO:Sea level pressure missing|TSNO:Lightning sensor out|PWINO:Precipitation sensor out|VISNO:Visibility sensor out|RVRNO:Runway visual range missing"),
    ("Forecasts", "TAF:Airport forecast, within 5 miles|AMD:Amended|FM:From this time, everything changes|TEMPO:Comes and goes, under an hour at a time|BECMG:Gradual change|PROB30:30% chance|PROB40:40% chance|P6SM:More than 6 miles|NSW:No significant weather, the earlier weather ended|WS020/18045KT:Wind shear below 2,000 ft|CNL:Cancelled|NIL:None issued|AIRMET:Hazards for light aircraft|G-AIRMET:The graphical AIRMET|SIERRA:IFR and mountain obscuration|TANGO:Turbulence, strong surface wind, wind shear|ZULU:Icing and freezing levels|SIGMET:Severe weather for all aircraft|CONVECTIVE SIGMET:Thunderstorm warning|CWA:Center weather advisory, next 2 hours|LLWS:Low-level wind shear"),
    ("Pilot reports", "UA:Routine pilot report|UUA:Urgent pilot report|/OV:Over, the position|/TM:Time, Zulu|/FL:Height, hundreds of feet MSL|/TP:Type of airplane|/SK:Sky, bases and tops MSL|/WX:Visibility and weather|/FV:Flight visibility|/TA:Air temperature, Celsius|/WV:Wind|/TB:Turbulence|/IC:Icing|/RM:Remarks|NEG:None found|LGT:Light|MOD:Moderate|SEV:Severe|EXTRM:Extreme|CHOP:Quick, even bumps|CAT:Clear air turbulence|RIME:Rough, milky ice|CLR (after /IC):Clear, heavy ice|MXD:Mixed ice|INTMT:On and off|CONS:Constant|DURC:During climb|DURD:During descent"),
    ("NOTAMs", "AD:Airport|AP:Airport|RWY:Runway|TWY:Taxiway|APRON:Parking area|CLSD:Closed|OBST:Obstacle|LGTD:Lighted|OTS or U/S:Out of service|UNUSBL:Unusable|AVBL:Available|WIP:Work in progress|WEF:With effect from|TIL:Until|EST:Estimated|PERM:Permanent|DLY:Daily|SR-SS:Sunrise to sunset|BTN:Between|WI:Within|FICON:Runway surface condition|THR:Threshold|DTHR:Displaced threshold|PAPI:Glide path lights|REIL:Runway end lights|NAV:Navigation aid|VOR:Radio beacon for direction|ILS:Instrument landing system|SVC:Service|TWR:Tower|TFR:Temporary flight restriction|PPR:Permission needed before you arrive|ACFT:Aircraft|PJE:Parachute jumping|UAS:Drones|BIRD:Bird activity"),
]


def find_shorthand(text=""):
    t = text.strip().upper()
    out = []
    for group, rows in SHORTHAND:
        items = [r.split(":", 1) for r in rows.split("|")]
        hit = [(a, b) for a, b in items if not t or t in a.upper() or t in b.upper()]
        if hit:
            out.append((group, sorted(hit, key=lambda x: x[0].upper() != t)))
    return out
