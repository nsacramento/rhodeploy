"""
Rho — logo marks (inline SVG, no image files needed).

To change the logo, set LOGO (sign-in page) or ICON (top bar) to one of:
    "lockup"    Rho Co-Pilot (the R is a Greek rho) with the m / V captain's cap
    "captain"   the m / V captain's cap alone
    "horizon"   rho whose bowl is an attitude indicator
    "wings"     pilot wings with rho in the center
    "cap"       pilot cap with a rho badge
    "formula"   rho = m / V, where V is an airplane
    "wordmark"  the word Rho spelled with the Greek letter, climbing out
"""

LOGO = "lockup"         # sign-in page
ICON = "captain"        # small mark beside the name in the top bar


def _rho(color, x=0.0, y=0.0, s=1.0, w=11):
    """The Greek letter rho drawn as strokes in a 100 x 100 box."""
    return ("<g transform='translate(%s %s) scale(%s)' fill='none' stroke='%s' stroke-width='%s' "
            "stroke-linecap='round'><circle cx='53' cy='38' r='23'/><path d='M30 38 V92'/></g>"
            % (x, y, s, color, w))


def _plane(color, x, y, s=1.0, rot=0):
    """Small top-view airplane, nose up, centered on x, y."""
    return ("<g transform='translate(%s %s) rotate(%s) scale(%s)' fill='%s'>"
            "<path d='M0 -22 C3 -22 4 -16 4 -11 L4 -6 L26 5 L26 10 L4 5 L3 15 L10 20 L10 23 L0 21 "
            "L-10 23 L-10 20 L-3 15 L-4 5 L-26 10 L-26 5 L-4 -6 L-4 -11 C-4 -16 -3 -22 0 -22 Z'/></g>"
            % (x, y, rot, s, color))


def _horizon(fg, ac):
    return (120, 120,
            "<defs><clipPath id='rb'><circle cx='66' cy='46' r='29'/></clipPath></defs>"
            "<g clip-path='url(#rb)'><rect x='30' y='10' width='80' height='80' fill='%s' opacity='0.22'/>"
            "<g transform='rotate(-12 66 46)'><rect x='20' y='47' width='100' height='60' fill='%s'/>"
            "<path d='M56 38 H76 M60 30 H72' stroke='%s' stroke-width='2.4' stroke-linecap='round'/></g></g>"
            "<circle cx='66' cy='46' r='32' fill='none' stroke='%s' stroke-width='9'/>"
            "<path d='M34 46 V112' stroke='%s' stroke-width='9' stroke-linecap='round'/>"
            "<path d='M47 46 H58 L66 53 L74 46 H85' fill='none' stroke='%s' stroke-width='4' "
            "stroke-linecap='round' stroke-linejoin='round'/>" % (fg, ac, fg, fg, fg, fg))


def _wings(fg, ac):
    left = ("<path d='M92 34 C60 22 30 20 4 24 C14 34 26 38 40 39 C30 40 24 40 18 39 "
            "C28 49 42 52 56 51 C48 53 42 53 36 52 C48 63 68 66 92 62 Z' fill='%s'/>" % fg)
    return (240, 100, left + "<g transform='translate(240 0) scale(-1 1)'>" + left + "</g>"
            "<circle cx='120' cy='48' r='35' fill='%s' stroke='%s' stroke-width='5'/>" % (ac, fg)
            + _rho("#ffffff", 91, 16, 0.58, 13))


def _cap(fg, ac):
    return (180, 120,
            "<path d='M12 44 C30 12 150 12 168 44 C160 58 148 64 140 66 H40 C32 64 20 58 12 44 Z' fill='%s'/>"
            "<path d='M40 66 H140 V84 C110 90 70 90 40 84 Z' fill='%s'/>"
            "<path d='M38 88 C70 96 110 96 142 88 C140 104 116 112 90 112 C64 112 40 104 38 88 Z' fill='%s'/>"
            % (fg, ac, fg) + _rho(ac, 67, 18, 0.44, 13))


def _formula(fg, ac):
    return (250, 130, _rho(fg, 0, 16, 1.0, 11)
            + "<path d='M100 60 H128 M100 76 H128' stroke='%s' stroke-width='7' stroke-linecap='round'/>" % fg
            + "<text x='191' y='48' font-family='Georgia,serif' font-style='italic' font-size='50' "
              "text-anchor='middle' fill='%s'>m</text>" % fg
            + "<path d='M150 66 H232' stroke='%s' stroke-width='6' stroke-linecap='round'/>" % fg
            + "<path d='M158 78 L191 124 L224 78 L191 100 Z' fill='%s'/>" % ac)


