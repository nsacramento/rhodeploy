"""
Rho — training diagrams, drawn for Rho as SVG strings (shown with st.image).

get(name, aircraft) -> SVG string or None.   NAMES lists every diagram.
"""

INK, MUTE, BLUE, RED, GREEN, AMBER = "#1e293b", "#64748b", "#1d4ed8", "#c62828", "#15803d", "#b45309"
_F = "font-family='Helvetica,Arial,sans-serif'"


def _esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def T(x, y, t, size=14, fill=INK, anchor="start", bold=False, extra=""):
    return "<text x='%s' y='%s' %s font-size='%s' fill='%s' text-anchor='%s'%s %s>%s</text>" % (
        x, y, _F, size, fill, anchor, " font-weight='700'" if bold else "", extra, _esc(t))


def L(x1, y1, x2, y2, c=INK, w=2.5, arrow=False, dash=None):
    return "<line x1='%s' y1='%s' x2='%s' y2='%s' stroke='%s' stroke-width='%s'%s%s/>" % (
        x1, y1, x2, y2, c, w, " marker-end='url(#a%s)'" % c[1:] if arrow else "",
        " stroke-dasharray='%s'" % dash if dash else "")


def P(d, c=INK, w=2.5, fill="none", arrow=False, dash=None):
    return "<path d='%s' fill='%s' stroke='%s' stroke-width='%s' stroke-linejoin='round'%s%s/>" % (
        d, fill, c, w, " marker-end='url(#a%s)'" % c[1:] if arrow else "",
        " stroke-dasharray='%s'" % dash if dash else "")


def R(x, y, w, h, fill, stroke="none", sw=2, rx=0):
    return "<rect x='%s' y='%s' width='%s' height='%s' rx='%s' fill='%s' stroke='%s' stroke-width='%s'/>" % (
        x, y, w, h, rx, fill, stroke, sw)


def C(x, y, r, fill, stroke="none", sw=2):
    return "<circle cx='%s' cy='%s' r='%s' fill='%s' stroke='%s' stroke-width='%s'/>" % (x, y, r, fill, stroke, sw)


def plane(x, y, rot=0, s=0.6, c=BLUE):
    return ("<g transform='translate(%s %s) rotate(%s) scale(%s)' fill='%s'>"
            "<path d='M0 -22 C3 -22 4 -16 4 -11 L4 -6 L26 5 L26 10 L4 5 L3 15 L10 20 L10 23 L0 21 L-10 23 "
            "L-10 20 L-3 15 L-4 5 L-26 10 L-26 5 L-4 -6 L-4 -11 C-4 -16 -3 -22 0 -22 Z'/></g>" % (x, y, rot, s, c))


def side(x, y, pitch=0, s=1.0, c=BLUE):
    """Side-view airplane pointing right; pitch up is positive."""
    return ("<g transform='translate(%s %s) rotate(%s) scale(%s)'>"
            "<path d='M-34 -2 L-42 -16 L-34 -16 L-24 -4 L4 -6 L10 -12 L20 -12 L26 -4 L36 -2 L36 5 L28 8 L-10 8 Z' "
            "fill='%s'/><rect x='0' y='-15' width='24' height='3.5' fill='%s'/>"
            "<circle cx='22' cy='13' r='3.5' fill='%s'/><circle cx='4' cy='13' r='3.5' fill='%s'/></g>"
            % (x, y, -pitch, s, c, c, INK, INK))


def svg(w, h, body, title):
    defs = "".join("<marker id='a%s' viewBox='0 0 10 10' refX='8' refY='5' markerWidth='6' markerHeight='6' "
                   "orient='auto-start-reverse'><path d='M0 0 L10 5 L0 10 z' fill='%s'/></marker>" % (c[1:], c)
                   for c in (INK, MUTE, BLUE, RED, GREEN, AMBER))
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' width='%d' height='%d' role='img'>"
            "<title>%s</title><defs>%s</defs><rect width='%d' height='%d' rx='10' fill='#ffffff'/>%s</svg>"
            % (w, h, w, h, _esc(title), defs, w, h, body))


