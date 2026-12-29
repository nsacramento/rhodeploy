"""Rho — blank printable forms: VFR nav log (2 pages) and preflight worksheet (1 page)."""

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfgen import canvas

_NAVY, _GRID, _SOFT = colors.HexColor("#0d2a4a"), colors.HexColor("#94a3b8"), colors.HexColor("#eef2f7")
_MUTE = colors.HexColor("#475569")


class _Form:
    def __init__(self, size, title):
        self.buf = io.BytesIO()
        self.W, self.H = size
        self.c = canvas.Canvas(self.buf, pagesize=size)
        self.c.setTitle(title)

    def t(self, x, y, s, size=8, bold=False, color=colors.black, center=False):
        self.c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        self.c.setFillColor(color)
        (self.c.drawCentredString if center else self.c.drawString)(x, y, s)

    def box(self, x, y, w, h, fill=None, line=0.6):
        self.c.setStrokeColor(_GRID)
        self.c.setLineWidth(line)
        if fill is not None:
            self.c.setFillColor(fill)
        self.c.rect(x, y, w, h, stroke=1, fill=1 if fill is not None else 0)

    def bar(self, y, left, right=""):
        self.c.setFillColor(_NAVY)
        self.c.rect(28, y, self.W - 56, 20, stroke=0, fill=1)
        self.t(36, y + 6, left, 11, True, colors.white)
        if right:
            self.c.setFont("Helvetica", 8)
            self.c.drawRightString(self.W - 36, y + 7, right)

    def field(self, x, y, w, h, label, fill=None):
        self.box(x, y, w, h, fill)
        self.t(x + 3, y + h - 8, label, 6.5, True, _MUTE)

    def foot(self, s):
        self.t(28, 16, s, 6.5, False, _MUTE)

    def done(self):
        self.c.save()
        return self.buf.getvalue()


