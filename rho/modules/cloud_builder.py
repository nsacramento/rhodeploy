"""
Rho — Cloud Builder: combine height, air, lift and moisture, and see which cloud forms.

The recipes are a teaching model: real skies mix these, and Rho says so. outcome() gives an
answer with a reason for every possible combination, so no choice is a dead end.
"""

import streamlit as st

from rho.modules.cloud_builder_js import CSS, JS

DIALS = [
    ("height", "Where", [("ground", "At the ground"), ("low", "Low, under 6,500 ft"),
                         ("middle", "Middle, 6,500 to 20,000 ft"), ("high", "High, above 20,000 ft")]),
    ("air", "Air", [("stable", "Stable"), ("some", "A bit unstable"), ("very", "Very unstable")]),
    ("lift", "What lifts or cools it", [("night", "Clear night, light wind"), ("gentle", "Gentle, wide lift"), ("sun", "Sun-heated ground"),
                                        ("strong", "Strong push, like a cold front"), ("mountain", "Wind over mountains")]),
    ("water", "Moisture", [("little", "A little"), ("plenty", "Plenty")]),
]

# key: name, height label, what it looks like, why it forms, in the airplane, fun fact, challenge level
CLOUDS = {
    "cumulus": ("Cumulus", "Low", "Separate white puffs with flat bottoms and cauliflower tops.",
                "The sun warms the ground and bubbles of air rise. Each bubble cools until its water turns to droplets. That height is the flat bottom.",
                "Bumpy below and inside, smooth on top. The spaces between are where the air sinks.",
                "An ordinary fair-weather cumulus holds around a million pounds of water. It floats because the droplets are tiny and spread out.", 1),
    "towering": ("Towering Cumulus", "Low base, tall", "A tall, sharp-edged tower, much higher than it is wide.",
                 "Very unstable, moist air keeps rising by itself once it gets started. It is a cumulus that didn't stop.",
                 "Strong updrafts, heavy turbulence and icing up high. Stay out, and watch it: the next stage is a thunderstorm.",
                 "It gets its own code in a METAR: TCU. A strong one climbs far faster than a Cessna 172 can.", 2),
    "cumulonimbus": ("Cumulonimbus", "Low base, tall", "A giant tower with a dark base, rain, and often a flat top shaped like an anvil.",
                     "Moisture, unstable air and a strong lift, all three together. That is the recipe for every thunderstorm.",
                     "Never fly in, under or near it. Stay at least 20 miles from a severe one. Hail, lightning, wind shear and violent turbulence.",
                     "The biggest tops pass 60,000 ft, higher than airliners fly. The anvil spreads where the rising air finally hits a stable layer.", 2),
    "stratus": ("Stratus", "Low", "A flat, gray, even sheet, like fog that doesn't touch the ground.",
                "Moist, stable air is lifted or cooled gently. Stable air won't bubble up, so it spreads out in a layer.",
                "Smooth, but the ceiling is low and you can't see far. A classic trap for VFR pilots. Icing if it's below freezing.",
                "Stratus is Latin for \"spread out\". A London pharmacist, Luke Howard, gave clouds their Latin names in 1802.", 1),
    "fog": ("Fog", "At the ground", "A cloud sitting on the ground.",
            "On a clear, calm night the ground loses heat and chills the moist air touching it down to its dew point.",
            "It can close an airport in minutes. Watch for temperature and dew point within about 2\u00b0C near sunrise.",
            "Fog is officially fog only when you can see less than 5/8 of a mile. Above that, a METAR calls it mist: BR.", 1),
    "stratocumulus": ("Stratocumulus", "Low", "A low, lumpy blanket: rolls or patches with a little blue between them.",
                      "The air is just unstable enough to make lumps, but a stable layer above stops them growing tall.",
                      "Light bumps below, smooth above. The ceiling is often high enough for VFR, but check it.",
                      "It is the most common cloud on Earth, covering about a fifth of the planet at any moment, mostly over oceans.", 2),
    "nimbostratus": ("Nimbostratus", "Middle, base often low", "A thick, dark gray layer with steady rain or snow. No sun at all.",
                     "Plenty of moist, stable air is lifted slowly over a huge area, often ahead of a warm front.",
                     "Hours of low visibility, low ceilings and possible icing. Not a VFR day.",
                     "Nimbus means rain cloud. Books disagree on where it belongs: some list it as low, others as middle.", 3),
    "altostratus": ("Altostratus", "Middle", "A gray or bluish veil. The sun looks like it's behind frosted glass.",
                    "Stable air is lifted gently over a wide area, with less moisture than nimbostratus.",
                    "Usually smooth, with possible icing inside. If it's thickening, rain and lower ceilings may be a few hours away.",
                    "Easy test: look at the ground. Under altostratus you have no shadow.", 3),
    "altocumulus": ("Altocumulus", "Middle", "Rows or patches of small white-gray puffs, each about as wide as your thumb at arm's length.",
                    "A middle layer that is a bit unstable breaks into small cells as it is lifted.",
                    "Some bumps, some icing. Little towers sprouting from it in the morning can mean storms by afternoon.",
                    "Airplanes can punch round holes in it. The wings chill the air just enough to freeze the droplets, and they fall out as snow.", 2),
    "lenticular": ("Lenticular", "Usually middle", "A smooth lens or stack of pancakes that stays in one place while the wind blows through it.",
                   "Stable air is pushed over a mountain and bounces in waves. Cloud forms at the top of each wave.",
                   "Beautiful, and a warning: mountain wave, with severe turbulence below and downwind.",
                   "People report them as flying saucers. A glider rode mountain waves above 76,000 ft in 2018.", 1),
    "cirrus": ("Cirrus", "High", "Thin white wisps and hooks, like brushed hair.",
               "A little moisture freezes high up. The ice crystals fall and the wind combs them into streaks.",
               "Far above you in a trainer. No icing to speak of, but thickening cirrus can mean a front in a day or so.",
               "It's made of ice even in July. Cirrus is Latin for a curl of hair.", 1),
    "cirrostratus": ("Cirrostratus", "High", "A thin, milky sheet over the whole sky, often with a ring around the sun.",
                     "Moist, stable air is lifted gently very high up, often well ahead of a warm front.",
                     "No problem at your altitude today. Check the forecast: lower cloud often follows.",
                     "The ring is called a halo. Ice crystals bend the light by 22 degrees, about a hand's width at arm's length.", 2),
    "cirrocumulus": ("Cirrocumulus", "High", "Tiny white ripples, like fish scales or sand on a beach.",
                     "A thin, high layer turns slightly unstable and breaks into very small cells of ice and supercooled water.",
                     "High above a trainer. It hints at changing weather.",
                     "It's one of the rarest main clouds and rarely lasts long. Sailors called this a mackerel sky.", 3),
}