def pattern(ac):
    vy = "Vy %s kt" % ac["vy"] if ac.get("vy") else "Vy"
    s = (ac.get("model") == "172S")
    b = R(300, 170, 76, 250, "#475569", rx=3) + L(338, 185, 338, 405, "#fff", 3, dash="16 14")
    b += P("M338 160 V70 H620 V520 H338 V432", BLUE, 4, arrow=True)
    b += plane(338, 115, 0) + plane(480, 70, 90) + plane(620, 200, 180) + plane(480, 520, 270) + plane(338, 475, 0)
    b += T(318, 60, "Departure / upwind", 15, BLUE, "end", True)
    for i, t in enumerate(["Full power", vy, "Turn at 500 ft" if s else "Turn within 300 ft", "" if s else "of pattern altitude"]):
        b += T(318, 82 + 19 * i, t, 13, INK, "end")
    b += T(480, 40, "Crosswind", 15, BLUE, "middle", True) + T(480, 104, "about 3 seconds, then turn" if s else "keep climbing", 13, INK, "middle")
    b += T(640, 150, "Downwind", 15, BLUE, "start", True)
    for i, t in enumerate(["Level at pattern altitude", "2,100 rpm" if s else "Cruise-pattern power", "Before-landing check"]):
        b += T(640, 171 + 19 * i, t, 13)
    b += L(384, 400, 606, 400, MUTE, 2, dash="5 6")
    b += T(640, 382, "Abeam the numbers", 15, BLUE, "start", True)
    for i, t in enumerate(["1,700 rpm" if s else "Power back", "Flaps 10 below 110 kt" if s else "First flaps below Vfe", "Descend 500 ft/min"]):
        b += T(640, 403 + 19 * i, t, 13)
    b += L(376, 420, 606, 508, MUTE, 2, dash="5 6") + T(520, 468, "45", 13, MUTE)
    b += T(480, 552, "Base", 15, BLUE, "middle", True) + T(480, 572, "About 600 ft, flaps 20 below 85 kt" if s else "More flaps", 13, INK, "middle")
    b += T(480, 590, "Look down final before you turn", 13, INK, "middle")
    b += T(318, 462, "Final", 15, BLUE, "end", True)
    for i, t in enumerate(["65 kt" if s else "Approach speed", "Flaps 30 below 85 kt" if s else "Landing flaps", "Stable or go around"]):
        b += T(318, 482 + 19 * i, t, 13, INK, "end")
    return svg(820, 610, b + T(20, 595, "Right-hand pattern shown, as in the notes. Left turns are standard.", 12, MUTE), "Traffic pattern")


def emergency_pattern(ac):
    b = R(330, 150, 110, 190, "#dcfce7", GREEN) + T(385, 250, "Field", 16, GREEN, "middle", True)
    for x in (355, 385, 415):
        b += L(x, 30, x, 82, MUTE, 3, True)
    b += T(438, 60, "Wind", 15, MUTE, "start", True)
    b += P("M500 330 C530 170 460 105 385 105 C290 105 250 190 250 300 C250 380 300 420 385 420 V350", RED, 4, arrow=True)
    b += plane(500, 330, 10, 0.6, RED) + plane(250, 280, 180, 0.6, RED)
    b += T(230, 240, "Abeam the field", 14, INK, "end", True) + T(230, 260, "about 1,000 ft AGL", 14, INK, "end")
    b += T(385, 448, "Land into the wind", 15, RED, "middle", True)
    b += T(520, 300, "Glide speed first", 14, INK, "start", True)
    b += T(520, 320, ("%s kt" % ac["vg"]) if ac.get("vg") else "best glide", 14)
    return svg(720, 470, b, "Emergency landing pattern")


def stall_power_off(ac):
    b = L(20, 270, 700, 270, "#cbd5e1", 3)
    b += P("M40 90 H210 C280 92 300 118 350 140 C400 160 420 150 450 150 C480 152 500 190 530 196 C590 200 630 150 690 110", BLUE, 3, dash="7 6")
    b += side(90, 80, 0) + side(230, 82, 4) + side(352, 132, -7) + side(450, 138, 18, c=RED) + side(545, 190, -8) + side(660, 122, 9, c=GREEN)
    for x, a, t in ((90, "Slow down", "1,500-1,700 rpm"), (222, "Flaps", "10, 20, 30"), (345, "Descend", "at 60 kt"),
                    (450, "Idle, nose up", "until it stalls"), (560, "Nose down", "full power"), (665, "Climb", "flaps 20, 10, 0")):
        b += T(x, 236, a, 13, INK, "middle", True) + T(x, 254, t, 12, MUTE, "middle")
    return svg(740, 285, b, "Power-off stall profile")


def stall_power_on(ac):
    b = L(20, 270, 700, 270, "#cbd5e1", 3)
    b += P("M40 170 H290 C360 166 390 110 440 82 C470 70 490 90 520 118 C560 140 620 110 700 70", BLUE, 3, dash="7 6")
    b += side(90, 160, 0) + side(250, 160, 7) + side(400, 104, 20) + side(462, 66, 24, c=RED) + side(545, 124, -8) + side(655, 86, 9, c=GREEN)
    for x, a, t in ((90, "Slow down", "1,500-1,700 rpm"), (245, "Rotation speed", "hold altitude"), (385, "Full power", "right rudder, pitch up"),
                    (520, "Nose down", "at the stall"), (650, "Climb away", "wings level")):
        b += T(x, 236, a, 13, INK, "middle", True) + T(x, 254, t, 12, MUTE, "middle")
    return svg(740, 285, b, "Power-on stall profile")