def blank_navlog_pdf():
    """Blank VFR navigation log. Two landscape letter pages, meant to be printed double-sided."""
    f = _Form(landscape(letter), "Rho VFR navigation log")
    f.bar(f.H - 46, "VFR NAVIGATION LOG", "Rho Co-Pilot")
    x, y, h = 28, f.H - 76, 28
    for lab, w in (("DATE", 78), ("PILOT", 130), ("AIRCRAFT / TAIL NO.", 130), ("FROM", 80), ("TO", 80), ("ALTERNATE", 80), ("CRUISE TAS", 78), ("FUEL, GPH", 80)):
        f.field(x, y, w, h, lab)
        x += w
    cols = [("CHECKPOINT", "", 128), ("ALT", "", 38), ("WIND", "dir / kt", 46), ("TEMP", "C", 30), ("TAS", "", 30), ("TC", "", 30), ("WCA", "-L +R", 32), ("TH", "", 30),
            ("VAR", "-E +W", 32), ("MH", "", 30), ("DEV", "", 28), ("CH", "", 30), ("DIST", "leg / left", 46), ("GS", "est / act", 46), ("TIME", "ETE / ATE", 50), ("CLOCK", "ETA / ATA", 54), ("FUEL", "used / left", 56)]
    top = y - 6
    x = 28
    for a, b, w in cols:
        f.box(x, top - 26, w, 26, _NAVY)
        f.t(x + w / 2, top - (12 if b else 16), a, 7, True, colors.white, True)
        if b:
            f.t(x + w / 2, top - 21, b, 5.5, False, colors.white, True)
        x += w
    rows, rh = 13, 29.5
    for r in range(rows):
        yy = top - 26 - (r + 1) * rh
        x = 28
        for i, (_, _, w) in enumerate(cols):
            f.box(x, yy, w, rh, _SOFT if r % 2 else colors.white)
            if i >= 12:                                   # two numbers in one cell
                f.c.setDash(1.5, 2)
                f.c.line(x, yy + rh / 2, x + w, yy + rh / 2)
                f.c.setDash()
            x += w
    yy = top - 26 - (rows + 1) * rh
    f.box(28, yy, sum(c[2] for c in cols[:12]), rh)
    f.t(36, yy + 10, "TOTALS", 9, True)
    x = 28 + sum(c[2] for c in cols[:12])
    for _, _, w in cols[12:]:
        f.box(x, yy, w, rh)
        x += w
    f.foot("TC true course, WCA wind correction angle, TH true heading, VAR variation, MH magnetic heading, DEV deviation, CH compass heading. "
           "TC + WCA = TH. TH + VAR = MH. MH + DEV = CH.   Training aid. You are responsible for your own planning.")
    f.c.showPage()

    f.bar(f.H - 46, "AIRPORTS, FUEL AND NOTES", "Rho Co-Pilot")
    colw = 78
    labels = ["ATIS / AWOS", "Clearance", "Ground", "Tower / CTAF", "Approach / departure", "Elevation", "Pattern altitude", "Runways, length", "Turn direction", "Notes"]
    X, Y, lw = 28, f.H - 70, 92
    for i, hd in enumerate(("", "Departure", "Destination", "Alternate")):
        w = lw if i == 0 else colw
        xx = X + (0 if i == 0 else lw + (i - 1) * colw)
        f.box(xx, Y, w, 17, _SOFT)
        f.t(xx + 5, Y + 5, hd, 8, True)
    for r, lab in enumerate(labels):
        yy = Y - (r + 1) * 23
        f.box(X, yy, lw, 23)
        f.t(X + 4, yy + 8, lab, 7.5)
        for i in range(3):
            f.box(X + lw + i * colw, yy, colw, 23)
    yb = Y - 230 - 24
    f.t(X, yb, "ATIS COPY", 8, True, _MUTE)
    aw = [("", 50), ("Code", 34), ("Time", 40), ("Wind", 50), ("Vis", 34), ("Sky", 60), ("Temp/dew", 0), ("Alt", 0)]
    heads = ["", "Letter", "Wind", "Vis, sky", "Temp / dew", "Altimeter", "Runway"]
    ws = [54, 34, 48, 62, 46, 42, 40]
    for r in range(3):
        xx = X
        for i, w in enumerate(ws):
            f.box(xx, yb - 8 - (r + 1) * 20, w, 20, _SOFT if r == 0 else None)
            if r == 0:
                f.t(xx + 3, yb - 21, heads[i], 6.5, True)
            elif i == 0:
                f.t(xx + 3, yb - 8 - (r + 1) * 20 + 7, ("", "Departure", "Arrival")[r], 7)
            xx += w
    yt = yb - 92
    f.t(X, yt, "TIMES", 8, True, _MUTE)
    for i, lab in enumerate(("Block out", "Takeoff", "Landing", "Block in", "Hobbs / tach out", "Hobbs / tach in")):
        f.field(X + (i % 3) * 108.6, yt - 34 - (i // 3) * 27, 108.6, 27, lab)
    X2 = 380
    f.t(X2, Y + 5, "FUEL PLAN", 8, True, _MUTE)
    for i, lab in enumerate(("Start, taxi, run-up", "Climb", "Cruise", "Descent and pattern", "Reserve (day 30 min, night 45 min, or more)", "TOTAL NEEDED", "Usable on board", "Extra")):
        yy = Y - 4 - (i + 1) * 21
        f.box(X2, yy, 210, 21, _SOFT if i == 5 else None)
        f.box(X2 + 210, yy, 80, 21, _SOFT if i == 5 else None)
        f.box(X2 + 290, yy, 94, 21, _SOFT if i == 5 else None)
        f.t(X2 + 4, yy + 7, lab, 7.5, i == 5)
        f.t(X2 + 276, yy + 4, "min", 5.5, False, _MUTE)
        f.t(X2 + 370, yy + 4, "gal", 5.5, False, _MUTE)
    yc = Y - 4 - 168 - 20
    f.t(X2, yc, "CLEARANCES AND NOTES", 8, True, _MUTE)
    n = int((yc - 6 - 34) // 21)
    for i in range(n):
        f.c.setStrokeColor(_GRID)
        f.c.line(X2, yc - 24 - i * 21, X2 + 384, yc - 24 - i * 21)
    f.foot("Opened a VFR flight plan? Close it: 1-800-WX-BRIEF.   Training aid. You are responsible for your own planning.")
    f.c.showPage()
    return f.done()


def preflight_worksheet_pdf():
    """One-page preflight worksheet: weather in briefing order, then NOTAMs, performance and the decision."""
    f = _Form(letter, "Rho preflight worksheet")
    f.bar(f.H - 46, "PREFLIGHT WORKSHEET", "Rho Co-Pilot")
    x = 28
    for lab, w in (("DATE / TIME (UTC)", 110), ("FROM", 74), ("TO", 74), ("AIRCRAFT", 104), ("BRIEFED BY / WHEN", 194)):
        f.field(x, f.H - 74, w, 26, lab)
        x += w
    y = f.H - 82
    W = f.W - 56

    def head(s):
        nonlocal y
        y -= 15
        f.box(28, y, W, 15, _SOFT)
        f.t(33, y + 4.5, s, 8, True, _NAVY)

    def row(lab, h=18, parts=1, lw=150):
        nonlocal y
        y -= h
        f.box(28, y, lw, h)
        f.t(33, y + h / 2 - 2.5, lab, 7.5)
        w = (W - lw) / float(parts)
        for i in range(parts):
            f.box(28 + lw + i * w, y, w, h)

    head("1. WHAT COULD STOP YOU")
    for s in ("TFRs, closed or unsafe runways", "Convective SIGMETs", "SIGMETs", "G-AIRMET Sierra: IFR, mountains", "G-AIRMET Tango: turbulence, wind", "G-AIRMET Zulu: icing", "Wind over 30 kt, low-level shear", "Pilot reports"):
        row(s, 17)
    head("2. BIG PICTURE")
    row("Fronts, highs, lows, tight isobars", 20)
    y -= 15
    f.box(28, y, 150, 15, _SOFT)
    f.t(33, y + 4.5, "3. NOW (METARs)", 8, True, _NAVY)
    for i, s in enumerate(("Departure", "Along the way", "Arrival")):
        f.box(178 + i * (W - 150) / 3.0, y, (W - 150) / 3.0, 15, _SOFT)
        f.t(184 + i * (W - 150) / 3.0, y + 4.5, s, 7.5, True)
    for s in ("Category: VFR, MVFR, IFR", "Wind, and crosswind on the runway", "Visibility", "Clouds and ceiling, AGL", "Temperature / dew point / spread"):
        row(s, 17, 3)
    head("4. LATER")
    for s in ("TAF at departure", "TAF at arrival", "TAF for the return trip", "Clouds and visibility on the route", "Forecaster confidence"):
        row(s, 18)
    head("5. WINDS ALOFT")
    row("Surface / 3,000 ft / my altitude", 18, 3)
    head("6. AIRPLANE AND ROUTE")
    row("NOTAMs that affect me", 28)
    row("Weight and center of gravity", 17)
    row("Runway length: departure / arrival", 17, 2)
    row("Takeoff / landing distance needed", 17, 2)
    row("Density altitude: departure / arrival", 17, 2)
    row("Fuel needed / on board", 17, 2)
    row("Alternate, and why", 17)
    head("7. PERSONAL MINIMUMS AND DECISION")
    row("My limits: ceiling / visibility / crosswind", 18, 3, 170)
    row("Pilot, Aircraft, enVironment, External", 20, 1, 170)
    y -= 28
    f.box(28, y, W, 28)
    for i, s in enumerate(("GO", "NO-GO", "WAIT, AND CHECK AGAIN AT")):
        xx = 40 + i * 110
        f.box(xx, y + 9, 10, 10, colors.white, 1)
        f.t(xx + 16, y + 10, s, 9, True)
    f.foot("Training aid. Check everything against official sources. The pilot in command decides.")
    f.c.showPage()
    return f.done()