def _wordmark(fg, ac):
    return (250, 120, _rho(fg, 4, 14, 0.98, 12)
            + "<text x='84' y='80' font-family='Helvetica,Arial,sans-serif' font-weight='700' font-size='76' "
              "letter-spacing='-2' fill='%s'>ho</text>" % fg
            + "<path d='M34 108 C100 112 170 104 212 52' fill='none' stroke='%s' stroke-width='5' "
              "stroke-linecap='round'/>" % ac + _plane(ac, 222, 36, 0.72, 38))


def _cap_paths(fg, ac):
    """Captain's cap that is also m / V: the crown is the m, the band the fraction bar, the visor the V."""
    return ("<path d='M34 66 L8 30 L54 9 L100 18 L146 9 L192 30 L166 66 L157.0 64.3 L136 27 L115.0 59.8 L100.0 59.5 L85.0 59.8 L64 27 L43.0 64.3 Z' fill='%s' stroke='%s' stroke-width='3' stroke-linejoin='round'/>"
            "<path d='M35 72 C76 65 124 65 165 72 L163 90 C122 83 78 83 37 90 Z' fill='%s'/>"
            "<path d='M36 96 C56 92 68 91 78 91 L100 107 L122 91 C132 91 144 92 164 96 C166 105 160 110 152 114 L107 137 Q100 141 93 137 L48 114 C40 110 34 105 36 96 Z' fill='%s' stroke='%s' stroke-width='2' stroke-linejoin='round'/>"
            % (fg, fg, ac, fg, fg))


def _captain(fg, ac):
    return (190, 136, "<g transform='translate(-5 -6)'>" + _cap_paths(fg, ac) + "</g>")