def outcome(height, air, lift, water):
    """(cloud key or None, one line saying why) for any combination."""
    wet, stable = water == "plenty", air == "stable"
    if lift == "night":
        if height == "ground":
            if not stable:
                return None, "Unstable air mixes, and mixing pulls drier air down. Fog needs still, stable air."
            return ("fog", "") if wet else (None, "The ground cooled the air, but it was too dry to reach its dew point.")
        if height == "low" and stable and wet:
            return "stratus", "Cooling under a stable layer made a low sheet. Fog that lifts in the morning looks the same."
        return None, "Night cooling works from the ground up. It rarely makes a cloud this high."
    if lift == "mountain":
        if height == "ground":
            return None, "The wind is too strong and mixed for cloud to sit on the ground here."
        if stable:
            return "lenticular", "" if height == "middle" else "They are most common at middle heights, but they form here too."
        if height == "low":
            if air == "very" and wet:
                return "cumulonimbus", "The mountain gave very unstable, moist air the push it needed. This is how summer mountain storms start."
            return "cumulus", "Unstable air doesn't make smooth waves. It bubbles up over the ridge."
        return ("altocumulus" if height == "middle" else "cirrocumulus"), "Unstable air broke the wave into small cells."
    if lift == "sun":
        if height == "ground":
            return None, "The air has to rise first. The cloud starts higher, where the bubble has cooled to its dew point."
        if stable:
            return None, "The warm bubbles started up, but stable air pushed them back down. You get haze instead."
        if height != "low":
            return None, "Heating starts at the ground, so these clouds have low bases. Try Low."
        if air == "very" and wet:
            return "towering", "On a hot, humid afternoon the sun alone can take this all the way to a thunderstorm."
        return "cumulus", "" if not wet and air == "some" else ("There was plenty of water, but the air wasn't unstable enough to go tall." if wet else "The air wanted to climb, but it was too dry to build a tower.")
    if lift == "gentle":
        if height == "ground":
            return ("fog", "Moist air sliding gently up a slope makes fog too. It's called upslope fog.") if stable and wet else (None, "It needs to be stable and moist to form right at the ground.")
        if height == "low":
            if stable:
                return ("stratus", "") if wet else (None, "It was lifted gently, but it was too dry to reach its dew point.")
            if air == "very" and wet:
                return "towering", "Very unstable air only needs a nudge."
            return ("stratocumulus", "") if wet else ("cumulus", "Just a few puffs: not enough water for a layer.")
        if height == "middle":
            if stable:
                return ("nimbostratus" if wet else "altostratus"), ""
            return "altocumulus", "" if air == "some" else "This unstable, it may sprout little towers. That's a hint of storms later."
        if stable:
            return ("cirrostratus" if wet else "cirrus"), ""
        return "cirrocumulus", ""
    # strong push
    if height == "ground":
        return None, "A strong push lifts the air away from the ground. The cloud forms higher."
    if height == "low":
        if stable:
            return ("nimbostratus", "Pushed hard, stable air still spreads into a layer: thick, dark and rainy.") if wet else (None, "It rose, but it was too dry to reach its dew point.")
        if air == "very":
            return ("cumulonimbus", "") if wet else ("towering", "Tall, but short of the water a storm needs.")
        return ("towering", "A strong push and plenty of water built a tower. More unstable air would make it a storm.") if wet else ("cumulus", "")
    if height == "middle":
        return (("nimbostratus" if wet else "altostratus") if stable else "altocumulus"), ""
    return (("cirrostratus" if wet else "cirrus") if stable else "cirrocumulus"), ""


@st.cache_resource
def _component():
    return st.components.v2.component("rho_cloud_builder", css=CSS, js=JS)


@st.cache_data
def _payload():
    table = {}
    for h, _ in DIALS[0][2]:
        for a, _ in DIALS[1][2]:
            for l, _ in DIALS[2][2]:
                for w, _ in DIALS[3][2]:
                    table["|".join((h, a, l, w))] = list(outcome(h, a, l, w))
    fields = ("name", "height", "looks", "why", "fly", "fact", "level")
    return {"dials": DIALS, "clouds": {k: dict(zip(fields, v)) for k, v in CLOUDS.items()}, "table": table}


def show_cloud_builder():
    _component()(data=_payload(), key="cloud_builder")