def climb_descent(ac):
    vy = ("Vy %s kt" % ac["vy"]) if ac.get("vy") else "Vy"
    b = P("M40 190 H150 C190 188 260 90 320 70 H430 C480 72 560 160 610 180 H700", BLUE, 3, dash="7 6")
    b += side(90, 178) + side(235, 126, 14, c=GREEN) + side(375, 58) + side(520, 116, -7, c=AMBER) + side(660, 168)
    for x, y, a, t in ((190, 60, "Climb", "full power, " + vy), (375, 105, "Level off", "nose down, then power back"), (590, 80, "Descend", "2,100 rpm or less")):
        b += T(x, y, a, 14, INK, "middle", True) + T(x, y + 18, t, 12, MUTE, "middle")
    return svg(740, 215, b, "Climb and descent")


def papi(ac):
    b = T(250, 32, "PAPI", 16, INK, "middle", True) + T(560, 32, "VASI (2-bar)", 16, INK, "middle", True)
    rows = [("Too high", 4), ("Slightly high", 3), ("On glide path", 2), ("Slightly low", 1), ("Too low", 0)]
    vasi = {"Too high": ("w", "w"), "On glide path": ("r", "w"), "Too low": ("r", "r")}
    for i, (t, w) in enumerate(rows):
        y = 66 + i * 50
        if t == "On glide path":
            b += R(10, y - 24, 690, 48, "#ecfdf5", rx=8)
        b += T(24, y + 5, t, 15, INK, "start", t == "On glide path")
        for k in range(4):
            b += C(190 + k * 40, y, 13, "#ffffff" if k < w else "#dc2626", INK)
        if t in vasi:
            for k, c in enumerate(vasi[t]):
                for m in (0, 1, 2):
                    b += C(520 + m * 40, y - 10 + k * 21, 8.5, "#ffffff" if c == "w" else "#dc2626", INK, 1.6)
    return svg(710, 305, b + T(24, 297, "VASI top row is the far bar. Red over white, you're all right.", 12, MUTE), "PAPI and VASI")