# "Rho" and "Co-Pilot". The R is the Greek letter rho plus an accent-colored leg, so with the cap
# the whole logo reads rho = m / V. The other letters are Poppins (SIL Open Font License), saved as
# outlines so no font is needed.
_LETTERS = (
    "<g transform='translate(13.30 0) skewX(-9)'><ellipse cx='30.90' cy='39.10' rx='17.2' ry='17.6' fill="
    "'none' stroke='@FG@' stroke-width='15.0'/><path d='M13.70 39.10 V76.50' fill='none' stroke='@FG@' st"
    "roke-width='15.0' stroke-linecap='round'/></g><path d='M27.84 66.80 H45.12 L59.25 84 H41.97 Z' fill="
    "'@AC@' stroke='@AC@' stroke-width='1.2' stroke-linejoin='round'/><path transform='translate(61.11 0)"
    "' d='M61.7 51.4V84H44.7V53.7Q44.7 48.1 41.8 45Q38.9 41.9 34 41.9Q29.1 41.9 26.2 45Q23.3 48.1 23.3 53"
    ".7V84H6.2V10H23.3V35.7Q25.9 32 30.4 29.8Q34.9 27.6 40.5 27.6Q50.1 27.6 55.9 33.9Q61.7 40.3 61.7 51.4"
    "ZM68.2 56.1Q68.2 47.5 72 41Q75.8 34.4 82.4 30.9Q89 27.4 97.2 27.4Q105.4 27.4 112 30.9Q118.6 34.4 122"
    ".4 41Q126.2 47.5 126.2 56.1Q126.2 64.7 122.4 71.2Q118.5 77.8 111.9 81.3Q105.2 84.8 97 84.8Q88.8 84.8"
    " 82.2 81.3Q75.7 77.8 72 71.3Q68.2 64.8 68.2 56.1ZM108.8 56.1Q108.8 49.4 105.5 45.8Q102.1 42.2 97.2 4"
    "2.2Q92.2 42.2 88.9 45.8Q85.6 49.3 85.6 56.1Q85.6 62.8 88.9 66.4Q92.1 70 97 70Q101.9 70 105.4 66.4Q10"
    "8.8 62.8 108.8 56.1Z' fill='@FG@'/><path d='M22 94.6Q27 94.6 30.8 97Q34.7 99.5 36.4 103.9H30.3Q29.1 "
    "101.5 27 100.3Q24.8 99.1 22 99.1Q19 99.1 16.5 100.5Q14.1 101.8 12.8 104.4Q11.4 107 11.4 110.4Q11.4 1"
    "13.9 12.8 116.5Q14.1 119 16.5 120.4Q19 121.9 22 121.9Q24.8 121.9 27 120.6Q29.1 119.4 30.3 117H36.4Q3"
    "4.7 121.5 30.8 123.9Q27 126.3 22 126.3Q17.7 126.3 14 124.2Q10.4 122.2 8.3 118.6Q6.2 115 6.2 110.4Q6."
    "2 105.9 8.3 102.3Q10.4 98.7 14.1 96.6Q17.7 94.6 22 94.6ZM40.7 113.7Q40.7 109.9 42.4 107.1Q44 104.2 4"
    "6.9 102.6Q49.7 101 53.2 101Q56.8 101 59.6 102.6Q62.5 104.2 64.1 107.1Q65.8 109.9 65.8 113.7Q65.8 117"
    ".4 64.1 120.3Q62.4 123.2 59.5 124.8Q56.5 126.4 53 126.4Q49.5 126.4 46.7 124.8Q43.9 123.2 42.3 120.4Q"
    "40.7 117.5 40.7 113.7ZM60.6 113.7Q60.6 111 59.5 109.2Q58.5 107.3 56.8 106.4Q55.1 105.4 53.1 105.4Q51"
    ".2 105.4 49.5 106.4Q47.8 107.3 46.9 109.2Q45.9 111 45.9 113.7Q45.9 117.7 47.9 119.8Q49.9 122 53 122Q"
    "55 122 56.7 121.1Q58.4 120.1 59.5 118.2Q60.6 116.4 60.6 113.7ZM89.7 107.7V112H71.3V107.7ZM107.6 113."
    "4H102V126H96.9V95H107.6Q111.2 95 113.6 96.2Q116.1 97.5 117.3 99.6Q118.6 101.7 118.6 104.2Q118.6 106."
    "6 117.4 108.7Q116.3 110.8 113.9 112.1Q111.4 113.4 107.6 113.4ZM113.3 104.2Q113.3 99.2 107.6 99.2H102"
    "V109.3H107.6Q110.5 109.3 111.9 108Q113.3 106.6 113.3 104.2ZM122.7 94.9Q122.7 93.5 123.7 92.6Q124.6 9"
    "1.7 126 91.7Q127.3 91.7 128.3 92.6Q129.2 93.5 129.2 94.9Q129.2 96.3 128.3 97.2Q127.3 98.2 126 98.2Q1"
    "24.6 98.2 123.7 97.2Q122.7 96.3 122.7 94.9ZM128.5 101.4V126H123.4V101.4ZM140.3 93V126H135.2V93ZM145."
    "3 113.7Q145.3 109.9 147 107.1Q148.6 104.2 151.5 102.6Q154.3 101 157.8 101Q161.4 101 164.2 102.6Q167."
    "1 104.2 168.7 107.1Q170.4 109.9 170.4 113.7Q170.4 117.4 168.7 120.3Q167 123.2 164.1 124.8Q161.1 126."
    "4 157.6 126.4Q154.1 126.4 151.3 124.8Q148.5 123.2 146.9 120.4Q145.3 117.5 145.3 113.7ZM165.2 113.7Q1"
    "65.2 111 164.1 109.2Q163.1 107.3 161.4 106.4Q159.7 105.4 157.8 105.4Q155.8 105.4 154.1 106.4Q152.4 1"
    "07.3 151.5 109.2Q150.5 111 150.5 113.7Q150.5 117.7 152.5 119.8Q154.5 122 157.6 122Q159.6 122 161.3 1"
    "21.1Q163 120.1 164.1 118.2Q165.2 116.4 165.2 113.7ZM181.3 105.6V119.2Q181.3 120.6 182 121.2Q182.6 12"
    "1.8 184.2 121.8H187.3V126H183.3Q179.9 126 178 124.4Q176.2 122.8 176.2 119.2V105.6H173.3V101.4H176.2V"
    "95.3H181.3V101.4H187.3V105.6Z' fill='@AC@'/>"
)


def _lockup(fg, ac):
    return (344, 134, _LETTERS.replace("@FG@", fg).replace("@AC@", ac)
            + "<g transform='translate(197.3 14) scale(0.72)'>%s</g>" % _cap_paths(fg, ac))


_MARKS = {"horizon": _horizon, "wings": _wings, "cap": _cap, "formula": _formula, "wordmark": _wordmark,
          "captain": _captain, "lockup": _lockup}


def logo_svg(height=64, fg="#ffffff", accent="#38bdf8", mark=None):
    """Logo as an inline SVG string."""
    w, h, body = _MARKS[mark or LOGO](fg, accent)
    return ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' height='%d' width='%d' role='img' "
            "aria-label='Rho'>%s</svg>" % (w, h, height, round(height * w / h), body))


def logo_data_uri(**kw):
    """Logo as a data URI, for <img> tags."""
    import base64
    return "data:image/svg+xml;base64," + base64.b64encode(logo_svg(**kw).encode("utf-8")).decode("ascii")


def favicon():
    """64 px browser-tab icon (the cap on a navy tile)."""
    import base64
    import io
    from PIL import Image
    return Image.open(io.BytesIO(base64.b64decode(_FAVICON)))


_FAVICON = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAJsklEQVR4nOSbCXAT1xnH/7uWLR/yfXEZHJvgI9xkOAITIJQZMGGY"
    "hGtIQye4hBLC0dSBAQopRwsEQkKBcJUALaFAcFKg2MEthHIkYChgY/DBYYwB37cl2ZYlbb/3ghjAkiWtbWqs34y8kvbQ+/773vuO"
    "51XABjyiR40QIcZIkPoLEDoAUjAgeKBVIWmoTYXUxjwBSJYMYoI6K+GUtbMEy7uGKVTR7tMhSUsFgRn94iFJUh79Wa7OrN0F/Edv"
    "7hhzAoiqqFGTBIgraO/LaAtIuCkJxiXq9OPx/NMTNBBAFR0ziQ7ZIwhwQxuCrNYKBuOU6qzjR5/8/ikBVJGj3oYgHiLjRbRBJAlG"
    "sniKOj3xG9N3jwXwiIzpQYYnt7U7/ywkQo0k4DVNemIK+2y606IgSgfauvEMZqMgYS8e2c7/0LifQe4tGg4CidCd2czfI3qYSiW5"
    "ZZOrC4QDQfFCkdrg3FXhYXSfIIhwKOMZ1OODPAT9eFEUpGFwUOjGDxTJP4bCUZGkSAV1hVA4KBQDtFPQZNBOaCwlsJGgAF/MfGcs"
    "ikrLkZJ+G1nZ91FeqUZz4eutQkR4Z/SJ7opAPx9s+foISsoq0UTaCZ7RMRKaQER4CBbMnII3XusDP29PcjECqtRa6HT1qKhS43rW"
    "XZz7bxrSb91D5p1cmxod4OeNSDL2lW6hGNyvO7pHvAQfLxVcXJzhpXJnSQ4X98S5y1i7/QBukthykS3AoL6vYOGsd9ArKhx+Pp6N"
    "Hqs3GFFWUQW9Xg+1tgbXMrJxMSWT95KM2zmI6hqKiLAQ9O8diZ5RYVC5u0GhUNB1vaBwajwqZ9dNSb+DNVv24cLVDNiL3QLEvDEQ"
    "i8jwLh2D+V2RS22djoZLBSqpl3jTdYL8feCqdIFcWG/LeVBAQvwdiaeSbT7PZgGmTRqNj2InwM/Xk7phK6uFPAEbfmyYbfgqHnvi"
    "j1s9vlEB2JiePuVNzPzlWLi7KenlihcFbU0tNPTa8rcj+OpgIu8h5rAowNABvbBz7Xw+vp1pPNpL9v18hIW0R3Mh93q6ej3KaZ6I"
    "nb8OZy9da7Df4gyTm1fEZ1s5xpeWV2HguFl8gmoOSuk6g9+ajZJy+92ei7OCZz85D/LN7rcowF1SfPHanRa7jiXqyP199peDfJKb"
    "t3wzqjVaNIUqtQZzPtnIuzMb17U6nV3nl1dWY8Hq7bifX2x2f6M+Jj7xNJJOX0K9Xg9bKSgqxZd/PczfH/nXj7hwJR1N4dylNBw7"
    "eZ6/37j7OxSXVNh8LnO7x05ewD+On7V4jNXS1/sLP0NBcTlsgd3tBWt2NDifuTs5FNN5v1n0+VPfLfx0B+8VtpBXWIoPl25o9Bib"
    "an+TP1yOwhLrIrCo7/tnfHBZRTVWf7kPak0N7EFDAdPKjXtRWf20sf88cZ6Cp1yr5zPRJ85abvU4mwRghrFuzRplCXa3Pv7TNrP7"
    "mBu6fvMu7CGVokVLfnz+qm389yzB2vnnXd+SUPdgDZurvxt2xeNy2k2z+5i3SDpzCWmZ2RbPn7n4cxpKZbCFgqIyzFi03uL+lBu3"
    "ceLHK/x3zbXlYmoWNu35DrZgV/l78uwVZo1gw2Pp+t2Nnpudm897AvMSjcG8x9Z9R5H7sLDR45au32W2LaxnsCFrK3Y5eY22lk8q"
    "21b9jqekDGbQzgMJ5Put++hPt+7nWWGHYH+aoQ2UJBl4csSTHycnHnPczy9Cwg8XrF6riETfE5+EuOkTeZbIYCHwjMXruYi2Iisb"
    "jHt/Ij54dxx//29KST/4/Rf4f7F9VRxGDOkLVubcTPMUixXsQXY6HNa5A3XrvJ8v4qKEa/vOcPYLgrOvPxQ+/nD2pq2XN5zcVBDd"
    "3CAq3aHwsD171GvUMNZpYaypgaFGDX1VJeorSqCvKKNtKXSlhajLz4VUr3vUnvZ8mNmL/XHuI4r9uiBk1Htw7dAZLv5BaG64WDYI"
    "VlfMhLiH4kunKX63XwDZa4BuIWHw6vFqixhvD8rAYHj17A+3TqGQg+weUF9eitaETmZ7ZAugr2xdAujLSyAH2QLonvlBXVkR6goe"
    "0iRFE1R5MW1L+DHGGi1/GWprYKzVPp60GkNwdoHo6g4nerEJ1MnVgybYAJpcA+DiFwiFbwCUwR3hQltL7bEV+UOgpBAPD2yDjmbi"
    "moc5cKUlV1Y8CaBCJiuZde4UjA49o6HycOM5+X2qL2z9+qhN12YizZwyGh3bBfKCBssj8ijLvPcgHdU5Wl4feEA5Rp0kwrVjF7iQ"
    "B6qnGyAH2QJ4uYgY4FSO6OHd0SNyHC+fBQX4wN/XC+2D/M2eM/L1VzH3k014UFBs8boh7YOwcfkcjBjc1+x+JkQZFVwKaf2BbdMo"
    "T8mg4CpZqUBFHexGdhzAosFxIwfDw92+OiFLrP64aa/Zyu0YqjgvmTOVrwfYg5oi1MNJZzFryQbYiyw3yBY/XJXOdhvPYIscm1fM"
    "w8q4WDg9qvmz7cqPY7FpxVy7jWeoqB1KCoflrG/JEoBlXGeSr0EubOVnXux4JOxejW5hnWi7BvOmjUeArzfkcvKnK5DTlWUPAdYL"
    "dq1bgPGjX0dTYFUkTw93NIX9R3/g6ba59NgaTsrAl5dBJqzm5+3pga6hHeHmqoQclI8yOTmwDHTH/mOIW7kFcmny4iiDLWAumTsV"
    "/Xp0a9Lylq1oa+tw9fotLNuwB8ky1gOfpFkEMPELcl1xMyajNy1hy5kgrcHqEVdv3MK67Qdx6vxVNAfNKoCJkUP6kRCTaKU3nBc7"
    "mgoLhFIz7mD9jm+oFHYZzUmLCGBi1ND++Gj6BPSICOMRob1Uk+GszvjFzkO85tgStKgAJmKGD8Rvfz0e3bu9ZJMQzPDrWT8bfvx0"
    "yxhu4rkIYGLsiEGY/d5bFAyFketrKARb8LielUMrQN/atcbfFJ6rAAxRFPEmhbzTJo7GwL7RfLJkoeyFKzew+9D3fClLjj+Xi6CK"
    "Gl1LQY08J94E2L/ARIaHYGj/Xjh9MZUnNAajEc8VSaoUPKNiciiI7gJHRJKyWC5QAAeFBlqBKAlIgeOSIkoGHIaDYgAO8BSaJsIr"
    "NBH2gQNB3T9VnZ7Ym9cDSIUVcDAESVrGt6YvHKkXmO4+e/+4IiQZjNPYA0Vo4/CHpoyYavr8WADNzaRUGKVfoQ3DH5uTjO9qMhPT"
    "TN85PXmArvR2utIv/KokCuNobMgv1bRC2J03wvC2JjPpqcWJBkVR9mQlyTSEPW6KtgJ7dNZgGKTNSEp4dlfjD09HusZS9fMPL/TD"
    "04KwUp2u3WnPw9MNUEWMGS44GcfQ7Dmg1T8+L+GhBOknameiOiPxjLWz/gcAAP//lLXx5wAAAAZJREFUAwBalRLe8JVxswAAAABJ"
    "RU5ErkJggg=="
)