def signs(ac):
    red, yel, blk = "#c62828", "#facc15", "#111111"
    items = [(red, "#fff", "4-22", "Hold short of this runway"), (yel, blk, "J \u2192", "Taxiway J is this way"),
             (red, "#fff", "4-APCH", "Hold: runway approach area"), (yel, blk, "\u2199 L", "Runway exit onto L"),
             (red, "#fff", "ILS", "Hold: ILS critical area"), (yel, blk, "22 \u2191", "To runway 22"),
             (red, "#fff", "no", "No entry"), (yel, blk, "\u2196 MIL", "Inbound: to the military ramp"),
             (blk, yel, "B", "You are on taxiway B"), (yel, blk, "hatch", "Taxiway ends"),
             (blk, yel, "22", "You are on runway 22"), (yel, blk, "hold", "Hold line: stop on the solid side"),
             (blk, "#fff", "4", "4,000 ft of runway left"), (yel, blk, "ils", "ILS hold line")]
    b = ""
    for i, (bg, fg, t, d) in enumerate(items):
        x, y = 16 + (i % 2) * 362, 16 + (i // 2) * 58
        b += R(x, y, 104, 44, bg, "#334155", 1.5, 4)
        if t == "no":
            b += C(x + 52, y + 22, 15, "none", "#fff", 3) + L(x + 43, y + 22, x + 61, y + 22, "#fff", 4)
        elif t == "hatch":
            for k in range(5):
                b += P("M%d %d l14 -36 h8 l-14 36 z" % (x + 6 + k * 18, y + 40), blk, 0.1, blk)
        elif t == "hold":
            b += L(x + 6, y + 9, x + 98, y + 9, blk, 3) + L(x + 6, y + 17, x + 98, y + 17, blk, 3)
            b += L(x + 6, y + 27, x + 98, y + 27, blk, 3, dash="12 8") + L(x + 6, y + 35, x + 98, y + 35, blk, 3, dash="12 8")
        elif t == "ils":
            b += L(x + 6, y + 14, x + 98, y + 14, blk, 3) + L(x + 6, y + 30, x + 98, y + 30, blk, 3)
            for k in (24, 30, 52, 58, 80, 86):
                b += L(x + k, y + 14, x + k, y + 30, blk, 3)
        else:
            b += T(x + 52, y + 31, t, 24, fg, "middle", True)
        b += T(x + 118, y + 28, d, 14)
    return svg(740, 430, b, "Airport signs")


def runway(ac):
    b = R(20, 90, 760, 110, "#374151")
    for k in range(4):
        b += P("M%d 98 l24 47 l-24 47" % (34 + k * 24), "#facc15", 6)
    b += R(142, 90, 5, 110, "#facc15")
    for x in (165, 205, 245):
        b += L(x, 145, x + 26, 145, "#fff", 3) + P("M%d 136 l10 9 l-10 9" % (x + 18), "#fff", 3)
    b += R(286, 90, 7, 110, "#fff")
    for k in range(8):
        b += R(304, 98 + k * 12.4 + (6 if k > 3 else 0), 52, 6, "#fff")
    b += T(0, 0, "R", 38, "#fff", "middle", True, "transform='translate(368 145) rotate(90)'")
    b += T(0, 0, "9", 38, "#fff", "middle", True, "transform='translate(402 145) rotate(90)'")
    b += L(426, 145, 776, 145, "#fff", 3, dash="30 24")
    for y in (104, 113, 122, 168, 177, 186):
        b += R(496, y - 3, 44, 5, "#fff")
    b += R(610, 106, 78, 22, "#fff") + R(610, 164, 78, 22, "#fff")
    b += L(147, 92, 780, 92, "#fff", 3) + L(147, 198, 780, 198, "#fff", 3)
    for x, tx, y0, y1, t, t2 in ((80, 80, 88, 62, "Chevrons", "not usable"), (289, 270, 88, 62, "Threshold bar", ""), (392, 400, 118, 62, "Runway number", "9 = about 090 magnetic"),
                                 (650, 650, 104, 62, "Aiming point", "about 1,000 ft in"), (215, 200, 156, 232, "Displaced threshold", "takeoff and rollout, no landing"),
                                 (330, 385, 194, 232, "Threshold markings", ""), (518, 540, 190, 232, "Touchdown zone", "every 500 ft"), (730, 715, 147, 232, "Centerline", "")):
        b += L(tx, y1 + (6 if y1 < 90 else -14), x, y0, RED, 1.6, True)
        b += T(tx, y1 - (18 if t2 and y1 < 90 else 0), t, 13, INK, "middle", True)
        if t2:
            b += T(tx, y1 - 2 if y1 < 90 else y1 + 17, t2, 12, MUTE, "middle")
    return svg(800, 265, b, "Runway markings")


def light_gun(ac):
    rows = [("Steady green", ["#16a34a"], "Cleared for takeoff", "Cleared to land"), ("Flashing green", ["#16a34a", "f"], "Cleared to taxi", "Return for landing"),
            ("Steady red", ["#dc2626"], "Stop", "Give way, keep circling"), ("Flashing red", ["#dc2626", "f"], "Clear the runway", "Airport unsafe, do not land"),
            ("Flashing white", ["#ffffff", "f"], "Return to start point", "Not used"), ("Red and green", ["#dc2626", "#16a34a"], "Extreme caution", "Extreme caution")]
    b = R(0, 0, 740, 44, INK, rx=10) + T(110, 28, "Signal", 15, "#fff", "start", True) + T(290, 28, "On the ground", 15, "#fff", "start", True) + T(500, 28, "In the air", 15, "#fff", "start", True)
    for i, (n, c, g, a) in enumerate(rows):
        y = 72 + i * 44
        if i % 2:
            b += R(0, y - 22, 740, 44, "#f8fafc")
        if len(c) == 2 and c[1] != "f":
            b += C(38, y, 12, c[0], INK, 1.5) + C(66, y, 12, c[1], INK, 1.5)
        else:
            b += C(52, y, 13, c[0], INK, 1.5)
            if "f" in c:
                for dx, dy in ((-24, -8), (-26, 6), (24, -8), (26, 6)):
                    b += L(52 + dx * 0.75, y + dy * 0.75, 52 + dx * 1.1, y + dy * 1.1, MUTE, 2)
        b += T(110, y + 5, n, 14, INK, "start", True) + T(290, y + 5, g, 14) + T(500, y + 5, a, 14)
    return svg(740, 322, b, "Light gun signals")


def fronts(ac):
    b = ""
    for i, (n, d) in enumerate((("Cold front", "fast, steep, showers and storms, then clearing"), ("Warm front", "slow, layered cloud, steady rain, low visibility"),
                                ("Stationary front", "neither side moves, a mix that can last days"), ("Occluded front", "cold front catches a warm front, a mix of both"))):
        y = 48 + i * 62
        cols = {0: (BLUE,), 1: (RED,), 2: (RED, BLUE), 3: ("#7e22ce",)}[i]
        b += L(20, y, 260, y, cols[-1], 4)
        for k in range(6):
            x = 34 + k * 38
            tri = i == 0 or (i in (2, 3) and k % 2)
            if tri:
                b += P("M%d %d l13 %d l13 %d z" % (x, y, 20 if i == 2 else -20, -20 if i == 2 else 20), "none", 0, cols[-1])
            else:
                b += P("M%d %d a13 13 0 0 1 26 0 z" % (x, y), "none", 0, cols[0])
        b += T(285, y - 3, n, 15, INK, "start", True) + T(285, y + 16, d, 13, MUTE)
    return svg(680, 265, b, "Weather fronts")


def high_low(ac):
    b = ""
    for cx, t, c, d, desc in ((180, "H", BLUE, 1, ("Air sinks and flows out", "clockwise, dry, clearer skies")), (540, "L", RED, 0, ("Air rises and flows in", "counterclockwise, cloud and rain"))):
        for r in (62, 88):
            b += C(cx, 110, r, "none", "#cbd5e1", 1.6)
        b += T(cx, 126, t, 46, c, "middle", True)
        for a in range(0, 360, 90):
            path = "M0 -75 A75 75 0 0 1 60 -45" if d else "M0 -75 A75 75 0 0 0 -60 -45"
            b += "<g transform='translate(%d 110) rotate(%d)'>%s</g>" % (cx, a, P(path, c, 4, arrow=True))
        b += T(cx, 226, desc[0], 14, INK, "middle", True) + T(cx, 245, desc[1], 13, MUTE, "middle")
    return svg(720, 260, b, "High and low pressure")


def forces(ac):
    b = side(180, 130, 0, 1.7)
    b += L(180, 88, 180, 24, GREEN, 5, True) + L(180, 160, 180, 224, RED, 5, True) + L(250, 130, 330, 130, BLUE, 5, True) + L(110, 130, 34, 130, AMBER, 5, True)
    b += T(194, 34, "Lift", 15, GREEN, "start", True) + T(194, 224, "Weight", 15, RED, "start", True) + T(300, 116, "Thrust", 15, BLUE, "middle", True) + T(60, 116, "Drag", 15, AMBER, "middle", True)
    b += "<g transform='rotate(12 560 120)'>" + P("M430 120 C440 84 520 80 690 120 C600 130 450 138 430 120 Z", INK, 2.5, "#e2e8f0") + L(430, 120, 690, 120, RED, 2, dash="7 5") + "</g>"
    b += L(380, 92, 436, 92, MUTE, 3, True) + T(376, 80, "Relative wind", 13, MUTE)
    b += L(433, 93, 700, 93, MUTE, 1.6, dash="4 5") + P("M640 93 A210 210 0 0 1 635 136", RED, 2.5)
    b += T(706, 122, "Angle", 13, RED, "start", True) + T(706, 138, "of attack", 13, RED, "start", True)
    b += L(520, 70, 535, 14, GREEN, 5, True) + T(550, 28, "Lift", 14, GREEN, "start", True) + T(560, 186, "Chord line (red dashes)", 13, INK, "middle")
    b += T(560, 212, "Too much angle of attack means a stall,", 13, INK, "middle", True) + T(560, 230, "at any airspeed or attitude", 13, INK, "middle", True)
    return svg(780, 245, b, "Four forces and angle of attack")


def vor(ac):
    cx, cy = 180, 170
    b = C(cx, cy, 140, "#111827") + C(cx, cy, 140, "none", "#94a3b8", 3)
    import math
    for k in range(0, 360, 10):
        a = math.radians(k - 90)
        r0 = 118 if k % 30 == 0 else 124
        b += L(round(cx + r0 * math.cos(a), 1), round(cy + r0 * math.sin(a), 1), round(cx + 134 * math.cos(a), 1), round(cy + 134 * math.sin(a), 1), "#fff", 2)
        if k % 30 == 0:
            t = {0: "N", 90: "E", 180: "S", 270: "W"}.get(k, str(k // 10))
            b += T(round(cx + 102 * math.cos(a), 1), round(cy + 102 * math.sin(a) + 6, 1), t, 16, "#fff", "middle", True)
    for k in range(-5, 6):
        if k:
            b += C(cx + k * 13, cy, 2.6, "#fff")
    b += C(cx, cy, 6, "none", "#fff", 2) + L(cx + 26, cy - 72, cx + 26, cy + 72, "#facc15", 4)
    b += T(cx - 40, cy - 34, "FROM", 12, "#fff", "middle", True) + P("M%d %d h16 l-8 10 z" % (cx - 48, cy - 26), "none", 0, "#fff")
    b += C(58, 292, 19, "#111827", "#94a3b8", 3) + T(58, 297, "OBS", 11, "#fff", "middle", True)
    for i, (h, t) in enumerate((("OBS knob", "picks the course you want"), ("TO / FROM", "does that course lead to or from the station?"),
                                ("Needle", "points toward the course line"), ("Here", "needle right: the course is to your right"), ("Each dot", "2 degrees off, 10 at full scale"))):
        b += T(345, 80 + i * 44, h, 15, BLUE, "start", True) + T(345, 98 + i * 44, t, 13)
    return svg(680, 330, b, "VOR indicator")


def headings(ac):
    steps = [("True course", "from the chart"), ("True heading", "correct for wind"), ("Magnetic heading", "variation"), ("Compass heading", "deviation card")]
    b = ""
    for i, (a, t) in enumerate(steps):
        x = 10 + i * 184
        b += R(x, 30, 160, 62, "#eff6ff", BLUE, 2, 8) + T(x + 80, 57, a, 15, BLUE, "middle", True) + T(x + 80, 78, t, 12.5, INK, "middle")
        if i < 3:
            b += L(x + 162, 61, x + 180, 61, INK, 3, True)
    return svg(740, 145, b + T(370, 124, "East is least (subtract). West is best (add).", 15, INK, "middle", True), "True to compass heading")


def cruise(ac):
    b = P("M180 30 A120 120 0 0 1 180 270 Z", BLUE, 2, "#dbeafe") + P("M180 30 A120 120 0 0 0 180 270 Z", AMBER, 2, "#fef3c7")
    b += T(180, 22, "0", 14, INK, "middle", True) + T(180, 290, "180", 14, INK, "middle", True)
    b += T(238, 136, "Odd", 18, BLUE, "middle", True) + T(238, 158, "+ 500 ft", 14, INK, "middle") + T(122, 136, "Even", 18, AMBER, "middle", True) + T(122, 158, "+ 500 ft", 14, INK, "middle")
    for i, (h, t) in enumerate((("Eastbound, 0 to 179", "3,500  5,500  7,500  9,500"), ("Westbound, 180 to 359", "4,500  6,500  8,500  10,500"), ("Applies", "above 3,000 ft AGL, by magnetic course"))):
        b += T(350, 84 + i * 62, h, 15, (BLUE, AMBER, INK)[i], "start", True) + T(350, 104 + i * 62, t, 14)
    return svg(680, 300, b, "VFR cruising altitudes")


def right_of_way(ac):
    b = ""
    for i, t in enumerate(("Converging", "Head-on", "Overtaking")):
        x = i * 240
        b += R(x + 8, 8, 224, 230, "#f8fafc", "#e2e8f0", 1.5, 8) + T(x + 120, 34, t, 15, INK, "middle", True)
    b += plane(60, 180, 45, 0.6, AMBER) + plane(180, 180, -45, 0.6, GREEN) + L(168, 166, 90, 88, GREEN, 3, True) + P("M72 166 C96 150 120 150 142 196", AMBER, 3, arrow=True)
    b += T(120, 226, "Give way to traffic on your right", 12.5, INK, "middle")
    b += plane(360, 60, 180, 0.6, AMBER) + plane(360, 186, 0, 0.6, AMBER) + P("M360 82 C358 108 338 116 320 124", AMBER, 3, arrow=True) + P("M360 166 C362 140 382 132 400 124", AMBER, 3, arrow=True)
    b += T(360, 226, "Both turn right", 12.5, INK, "middle")
    b += plane(590, 90, 0, 0.6, GREEN) + plane(590, 186, 0, 0.6, AMBER) + P("M594 166 C640 150 646 110 640 60", AMBER, 3, arrow=True)
    b += T(600, 226, "Pass on the right, well clear", 12.5, INK, "middle")
    return svg(720, 270, b + T(20, 260, "Green has the right of way. Amber moves.", 12.5, MUTE), "Right of way")


def asi(ac):
    import math
    v = {k: ac.get(k) for k in ("vs0", "vs1", "vfe", "vno", "vne")}
    if not all(v.values()):
        v = {"vs0": 40, "vs1": 48, "vfe": 85, "vno": 129, "vne": 163}
    top = v["vne"] + 20
    ang = lambda k: math.radians(-60 + 300.0 * (k - 20) / (top - 20))

    def pt(k, r):
        return round(170 + r * math.cos(ang(k)), 1), round(165 + r * math.sin(ang(k)), 1)

    def arc(a, z, r, c, w):
        big = 1 if ang(z) - ang(a) > math.pi else 0
        return P("M%s %s A%s %s 0 %d 1 %s %s" % (pt(a, r) + (r, r, big) + pt(z, r)), c, w)
    b = C(170, 165, 145, "#111827", "#94a3b8", 3)
    b += arc(v["vs1"], v["vno"], 126, "#22c55e", 12) + arc(v["vno"], v["vne"], 126, "#facc15", 12) + arc(v["vs0"], v["vfe"], 113, "#ffffff", 9)
    x1, y1 = pt(v["vne"], 106)
    x2, y2 = pt(v["vne"], 138)
    b += L(x1, y1, x2, y2, "#ef4444", 7)
    for k in range(40, int(top), 20):
        x, y = pt(k, 88)
        b += T(x, y + 5, k, 14, "#fff", "middle", True)
    b += T(170, 162, "KIAS", 13, "#fff", "middle")
    names = [("#94a3b8", "White arc", "flaps range: %s (Vs0) to %s (Vfe)" % (v["vs0"], v["vfe"])), ("#22c55e", "Green arc", "normal range: %s (Vs1) to %s (Vno)" % (v["vs1"], v["vno"])),
             ("#eab308", "Yellow arc", "smooth air only: %s to %s" % (v["vno"], v["vne"])), ("#ef4444", "Red line", "never exceed: %s (Vne)" % v["vne"])]
    for i, (c, h, t) in enumerate(names):
        y = 84 + i * 52
        b += R(345, y - 13, 16, 16, c, rx=3) + T(372, y, h, 15, INK, "start", True) + T(372, y + 19, t, 13.5)
    return svg(700, 330, b + T(345, 306, ac.get("display") or "Example: Cessna 172S", 12.5, MUTE), "Airspeed indicator")


def controls(ac):
    b = ""
    for i, (s, m, a, st, c) in enumerate((("Ailerons", "Roll", "Longitudinal (nose to tail)", "Lateral", BLUE), ("Elevator", "Pitch", "Lateral (wingtip to wingtip)", "Longitudinal", RED), ("Rudder", "Yaw", "Vertical", "Directional", GREEN))):
        x = 10 + i * 243
        b += R(x, 10, 232, 215, "#f8fafc", c, 2, 8) + T(x + 116, 38, "%s: %s" % (s, m.lower()), 16, c, "middle", True)
        if i == 0:
            b += "<g transform='translate(%d 105) rotate(-18)'>%s%s</g>" % (x + 116, R(-70, -4, 140, 8, c, rx=4), C(0, 0, 14, c)) + P("M%d 80 A60 60 0 0 0 %d 135" % (x + 40, x + 44), INK, 3, arrow=True)
        elif i == 1:
            b += side(x + 116, 108, 14, 1.4, c) + P("M%d 130 A70 70 0 0 0 %d 82" % (x + 196, x + 190), INK, 3, arrow=True)
        else:
            b += plane(x + 116, 108, 16, 1.5, c) + P("M%d 66 A60 60 0 0 1 %d 80" % (x + 140, x + 172), INK, 3, arrow=True)
        b += T(x + 116, 182, "Axis: " + a, 12.5, INK, "middle") + T(x + 116, 204, st + " stability", 12.5, MUTE, "middle")
    return svg(740, 236, b, "Flight controls")


def crosswind(ac):
    b = ""
    for i, (t, d) in enumerate((("On final: crab", "nose into the wind, wings level"), ("Before touchdown: wing low", "upwind wing down, opposite rudder"))):
        x = i * 350
        b += T(x + 175, 30, t, 15, INK, "middle", True) + T(x + 175, 50, d, 12.5, MUTE, "middle")
        b += P("M%d 260 L%d 90 H%d L%d 260 Z" % (x + 130, x + 155, x + 195, x + 220), INK, 1.5, "#64748b") + L(x + 175, 250, x + 175, 96, "#fff", 3, dash="14 12")
        for y in (120, 160, 200):
            b += L(x + 22, y, x + 78, y, BLUE, 3, True)
        b += T(x + 50, 228, "Wind", 13, BLUE, "middle", True)
    b += plane(175, 215, -20, 0.95, AMBER)
    b += "<g transform='translate(525 205) rotate(-10)'>%s%s%s</g>" % (R(-58, -4, 116, 7, GREEN, rx=3), "<ellipse cx='0' cy='4' rx='13' ry='15' fill='%s'/>" % GREEN, R(-2, -34, 4, 26, GREEN))
    b += C(503, 231, 5, INK) + C(546, 222, 5, INK) + T(612, 196, "Left wheel first", 12.5, INK) + T(612, 213, "(wind from left)", 12, MUTE)
    return svg(720, 280, b, "Crosswind landing")


def wake(ac):
    g = L(20, 230, 720, 230, "#94a3b8", 5)
    b = g + P("M30 60 L330 224", RED, 3, dash="8 6") + side(120, 100, -12, 1.3, RED) + T(70, 160, "Big airplane's path", 13, RED, "start", True)
    b += P("M60 30 L480 224", GREEN, 3) + side(250, 104, -10, 0.8, GREEN) + T(300, 92, "Stay above it", 14, GREEN, "start", True)
    b += L(330, 252, 330, 236, RED, 3, True) + T(330, 270, "It lands here", 13, RED, "middle", True) + L(480, 252, 480, 236, GREEN, 3, True) + T(480, 270, "You land beyond", 13, GREEN, "middle", True)
    for k in range(3):
        b += P("M%d %d c10 -8 20 8 10 12 c-10 3 -14 -8 -4 -10" % (170 + k * 40, 170 + k * 12), MUTE, 2)
    return svg(740, 285, b + T(560, 150, "Vortices sink and drift", 13, MUTE, "start") + T(560, 168, "with the wind", 13, MUTE, "start"), "Wake turbulence on landing")


def entry45(ac):
    b = R(250, 205, 240, 46, "#475569", rx=3) + L(262, 228, 478, 228, "#fff", 3, dash="16 14")
    b += P("M500 228 H600 V90 H120 V228 H240", BLUE, 4, arrow=True) + L(560, 8 + 6, 392, 84, GREEN, 5, True)
    b += plane(500, 40, 246, 0.6, GREEN) + plane(200, 90, 270) + T(575, 24, "Enter at 45 degrees, midfield,", 13.5, GREEN, "start", True) + T(575, 42, "already at pattern altitude", 13.5, GREEN)
    for x, y, t in ((270, 78, "Downwind"), (640, 160, "Crosswind"), (74, 165, "Base"), (180, 252, "Final"), (550, 252, "Upwind")):
        b += T(x, y, t, 14, BLUE, "middle", True)
    return svg(780, 275, b, "Pattern entry")


def load_factor(ac):
    import math
    X = lambda b: 60 + b * 4.4
    Y = lambda n: 250 - (n - 1) * 44
    b = L(60, 250, 440, 250, INK, 2) + L(60, 250, 60, 24, INK, 2)
    for d in range(0, 81, 10):
        b += L(X(d), 250, X(d), 255, INK, 1.5) + T(X(d), 271, d, 12, MUTE, "middle")
    for n in range(1, 6):
        b += L(60, Y(n), 440, Y(n), "#e2e8f0", 1) + T(50, Y(n) + 4, "%d G" % n, 12, MUTE, "end")
    pts = ["%.1f %.1f" % (X(d), Y(1 / math.cos(math.radians(d)))) for d in range(0, 80)]
    b += P("M" + " L".join(pts), RED, 3.5)
    for d in (30, 45, 60):
        b += C(X(d), Y(1 / math.cos(math.radians(d))), 6, BLUE)
    b += T(250, 292, "Bank angle, degrees (level turn)", 13, INK, "middle")
    b += T(480, 52, "Bank", 13, MUTE, "start", True) + T(550, 52, "Load", 13, MUTE, "start", True) + T(620, 52, "Stall speed", 13, MUTE, "start", True)
    for i, d in enumerate((0, 30, 45, 60, 75)):
        n = 1 / math.cos(math.radians(d))
        y = 82 + i * 32
        b += T(480, y, "%d" % d, 15, BLUE, "start", True) + T(550, y, "%.2f G" % n, 14) + T(620, y, "+%d%%" % round((math.sqrt(n) - 1) * 100), 14)
    return svg(730, 305, b, "Load factor in a turn")


def nav_lights(ac):
    b = R(0, 0, 720, 230, "#0f172a", rx=10)
    for i, (h, lights, d) in enumerate((("Red only", ((0, RED),), "crossing right to left"), ("Green only", ((0, "#22c55e"),), "crossing left to right"),
                                        ("Green and red", ((-26, "#22c55e"), (26, "#ef4444")), "coming at you"), ("White only", ((0, "#ffffff"),), "flying away from you"))):
        x = 90 + i * 180
        for dx, c in lights:
            c = "#ef4444" if c == RED else c
            b += "<circle cx='%d' cy='62' r='20' fill='%s' opacity='0.25'/>" % (x + dx, c) + C(x + dx, 62, 9, c)
        b += T(x, 116, h, 15, "#ffffff", "middle", True) + T(x, 138, d, 13, "#cbd5e1", "middle")
    b += plane(300, 188, 0, 0.75, "#94a3b8") + C(280, 192, 5, "#ef4444") + C(320, 192, 5, "#22c55e") + C(300, 207, 4, "#ffffff")
    b += T(340, 186, "Left wing red, right wing green, tail white", 13.5, "#ffffff") + T(340, 206, "Green on the left, red on the right: it's facing you", 12.5, "#cbd5e1")
    return svg(720, 230, b, "Position lights at night")


def taxi_wind(ac):
    b = plane(360, 150, 0, 2.1, BLUE)
    for x, y, x2, y2, tx, anc, l1, l2 in ((190, 40, 280, 100, 20, "start", "Wind from front left", "Yoke left, elevator neutral"),
                                         (530, 40, 440, 100, 700, "end", "Wind from front right", "Yoke right, elevator neutral"),
                                         (190, 262, 280, 202, 20, "start", "Wind from back left", "Yoke right and forward"),
                                         (530, 262, 440, 202, 700, "end", "Wind from back right", "Yoke left and forward")):
        c = GREEN if y < 100 else RED
        ty = 84 if y < 100 else 212
        b += L(x, y, x2, y2, c, 5, True) + T(tx, ty, l1, 14, c, anc, True) + T(tx, ty + 19, l2, 13, INK, anc)
    b += T(360, 292, "Turn into a headwind. Dive away from a tailwind.", 15, INK, "middle", True)
    return svg(720, 305, b + T(360, 24, "Tricycle gear", 12.5, MUTE, "middle"), "Taxiing in wind")


NAMES = {"pattern": pattern, "emergency_pattern": emergency_pattern, "stall_power_off": stall_power_off, "stall_power_on": stall_power_on,
         "climb_descent": climb_descent, "papi": papi, "signs": signs, "runway": runway, "light_gun": light_gun, "fronts": fronts,
         "high_low": high_low, "forces": forces, "vor": vor, "headings": headings, "cruise": cruise, "right_of_way": right_of_way,
         "asi": asi, "controls": controls, "crosswind": crosswind, "wake": wake, "entry45": entry45,
         "load_factor": load_factor, "nav_lights": nav_lights, "taxi_wind": taxi_wind}


def get(name, aircraft=None):
    fn = NAMES.get(name)
    return fn(aircraft or {}) if fn else None
