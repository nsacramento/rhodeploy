"""
Rho — Student Pilot Co-Pilot
Streamlit V1 web application

Run with: streamlit run app.py
"""

import base64
from html import escape as html_escape
import streamlit as st
import pandas as pd
import os
import sys
import io
from datetime import datetime
from datetime import datetime as _dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
sys.path.insert(0, ".")

# ── Page config ───────────────────────────────────────────────────────────────
from rho.modules.brand import favicon, logo_data_uri, ICON as BRAND_ICON  # noqa: E402

st.set_page_config(
    page_title="Rho — Student Pilot Co-Pilot",
    page_icon=favicon(),
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global styles ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
header[data-testid="stHeader"] { display: none; }
[data-testid="stToolbar"] { display: none; }
[data-testid="stSidebar"] { display: none !important; }

/* ── Input field contrast — text inputs, number inputs, textareas ─────── */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    border: 1.5px solid #94a3b8 !important;
    border-radius: 6px !important;
    background: #ffffff !important;
}

/* ── Selectbox / dropdown contrast ─────────────────────────────────────── */
/* Streamlit now uses React ARIA (not BaseWeb) for selectboxes.
   Target the role="group" div which wraps the visible input + arrow button. */
[data-testid="stSelectbox"] [role="group"],
[data-testid="stMultiSelect"] [role="group"] {
    border: 1.5px solid #94a3b8 !important;
    border-radius: 6px !important;
    background-color: #ffffff !important;
}
[data-testid="stSelectbox"] input[role="combobox"],
[data-testid="stMultiSelect"] input[role="combobox"] {
    background-color: #ffffff !important;
}

/* ── Login tab colors (dark bg) — overridden to white in show_auth() ──── */
[data-baseweb="tab"], [role="tab"] {
    color: #1e293b !important;
    font-weight: 600 !important;
    opacity: 1 !important;
}
[data-baseweb="tab"][aria-selected="true"],
[role="tab"][aria-selected="true"] {
    color: #1d4ed8 !important;
    font-weight: 700 !important;
}

/* Section headers */
h2, h3 { color: #1a1a2e; font-weight: 600; }

/* Metric cards */
[data-testid="metric-container"] {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 0.75rem 1rem;
}

/* Active flight banner */
.active-flight-banner {
    background: #1e40af;
    color: white;
    padding: 0.6rem 1rem;
    border-radius: 6px;
    margin-bottom: 1rem;
    font-weight: 500;
}

/* ── GO button — green ── */
button[data-testid="baseButton-primary"] {
    background-color: #15803d !important;
    border-color: #15803d !important;
    color: white !important;
}
button[data-testid="baseButton-primary"]:hover {
    background-color: #166534 !important;
    border-color: #166534 !important;
}

/* ── NO-GO button — red ──
   Targets a secondary button in the last (2nd) column of a 2-column layout.
   nth-child(2):last-child ensures exactly 2 columns (not nav bars with more). */
[data-testid="stColumn"]:nth-child(2):last-child button[data-testid="baseButton-secondary"] {
    background-color: #991b1b !important;
    border-color: #991b1b !important;
    color: white !important;
}
[data-testid="stColumn"]:nth-child(2):last-child button[data-testid="baseButton-secondary"]:hover {
    background-color: #7f1d1d !important;
    border-color: #7f1d1d !important;
}

/* ── App background — light aviation blue-gray (logged-in state) ── */
[data-testid="stAppViewContainer"] { background-color: #eef2f7 !important; }
[data-testid="stMain"]             { background-color: #eef2f7 !important; }
.block-container { padding-top: 1.2rem !important; }

/* ── Login page — aviation sky gradient (overrides above) ── */
.rho-login-page [data-testid="stAppViewContainer"],
.rho-login-bg {
    background: linear-gradient(160deg, #0a1628 0%, #1a3a5c 40%, #1e6091 70%, #5ba3d4 100%) !important;
    min-height: 100vh;
}

/* Second menu row: plain underlined tabs, so it reads as a level below the main menu */
.st-key-subnav { margin-top: -0.35rem; border-bottom: 1px solid #cbd5e1; }
.st-key-subnav [data-testid="stButtonGroup"] > div, .st-key-subnav [data-testid="stButtonGroup"] { gap: 0.35rem !important; }
.st-key-subnav button { background: transparent !important; border: 0 !important; border-bottom: 3px solid transparent !important;
    border-radius: 0 !important; margin: 0 !important; padding: 0.3rem 0.7rem !important; min-height: 44px; }
.st-key-subnav button p { color: #475569 !important; font-weight: 500; }
.st-key-subnav button:hover p { color: #0d2a4a !important; }
.st-key-subnav button[kind="segmented_controlActive"], .st-key-subnav button[aria-checked="true"] { border-bottom-color: #15803d !important; }
.st-key-subnav button[kind="segmented_controlActive"] p, .st-key-subnav button[aria-checked="true"] p { color: #0d2a4a !important; font-weight: 700; }

/* Table */
table { border-collapse: collapse; width: 100%; font-size: 12px; font-family: 'Inter', sans-serif; }
th { background: #1a1a2e; color: white; padding: 6px 8px; text-align: center; font-weight: 500; }
th.task-col { text-align: left; }
td { padding: 4px 6px; border-bottom: 1px solid #f0f0f0; }
td.task-cell { font-size: 11px; max-width: 220px; }
tr.area-header td { background: #f1f5f9; font-weight: 600; font-size: 11px; color: #475569; padding: 6px 8px; }
td.cell-green { background: #dcfce7; color: #166534; text-align: center; font-weight: 600; }
td.cell-yellow { background: #fef9c3; color: #854d0e; text-align: center; font-weight: 600; }
td.cell-red { background: #fee2e2; color: #991b1b; text-align: center; font-weight: 600; }
td.cell-blank { background: #f8fafc; color: #cbd5e1; text-align: center; }
td.cell-total-green { background: #16a34a; color: white; text-align: center; font-weight: 700; }
td.cell-total-yellow { background: #ca8a04; color: white; text-align: center; font-weight: 700; }
td.cell-total-red { background: #dc2626; color: white; text-align: center; font-weight: 700; }
td.cell-total-blank { background: #e2e8f0; color: #94a3b8; text-align: center; }

/* ═══ Mobile — iPhone (≤480px) ════════════════════════════════════════════ */
@media screen and (max-width: 480px) {
    /* Reduce page padding */
    .block-container {
        padding: 0.75rem 0.5rem 2rem !important;
    }

    /* Stack all columns vertically */
    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 0 !important;
    }
    [data-testid="stHorizontalBlock"] > div {
        min-width: 100% !important;
        width: 100% !important;
        flex: 0 0 100% !important;
    }

    /* Nav segmented control — horizontal scroll, no scrollbar */
    [data-testid="stSegmentedControl"] {
        overflow-x: auto !important;
        -webkit-overflow-scrolling: touch !important;
        scrollbar-width: none !important;
        -ms-overflow-style: none !important;
    }
    [data-testid="stSegmentedControl"]::-webkit-scrollbar { display: none !important; }
    [data-testid="stSegmentedControl"] > div {
        min-width: max-content !important;
    }

    /* Metric cards — smaller values */
    [data-testid="stMetricValue"] { font-size: 1.2rem !important; }
    [data-testid="stMetricLabel"] { font-size: 0.72rem !important; }

    /* Dataframe / tables — horizontal scroll */
    [data-testid="stDataFrame"], .stDataFrame, .element-container table {
        overflow-x: auto !important;
        display: block !important;
    }

    /* Headers */
    h1 { font-size: 1.5rem !important; }
    h2 { font-size: 1.2rem !important; }
    h3 { font-size: 1.05rem !important; }

    /* Buttons — full width */
    [data-testid="stButton"] button { min-width: 100%; }
    .st-key-gamebar [data-testid="stButton"] button { min-width: 0; }
    .st-key-gamebar, .st-key-gamebar > div { flex-wrap: nowrap !important; }
    .st-key-gamebar [data-testid="stElementContainer"], .st-key-gamebar [data-testid="stPopover"], .st-key-gamebar [data-testid="stLayoutWrapper"] { width: auto !important; min-width: 0 !important; flex: 0 1 auto !important; }

    /* Main menu: five labels on one line */
    .st-key-mainnav button { padding-left: 0.5rem !important; padding-right: 0.5rem !important; }
    .st-key-mainnav button p { font-size: 0.86rem !important; white-space: nowrap; }
}

/* ═══ iPad mini portrait (481–820px) ══════════════════════════════════════ */
@media screen and (min-width: 481px) and (max-width: 820px) {
    .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }

    /* Nav — horizontal scroll */
    [data-testid="stSegmentedControl"] {
        overflow-x: auto !important;
        -webkit-overflow-scrolling: touch !important;
        scrollbar-width: none !important;
    }
    [data-testid="stSegmentedControl"]::-webkit-scrollbar { display: none !important; }
    [data-testid="stSegmentedControl"] > div { min-width: max-content !important; }

    /* Dataframe / tables — horizontal scroll */
    [data-testid="stDataFrame"], .stDataFrame, .element-container table {
        overflow-x: auto !important;
        display: block !important;
    }

    /* Rows of 4 or more wrap into 2×2. Rows of 2 or 3 must stay on one line:
       wrapping them pushed centered pages off to the right. */
    [data-testid="stHorizontalBlock"]:has(> div:nth-child(4)) { flex-wrap: wrap !important; }
    [data-testid="stHorizontalBlock"]:has(> div:nth-child(4)) > div {
        min-width: calc(50% - 1rem) !important; flex: 1 1 calc(50% - 1rem) !important; }
}

/* Centered pages (sign-in, notice): same on every screen, no spacer columns */
.st-key-login_box      { max-width: 560px; margin-left: auto; margin-right: auto; }
.st-key-disclaimer_box { max-width: 720px; margin-left: auto; margin-right: auto; }

/* Top bar stays on one line on phones; other stacked columns keep a gap */
@media screen and (max-width: 640px) {
    [data-testid="stHorizontalBlock"] { row-gap: 0.75rem !important; }
    .st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.5rem !important; }
    .st-key-topbar [data-testid="stHorizontalBlock"] > div { min-width: 0 !important; flex: 1 1 auto !important; width: auto !important; }
}

/* Training diagrams: fit wide screens, swipe sideways on phones */
.rho-fig { overflow-x: auto; margin: 0.25rem 0 0.75rem; }
.rho-fig img { display: block; width: 100%; max-width: 760px; min-width: 600px; }
</style>
""", unsafe_allow_html=True)

# ── Module imports ────────────────────────────────────────────────────────────
from rho.modules.auth       import (
    sign_in, sign_up, sign_out, get_user_id, get_user_metadata,
    restore_session, keep_fresh, current_token,
)
from rho.modules import session_cookie
from rho.modules.weather    import GFA_WINDS_URL
from rho.modules.insights   import get_preflight_brief, _derive_category, _format_sky
from rho.modules.comms      import get_comms
from rho.modules.kneeboard  import generate_kneeboard
from rho.modules.airport_diagram import (
    get_airport_layout, pick_active_end, generate_airport_diagram_png, components_label,
)
from rho.modules.navlog    import generate_navlog
from rho.modules.airspace_mins import (
    MINIMUMS as VFR_MINIMUMS, NOTES as VFR_MIN_NOTES, generate_vfr_mins_png,
)
from rho.modules.training  import (
    PROCEDURES, TECHNIQUES, ITEMS as TRAINING_ITEMS, PROCEDURE_KEYS,
    fill as training_fill, recommend_for_brief, has_numbers as training_has_numbers,
    all_text as training_all_text,
)
from rho.modules.reports   import generate_readiness_report, generate_lesson_plan
from rho.modules.feedback  import submit_feedback, FEEDBACK_FEATURES
from rho.modules.flights  import (
    create_flight, complete_flight, create_manual_flight,
    delete_flight, get_active_flights, get_flights, get_flight, get_progress,
    REQUIREMENTS, LABELS,
)
from rho.modules.acs import (
    log_flight_skills, get_flight_skill_matrix,
    get_training_plan, get_readiness_summary, get_skill_warnings,
    ACS_TASKS, RATING_LABELS,
)
from rho.modules.airport import get_airports_by_state
from rho.modules.my_files_ui import page_my_files
from rho.modules.references import LINKS as REFERENCE_LINKS
from rho.modules.cloud_builder import show_cloud_builder
from rho.modules.airspace_game import show_airspace_game
from rho.modules.metar_game import show_metar_game
from rho.modules.signs_game import show_signs_game
from rho.modules.sources import SOURCES, OFFICIAL, OTHER, check_all as check_sources
from rho.modules.forms import blank_navlog_pdf, preflight_worksheet_pdf
from rho.modules.visuals import get as get_visual
from rho.modules.profile import (
    create_or_update_profile, get_profile, get_favorites, save_favorites,
    get_my_students, get_my_instructor, get_pending_invites,
)
from rho.modules.instructor import (
    create_invite, accept_invite,
    get_student_flights, get_student_skill_log,
    save_instructor_ratings, get_instructor_ratings,
    get_all_student_ratings,
    cancel_invite, remove_instructor_link,
)
from rho.modules.aircraft import (
    AIRCRAFT_OPTIONS, AIRCRAFT_DISPLAY,
    get_aircraft, vspeeds_summary, fuel_endurance_hrs, max_range_nm,
)

# ── Session state ─────────────────────────────────────────────────────────────
for key, default in [
    ("authenticated",         False),
    ("user_email",            None),
    ("user_role",             None),   # "student" | "instructor"
    ("user_name",             None),
    ("current_page",          "home"),
    ("lib_focus",             None),     # {"key", "reason"} — technique opened from a brief
    ("last_brief",            None),
    ("pending_skills_flight", None),   # flight_id waiting for skill log after completion
    ("acs_editing_flight",    None),   # flight_id currently open in the inline ACS editor
    ("instr_student_id",      None),   # instructor dashboard: selected student
    ("generated_invite_link", None),   # persisted invite link so it survives reruns
    ("invite_email",          ""),     # email typed into instructor invite input
    ("pending_invite",        None),   # invite token preserved across login/signup rerun
    ("aircraft_type",         None),   # default aircraft type key (e.g. 'c172s')
    ("aircraft_tail",         None),   # default tail number (e.g. 'N12345')
    ("feedback_ids",          None),   # list of unique feedback entry IDs (int)
    ("feedback_next_id",      0),      # counter for next feedback entry ID
    ("disclaimer_accepted",   False),  # must click through once per session
    ("guest",                 False),  # looking around without an account
    ("auth_view",             None),   # None = landing page | "signin" | "signup"
    ("auth_notice",           None),   # one-time message above the sign-in form
    ("_restore_attempted",    False),  # prevents repeated restore attempts per session
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ── US States ─────────────────────────────────────────────────────────────────
US_STATES = [
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA",
    "HI","ID","IL","IN","IA","KS","KY","LA","ME","MD",
    "MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ",
    "NM","NY","NC","ND","OH","OK","OR","PA","RI","SC",
    "SD","TN","TX","UT","VT","VA","WA","WV","WI","WY",
]

ACS_TASK_DESCRIPTIONS = {
    "I-A":    "Pilot Qualifications — certificates, medical, currency requirements (61.3, 61.56, 61.57)",
    "I-B":    "Airworthiness — annual, 100-hr, ADs, equipment list, weight & balance",
    "I-C":    "Weather — METARs, TAFs, PIREPs, SIGMETs, G-AIRMETs, winds aloft, go/no-go decision",
    "I-D":    "Cross-Country Planning — sectional chart, VFR flight plan, fuel, alternates, TFRs",
    "I-E":    "National Airspace System — Class A/B/C/D/E/G rules, MOAs, restricted areas, TFRs",
    "I-F":    "Performance & Limitations — POH, density altitude, weight & balance, takeoff/landing distance",
    "I-G":    "Operation of Systems — engine, fuel, electrical, pitot-static, flight controls, avionics",
    "I-H":    "Human Factors — IMSAFE, hazardous attitudes, ADM, risk management",
    "II-A":   "Preflight Assessment — walk-around, oil, fuel quantity/quality, sumping, control check",
    "II-B":   "Flight Deck Management — checklist discipline, seat/rudder adjustment, passenger briefing",
    "II-C":   "Engine Starting — mixture, primer, start procedure, after-start checks",
    "II-D":   "Taxiing — throttle, brakes, heading, wind correction, speed control",
    "II-E":   "Taxiway Signs, Markings, Lighting — hold short lines, runway markings, incursion avoidance",
    "II-F":   "Before Takeoff Check — run-up: magnetos, carb heat, controls, instruments, abort criteria",
    "III-A":  "Communications & Lighting — radio procedures, light gun signals, CTAF, ATIS, clearances",
    "III-B":  "Traffic Patterns — entry/exit, rectangular course, wind correction, sequencing",
    "IV-A":   "Normal Takeoff & Climb — rotation speed, Vx vs Vy, crosswind correction, obstacle clearance",
    "IV-B":   "Normal Approach & Landing — VASI/PAPI, stabilised approach, flare, touchdown, rollout",
    "IV-C":   "Soft-Field Takeoff — full back pressure, ground effect, accelerate to Vx/Vy",
    "IV-D":   "Soft-Field Approach & Landing — flat attitude, nose high, minimum roll",
    "IV-E":   "Short-Field Takeoff — max performance climb, obstacle clearance speed",
    "IV-F":   "Short-Field Approach & Landing — precise airspeed, threshold crossing, spot landing",
    "IV-G":   "Crosswind Takeoff & Landing — crab vs sideslip, upwind main first, max demonstrated",
    "IV-H":   "Forward Slip to Landing — full rudder/opposite aileron, steepen descent, no flap awareness",
    "IV-I":   "Go-Around / Rejected Landing — full power, carb heat off, flap retraction sequence, Vx/Vy",
    "V-A":    "Steep Turns — 45° bank, altitude ±100 ft, airspeed ±10 kt, rollout on heading",
    "V-B":    "Ground Reference Maneuvers — rectangular course, S-turns, turns around a point; wind drift correction",
    "VI-A":   "Pilotage & Dead Reckoning — chart reading, checkpoints, estimated vs actual time/fuel",
    "VI-B":   "Navigation Systems & Radar — VOR, GPS, ATC radar services, flight following",
    "VI-C":   "Diversion — unexpected weather/fuel/ATC, pick alternate, new heading/time/fuel, notify ATC",
    "VI-D":   "Lost Procedures — maintain VFR, landmark ID, ATC assist, transponder 7700",
    "VII-A":  "Slow Flight — Vs+5–10 kt, all configurations, coordinated turns, stall recognition",
    "VII-B":  "Power-Off Stalls — approach config, buffet recognition, recovery with minimal altitude loss",
    "VII-C":  "Power-On Stalls — departure config, full power, recovery, no secondary stall",
    "VII-D":  "Spin Awareness — aerodynamics, incipient phase recognition, PARE recovery (no spin required)",
    "VIII-A": "Straight-and-Level (Instruments) — attitude + power, scan technique, ±10° heading, ±100 ft",
    "VIII-B": "Climbs & Descents (Instruments) — constant airspeed, level-off at altitude ±100 ft",
    "VIII-C": "Turns to Headings (Instruments) — standard rate, rollout ±10°, coordination",
    "VIII-D": "Unusual Attitudes (Instruments) — nose high: power, lower nose, wings level; nose low: power, wings, pull",
    "VIII-E": "Radio Nav & Radar (Instruments) — VOR intercept/track, ATC services under IMC-simulated",
    "IX-A":   "Emergency Descent — max-performance descent, clearing turns, Vne awareness",
    "IX-B":   "Emergency Landing (Simulated) — best glide, field selection, ABCDE checklist, pattern, mayday",
    "IX-C":   "Systems & Equipment Malfunctions — partial panel, vacuum failure, electrical, carb ice, rough engine",
    "IX-D":   "Emergency Equipment & Survival — ELT, life vest, first aid, survival kit knowledge",
    "X-A":    "Night Preparation — lighting, dark adaptation, night illusions, night currency requirements",
    "XI-A":   "After Landing, Parking & Securing — runway exit, taxi, shutdown, tie-down, chocks, logbook",
}

@st.cache_data(ttl=3600)
def cached_airports_by_state(state_code):
    return get_airports_by_state(state_code)


def airport_selector(label_state, label_airport, key_state, key_apt,
                     default_state="FL", default_icao=None):
    """Render a state → airport cascading selector. Returns selected ICAO string."""
    idx = US_STATES.index(default_state) if default_state in US_STATES else 0
    state = st.selectbox(label_state, US_STATES, index=idx, key=key_state)
    try:
        airports = cached_airports_by_state(state)
    except Exception as e:
        st.warning(f"Airport list unavailable: {e}")
        airports = []

    if airports:
        opts = {a["display"]: a["icao"] for a in airports}
        default_disp = next(
            (d for d, i in opts.items() if i == default_icao), list(opts.keys())[0]
        )
        sel = st.selectbox(label_airport, list(opts.keys()),
                           index=list(opts.keys()).index(default_disp), key=key_apt)
        return opts[sel]
    else:
        return st.text_input(label_airport, value=default_icao or "", key=key_apt).upper().strip()


# ── Shared helpers ────────────────────────────────────────────────────────────

def _progress_html(pct, color="#15803d"):
    """Dark, high-contrast progress bar (replaces Streamlit's light-on-light default)."""
    w = max(0.0, min(1.0, float(pct))) * 100
    return (
        "<div style='background:#cbd5e1;border-radius:4px;height:8px;"
        "overflow:hidden;margin:4px 0 12px;'>"
        "<div style='width:" + f"{w:.1f}" + "%;background:" + color + ";height:100%;"
        "border-radius:4px;'></div></div>"
    )


# ── Disclaimer ────────────────────────────────────────────────────────────────

def show_disclaimer():
    """Full-screen disclaimer shown once per session after login."""
    st.markdown("""
    <style>
    .disclaimer-box {
        background: #ffffff;
        border: 2px solid #e2e8f0;
        border-radius: 12px;
        padding: 2rem 2.5rem;
        max-width: 680px;
        margin: 3rem auto;
    }
    .disclaimer-title {
        font-size: 1.3rem;
        font-weight: 800;
        color: #1e293b;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .disclaimer-body {
        font-size: 0.88rem;
        color: #334155;
        line-height: 1.7;
    }
    .disclaimer-body li {
        margin-bottom: 0.5rem;
    }
    </style>
    """, unsafe_allow_html=True)

    with st.container(key="disclaimer_box"):
        st.markdown("""
        <div class="disclaimer-box">
          <div class="disclaimer-title">Important Notice — Please Read Before Continuing</div>
          <div class="disclaimer-body">
            <p>By using Rho, you acknowledge and agree to the following:</p>
            <ul>
              <li><b>Reference and training purposes only.</b> Rho is an educational tool designed to support student pilot training. It does not replace official FAA publications, your Pilot's Operating Handbook, your certified flight instructor (CFI), or any other authoritative aviation resource.</li>
              <li><b>Not a legal logbook.</b> Flight records entered in Rho do not constitute a legal pilot logbook under 14 CFR Part 61. You are solely responsible for maintaining an accurate and compliant logbook as required by the FAA.</li>
              <li><b>Go/No-Go is advisory only.</b> The go/no-go assessment is an automated interpretation of weather and condition data. It is a training aid and situational awareness tool — it does not constitute a directive or authorization to fly. The pilot-in-command (PIC) bears full responsibility for all preflight decisions.</li>
              <li><b>Information may not be current.</b> Weather data, NOTAMs, TFRs, airspace information, and other content are fetched from third-party sources and may be delayed, incomplete, or inaccurate. Always verify critical information through official FAA and NOAA sources before flight.</li>
              <li><b>FAA and official sources are authoritative.</b> In any conflict between information displayed in Rho and official FAA, NOAA, or regulatory sources, the official source governs. Visit <a href="https://www.faa.gov" target="_blank">faa.gov</a> and <a href="https://aviationweather.gov" target="_blank">aviationweather.gov</a> for authoritative data.</li>
              <li><b>No liability.</b> Rho and its developers assume no liability for decisions made based on information provided by this application. Use of Rho is at your own risk.</li>
            </ul>
          </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "I Understand & Agree — Continue to Rho",
            type="primary",
            use_container_width=True,
            key="disclaimer_agree_btn",
        ):
            st.session_state.disclaimer_accepted = True
            st.rerun()


# ── Auth ──────────────────────────────────────────────────────────────────────

def _set_auth_view(view):
    """Callback: open the sign-in or create-account form (from the landing page or as a guest)."""
    st.session_state.auth_view = view


def _signed_in(email):
    """Switch this session from visitor or guest to the account that just signed in."""
    ss = st.session_state
    ss.authenticated, ss.user_email = True, email
    ss.guest, ss.auth_view, ss.auth_notice = False, None, None
    ss.user_role = ss.user_name = ss.aircraft_type = ss.aircraft_tail = ss.favorites = None
    # Keep an instructor invite across the rerun, and open Profile to accept it
    tok = st.query_params.get("invite")
    if tok:
        ss.pending_invite = tok
        ss.current_page = "profile"


def show_auth():
    """Landing page, or the sign-in / create-account form."""
    view = st.session_state.auth_view
    if view is None and st.query_params.get("invite"):
        view = "signin"
    # Aviation sky background
    st.markdown("""
    <style>
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(160deg, #0a1628 0%, #0d2a4a 35%, #1a4f7a 65%, #4a90c4 100%) !important;
    }
    [data-testid="stMain"]   { background: transparent !important; }
    [data-testid="stBottom"] { background: transparent !important; }
    /* Override app background on login page */
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(160deg, #0a1628 0%, #0d2a4a 35%, #1a4f7a 65%, #4a90c4 100%) !important;
    }
    /* White labels for form fields on dark background */
    [data-testid="stTextInput"] label,
    [data-testid="stSelectbox"] label,
    [data-testid="stForm"] label { color: rgba(255,255,255,0.9) !important; }
    /* Tab styles injected globally above — no duplicate needed here */
    .rho-login-card {
        background: rgba(255,255,255,0.95);
        border-radius: 16px;
        padding: 2rem 2.5rem 2.5rem;
        box-shadow: 0 20px 60px rgba(0,0,0,0.4);
        backdrop-filter: blur(10px);
    }
    .rho-login-header {
        text-align: center;
        margin-bottom: 0.25rem;
    }
    .rho-login-logo {
        font-size: 3rem;
        line-height: 1;
        margin-bottom: 0.25rem;
        filter: brightness(0) invert(1);
    }
    .rho-login-title {
        font-size: 2rem;
        font-weight: 800;
        color: #ffffff;
        letter-spacing: -0.5px;
        margin: 0;
        text-shadow: 0 1px 4px rgba(0,0,0,0.4);
    }
    .rho-login-tagline {
        font-size: 0.9rem;
        color: #b8d4f0;
        margin: 0.15rem 0 0;
        font-style: italic;
    }
    .rho-land { color: #e2ecf7; font-size: 0.95rem; line-height: 1.55; text-align: center; margin: 0.25rem 0 1rem; }
    .rho-land b { color: #ffffff; }
    .rho-form-title { color: #ffffff; font-size: 1.25rem; font-weight: 700; margin: 0; }
    .st-key-auth_switch button, .st-key-auth_switch button p { color: #ffffff !important; }
    .st-key-auth_switch button { background: transparent !important; border: 1px solid rgba(255,255,255,0.45) !important; }
    .st-key-guest_go button { background: #38bdf8 !important; border-color: #38bdf8 !important; min-height: 3rem; }
    .st-key-guest_go button p { color: #0a1628 !important; font-weight: 700; }
    </style>
    """, unsafe_allow_html=True)

    with st.container(key="login_box"):
        st.markdown(f"""
        <div class="rho-login-header">
            <img src="{logo_data_uri(height=126)}" alt="Rho Co-Pilot" style="width:330px;height:auto;max-width:88%;margin:0.5rem auto 0.9rem;display:block;">
            <p class="rho-login-tagline">VFR flight planning and training for student pilots</p>
        </div>
        """, unsafe_allow_html=True)
        if view is None:
            _render_landing()
            return
        if st.session_state.auth_notice:
            st.warning(st.session_state.auth_notice)
        if view == "signin":
            st.markdown("<p class='rho-form-title'>Sign in</p>", unsafe_allow_html=True)
            with st.form("signin"):
                email = st.text_input("Email")
                pw    = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", use_container_width=True):
                    try:
                        sign_in(email, pw)
                        # Bootstrap profile from metadata if this is a freshly confirmed account
                        try:
                            prof = get_profile()
                            if not prof or not prof.get("full_name"):
                                meta = get_user_metadata()
                                if meta:
                                    create_or_update_profile(
                                        full_name=meta.get("full_name"),
                                        role=meta.get("role", "student"),
                                    )
                        except Exception:
                            pass
                        _signed_in(email)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Sign-in failed: {e}")
        else:
            st.markdown("<p class='rho-form-title'>Create your account</p>", unsafe_allow_html=True)
            with st.form("signup"):
                email     = st.text_input("Email")
                pw        = st.text_input("Password (min 6 chars)", type="password")
                full_name = st.text_input("Full Name", placeholder="First Last")
                role      = st.selectbox("I am a …", ["student", "instructor"])
                tos_ok    = st.checkbox(
                    "I agree that Rho is for reference and training purposes only, "
                    "does not constitute a legal logbook, and that I am the pilot-in-command "
                    "responsible for all flight decisions."
                )
                if st.form_submit_button("Create Account", use_container_width=True):
                    if not tos_ok:
                        st.error("Please agree to the terms above before creating an account.")
                        st.stop()
                    try:
                        sign_up(email, pw, full_name=full_name, role=role)
                        # Email confirmation is required — try signing in immediately,
                        # but gracefully handle the "not confirmed" case.
                        try:
                            sign_in(email, pw)
                            create_or_update_profile(full_name=full_name, role=role)
                            _signed_in(email)
                            st.rerun()
                        except Exception as signin_err:
                            err_lower = str(signin_err).lower()
                            if "not confirmed" in err_lower or "email" in err_lower:
                                st.markdown(
                                    f"<div style='background:rgba(255,255,255,0.15);border:1px solid "
                                    f"rgba(255,255,255,0.35);border-radius:8px;padding:1rem;"
                                    f"color:#ffffff;font-size:0.9rem;'>"
                                    f"<b>Almost there!</b> A confirmation link has been sent to "
                                    f"<b>{email}</b>. Click it to activate your account, "
                                    f"then come back here and sign in."
                                    f"</div>",
                                    unsafe_allow_html=True,
                                )
                            else:
                                raise signin_err
                    except Exception as e:
                        err_lower = str(e).lower()
                        if "not confirmed" in err_lower or "email" in err_lower:
                            st.markdown(
                                f"<div style='background:rgba(255,255,255,0.15);border:1px solid "
                                f"rgba(255,255,255,0.35);border-radius:8px;padding:1rem;"
                                f"color:#ffffff;font-size:0.9rem;'>"
                                f"<b>Almost there!</b> A confirmation link has been sent to "
                                f"<b>{email}</b>. Click it to activate your account, "
                                f"then come back here and sign in."
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                        else:
                            st.error(f"Sign-up failed: {e}")

        with st.container(key="auth_switch"):
            c1, c2 = st.columns(2)
            other = ("signup", "Create an account") if view == "signin" else ("signin", "I have an account")
            c1.button(other[1], key="auth_other", use_container_width=True, on_click=_set_auth_view, args=(other[0],))
            c2.button("Back", key="auth_back", use_container_width=True, on_click=_leave_auth)


def _leave_auth():
    """Callback: back to the landing page, or to where a guest was."""
    st.session_state.auth_view = None
    st.session_state.auth_notice = None
    if "invite" in st.query_params:
        del st.query_params["invite"]


def _go_guest():
    st.session_state.guest = True


def _render_landing():
    st.markdown("<div style='height:0.9rem'></div>", unsafe_allow_html=True)
    st.button("Continue as guest", key="guest_go", type="primary", use_container_width=True, on_click=_go_guest)
    with st.container(key="auth_switch"):
        c1, c2 = st.columns(2)
        c1.button("Sign in", key="land_signin", use_container_width=True, on_click=_set_auth_view, args=("signin",))
        c2.button("Create account", key="land_signup", use_container_width=True, on_click=_set_auth_view, args=("signup",))
    st.markdown(
        "<div class='rho-land' style='font-size:0.82rem;margin-top:0.75rem;'>A free account saves your go / no-go "
        "decisions, flight log, ACS progress, favorites and private files.</div>",
        unsafe_allow_html=True,
    )


# ── Guests ────────────────────────────────────────────────────────────────────

# Pages that need an account: page key -> (title, what it does)
ACCOUNT_PAGES = {
    "logbook":    ("Flight Log", "saves your flights, briefs and debriefs, and counts your hours toward the certificate"),
    "skills":     ("ACS Skills", "tracks how ready you are for each checkride task"),
    "my_files":   ("My Files", "keeps your own checklists, notes and documents private to you"),
    "profile":    ("Profile", "stores your name, role and default airplane"),
    "feedback":   ("Feedback", "sends your ideas and problems straight to the Rho team"),
    "instructor": ("Students", "shows an instructor their connected students"),
}


def is_guest():
    return bool(st.session_state.guest and not st.session_state.authenticated)


def _gate(title, what):
    """Callback for anything a guest taps that needs an account: opens the prompt below."""
    st.session_state.gate = (title, what)


@st.dialog("Create a free account")
def _account_prompt(title, what):
    st.markdown(f"**{title}**")
    st.markdown(what)
    st.caption("It's free. Your brief stays here while you sign up or sign in.")
    if st.button("Create a free account", key="gate_up", type="primary", use_container_width=True):
        _set_auth_view("signup")
        st.rerun()
    if st.button("I have an account", key="gate_in", use_container_width=True):
        _set_auth_view("signin")
        st.rerun()


def _signin_buttons(where):
    c1, c2, _ = st.columns([1, 1, 2])
    c1.button("Create a free account", key=f"gate_up_{where}", type="primary", use_container_width=True,
              on_click=_set_auth_view, args=("signup",))
    c2.button("Sign in", key=f"gate_in_{where}", use_container_width=True,
              on_click=_set_auth_view, args=("signin",))


def _example_tag():
    st.markdown("<span style='background:#fef3c7;color:#92400e;font-weight:700;font-size:11px;"
                "padding:2px 8px;border-radius:4px;'>EXAMPLE: this is what yours could look like</span>",
                unsafe_allow_html=True)


def page_locked(page):
    """What an account adds, shown with example data. Every button opens the account prompt."""
    title, what = ACCOUNT_PAGES[page]
    st.header(title)
    st.info(f"**{title} comes with a free account.** It {what}.")
    if page == "logbook":
        st.caption(LOG_NOTE)
    _signin_buttons(page)
    if page not in ("logbook", "skills", "my_files"):
        return
    st.divider()
    _example_tag()

    if page == "logbook":
        for col, (lbl, val, pct, clr) in zip(st.columns(4), (
                ("Total Hours", "24.3 / 40", .61, "#15803d"), ("Solo Hours", "4.1 / 10", .41, "#0284c7"),
                ("Dual Hours", "20.2 / 20", 1, "#7c3aed"), ("Requirements Met", "5 / 11", .45, "#f59e0b"))):
            col.metric(lbl, val)
            col.markdown(_progress_html(pct, clr), unsafe_allow_html=True)
        for i, (line, note) in enumerate((
                ("KSRQ to KVNC, 1h 12m, Cessna 172S", "GO. Crosswind landings, 6 kt from the left. Flare late on the second one."),
                ("KSRQ local, 0h 54m, Cessna 172S", "Slow flight and power-off stalls. Altitude within 80 ft."),
                ("KSRQ to KPGD", "NO-GO. Ceiling 1,400 ft at the destination."))):
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                c1.markdown(f"**{line}**  \n{note}")
                c2.button("Open", key=f"ex_log_{i}", use_container_width=True, on_click=_gate,
                          args=("Keep every flight in one place", "Rho saves the brief you flew with, your notes and your hours, and shows what's left for your certificate."))
        st.button("Log a past flight", key="ex_log_add", type="primary", on_click=_gate,
                  args=("Log your flights", "Add past flights and Rho counts your hours toward the Part 61 minimums."))
    elif page == "skills":
        st.markdown("**ACS Checkride Readiness: 38%**, 17 of 45 tasks at standard")
        st.markdown(_progress_html(.38), unsafe_allow_html=True)
        for i, (code, clr, name, note) in enumerate((
                ("R", "#dc2626", "VII-B Power-Off Stalls", "Practice next"),
                ("Y", "#d97706", "IV-G Crosswind Takeoff & Landing", "Getting there"),
                ("Y", "#d97706", "VI-C Diversion", "Getting there"),
                ("G", "#16a34a", "V-A Steep Turns", "At standard"))):
            c1, c2 = st.columns([4, 1])
            c1.markdown(f"<span style='background:{clr};color:white;padding:1px 6px;border-radius:3px;font-size:11px;"
                        f"font-weight:700;'>{code}</span> <b>{name}</b> <span style='color:#475569;'>{note}</span>",
                        unsafe_allow_html=True)
            c2.button("Rate", key=f"ex_acs_{i}", use_container_width=True, on_click=_gate,
                      args=("Track your checkride readiness", "Rate each task after a flight. Rho shows your weak spots, plans your next lesson, and can share it with your instructor."))
    else:
        for i, n in enumerate(("Cessna 172S checklist", "Preflight walk-around", "Notes from lesson 14", "Weight and balance sheet.pdf")):
            st.button(n, key=f"ex_file_{i}", use_container_width=True, on_click=_gate,
                      args=("Bring your own checklists", "Add your checklists, notes, photos and PDFs. Tick through a checklist in the airplane. Only you can open your files."))
        st.button("Add a checklist", key="ex_file_add", type="primary", on_click=_gate,
                  args=("Bring your own checklists", "Type or upload a checklist and run it item by item. Only you can open your files."))


def page_home_guest():
    st.header("Welcome to Rho")
    st.markdown("You're looking around as a guest. Here's what you can do now:")
    c1, c2, c3 = st.columns(3)
    for col, key, label, text in (
        (c1, "preflight", "Plan a flight", "Live weather, airspace, TFRs, frequencies, a kneeboard and a nav log."),
        (c2, "procedures", "Study procedures", "Maneuvers, flows, emergencies and speeds, step by step."),
        (c3, "games", "Play a game", "Taxi a real airport, fly through airspace, decode weather, build clouds."),
    ):
        with col:
            if st.button(label, key=f"guest_{key}", type="primary", use_container_width=True):
                st.session_state.current_page = key
                st.rerun()
            st.caption(text)
    st.divider()
    st.markdown("**See what a free account adds**")
    c1, c2, c3 = st.columns(3)
    for col, key, label, text in (
        (c1, "logbook", "Flight Log", "Every brief, decision and debrief, with your hours counted. For personal tracking only, not an official logbook."),
        (c2, "skills", "ACS Progress", "How ready you are for each checkride task."),
        (c3, "my_files", "My Files", "Your own checklists, notes and documents, private to you."),
    ):
        with col:
            if st.button(label, key=f"guest_{key}", use_container_width=True):
                st.session_state.current_page = key
                st.rerun()
            st.caption(text)
    _signin_buttons("home")


# ── Navigation ────────────────────────────────────────────────────────────────

def show_nav():
    guest = is_guest()
    # Lazy-load profile into session state once per session
    if st.session_state.user_role is None and not guest:
        try:
            prof = get_profile()
            if prof:
                st.session_state.user_role     = prof.get("role", "student")
                st.session_state.user_name     = prof.get("full_name") or st.session_state.user_email
                st.session_state.aircraft_type = prof.get("aircraft_type")
                st.session_state.aircraft_tail = prof.get("tail_number")
        except Exception:
            pass

    name_display = "Guest" if guest else (st.session_state.user_name or st.session_state.user_email or "Pilot")
    role_display = "Nothing is saved" if guest else (st.session_state.user_role or "student").capitalize()

    # Five sections. A section with more than one page shows a second row.
    sections = [
        ("Home",     [("Home", "home")]),
        ("Train",    [("Procedures", "procedures"), ("Techniques", "techniques"),
                      ("Games", "games"), ("References", "references")]),
        ("Fly",      [("Pre-Flight Brief", "preflight"), ("Flight Log", "logbook"), ("Tools", "tools")]),
        ("Skills Progress", [("ACS Skills", "skills")]),
        ("My Files", [("My Files", "my_files")]),
    ]
    if st.session_state.user_role == "instructor":
        sections.append(("Students", [("Students", "instructor")]))

    # ── Top bar: brand + pilot info + account menu ───────────────────────────
    with st.container(key="topbar"):
        brand_col, info_col, acct_col = st.columns([1, 5, 2])
    with brand_col:
        st.markdown(
            "<div style='font-size:1.1rem;font-weight:800;color:#1e293b;white-space:nowrap;"
            "padding:6px 0;letter-spacing:-0.5px;display:flex;align-items:center;gap:6px;'>"
            f"<img src='{logo_data_uri(height=28, mark=BRAND_ICON, fg='#0d2a4a', accent='#0284c7')}' "
            "alt='' style='height:28px;'>Rho</div>",
            unsafe_allow_html=True,
        )
    with info_col:
        st.markdown(
            f"<div style='padding:6px 0;font-size:0.82rem;color:#64748b;'>"
            f"<b style='color:#1e293b;'>{name_display}</b> &nbsp;·&nbsp; {role_display}"
            f"</div>",
            unsafe_allow_html=True,
        )
    with acct_col:
        with st.popover("Sign in" if guest else "Account", use_container_width=True):
            if guest:
                st.button("Sign in", key="nav_signin", type="primary", use_container_width=True,
                          on_click=_set_auth_view, args=("signin",))
                st.button("Create account", key="nav_signup", use_container_width=True,
                          on_click=_set_auth_view, args=("signup",))
            for _lbl, _key in ((("Guide", "guide"), ("Data Sources", "sources")) if guest else
                               (("Profile", "profile"), ("Guide", "guide"), ("Data Sources", "sources"),
                                ("Feedback", "feedback"))):
                if st.button(_lbl, key=f"acct_{_key}", use_container_width=True,
                             type="primary" if st.session_state.current_page == _key else "secondary"):
                    st.session_state.current_page = _key
                    st.rerun()
            if not guest:
                st.divider()
            if not guest and st.button("Sign Out", key="signout", use_container_width=True):
                sign_out()
                # Clear everything, so the next person on this device sees nothing of yours
                st.session_state.clear()
                st.session_state._restore_attempted = True
                st.rerun()

    # ── Navigation: sections, then pages inside the open section ─────────────
    page = st.session_state.current_page

    def _go(key):
        st.session_state.current_page = key
        st.session_state.lib_focus = None
        st.rerun()

    # None on an account page (Profile / Guide / Feedback): nothing highlighted
    section = next((name for name, pages in sections if page in [k for _, k in pages]), None)
    last = st.session_state.setdefault("_last_in_section", {})     # reopen a section where you left it
    if section:
        last[section] = page

    # Keys change with the page, so the highlight follows jumps made by buttons
    with st.container(key="mainnav"):
        picked = st.segmented_control("Sections", [name for name, _ in sections], default=section,
                                      key=f"_nav_{page}", label_visibility="collapsed")
    if picked and picked != section:
        _go(last.get(picked) or dict(sections)[picked][0][1])

    pages = dict(sections).get(section) or []
    if len(pages) > 1:
        label = next(lbl for lbl, k in pages if k == page)
        with st.container(key="subnav"):
            sub = st.segmented_control("Pages", [lbl for lbl, _ in pages], default=label,
                                       key=f"_subnav_{page}", label_visibility="collapsed")
        if sub and sub != label:
            _go(dict(pages)[sub])

    # ── Profile missing banner ────────────────────────────────────────────────
    if st.session_state.user_role is None and not guest:
        col_pmsg, col_pbtn = st.columns([5, 1])
        with col_pmsg:
            st.warning("Profile not set up — add your name, role, and default aircraft.")
        with col_pbtn:
            if st.button("Set Up Profile", key="nav_profile_prompt"):
                st.session_state.current_page = "profile"
                st.rerun()

    # ── Active flight banner ──────────────────────────────────────────────────
    try:
        active_flights = [] if guest else get_active_flights()
    except Exception:
        active_flights = []

    if active_flights:
        f = active_flights[0]
        col_msg, col_btn = st.columns([5, 1])
        with col_msg:
            st.info(
                f"Active flight in progress: **{f['origin']} → {f['destination']}** "
                f"(planned {f.get('planned_date', '')})"
            )
        with col_btn:
            if st.button("Complete Log", key="banner_complete", use_container_width=True):
                st.session_state.current_page = "logbook"
                st.rerun()

    if len(pages) < 2:                 # the second row already draws a line
        st.divider()
    return st.session_state.current_page


# ── Dashboard / Home ──────────────────────────────────────────────────────────

def page_home():
    if is_guest():
        page_home_guest()
        return
    name_str = st.session_state.user_name or st.session_state.user_email or "Pilot"
    st.header(f"Welcome back, {name_str}")

    # Aircraft badge
    ac_key  = st.session_state.get("aircraft_type")
    ac_tail = st.session_state.get("aircraft_tail")
    if ac_key:
        ac = get_aircraft(ac_key)
        if ac:
            tail_str = f" — {ac_tail}" if ac_tail else ""
            st.caption(f"{ac['display']}{tail_str}")

    st.divider()

    # ── Part 61 flight hours ──────────────────────────────────────────────────
    try:
        prog      = get_progress()
        total_hrs = prog["logged"].get("total_hours", 0)
        solo_hrs  = prog["logged"].get("solo_hours", 0)
        dual_hrs  = prog["logged"].get("dual_hours", 0)
        met_count = sum(1 for p in prog["progress"].values() if p["met"])
        total_req = len(prog["progress"])
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            pct_t = min(total_hrs / 40.0, 1.0)
            st.metric("Total Hours", f"{total_hrs:.1f} / 40")
            st.markdown(_progress_html(pct_t), unsafe_allow_html=True)
        with c2:
            pct_s = min(solo_hrs / 10.0, 1.0)
            st.metric("Solo Hours", f"{solo_hrs:.1f} / 10")
            st.markdown(_progress_html(pct_s, "#0284c7"), unsafe_allow_html=True)
        with c3:
            pct_d = min(dual_hrs / 20.0, 1.0)
            st.metric("Dual Hours", f"{dual_hrs:.1f} / 20")
            st.markdown(_progress_html(pct_d, "#7c3aed"), unsafe_allow_html=True)
        with c4:
            st.metric("Requirements Met", f"{met_count} / {total_req}")
            pct_r = min(met_count / max(total_req, 1), 1.0)
            st.markdown(_progress_html(pct_r, "#f59e0b"), unsafe_allow_html=True)
        st.caption("Hours come from your Flight Log. " + LOG_NOTE_SHORT)
    except Exception:
        pass

    # ── ACS checkride readiness ───────────────────────────────────────────────
    try:
        readiness = get_readiness_summary()
        pct   = readiness["pct"]
        green = readiness["green"]
        total = readiness["total"]
        st.markdown(
            f"**ACS Checkride Readiness: {pct}%** "
            f"— {green} of {total} tasks at standard"
        )
        st.markdown(_progress_html(pct / 100), unsafe_allow_html=True)
    except Exception:
        pass

    st.divider()
    if _favorites():
        _render_favorite_buttons("home")
        st.divider()

    # ── Two-column: recent flights + training priorities ───────────────────────
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.subheader("Recent Flights")
        try:
            recent = get_flights(limit=5, status="completed")
        except Exception:
            recent = []
        if recent:
            for f in recent:
                h, m    = divmod(f.get("duration_min") or 0, 60)
                ac_str  = ""
                if f.get("tail_number"):
                    ac_str = f" · {f['tail_number']}"
                elif f.get("aircraft_type"):
                    ac_str = " · " + AIRCRAFT_DISPLAY.get(f.get("aircraft_type", ""), "")
                st.markdown(
                    f"**{f.get('flight_date', '—')}** &nbsp; "
                    f"{f['origin']} → {f['destination']} "
                    f"— {h}h {m:02d}m{ac_str}"
                )
        else:
            st.caption("No completed flights yet.")
        if st.button("Go to Flight Log →", key="dash_goto_log"):
            st.session_state.current_page = "logbook"
            st.rerun()

    with col_right:
        st.subheader("Training Priorities")
        try:
            plan = get_training_plan()
        except Exception:
            plan = []
        if plan:
            for item in plan[:5]:
                badge_clr = {3: "#16a34a", 2: "#d97706", 1: "#dc2626"}.get(
                    item.get("rating"), "#94a3b8"
                )
                rating_lbl = {3: "G", 2: "Y", 1: "R"}.get(item.get("rating"), "·")
                st.markdown(
                    f"<span style='background:{badge_clr};color:white;padding:1px 5px;"
                    f"border-radius:3px;font-size:11px;font-weight:700;'>{rating_lbl}</span>"
                    f" <b>{item['task_id']}</b> {item['name']}",
                    unsafe_allow_html=True,
                )
        else:
            st.success("All tasks at standard — checkride ready!")
        if st.button("Go to ACS Skills →", key="dash_goto_skills"):
            st.session_state.current_page = "skills"
            st.rerun()

    st.divider()

    # ── Quick actions ─────────────────────────────────────────────────────────
    st.subheader("Quick Actions")
    qa1, qa2, qa3 = st.columns(3)
    with qa1:
        if st.button("New Pre-Flight Brief", use_container_width=True, type="primary",
                     key="dash_goto_brief"):
            st.session_state.current_page = "preflight"
            st.rerun()
    with qa2:
        if st.button("Log a Past Flight", use_container_width=True,
                     key="dash_goto_log2"):
            st.session_state.current_page = "logbook"
            st.rerun()
    with qa3:
        if st.button("Profile / Aircraft", use_container_width=True,
                     key="dash_goto_profile"):
            st.session_state.current_page = "profile"
            st.rerun()


# ── Pre-Flight Brief ──────────────────────────────────────────────────────────

def page_preflight():
    st.header("Pre-Flight Brief")

    # Airport selectors
    cols = st.columns([1, 2, 1, 2, 1])
    with cols[0]:
        state_o = st.selectbox("Origin State", US_STATES,
                               index=US_STATES.index("FL"), key="pf_state_o")
    with cols[1]:
        try:
            apts_o = cached_airports_by_state(state_o)
        except Exception:
            apts_o = []
        if apts_o:
            opts_o = {a["display"]: a["icao"] for a in apts_o}
            def_o  = next((d for d, i in opts_o.items() if i == "KSRQ"), list(opts_o.keys())[0])
            origin = opts_o[st.selectbox("Origin", list(opts_o.keys()),
                                          index=list(opts_o.keys()).index(def_o), key="pf_apt_o")]
        else:
            origin = st.text_input("Origin ICAO", value="KSRQ", key="pf_apt_o").upper().strip()

    with cols[2]:
        state_d = st.selectbox("Dest State", US_STATES,
                               index=US_STATES.index("FL"), key="pf_state_d")
    with cols[3]:
        try:
            apts_d = cached_airports_by_state(state_d)
        except Exception:
            apts_d = []
        if apts_d:
            opts_d = {a["display"]: a["icao"] for a in apts_d}
            def_d  = next((d for d, i in opts_d.items() if i == "KVNC"), list(opts_d.keys())[0])
            dest   = opts_d[st.selectbox("Destination", list(opts_d.keys()),
                                          index=list(opts_d.keys()).index(def_d), key="pf_apt_d")]
        else:
            dest = st.text_input("Destination ICAO", value="KVNC", key="pf_apt_d").upper().strip()

    with cols[4]:
        alt = st.number_input("Cruise Alt (ft)", value=3500, step=500)

    # ── Aircraft (per-flight, profile default pre-fills) ──────────────────────
    ac_cols = st.columns([2, 1])
    with ac_cols[0]:
        ac_options_list = ["(none)"] + list(AIRCRAFT_OPTIONS.keys())
        default_ac_disp = AIRCRAFT_DISPLAY.get(st.session_state.get("aircraft_type") or "", "(none)")
        ac_idx = ac_options_list.index(default_ac_disp) if default_ac_disp in ac_options_list else 0
        ac_sel = st.selectbox("Aircraft Type", ac_options_list, index=ac_idx, key="pf_aircraft")
        pf_aircraft_key = AIRCRAFT_OPTIONS.get(ac_sel) if ac_sel != "(none)" else None
    with ac_cols[1]:
        pf_tail = st.text_input(
            "Tail Number",
            value=st.session_state.get("aircraft_tail") or "",
            placeholder="N12345",
            key="pf_tail",
        ).strip().upper() or None

    if st.button("Generate Brief", type="primary", use_container_width=True):
        with st.spinner("Fetching weather, airspace, and comms..."):
            try:
                brief          = get_preflight_brief(origin, dest, cruise_alt_ft=alt)
                try:
                    skill_warnings = [] if is_guest() else get_skill_warnings(brief)
                except Exception:
                    skill_warnings = []
                comms_o        = get_comms(origin)
                comms_d        = get_comms(dest)
                st.session_state.last_brief = {
                    "brief": brief, "skill_warnings": skill_warnings,
                    "comms_o": comms_o, "comms_d": comms_d,
                    "aircraft_key": pf_aircraft_key,
                    "tail_number":  pf_tail,
                }
            except Exception as e:
                print(f"[Rho] Brief failed: {e!r}")
                st.error("The brief didn't finish. Please try again in a minute. If it keeps happening, "
                         "get your weather from aviationweather.gov or call 1-800-WX-BRIEF.")
                return

    if st.session_state.last_brief:
        # Aircraft + tail come from the current selectors, so changing them after
        # generating the brief updates the brief and the PDFs (weather doesn't change).
        _render_brief(**{**st.session_state.last_brief,
                         "aircraft_key": pf_aircraft_key,
                         "tail_number":  pf_tail})


def _route_map_image(brief):
    """
    Generate a route overview map as PNG bytes.
    Delegates to map_utils (contextily tiles + shapely polygons).
    Returns PNG bytes, or None if coordinates are unavailable.
    """
    origin_apt = brief.get("origin_apt") or {}
    dest_apt   = brief.get("dest_apt")   or {}
    o_lat = origin_apt.get("lat")
    o_lon = origin_apt.get("lon")
    d_lat = dest_apt.get("lat")
    d_lon = dest_apt.get("lon")
    if not all([o_lat, o_lon, d_lat, d_lon]):
        return None

    try:
        from rho.modules.map_utils import generate_route_map_png
        return generate_route_map_png(
            o_lat, o_lon, d_lat, d_lon,
            brief.get("origin_icao", "ORIG"),
            brief.get("dest_icao",   "DEST"),
            airspaces=brief.get("airspaces"),
            cruise_alt_ft=brief.get("cruise_alt_ft", 3500),
            width_in=9.0, height_in=6.0,
            dark=True,
        )
    except Exception:
        return None


def _fmt_ts(iso_str):
    """Format an ISO timestamp string to 'YYYY-MM-DD HH:MM UTC'."""
    if not iso_str:
        return None
    try:
        clean = str(iso_str).replace("Z", "+00:00")
        dt    = _dt.fromisoformat(clean)
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return str(iso_str)[:16]


def _fmt_z(iso_str):
    """'2026-12-29T18:00Z' -> '29th 18Z' style: day/hourZ, as pilots read a TAF."""
    try:
        t = _dt.fromisoformat(str(iso_str).replace("Z", "+00:00"))
        return f"{t.day:02d}/{t.hour:02d}{'' if not t.minute else f'{t.minute:02d}'}Z"
    except ValueError:
        return "?"


def _winds_entry(brief):
    """Winds aloft, read by the pilot from the official map. Feeds the nav log and kneeboard."""
    alt = int(brief.get("cruise_alt_ft") or 3500)
    with st.expander("Winds aloft: add them for your nav log", expanded=not brief.get("winds_aloft")):
        st.markdown(f"The old winds aloft tables ended in November 2026. Open the [official winds map]({GFA_WINDS_URL}), "
                    f"set it near **{alt:,} ft**, and enter the wind along your route.")
        with st.form(f"winds_{brief['origin_icao']}_{brief['dest_icao']}_{alt}", border=False):
            c1, c2, c3 = st.columns(3)
            wdir = c1.number_input("From (degrees true)", 0, 360, value=None, step=10, placeholder="270")
            wspd = c2.number_input("Speed (kt)", 0, 150, value=None, step=1, placeholder="15")
            wtmp = c3.number_input("Temp (°C, optional)", -60, 50, value=None, step=1)
            if st.form_submit_button("Use this wind"):
                if wdir is None or wspd is None:
                    st.error("Enter both direction and speed.")
                else:
                    wdir = wdir or 360
                    brief["winds_aloft"] = {str(alt): {
                        "dir": wdir, "spd": wspd, "temp_c": wtmp, "station": "pilot",
                        "label": f"{wdir:03d}° @ {wspd} kt" + (f"  {wtmp:+d}°C" if wtmp is not None else ""),
                    }}
                    st.rerun()
        wa = (brief.get("winds_aloft") or {}).get(str(alt))
        if not wa:
            st.caption("Until you add it, the nav log and kneeboard assume no wind: groundspeed equals airspeed.")
    if wa:
        st.success(f"Using {wa['label']} at {alt:,} ft in your nav log and kneeboard.")


def _render_brief_snapshot(flight):
    """
    Render a compact historical brief from a completed flight record.
    Uses weather_snap / route_snap JSONB stored at brief creation time.
    """
    # Timestamp
    brief_at = flight.get("brief_at") or flight.get("created_at")
    if brief_at:
        st.caption(f"Brief generated: {_fmt_ts(brief_at)}")

    # Aircraft (at brief time)
    ac_type = flight.get("aircraft_type")
    ac_tail = flight.get("tail_number")
    if ac_type:
        ac = get_aircraft(ac_type)
        if ac:
            tail_str = f" ({ac_tail})" if ac_tail else ""
            st.caption(f"Aircraft: {ac['display']}{tail_str}  ·  {vspeeds_summary(ac)}")

    # Recommendation
    rec     = flight.get("recommendation", "—")
    reason  = flight.get("reason", "")
    rec_clr = {"GO": "#15803d", "CAUTION": "#92400e", "NO-GO": "#991b1b"}.get(rec, "#374151")
    st.markdown(
        f"<span style='background:{rec_clr};color:white;padding:2px 8px;"
        f"border-radius:4px;font-weight:700;font-size:0.9rem;'>{rec}</span>"
        f" &nbsp; {reason}",
        unsafe_allow_html=True,
    )

    # Weather snapshot
    wx     = flight.get("weather_snap") or {}
    origin = flight.get("origin", "?")
    dest   = flight.get("destination", "?")
    col_o, col_d = st.columns(2)
    for col, label, apt in [
        (col_o, origin, wx.get("origin")),
        (col_d, dest,   wx.get("destination")),
    ]:
        with col:
            if not apt:
                st.caption(f"{label}: no data")
                continue
            cat     = apt.get("category", "?")
            cat_clr = {"VFR": "#15803d", "MVFR": "#b45309",
                       "IFR": "#991b1b", "LIFR": "#7c1d6f"}.get(cat, "#374151")
            wd, wk  = apt.get("wind_dir"), apt.get("wind_kt")
            wind_s  = f"{wd:03d}° @ {wk} kt" if wd is not None and wk is not None else "—"
            ceil_s  = f"{apt['ceiling_ft']:,} ft AGL" if apt.get("ceiling_ft") else "Clear"
            vis_s   = f"{apt['visibility']} sm" if apt.get("visibility") is not None else "—"
            st.markdown(
                f"<b>{label}</b> &nbsp;"
                f"<span style='color:{cat_clr};font-weight:700;'>{cat}</span><br/>"
                f"<small>Winds {wind_s} &nbsp;·&nbsp; Ceil {ceil_s} &nbsp;·&nbsp; Vis {vis_s}</small>",
                unsafe_allow_html=True,
            )

    # Route snapshot
    route_snap = flight.get("route_snap") or {}
    dist = route_snap.get("distance_nm")
    pens = route_snap.get("airspace_penetrations") or []
    if dist:
        pen_note = f"  ·  {len(pens)} airspace crossing(s)" if pens else ""
        st.caption(f"Route: {dist} nm direct{pen_note}")

    # Hazards at brief time
    hazards = wx.get("hazards") or []
    if hazards:
        st.markdown("**Hazards at brief time:**")
        for h in hazards[:5]:
            st.caption(f"- {h}")


def _render_brief(brief, skill_warnings, comms_o, comms_d, aircraft_key=None, tail_number=None):
    origin = brief["origin_icao"]
    dest   = brief["dest_icao"]
    rec    = brief["recommendation"]
    o      = brief["origin_assess"]
    d      = brief["dest_assess"]

    # Brief timestamp
    st.caption(f"Brief generated: {brief.get('generated_utc', 'time unknown')}")
    st.button("Where this data comes from", key="brief_sources", type="tertiary", on_click=_open_sources)

    # ── Go/No-Go banner ───────────────────────────────────────────────────────
    banner = {"GO": ("GO", "#15803d"), "CAUTION": ("CAUTION", "#92400e"), "NO-GO": ("NO-GO", "#991b1b")}
    label, color = banner.get(rec, ("UNKNOWN", "#374151"))
    st.markdown(
        f"<div style='background:{color};color:white;padding:0.75rem 1rem;"
        f"border-radius:6px;font-size:1.1rem;font-weight:700;margin-bottom:0.5rem;'>"
        f"{label} — {brief['reason']}</div>",
        unsafe_allow_html=True,
    )

    # ── Why: each factor behind the recommendation ───────────────────────────
    factors = brief.get("factors") or []
    if factors:
        lvl_clr = {"NO-GO": "#991b1b", "CAUTION": "#92400e", "NOTE": "#475569"}
        lvl_bg  = {"NO-GO": "#fee2e2", "CAUTION": "#fef3c7", "NOTE": "#f1f5f9"}
        rows_html = ""
        for f in factors:
            lv = f.get("level", "NOTE")
            rows_html += (
                f"<tr>"
                f"<td style='padding:4px 6px;white-space:nowrap;vertical-align:top;'>"
                f"<span style='background:{lvl_bg[lv]};color:{lvl_clr[lv]};font-weight:700;"
                f"font-size:10px;padding:1px 6px;border-radius:4px;'>{lv}</span></td>"
                f"<td style='padding:4px 6px;white-space:nowrap;vertical-align:top;font-weight:600;'>"
                f"{f.get('type', '')}</td>"
                f"<td style='padding:4px 6px;white-space:nowrap;vertical-align:top;color:#6b7280;'>"
                f"{f.get('airport', '')}</td>"
                f"<td style='padding:4px 6px;vertical-align:top;'>{f.get('detail', '')}</td>"
                f"</tr>"
            )
        title = "Why" if rec != "GO" else "Worth knowing"
        st.markdown(
            f"<div style='border:1px solid #e2e8f0;border-radius:8px;padding:0.5rem 0.75rem;"
            f"margin-bottom:0.75rem;background:white;'>"
            f"<div style='font-weight:700;font-size:0.9rem;margin-bottom:0.25rem;'>{title}</div>"
            f"<table style='width:100%;font-size:12px;border-collapse:collapse;'>{rows_html}</table>"
            f"<div style='color:#6b7280;font-size:11px;margin-top:0.35rem;'>Student VFR minimums used: "
            f"ceiling 3,000+ ft and visibility 5+ sm for GO; below 1,000 ft or 3 sm is NO-GO; "
            f"wind over 15 kt or crosswind over 10 kt is CAUTION. Your CFI's personal minimums govern.</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # ── Runway layouts (geometry for diagrams + favored runway end) ──────────
    layouts = {}
    for _icao, _apt, _ass in [
        (origin, brief.get("origin_apt"), o),
        (dest,   brief.get("dest_apt"),   d),
    ]:
        try:
            _lay = get_airport_layout(_icao, (_apt or {}).get("runways"))
            _act = pick_active_end(_lay, _ass.get("best_runway"),
                                   _ass.get("wind_dir"), _ass.get("wind_kt"))
        except Exception:
            _lay, _act = None, None
        layouts[_icao] = (_lay, _act)

    # ── Airport cards ─────────────────────────────────────────────────────────
    col_o, col_d = st.columns(2)
    for col, icao, assess, comms, wx in [
        (col_o, origin, o, comms_o, brief.get("origin_wx", {})),
        (col_d, dest,   d, comms_d, brief.get("dest_wx",   {})),
    ]:
        with col:
            cat      = assess["category"]
            cat_clr  = {"VFR": "#15803d", "MVFR": "#b45309", "IFR": "#991b1b", "LIFR": "#7c1d6f"}.get(cat, "#374151")
            trend    = assess.get("trend", "steady")
            trend_str = " — TAF deteriorating" if trend == "deteriorating" else (
                        " — TAF improving" if trend == "improving" else "")

            st.markdown(
                f"<div style='border:1px solid #e2e8f0;border-radius:8px;padding:0.75rem 1rem;'>"
                f"<div style='font-size:1rem;font-weight:700;margin-bottom:0.5rem;'>"
                f"{icao} &nbsp;<span style='color:{cat_clr};'>{cat}</span>"
                f"<span style='color:#6b7280;font-size:0.8rem;font-weight:400;'>{trend_str}</span></div>",
                unsafe_allow_html=True,
            )

            rows = []
            wd, wk = assess.get("wind_dir"), assess.get("wind_kt")
            if not assess.get("raw_metar"):
                rows.append(("Weather", "<b>No current report.</b> Conditions here are unknown."))
            elif not wk:
                rows.append(("Winds", "Calm"))
            elif wd is not None:
                rows.append(("Winds", f"{wd:03d}&deg; @ {wk} kt"))
            else:
                rows.append(("Winds", f"Variable @ {wk} kt"))
            _act = layouts.get(icao, (None, None))[1]
            if _act:
                rows.append(("Favored Runway",
                             f"{components_label(_act, assess.get('wind_kt'))} — verify pattern direction in Chart Supplement"))
            elif assess.get("best_runway"):
                xw = f" ({assess['crosswind_kt']:.0f} kt XW)" if assess.get("crosswind_kt") else ""
                rows.append(("Active Runway", f"{assess['best_runway']}{xw} — left traffic (verify A/FD)"))
            if assess.get("raw_metar"):
                rows.append(("Sky", _decode_sky(assess.get("sky_conditions", ""))))
            if assess.get("ceiling_ft"):
                rows.append(("Ceiling", f"{assess['ceiling_ft']:,} ft AGL"))
            if assess.get("visibility") is not None:
                rows.append(("Visibility", f"{assess['visibility']:g}{'+' if assess['visibility'] >= 10 else ''} sm"))
            if assess.get("temp_c") is not None:
                spread = ""
                if assess.get("dewpoint_c") is not None:
                    spread = f" &nbsp;|&nbsp; Dewpoint {assess['dewpoint_c']}&deg;C"
                    t_d = round(assess["temp_c"] - assess["dewpoint_c"], 1)
                    spread += f" &nbsp;|&nbsp; T/D spread {t_d}&deg;C"
                rows.append(("Temp", f"{assess['temp_c']}&deg;C{spread}"))
            if assess.get("altimeter"):
                try:
                    rows.append(("Altimeter", f'{float(assess["altimeter"]):.2f}&#34; Hg'))
                except (ValueError, TypeError):
                    rows.append(("Altimeter", str(assess["altimeter"])))

            # Comms
            freq_parts = []
            if comms.get("atis"):   freq_parts.append(f"{comms.get('wx_label') or 'ATIS'} {comms['atis']}")
            if comms.get("clearance") and comms.get("has_tower"):
                freq_parts.append(f"CLNC {comms['clearance']}")
            if comms.get("tower"):
                freq_parts.append("TWR " + " or ".join(t["freq"] for t in (comms.get("tower_all") or [])[:3]))
            if comms.get("ground"): freq_parts.append(f"GND {comms['ground']}")
            if comms.get("ctaf"):   freq_parts.append(f"CTAF {comms['ctaf']}")
            if comms.get("unicom"): freq_parts.append(f"UNICOM {comms['unicom']}")
            for ap in (comms.get("approach") or [])[:3]:
                freq_parts.append(f"{ap.get('facility') or ''} APP {ap['freq']}".strip() + (f" ({ap['sector'].lower()})" if ap.get("sector") else ""))
            if freq_parts:
                note = f"FAA data effective {comms.get('effective')}."
                if comms.get("tower_hours") and comms["tower_hours"] != "24":
                    note = f"Tower open {comms['tower_hours'].lower()} local. " + note
                if not comms.get("current"):
                    note += " <b style='color:#92400e;'>A newer FAA cycle is out. Verify in the Chart Supplement.</b>"
                rows.append(("Comms", " &nbsp;|&nbsp; ".join(freq_parts) + f"<br><span style='color:#475569;'>{note}</span>"))
            else:
                rows.append(("Comms", "None listed by the FAA. Check the Chart Supplement."))

            # Airport links
            rows.append(("Links", (
                f'<a href="https://skyvector.com/airport/{icao}" target="_blank">SkyVector</a>'
                f' &nbsp;|&nbsp; '
                f'<a href="https://www.airnav.com/airport/{icao}" target="_blank">AirNav</a>'
                f' &nbsp;|&nbsp; '
                f'<a href="https://www.1800wxbrief.com/Website/#!/" target="_blank">1800WxBrief</a>'
            )))

            table_html = "<table style='width:100%;font-size:11px;border-collapse:collapse;'>"
            for label_r, val in rows:
                table_html += (
                    f"<tr><td style='padding:2px 4px;color:#6b7280;white-space:nowrap;"
                    f"font-weight:500;width:110px;'>{label_r}</td>"
                    f"<td style='padding:2px 4px;'>{val}</td></tr>"
                )
            table_html += "</table>"

            st.markdown(table_html + "</div>", unsafe_allow_html=True)

            # Raw METAR with plain-English interpretation
            if assess.get("raw_metar"):
                with st.expander("Raw METAR"):
                    st.code(assess["raw_metar"])
                    st.caption(_interpret_metar(assess))

            # TAF — terminal area forecast
            taf = wx.get("taf")
            if taf:
                raw_taf = taf.get("raw") or ""
                forecasts = taf.get("forecasts") or []
                with st.expander("TAF"):
                    if raw_taf:
                        st.code(raw_taf)
                    if forecasts:
                        for fc in forecasts[:6]:
                            t_from = _fmt_z(fc.get("valid_from_utc"))
                            t_to   = _fmt_z(fc.get("valid_to_utc"))
                            fc_cat = _derive_category(
                                _ceiling_from_fc(fc),
                                _parse_vis_fc(fc),
                            )
                            fc_clr = {"VFR":"#15803d","MVFR":"#b45309","IFR":"#991b1b","LIFR":"#7c1d6f"}.get(fc_cat,"#374151")
                            wnd = ""
                            if fc.get("wind_kt"):
                                try:
                                    wd_i = int(fc.get("wind_dir") or 0)
                                    wnd = f"  winds {wd_i:03d}@{fc['wind_kt']}kt"
                                except (ValueError, TypeError):
                                    wnd = f"  winds VRB@{fc['wind_kt']}kt"
                            vis = f"  vis {fc.get('visibility','')}sm" if fc.get("visibility") else ""
                            sky = _format_sky(fc.get("clouds") or [])
                            st.markdown(
                                f"<span style='color:{fc_clr};font-weight:600;'>{fc_cat}</span>"
                                f" &nbsp;{t_from}–{t_to}{wnd}{vis}  {sky}",
                                unsafe_allow_html=True,
                            )

    # ── Airport diagrams ─────────────────────────────────────────────────────
    with st.expander("Airport Diagrams — runways & wind", expanded=True):
        dg_o, dg_d = st.columns(2)
        for _col, _icao, _apt, _ass in [
            (dg_o, origin, brief.get("origin_apt") or {}, o),
            (dg_d, dest,   brief.get("dest_apt")   or {}, d),
        ]:
            with _col:
                _lay, _act = layouts.get(_icao, (None, None))
                _png = None
                if _lay:
                    _sub = []
                    if _apt.get("name"):
                        _sub.append(_apt["name"].title())
                    if _apt.get("elevation_ft") is not None:
                        _sub.append(f"Elev {_apt['elevation_ft']:,} ft")
                    _png = generate_airport_diagram_png(
                        _lay, _act, _ass.get("wind_dir"), _ass.get("wind_kt"),
                        title=_icao, subtitle="  ·  ".join(_sub),
                        width_in=4.2, height_in=4.0, dark=False,
                    )
                if _png:
                    st.image(_png, use_container_width=True)
                else:
                    st.caption(f"Runway diagram unavailable for {_icao}.")
        st.caption(
            "Runways drawn to scale, true north up. Green = favored runway for the reported wind "
            "(arrow shows takeoff/landing direction). Taxiways not shown — use the "
            "[FAA airport diagram](https://www.faa.gov/airports/runway_safety/diagrams/) "
            "and Chart Supplement for ground ops and pattern direction."
        )

    # ── VFR weather minimums (today's check) ─────────────────────────────────
    try:
        _render_brief_vfr_mins(brief)
    except Exception:
        pass

    # ── Techniques for this flight ───────────────────────────────────────────
    _render_brief_techniques(brief, comms_o, comms_d, layouts)

    # ── Aircraft ──────────────────────────────────────────────────────────────
    ac_key  = aircraft_key
    ac_tail = tail_number
    if ac_key:
        ac = get_aircraft(ac_key)
        if ac:
            tail_str  = f" — {ac_tail}" if ac_tail else ""
            ac_header = f"{ac['display']}{tail_str}"
            endurance = fuel_endurance_hrs(ac)
            rng       = max_range_nm(ac)
            ac_rows   = [
                ("V-speeds", vspeeds_summary(ac)),
                ("Weights",  f"{ac['max_gross_lbs']:,} lbs gross  |  {ac['useful_load_lbs']:,} lbs useful load"),
                ("Fuel",     f"{ac['fuel_usable_gal']} gal usable  |  {ac['fuel_burn_gph']} gph"),
            ]
            if endurance is not None:
                ac_rows.append(("Endurance", f"{endurance} hrs (5 gal reserve)"))
            if rng is not None:
                ac_rows.append(("Max Range", f"{rng} nm (5 gal reserve)"))
            with st.expander(f"Aircraft — {ac_header}", expanded=True):
                ac_tbl = "<table style='width:100%;font-size:11px;border-collapse:collapse;'>"
                for lbl, val in ac_rows:
                    ac_tbl += (
                        f"<tr><td style='padding:2px 4px;color:#6b7280;white-space:nowrap;"
                        f"font-weight:500;width:90px;'>{lbl}</td>"
                        f"<td style='padding:2px 4px;'>{val}</td></tr>"
                    )
                ac_tbl += "</table>"
                st.markdown(ac_tbl, unsafe_allow_html=True)
                st.caption("Verify V-speeds against your specific aircraft's POH before flight.")

    # ── Route ─────────────────────────────────────────────────────────────────
    route = brief.get("route")
    if route and route.get("direct"):
        dist = route["direct"].get("distance_nm")
        pens = route["direct"].get("airspace_penetrations", [])
        if dist:
            pen_str = f" | {len(pens)} airspace penetration(s)" if pens else (
                " | Airspace NOT checked" if brief.get("airspaces") is None else " | No airspace conflicts at planned altitude")
            st.info(f"Direct route: **{dist} nm**{pen_str}")
        if pens:
            for p in pens:
                st.warning(
                    f"Class {p['class']} — {p['name']}  "
                    f"({p['lower']} – {p['upper']}) — you are inside this airspace at "
                    f"{brief.get('cruise_alt_ft', '?')} ft"
                )

    # ── Route map ─────────────────────────────────────────────────────────────
    try:
        map_png = _route_map_image(brief)
        if map_png:
            with st.expander("Route Overview Map", expanded=True):
                st.image(map_png, use_container_width=True)
                st.caption(
                    "Airspace shown: Class B (blue), C (purple), D (teal). "
                    "Filled polygons are actual FAA boundaries. "
                    "Only airspace whose vertical band includes your cruise altitude "
                    "is flagged as a penetration."
                )
    except Exception as _map_err:
        pass   # map is best-effort — don't break the brief if it fails

    # ── Hazards ───────────────────────────────────────────────────────────────
    all_hazards = (brief.get("hazards") or []) + skill_warnings
    if all_hazards:
        st.subheader("Hazards & Advisories")
        for w in all_hazards:
            st.warning(w)
    elif any(n != "Pilot reports" for n, _ in brief.get("unchecked") or []):
        st.warning("No hazards found in what Rho could check, but some sources didn't answer. See the list at the top.")
    else:
        st.success("No hazards found in the sources Rho checks. NOTAMs are not included: check them on "
                   "the FAA NOTAM Search page.")

    # ── Pilot reports ─────────────────────────────────────────────────────────
    pireps = []
    for wx in (brief.get("origin_wx") or {}, brief.get("dest_wx") or {}):
        pireps += [p["raw"] for p in wx.get("pireps") or [] if p.get("raw") and p["raw"] not in pireps]
    no_pireps = any(n == "Pilot reports" for n, _ in brief.get("unchecked") or [])
    with st.expander(f"Pilot reports within 100 nm ({'not available' if no_pireps else len(pireps)})"):
        if no_pireps:
            st.caption("The weather service didn't answer for pilot reports. Try again in a few minutes.")
        elif not pireps:
            st.caption("None right now.")
        for raw in pireps[:15]:
            st.code(raw, language=None)

    # ── SIGMETs (full text) ───────────────────────────────────────────────────
    sigmets = brief.get("sigmets") or []
    if sigmets:
        st.subheader("Active SIGMETs")
        for s in sigmets:
            hazard = s.get("hazard", "UNKNOWN")
            valid_f = s.get("valid_from_utc", "")
            valid_t = s.get("valid_to_utc", "")
            raw     = s.get("raw") or ""
            st.markdown(f"**{hazard}** &nbsp; valid {valid_f} – {valid_t}")
            if raw:
                st.code(raw, language=None)

    # ── Downloads ─────────────────────────────────────────────────────────────
    st.divider()
    st.subheader("Flight Documents")
    _winds_entry(brief)
    dl_c1, dl_c2 = st.columns(2)

    with dl_c1:
        st.markdown("**Kneeboard** — 2 pages: route, frequencies in call order, weather, "
                    "airspace, runway diagrams, radio scripts, V-speeds, emergencies.")
        try:
            kb_bytes = generate_kneeboard(
                brief, comms_o, comms_d,
                aircraft=get_aircraft(aircraft_key),
                tail_number=tail_number,
                flight_rules="VFR",
            )
            st.download_button(
                label="Download Kneeboard (PDF)",
                data=kb_bytes,
                file_name=f"kneeboard_{origin}_{dest}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
            )
        except Exception as e:
            st.error(f"Could not generate kneeboard: {e}")

    with dl_c2:
        st.markdown("**VFR Nav Log** — headings, WCA, GS, ETE, fuel planning.")
        try:
            nl_bytes = generate_navlog(
                brief,
                aircraft=get_aircraft(aircraft_key),
                flight_rules="VFR",
            )
            st.download_button(
                label="Download Nav Log (PDF)",
                data=nl_bytes,
                file_name=f"navlog_{origin}_{dest}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.caption(f"Nav log unavailable: {e}")

    # ── Go / No-Go decision ───────────────────────────────────────────────────
    st.divider()
    st.subheader("Your Decision")
    if is_guest():
        st.caption("Make the call, and Rho keeps this brief, your notes and the outcome in your Flight Log. " + LOG_NOTE_SHORT)
        g1, g2 = st.columns(2)
        why = ("Save this decision", "Your go / no-go, this whole brief and your notes go into your Flight Log, "
               "so you and your instructor can look back at what you decided and why.")
        g1.button("GO — Save and create flight log", key="g_go", type="primary", use_container_width=True, on_click=_gate, args=why)
        g2.button("NO-GO — Archive brief only", key="g_nogo", use_container_width=True, on_click=_gate, args=why)
        return
    notes = st.text_area("Pilot notes (optional)", key="brief_notes", height=80)

    col_go, col_nogo = st.columns(2)
    with col_go:
        if st.button("GO — Save and create flight log", type="primary",
                     use_container_width=True, key="btn_go"):
            try:
                uid    = get_user_id()
                flight = create_flight(
                    brief, status="in-progress",
                    pilot_notes=notes or None, user_id=uid,
                    aircraft_type=aircraft_key,
                    tail_number=tail_number,
                    brief_at=_dt.utcnow().isoformat(),
                )
                st.success(f"Flight created — {origin} to {dest}. Head to Flight Log after landing.")
                st.session_state.last_brief = None
            except Exception as e:
                st.error(f"Save failed: {e}")

    with col_nogo:
        if st.button("NO-GO — Archive brief only", use_container_width=True, key="btn_nogo"):
            try:
                uid = get_user_id()
                create_flight(
                    brief, status="no-go",
                    pilot_notes=notes or None, user_id=uid,
                    aircraft_type=aircraft_key,
                    tail_number=tail_number,
                    brief_at=_dt.utcnow().isoformat(),
                )
                st.info("No-Go decision saved.")
                st.session_state.last_brief = None
            except Exception as e:
                st.error(f"Save failed: {e}")


def _decode_sky(sky_str):
    """Convert METAR sky string 'FEW018 BKN065' to human-readable 'Few at 1,800 ft AGL · Broken at 6,500 ft AGL'."""
    if not sky_str or sky_str in ("CLR", "SKC", "CAVOK"):
        return "Clear"
    COVER = {"FEW": "Few", "SCT": "Scattered", "BKN": "Broken", "OVC": "Overcast", "VV": "Vert. vis."}
    parts = []
    for token in sky_str.split():
        code = token[:3]
        alt_str = token[3:6] if len(token) >= 6 else ""
        cover_full = COVER.get(code, code)
        try:
            alt_ft = int(alt_str) * 100
            parts.append(f"{cover_full} at {alt_ft:,} ft AGL")
        except (ValueError, TypeError):
            parts.append(cover_full)
    return " · ".join(parts) if parts else sky_str


def _interpret_metar(assess):
    """
    Plain-English decode of a METAR, in the order the fields appear:
    winds → visibility → sky → temp/dew → altimeter → flight category
    """
    parts = []

    # Winds
    wd = assess.get("wind_dir")
    wk = assess.get("wind_kt")
    if wd is None and wk:
        parts.append(f"Wind variable at {wk} knots.")
    elif wd is not None and wk:
        compass = _deg_to_compass(wd)
        parts.append(f"Wind from {wd:03d}° ({compass}) at {wk} knots.")
    elif wk == 0:
        parts.append("Wind calm.")

    # Visibility
    vis = assess.get("visibility")
    if vis is not None:
        if float(vis) >= 10:
            parts.append("Visibility 10 miles or more.")
        else:
            parts.append(f"Visibility {vis} statute miles.")

    # Sky / ceiling
    sky = assess.get("sky_conditions", "")
    if sky == "CLR" or not sky:
        parts.append("Sky clear.")
    else:
        layers = []
        for layer_str in sky.split():
            # e.g. "FEW018", "BKN065", "OVC010"
            cover = layer_str[:3]
            alt_code = layer_str[3:]
            cover_full = {"FEW": "few", "SCT": "scattered", "BKN": "broken", "OVC": "overcast"}.get(cover, cover)
            try:
                alt_ft = int(alt_code) * 100
                layers.append(f"{cover_full} clouds at {alt_ft:,} ft AGL")
            except ValueError:
                layers.append(f"{cover_full}")
        # Note ceiling (lowest BKN or OVC)
        ceiling = assess.get("ceiling_ft")
        sky_str = "; ".join(layers)
        if ceiling:
            sky_str += f" — ceiling {ceiling:,} ft"
        parts.append(f"Sky: {sky_str}.")

    # Temp / dewpoint
    tc = assess.get("temp_c")
    dc = assess.get("dewpoint_c")
    if tc is not None:
        tc_f = round(tc * 9 / 5 + 32)
        if dc is not None:
            dc_f = round(dc * 9 / 5 + 32)
            spread = round(tc - dc, 1)
            spread_note = (
                "spread very tight — fog or low cloud likely"
                if spread <= 2 else
                "spread narrow — monitor for fog"
                if spread <= 4 else
                "spread OK"
            )
            parts.append(
                f"Temperature {tc}°C ({tc_f}°F), dewpoint {dc}°C ({dc_f}°F) — "
                f"T/D spread {spread}°C ({spread_note})."
            )
        else:
            parts.append(f"Temperature {tc}°C ({tc_f}°F).")

    # Altimeter
    alt = assess.get("altimeter")
    if alt:
        parts.append(f'Altimeter {alt:.2f}" Hg -- set this in your Kollsman window before takeoff.')

    # Flight category summary
    cat = assess.get("category", "")
    cat_notes = {
        "VFR":  "Conditions are VFR (ceiling 3,000+ ft and visibility 5+ sm). Standard VFR flight permitted.",
        "MVFR": "Conditions are marginal VFR (ceiling 1,000–2,999 ft or visibility 3–4 sm). Student pilots should exercise caution.",
        "IFR":  "Conditions are IFR (ceiling below 1,000 ft or visibility below 3 sm). VFR flight not permitted.",
        "LIFR": "Conditions are Low IFR (ceiling below 500 ft or visibility below 1 sm). VFR flight not permitted.",
    }
    if cat in cat_notes:
        parts.append(cat_notes[cat])

    return " ".join(parts) if parts else "No decoded data available."


def _deg_to_compass(deg):
    """Convert degrees to 8-point compass label."""
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return dirs[int((deg + 22.5) / 45) % 8]


def _ceiling_from_fc(forecast):
    """Extract ceiling from a TAF forecast period's cloud layers."""
    clouds = forecast.get("clouds") or []
    ceiling = None
    for layer in clouds:
        cover = layer.get("cover") or ""
        if cover in ("BKN", "OVC"):
            base = layer.get("base")
            if base is not None:
                ft = int(base)
                if ceiling is None or ft < ceiling:
                    ceiling = ft
    return ceiling


def _parse_vis_fc(forecast):
    """Extract visibility from a TAF forecast period."""
    vis = forecast.get("visibility")
    if vis is None:
        return None
    try:
        return float(str(vis).replace("+", ""))
    except ValueError:
        return None


# ── Flight Log (combined logbook + debrief) ───────────────────────────────────

# Shown wherever flights or hours are logged
LOG_NOTE = ("**For personal tracking only.** This is not an FAA-approved or official pilot logbook. Keep your own logbook, "
            "with your instructor's signatures and endorsements, for training, currency and your checkride.")
LOG_NOTE_SHORT = "For personal tracking only. Not an FAA-approved or official logbook."


def page_logbook():
    st.header("Flight Log")
    st.info(LOG_NOTE)

    # ── Pending skills prompt ─────────────────────────────────────────────────
    if st.session_state.pending_skills_flight:
        fid = st.session_state.pending_skills_flight
        f   = get_flight(fid)
        if f:
            st.success(
                f"Flight completed: {f['origin']} to {f['destination']}. "
                f"Ready to log your ACS skills?"
            )
            col_yes, col_skip = st.columns(2)
            with col_yes:
                if st.button("Log Skills Now", type="primary", use_container_width=True):
                    # Keep pending_skills_flight — page_skills() will auto-enter edit mode for it
                    st.session_state.current_page = "skills"
                    st.rerun()
            with col_skip:
                if st.button("Skip for Now", use_container_width=True):
                    st.session_state.pending_skills_flight = None
                    st.rerun()
            st.divider()

    # ── Active flights ────────────────────────────────────────────────────────
    try:
        active = get_active_flights()
    except Exception:
        active = []

    if active:
        st.subheader("Complete a Flight")
        opts = {
            f"{f['origin']} → {f['destination']}  (briefed {f.get('planned_date','')})": f
            for f in active
        }
        sel_label = st.selectbox("Select active flight", list(opts.keys()), key="active_flt_sel")
        flight    = opts[sel_label]

        _render_complete_flight_form(flight)
        st.divider()

    # ── Log a past flight ─────────────────────────────────────────────────────
    with st.expander("Log a Past Flight (no brief)"):
        _render_manual_flight_form()

    # ── Delete a flight ───────────────────────────────────────────────────────
    all_flights = get_flights(limit=50)
    if all_flights:
        with st.expander("Delete a Flight Record"):
            del_opts = {
                f"{f.get('flight_date') or f.get('planned_date','')} — "
                f"{f['origin']}→{f['destination']} [{f['status']}]": f["id"]
                for f in all_flights
            }
            del_sel     = st.selectbox("Select flight to delete", list(del_opts.keys()), key="del_flt_sel")
            confirm_del = st.checkbox("Confirm — permanently delete this flight record", key="del_confirm")
            if st.button("Delete Flight", type="secondary", key="del_flt_btn", disabled=not confirm_del):
                try:
                    delete_flight(del_opts[del_sel])
                    st.success("Flight deleted.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Delete failed: {e}")

    st.divider()

    # ── Part 61 Progress ──────────────────────────────────────────────────────
    st.subheader("Part 61.109 Progress")
    st.caption(LOG_NOTE_SHORT + " Check your totals against your signed logbook.")
    try:
        prog = get_progress()
    except Exception as e:
        st.error(f"Could not load progress: {e}")
        return

    c = st.columns(3)
    for i, (key, req) in enumerate(prog["progress"].items()):
        with c[i % 3]:
            pct = min(req["logged"] / req["required"], 1.0) if req["required"] else 1.0
            bar_color = "#15803d" if req["met"] else "#0284c7"
            st.metric(
                LABELS[key],
                f"{req['logged']:.1f} / {req['required']:.0f} hrs",
                delta="Met" if req["met"] else f"-{req['remaining']:.1f} to go",
            )
            st.markdown(_progress_html(pct, bar_color), unsafe_allow_html=True)

    st.divider()
    st.subheader(f"All Flights ({prog['flights']} completed)")
    flights = get_flights(limit=20, status="completed")
    if not flights:
        st.info("No completed flights yet.")
    for f in flights:
        tags = " | ".join([t for t, v in [
            ("Dual", f.get("dual")), ("Solo", f.get("solo")),
            ("XC", f.get("cross_country")), ("Night", f.get("night")),
            ("Hood", f.get("instrument_hood")),
        ] if v])
        h, m    = divmod(f.get("duration_min") or 0, 60)
        dur_str = f"{h}h {m:02d}m"
        ac_str  = ""
        if f.get("aircraft_type"):
            ac_str = "  ·  " + AIRCRAFT_DISPLAY.get(f["aircraft_type"], f["aircraft_type"])
        if f.get("tail_number"):
            ac_str += f" ({f['tail_number']})"
        tag_str = f"  ·  {tags}" if tags else ""
        st.markdown(
            f"**{f.get('flight_date', '—')}** — {f['origin']} → {f['destination']} "
            f"— {dur_str}{ac_str}{tag_str}"
        )
        if f.get("brief_at"):
            st.caption(f"Brief: {_fmt_ts(f['brief_at'])}")
        if f.get("remarks"):
            st.caption(f["remarks"])
        if f.get("weather_snap") or f.get("route_snap"):
            with st.expander("Brief Snapshot"):
                _render_brief_snapshot(f)


def _render_complete_flight_form(flight):
    """Unified flight log + debrief form for completing an in-progress flight."""
    st.markdown(
        f"**{flight['origin']} to {flight['destination']}** — "
        f"Brief: {flight.get('recommendation','—')} — {flight.get('reason','')}"
    )

    with st.form("complete_flight"):
        st.markdown("#### Flight Details")
        c1, c2, c3 = st.columns(3)
        with c1:
            fdate    = st.date_input("Date flown")
            duration = st.number_input("Duration (min)", min_value=1, value=60)
        with c2:
            dual     = st.checkbox("Dual (with CFI)")
            solo     = st.checkbox("Solo")
            xc       = st.checkbox("Cross-Country")
            night    = st.checkbox("Night")
            hood     = st.checkbox("Hood / Instrument")
        with c3:
            t_os = st.number_input("Takeoffs",   min_value=0, value=1)
            l_gs = st.number_input("Landings",   min_value=0, value=1)
            nt   = st.number_input("Night T/Os", min_value=0, value=0)
            nl   = st.number_input("Night Ldgs", min_value=0, value=0)

        c_tail, c_rmk = st.columns([1, 2])
        with c_tail:
            tail_input = st.text_input(
                "Tail Number",
                value=flight.get("tail_number") or st.session_state.get("aircraft_tail") or "",
                placeholder="N12345",
            )
        with c_rmk:
            remarks = st.text_input("Remarks")

        st.markdown("#### Debrief")
        c4, c5 = st.columns(2)
        with c4:
            route_actual = st.text_input("Route flown / deviations")
            wx_actual    = st.text_input("Weather encountered")
        with c5:
            correct  = st.radio("Was the go/no-go call correct?", ["Yes", "No"], horizontal=True)
            lessons  = st.text_area("Lessons learned", height=80)
        deb_notes = st.text_area("Additional notes", height=60)

        st.caption(LOG_NOTE_SHORT)
        if st.form_submit_button("Complete Flight Log", type="primary", use_container_width=True):
            try:
                uid = get_user_id()
                complete_flight(
                    flight["id"],
                    log_data={
                        "flight_date":    fdate,
                        "duration_min":   duration,
                        "dual":           dual,
                        "solo":           solo,
                        "cross_country":  xc,
                        "night":          night,
                        "instrument_hood": hood,
                        "takeoffs":       t_os,
                        "landings":       l_gs,
                        "night_takeoffs": nt,
                        "night_landings": nl,
                        "remarks":        remarks or None,
                        "actual_route":   route_actual or None,
                        "weather_actual": wx_actual or None,
                        "go_nogo_correct": correct == "Yes",
                        "lessons":        lessons or None,
                        "debrief_notes":  deb_notes or None,
                        "tail_number":    tail_input.strip() or None,
                    },
                    user_id=uid,
                )
                st.session_state.pending_skills_flight = flight["id"]
                st.success("Flight logged and debrief saved!")
                st.rerun()
            except Exception as e:
                st.error(f"Save failed: {e}")


def _render_manual_flight_form():
    """Form for logging a past flight without a pre-flight brief."""
    with st.form("manual_flight"):
        c1, c2 = st.columns(2)
        with c1:
            state_o = st.selectbox("Origin State", US_STATES, index=US_STATES.index("FL"), key="ml_state_o")
        with c2:
            state_d = st.selectbox("Dest State", US_STATES, index=US_STATES.index("FL"), key="ml_state_d")

        c3, c4 = st.columns(2)
        with c3:
            try:
                apts_o = cached_airports_by_state(state_o)
            except Exception:
                apts_o = []
            if apts_o:
                opts_o   = {a["display"]: a["icao"] for a in apts_o}
                def_o    = next((d for d, i in opts_o.items() if i == "KSRQ"), list(opts_o.keys())[0])
                ml_origin = opts_o[st.selectbox("Origin", list(opts_o.keys()),
                                                 index=list(opts_o.keys()).index(def_o), key="ml_apt_o")]
            else:
                ml_origin = st.text_input("Origin ICAO", value="KSRQ", key="ml_apt_o").upper()
        with c4:
            try:
                apts_d = cached_airports_by_state(state_d)
            except Exception:
                apts_d = []
            if apts_d:
                opts_d  = {a["display"]: a["icao"] for a in apts_d}
                def_d   = next((d for d, i in opts_d.items() if i == "KSRQ"), list(opts_d.keys())[0])
                ml_dest = opts_d[st.selectbox("Destination", list(opts_d.keys()),
                                               index=list(opts_d.keys()).index(def_d), key="ml_apt_d")]
            else:
                ml_dest = st.text_input("Destination ICAO", value="KSRQ", key="ml_apt_d").upper()

        c5, c6, c7 = st.columns(3)
        with c5:
            fdate    = st.date_input("Date", key="ml_date")
            duration = st.number_input("Duration (min)", min_value=1, value=60, key="ml_dur")
        with c6:
            dual  = st.checkbox("Dual",          key="ml_dual")
            solo  = st.checkbox("Solo",          key="ml_solo")
            xc    = st.checkbox("Cross-Country", key="ml_xc")
            night = st.checkbox("Night",         key="ml_night")
            hood  = st.checkbox("Hood",          key="ml_hood")
        with c7:
            t_os = st.number_input("Takeoffs",   min_value=0, value=1, key="ml_to")
            l_gs = st.number_input("Landings",   min_value=0, value=1, key="ml_lg")
            nt   = st.number_input("Night T/Os", min_value=0, value=0, key="ml_nto")
            nl   = st.number_input("Night Ldgs", min_value=0, value=0, key="ml_nlg")

        remarks = st.text_input("Remarks", key="ml_rmk")

        if st.form_submit_button("Save Past Flight", use_container_width=True):
            try:
                uid = get_user_id()
                create_manual_flight(
                    ml_origin, ml_dest, duration, flight_date=fdate,
                    dual=dual, solo=solo, cross_country=xc, night=night,
                    instrument_hood=hood, takeoffs=t_os, landings=l_gs,
                    night_takeoffs=nt, night_landings=nl,
                    remarks=remarks or None, user_id=uid,
                )
                st.success("Past flight logged!")
                st.rerun()
            except Exception as e:
                st.error(f"Save failed: {e}")


# ── ACS Skills ────────────────────────────────────────────────────────────────

RATING_STR  = {"": None, "G": 3, "Y": 2, "R": 1}
RATING_RSTR = {None: "", 3: "G", 2: "Y", 1: "R"}

_CELL_STYLE = {
    3: "background:#16a34a;color:white;font-weight:700;text-align:center;",
    2: "background:#d97706;color:white;font-weight:700;text-align:center;",
    1: "background:#dc2626;color:white;font-weight:700;text-align:center;",
    None: "background:rgba(100,116,139,0.15);color:#94a3b8;text-align:center;",
}
_CELL_LABEL = {3: "G", 2: "Y", 1: "R", None: "·"}


def _acs_html_table(flights, by_flt, latest, task_ids, editing_fid=None):
    """Render the ACS matrix as a color-coded HTML table.

    editing_fid: if set, that flight's column header gets a blue highlight border
                 to show it matches the active editor above.
    """
    html = (
        "<div style='overflow-x:auto;'>"
        "<table style='border-collapse:collapse;width:100%;font-size:12px;"
        "font-family:Inter,sans-serif;'>"
        "<thead><tr>"
        "<th style='background:#1e293b;color:white;padding:6px 8px;text-align:left;"
        "min-width:160px;max-width:200px;position:sticky;left:0;z-index:1;'>Task</th>"
    )
    for f in flights:
        date_str   = f.get("flight_date") or f.get("planned_date", "?")
        route      = f"{f['origin']}→{f['destination']}"
        is_edit    = (f["id"] == editing_fid)
        border     = "border-bottom:3px solid #3b82f6;" if is_edit else ""
        edit_badge = "<br><span style='font-size:9px;color:#93c5fd;'>editing</span>" if is_edit else ""
        html += (
            f"<th style='background:#1e293b;color:white;padding:6px 8px;"
            f"text-align:center;min-width:70px;{border}'>"
            f"{date_str}<br><span style='font-weight:400;font-size:10px;'>{route}</span>"
            f"{edit_badge}"
            f"</th>"
        )
    html += (
        "<th style='background:#334155;color:white;padding:6px 8px;"
        "text-align:center;min-width:60px;'>Latest</th>"
        "</tr></thead><tbody>"
    )

    last_area = None
    for tid in task_ids:
        task      = ACS_TASKS[tid]
        area_name = task["area_name"]
        if area_name != last_area:
            last_area = area_name
            span = 2 + len(flights)
            html += (
                f"<tr><td colspan='{span}' style='background:rgba(100,116,139,0.2);"
                f"color:#94a3b8;font-weight:600;font-size:11px;padding:5px 8px;"
                f"border-top:2px solid rgba(100,116,139,0.3);letter-spacing:0.03em;'>"
                f"{area_name}</td></tr>"
            )
        html += (
            f"<tr>"
            f"<td style='padding:4px 8px;border-bottom:1px solid rgba(100,116,139,0.15);"
            f"color:inherit;max-width:200px;white-space:normal;'>"
            f"<b style='font-size:11px;'>{tid}</b>"
            f"<br><span style='font-size:10px;color:#94a3b8;'>{task['name']}</span></td>"
        )
        for f in flights:
            entry  = by_flt.get(f["id"], {}).get(tid)
            rating = entry["rating"] if entry else None
            style  = _CELL_STYLE[rating]
            label  = _CELL_LABEL[rating]
            html += (
                f"<td style='padding:4px 6px;"
                f"border-bottom:1px solid rgba(100,116,139,0.15);{style}'>{label}</td>"
            )
        # Latest column
        lat     = latest.get(tid)
        l_style = _CELL_STYLE[lat]
        l_label = _CELL_LABEL[lat]
        html += (
            f"<td style='padding:4px 6px;"
            f"border-bottom:1px solid rgba(100,116,139,0.15);"
            f"border-left:2px solid rgba(100,116,139,0.3);{l_style}'>{l_label}</td>"
        )
        html += "</tr>"

    html += "</tbody></table></div>"
    return html


def page_skills():
    st.header("ACS Skills Matrix")

    with st.spinner("Loading skill data..."):
        data    = get_flight_skill_matrix(limit=12)
        flights = data["flights"]
        by_flt  = data["by_flight"]
        latest  = data["latest_per_task"]

    stats = get_readiness_summary(latest)
    st.info(stats["summary"])
    rdy_clr = "#15803d" if stats["pct"] >= 80 else ("#b45309" if stats["pct"] >= 50 else "#991b1b")
    st.markdown(
        f"<div style='font-size:0.8rem;color:#475569;margin-bottom:2px;'>"
        f"{stats['pct']}% of ACS tasks at standard ({stats['green']}/{stats['total']})"
        f"</div>"
        + _progress_html(stats["pct"] / 100, rdy_clr),
        unsafe_allow_html=True,
    )

    if not flights:
        st.info("Complete flights to populate the skills matrix.")
        return

    task_ids = list(ACS_TASKS.keys())

    # ── Auto-enter edit mode when redirected from completed flight ─────────────
    pending = st.session_state.get("pending_skills_flight")
    if pending and not st.session_state.get("acs_editing_flight"):
        if any(f["id"] == pending for f in flights):
            st.session_state.acs_editing_flight = pending
            st.session_state.pending_skills_flight = None   # consumed

    editing_fid = st.session_state.get("acs_editing_flight")

    # ── Edit flight selector buttons ──────────────────────────────────────────
    st.caption("Select a flight to log or edit skill ratings:")
    btn_cols = st.columns(min(len(flights), 5))
    for i, flt in enumerate(flights[:5]):
        fid      = flt["id"]
        date_str = flt.get("flight_date") or flt.get("planned_date", "?")
        route    = f"{flt['origin']}→{flt['destination']}"
        is_active = (editing_fid == fid)
        with btn_cols[i % 5]:
            label = f"{'Editing: ' if is_active else ''}{date_str} {route}"
            if st.button(label, key=f"acs_edit_btn_{fid}",
                         type="primary" if is_active else "secondary",
                         use_container_width=True):
                if is_active:
                    st.session_state.acs_editing_flight = None
                else:
                    st.session_state.acs_editing_flight = fid
                    st.session_state.pending_skills_flight = None
                st.rerun()

    # ── Inline editor (shown above the matrix when a flight is selected) ───────
    if editing_fid:
        edit_flt = next((f for f in flights if f["id"] == editing_fid), None)
        if edit_flt:
            existing  = by_flt.get(editing_fid, {})
            date_str  = edit_flt.get("flight_date") or edit_flt.get("planned_date", "?")
            flt_label = f"{date_str} — {edit_flt['origin']}→{edit_flt['destination']}"

            st.divider()
            st.markdown(f"**Editing: {flt_label}**")
            st.caption("Set G = Met standard, Y = Needs work, R = Below standard, blank = not practiced. Click Save when done.")

            # Build the ratings dataframe
            rows = []
            for tid, task_info in ACS_TASKS.items():
                entry     = existing.get(tid)
                cur_str   = RATING_RSTR.get(entry.get("rating") if entry else None, "") if entry else ""
                rows.append({
                    "Area":   task_info["area_name"],
                    "Task":   f"{tid} — {task_info['name']}",
                    "Rating": cur_str,
                    "_tid":   tid,
                })

            df = pd.DataFrame(rows)
            edited = st.data_editor(
                df[["Area", "Task", "Rating"]],
                column_config={
                    "Area": st.column_config.TextColumn(
                        "Area", disabled=True, width="medium"
                    ),
                    "Task": st.column_config.TextColumn(
                        "Task", disabled=True, width="large"
                    ),
                    "Rating": st.column_config.SelectboxColumn(
                        "Rating",
                        options=["", "G", "Y", "R"],
                        width="small",
                        required=False,
                        help="G = Met standard, Y = Needs work, R = Below standard",
                    ),
                },
                hide_index=True,
                use_container_width=True,
                num_rows="fixed",
                key=f"acs_editor_{editing_fid}",
            )

            c1, c2, _ = st.columns([1, 1, 5])
            with c1:
                if st.button("Save Ratings", type="primary", key="acs_inline_save"):
                    task_id_list = list(ACS_TASKS.keys())
                    to_save = {}
                    for i, tid in enumerate(task_id_list):
                        val = str(edited.iloc[i]["Rating"] or "").strip() if i < len(edited) else ""
                        num = RATING_STR.get(val)
                        if num is not None:
                            to_save[tid] = num
                    if to_save:
                        try:
                            uid = get_user_id()
                            log_flight_skills(editing_fid, to_save, user_id=uid)
                            st.success(f"Saved {len(to_save)} rating(s).")
                            st.session_state.acs_editing_flight = None
                            st.rerun()
                        except Exception as e:
                            st.error(f"Save failed: {e}")
                    else:
                        st.info("No ratings selected — set at least one G/Y/R before saving.")
            with c2:
                if st.button("Cancel", key="acs_inline_cancel"):
                    st.session_state.acs_editing_flight = None
                    st.rerun()

            st.divider()

    # ── Color-coded matrix table ───────────────────────────────────────────────
    st.caption("G = Met standard   |   Y = Needs work   |   R = Below standard   |   · = Not practiced")
    st.markdown(
        _acs_html_table(flights, by_flt, latest, task_ids, editing_fid=editing_fid),
        unsafe_allow_html=True,
    )

    # ── Task descriptions ──────────────────────────────────────────────────────
    with st.expander("ACS Task Descriptions"):
        for tid, desc in ACS_TASK_DESCRIPTIONS.items():
            task = ACS_TASKS[tid]
            st.markdown(f"**{tid} — {task['name']}**")
            st.caption(desc)

    # ── Training plan ─────────────────────────────────────────────────────────
    st.divider()
    st.subheader("Training Priorities")
    plan = get_training_plan(latest)
    if plan:
        for item in plan[:12]:
            badge_clr = {"3": "#16a34a", "2": "#d97706", "1": "#dc2626"}.get(
                str(item.get("rating")), "#6b7280"
            )
            st.markdown(
                f"<div style='padding:4px 0;'>"
                f"<span style='background:{badge_clr};color:white;padding:2px 6px;"
                f"border-radius:4px;font-size:11px;font-weight:600;margin-right:8px;'>"
                f"{_CELL_LABEL.get(item.get('rating'))}</span>"
                f"<b>{item['task_id']}</b> — {item['name']} "
                f"<span style='color:#94a3b8;font-size:11px;'>({item['area_name']})</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
    else:
        st.success("All ACS tasks at standard — checkride ready!")

    # ── PDF Downloads ─────────────────────────────────────────────────────────
    st.divider()
    st.subheader("Reports")
    rpt_c1, rpt_c2 = st.columns(2)

    pilot_name = st.session_state.get("user_name") or st.session_state.get("user_email")

    with rpt_c1:
        st.markdown("**Checkride Readiness Report** — full per-area ACS breakdown, student + CFI signature block.")
        try:
            rpt_bytes = generate_readiness_report(
                latest_per_task=latest,
                stats=stats,
                pilot_name=pilot_name,
                flight_rules="VFR",
            )
            st.download_button(
                label="Download Readiness Report (PDF)",
                data=rpt_bytes,
                file_name="checkride_readiness.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
            )
        except Exception as e:
            st.error(f"Could not generate report: {e}")

    with rpt_c2:
        st.markdown("**Lesson Plan** — next 3 lessons targeting your highest-priority skill gaps.")
        try:
            lp_bytes = generate_lesson_plan(
                plan=plan,
                latest_per_task=latest,
                n_lessons=3,
                pilot_name=pilot_name,
                flight_rules="VFR",
            )
            st.download_button(
                label="Download Lesson Plan (PDF)",
                data=lp_bytes,
                file_name="lesson_plan.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        except Exception as e:
            st.caption(f"Lesson plan unavailable: {e}")

    # ── Instructor ratings (students with a connected instructor) ─────────────
    if st.session_state.get("user_role") == "student":
        try:
            instructor = get_my_instructor()
        except Exception:
            instructor = None
        if instructor:
            instr_name = instructor.get("full_name") or instructor.get("email") or "your instructor"
            st.divider()
            st.subheader(f"Instructor Ratings — {instr_name}")
            try:
                uid       = get_user_id()
                instr_all = get_all_student_ratings(uid)
            except Exception:
                instr_all = []

            if instr_all:
                # Latest instructor rating per task
                instr_by_task = {}
                for r in instr_all:
                    tid = r["task_id"]
                    instr_by_task[tid] = r["rating"]

                # Find discrepancies between self and instructor
                discrepancies = []
                RATING_LBL = {3: ":green[**Proficient**]", 2: ":orange[**Progressing**]", 1: ":red[**Needs Work**]"}
                for tid, instr_r in instr_by_task.items():
                    student_r = latest.get(tid)
                    if student_r is not None and student_r != instr_r:
                        discrepancies.append({
                            "task_id":    tid,
                            "name":       ACS_TASKS.get(tid, {}).get("name", tid),
                            "student":    student_r,
                            "instructor": instr_r,
                        })

                if discrepancies:
                    st.warning(
                        f"{len(discrepancies)} discrepancy(ies) — "
                        "your self-rating differs from your instructor's:"
                    )
                    for d in discrepancies[:10]:
                        s_lbl = RATING_LBL.get(d["student"], "—")
                        i_lbl = RATING_LBL.get(d["instructor"], "—")
                        st.markdown(
                            f"**{d['task_id']}** {d['name']}: "
                            f"You → {s_lbl} &nbsp;·&nbsp; Instructor → {i_lbl}",
                            unsafe_allow_html=True,
                        )
                else:
                    st.success("Your ratings align with your instructor's.")

                # Summary count
                st.caption(
                    f"Instructor has rated {len(instr_by_task)} of "
                    f"{len(ACS_TASKS)} tasks."
                )
            else:
                st.caption(f"No instructor ratings yet from {instr_name}.")


# ── Profile page ──────────────────────────────────────────────────────────────

def page_profile():
    st.header("Profile")

    # ── Check for incoming invite token (URL param or session state) ─────────
    invite_token = st.query_params.get("invite") or st.session_state.get("pending_invite")
    if invite_token:
        try:
            result = accept_invite(invite_token)
            if result.get("ok"):
                st.success(
                    "You're now connected as this student's instructor! "
                    "You can view their flights in the **Students** tab."
                )
                st.session_state.pending_invite = None
                st.session_state.user_role      = "instructor"
                st.query_params.clear()
            else:
                err = result.get("error", "Could not process invite.")
                if "already used" in err or "not found" in err:
                    st.info(
                        "This invite link has already been used or expired. "
                        "Ask the student to generate a new one."
                    )
                else:
                    st.error(err)
                st.session_state.pending_invite = None
        except Exception as e:
            st.warning(f"Invite processing error: {e}")
            st.session_state.pending_invite = None
        st.divider()

    # ── Manual invite code entry (fallback for instructors) ───────────────────
    with st.expander("Enter an invite code manually"):
        manual_token = st.text_input("Paste invite code here", key="manual_invite_input",
                                     placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx")
        if st.button("Connect", key="manual_invite_btn") and manual_token.strip():
            try:
                result = accept_invite(manual_token.strip())
                if result.get("ok"):
                    st.success("Connected! Check the Students tab.")
                    st.session_state.user_role = "instructor"
                    st.rerun()
                else:
                    st.error(result.get("error", "Invalid or expired code."))
            except Exception as e:
                st.error(f"Error: {e}")
    st.divider()

    # ── Load current profile ──────────────────────────────────────────────────
    try:
        prof = get_profile()
    except Exception as e:
        st.error(f"Could not load profile: {e}")
        return

    if not prof:
        st.warning("No profile found. Fill in your details below to create one.")
        prof = {}

    # ── Edit form ─────────────────────────────────────────────────────────────
    with st.form("profile_form"):
        full_name = st.text_input("Full Name", value=prof.get("full_name") or "")
        role      = st.selectbox(
            "Role",
            ["student", "instructor"],
            index=0 if prof.get("role", "student") == "student" else 1,
        )
        st.markdown("#### Default Aircraft")
        ac_options_list = ["(none)"] + list(AIRCRAFT_OPTIONS.keys())
        current_ac_disp = AIRCRAFT_DISPLAY.get(prof.get("aircraft_type") or "", "")
        ac_idx  = ac_options_list.index(current_ac_disp) if current_ac_disp in ac_options_list else 0
        ac_sel  = st.selectbox("Aircraft Type", ac_options_list, index=ac_idx)
        tail    = st.text_input("Tail Number", value=prof.get("tail_number") or "",
                                placeholder="N12345")
        if st.form_submit_button("Save Profile", use_container_width=False):
            try:
                ac_key = AIRCRAFT_OPTIONS.get(ac_sel) if ac_sel != "(none)" else None
                create_or_update_profile(
                    full_name=full_name, role=role,
                    aircraft_type=ac_key,
                    tail_number=tail or None,
                )
                st.session_state.user_role     = role
                st.session_state.user_name     = full_name
                st.session_state.aircraft_type = ac_key
                st.session_state.aircraft_tail = tail.strip() or None
                st.success("Profile saved.")
                st.rerun()
            except Exception as e:
                st.error(f"Could not save profile: {e}")

    st.divider()

    # ── Instructor connection (students only) ─────────────────────────────────
    if (prof.get("role") or st.session_state.user_role) == "student":
        st.subheader("Instructor Connection")
        import urllib.parse
        try:
            instructor = get_my_instructor()
        except Exception:
            instructor = None

        if instructor:
            instr_name = instructor.get("full_name") or instructor.get("email", "Unknown")
            st.success(f"Connected to: **{instr_name}**")
            st.caption("Your instructor can view your flights and rate your ACS skills from the Students tab.")
            if st.button("Remove Instructor Connection", key="remove_instr_btn"):
                try:
                    remove_instructor_link()
                    st.success("Instructor connection removed.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not remove connection: {e}")
        else:
            st.info("No instructor connected yet.")
            st.caption(
                "How it works: generate a link below and share it with your instructor. "
                "When they click it and log in (or create an account), they'll be linked to you automatically. "
                "One instructor can have multiple students — each student generates their own invite."
            )
            instr_email = st.text_input(
                "Instructor's email (optional — pre-fills the share message)",
                value=st.session_state.get("invite_email", ""),
                placeholder="cfi@example.com",
                key="invite_email_input",
            )
            st.session_state.invite_email = instr_email

            if st.button("Generate Invite Link"):
                try:
                    token = create_invite()
                    base  = os.environ.get("RHO_BASE_URL", "http://localhost:8501")
                    st.session_state.generated_invite_link = f"{base}/?invite={token}"
                except Exception as e:
                    st.error(f"Could not create invite: {e}")

            if st.session_state.generated_invite_link:
                link = st.session_state.generated_invite_link
                st.code(link, language=None)
                subject = urllib.parse.quote("You're invited to connect on Rho — Student Pilot Co-Pilot")
                body = urllib.parse.quote(
                    f"Hi,\n\nI'd like to add you as my instructor on Rho, a student pilot co-pilot app.\n\n"
                    f"Click the link below to connect:\n{link}\n\n"
                    f"The link expires in 7 days. If you don't have an account yet, you'll be prompted to create one.\n\nThanks!"
                )
                to = urllib.parse.quote(instr_email) if instr_email else ""
                mailto = f"mailto:{to}?subject={subject}&body={body}"
                st.markdown(
                    f"[Open in email client]({mailto}) — or copy the link above and paste it manually.",
                    unsafe_allow_html=False,
                )
                st.caption("Link expires in 7 days.")

        # ── Pending invites ───────────────────────────────────────────────────
        try:
            pending = get_pending_invites()
        except Exception:
            pending = []
        if pending:
            st.markdown(f"**{len(pending)} pending invite(s)**")
            base = os.environ.get("RHO_BASE_URL", "http://localhost:8501")
            for inv in pending:
                token = inv.get("token", "")
                inv_email = inv.get("instructor_email") or "no email specified"
                inv_link  = f"{base}/?invite={token}"
                with st.container():
                    c_lbl, c_link, c_cancel = st.columns([2, 4, 1])
                    with c_lbl:
                        st.caption(f"To: {inv_email}")
                    with c_link:
                        st.code(inv_link, language=None)
                    with c_cancel:
                        if st.button("Cancel", key=f"cancel_inv_{token}"):
                            try:
                                cancel_invite(token)
                                if st.session_state.generated_invite_link and token in st.session_state.generated_invite_link:
                                    st.session_state.generated_invite_link = None
                                st.rerun()
                            except Exception as e:
                                st.error(f"Could not cancel: {e}")

    # ── Students (instructors only) ───────────────────────────────────────────
    elif (prof.get("role") or st.session_state.user_role) == "instructor":
        st.subheader("Your Students")
        try:
            students = get_my_students()
        except Exception:
            students = []

        if students:
            for s in students:
                st.write(f"• {s.get('full_name') or s.get('email')}")
        else:
            st.info(
                "No students connected yet. Students generate an invite link from their Profile page — "
                "visit that link to connect."
            )


# ── Instructor dashboard ───────────────────────────────────────────────────────

def page_instructor():
    st.header("Student Dashboard")

    # ── Student selector ──────────────────────────────────────────────────────
    try:
        students = get_my_students()
    except Exception as e:
        st.error(f"Could not load students: {e}")
        return

    if not students:
        st.info(
            "No students connected yet. Students generate an invite link from their Profile page — "
            "visit that link to connect."
        )
        return

    student_opts = {
        (s.get("full_name") or s.get("email")): s["id"]
        for s in students
    }
    chosen_name = st.selectbox("Select student", list(student_opts.keys()))
    student_id  = student_opts[chosen_name]
    st.session_state.instr_student_id = student_id

    # ── Fetch student flights ─────────────────────────────────────────────────
    try:
        flights = get_student_flights(student_id)
    except Exception as e:
        st.error(f"Could not load student flights: {e}")
        return

    if not flights:
        st.info("No flights logged yet for this student.")
        return

    completed = [f for f in flights if f.get("status") == "completed"]
    st.caption(f"{len(completed)} completed flights")

    # ── Flight selector ───────────────────────────────────────────────────────
    flight_opts = {
        f"{f.get('flight_date') or f.get('planned_date', '?')}  {f.get('origin','?')} → {f.get('destination','?')}": f["id"]
        for f in completed
    }
    chosen_flight_label = st.selectbox("Select flight to review", list(flight_opts.keys()))
    flight_id = flight_opts[chosen_flight_label]

    # ── Load skill logs ───────────────────────────────────────────────────────
    try:
        skill_rows = get_student_skill_log(student_id, [flight_id])
    except Exception as e:
        st.error(f"Could not load skill log: {e}")
        skill_rows = []

    try:
        instr_ratings = get_instructor_ratings(flight_id)
    except Exception:
        instr_ratings = {}

    student_ratings = {r["acs_task_id"]: r["proficiency"] for r in skill_rows}

    # ── Build dual-column ACS matrix ─────────────────────────────────────────
    RATING_ICON = {3: ":green[**Proficient**]", 2: ":orange[**Progressing**]", 1: ":red[**Needs work**]", None: "—"}
    RATING_LABEL_SHORT = {3: "3 Proficient", 2: "2 Progressing", 1: "1 Needs Work"}

    st.subheader(f"ACS Skills — {chosen_flight_label}")

    # Group tasks by area
    from collections import OrderedDict
    areas = OrderedDict()
    for task_id, info in ACS_TASKS.items():
        area_name = info["area_name"]
        if area_name not in areas:
            areas[area_name] = []
        areas[area_name].append((task_id, info["name"]))

    # Instructor rating form
    new_ratings = {}
    with st.form("instructor_ratings_form"):
        for area_name, tasks in areas.items():
            st.markdown(f"**{area_name}**")
            for task_id, task_name in tasks:
                stu_r     = student_ratings.get(task_id)
                instr_r   = (instr_ratings.get(task_id) or {}).get("rating")
                stu_icon  = RATING_ICON.get(stu_r, "—")
                col_label, col_stu, col_instr = st.columns([3, 1, 2])
                with col_label:
                    st.caption(f"{task_id}: {task_name}")
                with col_stu:
                    st.caption(f"Student: {stu_icon}")
                with col_instr:
                    options = ["(no rating)", "1 Needs Work", "2 Progressing", "3 Proficient"]
                    default_idx = 0
                    if instr_r is not None:
                        label = RATING_LABEL_SHORT.get(instr_r, "")
                        if label in options:
                            default_idx = options.index(label)
                    sel = st.selectbox(
                        "Instructor",
                        options,
                        index=default_idx,
                        key=f"instr_{task_id}_{flight_id}",
                        label_visibility="collapsed",
                    )
                    if sel != "(no rating)":
                        new_ratings[task_id] = int(sel[0])

        if st.form_submit_button("Save Instructor Ratings", type="primary"):
            try:
                result = save_instructor_ratings(flight_id, student_id, new_ratings)
                saved = result.get("saved", 0)
                st.success(f"Saved {saved} rating(s).")
            except Exception as e:
                st.error(f"Could not save ratings: {e}")


# ── Tools ─────────────────────────────────────────────────────────────────────

def page_tools():
    st.header("Tools")

    # ── Printable forms ───────────────────────────────────────────────────────
    st.subheader("Printable Forms")
    st.caption("Blank forms to fill in by hand, as you will for your cross-countries and checkride. "
               "For a nav log with the numbers already worked out, run a Pre-Flight Brief.")
    f1, f2, _ = st.columns(3)
    f1.download_button("Blank Nav Log (PDF)", blank_navlog_pdf(), "rho_nav_log.pdf", "application/pdf",
                       key="dl_blank_navlog", use_container_width=True)
    f2.download_button("Preflight Worksheet (PDF)", preflight_worksheet_pdf(), "rho_preflight_worksheet.pdf",
                       "application/pdf", key="dl_preflight_ws", use_container_width=True)
    st.divider()

    # ── Density Altitude Calculator ───────────────────────────────────────────
    st.subheader("Density Altitude")
    st.caption("Performance calculations use density altitude, not pressure altitude. High DA = reduced climb rate, longer takeoff roll, reduced engine power.")

    da_c1, da_c2, da_c3 = st.columns(3)
    with da_c1:
        elev_ft = st.number_input("Field Elevation (ft)", min_value=-300, max_value=15000,
                                  value=0, step=100, key="da_elev")
    with da_c2:
        oat_c = st.number_input("Outside Air Temp (°C)", min_value=-40, max_value=50,
                                value=15, step=1, key="da_oat")
    with da_c3:
        altimeter_in = st.number_input('Altimeter Setting ("Hg)', min_value=27.0,
                                       max_value=31.0, value=29.92, step=0.01,
                                       format="%.2f", key="da_alt")

    # Pressure altitude from altimeter setting
    pa_ft = elev_ft + (29.92 - altimeter_in) * 1000
    # ISA temperature at PA
    isa_temp_c = 15.0 - (pa_ft / 1000.0) * 1.98
    temp_dev   = oat_c - isa_temp_c

    # ICAO density altitude formula: DA = PA + 118.8 * (OAT - ISA)
    density_alt = int(round(pa_ft + 118.8 * temp_dev))

    da_color = (
        "green"  if density_alt < 2000 else
        "orange" if density_alt < 5000 else
        "red"
    )
    st.markdown(
        f"<div style='background:#f1f5f9;border-radius:8px;padding:16px 20px;margin:8px 0;'>"
        f"<span style='font-size:0.9rem;color:#475569;'>Density Altitude</span><br/>"
        f"<span style='font-size:2rem;font-weight:800;color:{da_color};'>{density_alt:,} ft</span>"
        f"&nbsp;&nbsp;<span style='font-size:0.85rem;color:#6b7280;'>"
        f"Pressure altitude: {pa_ft:,.0f} ft &nbsp;|&nbsp; Standard temperature: {isa_temp_c:.1f}°C &nbsp;|&nbsp; "
        f"Temp deviation: {temp_dev:+.1f}°C from ISA</span>"
        f"</div>",
        unsafe_allow_html=True,
    )

    if density_alt > 5000:
        st.warning("High density altitude — expect significantly degraded climb performance and longer takeoff roll. Review POH performance charts.")
    elif density_alt > 2000:
        st.info("Elevated density altitude — review POH performance charts before flight.")

    st.divider()

    # ── W&B Calculator ────────────────────────────────────────────────────────
    st.subheader("Weight & Balance")
    st.caption("Select your aircraft, enter station weights, and Rho will compute gross weight and CG. Always verify against your specific aircraft's POH loading graph.")

    # Aircraft selector
    ac_options_list = list(AIRCRAFT_OPTIONS.keys())
    default_ac = None
    if st.session_state.get("aircraft_type"):
        default_disp = AIRCRAFT_DISPLAY.get(st.session_state.aircraft_type)
        if default_disp and default_disp in ac_options_list:
            default_ac = default_disp

    ac_sel = st.selectbox(
        "Aircraft",
        ac_options_list,
        index=ac_options_list.index(default_ac) if default_ac else 0,
        key="wb_aircraft",
    )
    ac_key = AIRCRAFT_OPTIONS.get(ac_sel)
    ac     = get_aircraft(ac_key) if ac_key else None
    wb     = ac.get("wb") if ac else None

    if not ac or not wb:
        st.info("W&B data not available for this aircraft. Select a different aircraft.")
        return

    st.caption(f"Datum: {wb['datum']} &nbsp;|&nbsp; Empty weight: {ac['empty_weight_lbs']:,} lbs at arm {wb['empty_arm']} in &nbsp;|&nbsp; Max gross: {ac['max_gross_lbs']:,} lbs &nbsp;|&nbsp; CG limits: {wb['cg_fwd_in']}–{wb['cg_aft_in']} in")

    # Station inputs
    stations = wb["stations"]
    st.markdown("**Enter station weights:**")

    wb_inputs = {}
    n_cols = min(len(stations), 4)
    wb_cols = st.columns(n_cols)
    for i, (station_name, station) in enumerate(stations.items()):
        with wb_cols[i % n_cols]:
            max_lbs = station["max_lbs"]
            if "Fuel" in station_name:
                # Offer gallons → auto-convert
                gal = st.number_input(
                    f"{station_name} (gal)",
                    min_value=0.0,
                    max_value=float(ac.get("fuel_usable_gal", max_lbs // 6)),
                    value=0.0,
                    step=1.0,
                    key=f"wb_{station_name}",
                )
                lbs = round(gal * wb.get("fuel_lbs_per_gal", 6.0), 1)
                st.caption(f"= {lbs} lbs")
                wb_inputs[station_name] = lbs
            else:
                lbs = st.number_input(
                    f"{station_name} (lbs)",
                    min_value=0,
                    max_value=max_lbs,
                    value=0,
                    step=5,
                    key=f"wb_{station_name}",
                )
                wb_inputs[station_name] = lbs

    # Calculate
    empty_wt  = ac["empty_weight_lbs"]
    empty_mom = empty_wt * wb["empty_arm"]

    total_payload_wt  = sum(wb_inputs.values())
    total_payload_mom = sum(
        wb_inputs[sn] * stations[sn]["arm"]
        for sn in stations
    )

    gross_wt  = empty_wt + total_payload_wt
    total_mom = empty_mom + total_payload_mom
    cg_in     = round(total_mom / gross_wt, 2) if gross_wt else 0

    max_gross  = ac["max_gross_lbs"]
    cg_fwd     = wb["cg_fwd_in"]
    cg_aft     = wb["cg_aft_in"]

    wt_ok  = gross_wt <= max_gross
    cg_ok  = cg_fwd <= cg_in <= cg_aft
    all_ok = wt_ok and cg_ok

    # Results display
    res_clr = "#15803d" if all_ok else "#991b1b"
    verdict = "WITHIN LIMITS" if all_ok else "OUT OF LIMITS"

    st.markdown(
        f"<div style='background:#f1f5f9;border-radius:8px;padding:16px 20px;margin:12px 0;'>"
        f"<div style='display:flex;gap:40px;align-items:center;'>"
        f"<div><span style='font-size:0.8rem;color:#475569;'>Gross Weight</span><br/>"
        f"<span style='font-size:1.6rem;font-weight:800;color:{'#15803d' if wt_ok else '#991b1b'};'>"
        f"{gross_wt:,} lbs</span><br/>"
        f"<span style='font-size:0.75rem;color:#6b7280;'>max {max_gross:,} lbs</span></div>"
        f"<div><span style='font-size:0.8rem;color:#475569;'>CG Position</span><br/>"
        f"<span style='font-size:1.6rem;font-weight:800;color:{'#15803d' if cg_ok else '#991b1b'};'>"
        f"{cg_in} in</span><br/>"
        f"<span style='font-size:0.75rem;color:#6b7280;'>limits: {cg_fwd}–{cg_aft} in</span></div>"
        f"<div><span style='font-size:0.8rem;color:#475569;'>Verdict</span><br/>"
        f"<span style='font-size:1.4rem;font-weight:800;color:{res_clr};'>{verdict}</span></div>"
        f"</div></div>",
        unsafe_allow_html=True,
    )

    if not wt_ok:
        over = gross_wt - max_gross
        st.error(f"Over max gross weight by {over} lbs. Reduce payload before flight.")
    if not cg_ok:
        if cg_in < cg_fwd:
            st.error(f"CG too far forward ({cg_in} in vs limit {cg_fwd} in). Shift weight aft or reduce forward stations.")
        else:
            st.error(f"CG too far aft ({cg_in} in vs limit {cg_aft} in). This is a serious stability hazard — do not fly.")

    # Station breakdown table
    with st.expander("Station breakdown"):
        rows = [("Station", "Weight (lbs)", "Arm (in)", "Moment (lb·in)")]
        rows.append((f"Empty Aircraft", f"{empty_wt:,}", f"{wb['empty_arm']}", f"{int(empty_mom):,}"))
        for sn, lbs in wb_inputs.items():
            arm = stations[sn]["arm"]
            mom = lbs * arm
            rows.append((sn, f"{lbs}", f"{arm}", f"{int(mom):,}"))
        rows.append(("TOTAL", f"{gross_wt:,}", f"{cg_in}", f"{int(total_mom):,}"))

        for i, row in enumerate(rows):
            cols = st.columns([2, 1, 1, 1.5])
            for j, cell in enumerate(row):
                bold = (i == 0 or i == len(rows) - 1)
                cols[j].markdown(f"**{cell}**" if bold else cell)

    st.caption("CG limits shown are simplified two-point envelopes. Always verify against the POH loading graph for your specific aircraft serial number.")


# ── Feedback ──────────────────────────────────────────────────────────────────

def page_feedback():
    st.header("Share Feedback")
    st.caption(
        "Rho is in beta — your feedback shapes what gets built next. "
        "You can log feedback for multiple features in one go."
    )

    # Better selectbox contrast
    st.markdown("""
    <style>
    div[data-testid="stSelectbox"] > div:first-child > div:first-child {
        background: #f8fafc !important;
        border: 1px solid #94a3b8 !important;
    }
    div[data-testid="stSelectbox"] svg { color: #334155 !important; fill: #334155 !important; }
    </style>
    """, unsafe_allow_html=True)

    # Initialize entry ID list
    if not st.session_state.get("feedback_ids"):
        st.session_state.feedback_ids    = [0]
        st.session_state.feedback_next_id = 1

    fb_ids = st.session_state.feedback_ids

    default_idx = FEEDBACK_FEATURES.index("Overall App / General")

    for pos, fid in enumerate(fb_ids):
        if pos > 0:
            st.markdown("---")
        hdr_col, rm_col = st.columns([6, 1])
        with hdr_col:
            if len(fb_ids) > 1:
                st.markdown(f"**Feedback {pos + 1}**")
        with rm_col:
            if len(fb_ids) > 1:
                if st.button("Remove", key=f"fb_rm_{fid}"):
                    st.session_state.feedback_ids = [x for x in fb_ids if x != fid]
                    # clear widget state for removed entry
                    for suffix in ("feature", "rating", "message"):
                        st.session_state.pop(f"fb_{suffix}_{fid}", None)
                    st.rerun()

        st.selectbox(
            "Feature",
            FEEDBACK_FEATURES,
            index=st.session_state.get(f"fb_feature_{fid}", default_idx)
                  if isinstance(st.session_state.get(f"fb_feature_{fid}"), int)
                  else default_idx,
            key=f"fb_feature_{fid}",
            label_visibility="collapsed",
        )

        st.caption("Rating (1 = poor, 5 = excellent)")
        st.radio(
            "Rating",
            [1, 2, 3, 4, 5],
            format_func=str,
            index=(st.session_state.get(f"fb_rating_{fid}", 4) - 1),
            horizontal=True,
            key=f"fb_rating_{fid}",
            label_visibility="collapsed",
        )

        st.text_area(
            "Feedback",
            placeholder="What worked? What was confusing? What would you change?",
            height=100,
            key=f"fb_message_{fid}",
            label_visibility="collapsed",
        )

    add_col, _ = st.columns([2, 5])
    with add_col:
        if st.button("+ Add another feature", key="fb_add"):
            nid = st.session_state.feedback_next_id
            st.session_state.feedback_ids     = fb_ids + [nid]
            st.session_state.feedback_next_id = nid + 1
            st.rerun()

    st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

    if st.button("Submit Feedback", type="primary"):
        # Read all entries from session state widget keys
        fb_ids = st.session_state.feedback_ids
        all_entries = []
        empty_nums  = []
        for pos, fid in enumerate(fb_ids):
            msg = (st.session_state.get(f"fb_message_{fid}") or "").strip()
            if not msg:
                empty_nums.append(str(pos + 1))
            else:
                feat_val = st.session_state.get(f"fb_feature_{fid}")
                feature  = (
                    FEEDBACK_FEATURES[feat_val]
                    if isinstance(feat_val, int)
                    else (feat_val or FEEDBACK_FEATURES[default_idx])
                )
                all_entries.append({
                    "feature": feature,
                    "rating":  st.session_state.get(f"fb_rating_{fid}", 4),
                    "message": msg,
                })
        if empty_nums:
            st.warning(f"Please add a message for feedback {', '.join(empty_nums)}.")
        else:
            errors = []
            uid = get_user_id()
            for e in all_entries:
                try:
                    submit_feedback(feature=e["feature"], message=e["message"],
                                    rating=e["rating"], user_id=uid)
                except Exception as ex:
                    errors.append(str(ex))
            if errors:
                st.error(f"Some entries failed: {errors[0]}")
            else:
                n = len(all_entries)
                st.success(
                    f"{'Feedback' if n == 1 else str(n) + ' entries'} submitted — "
                    "thank you! It goes straight to Nic."
                )
                # Reset form
                for fid in st.session_state.feedback_ids:
                    for suffix in ("feature", "rating", "message"):
                        st.session_state.pop(f"fb_{suffix}_{fid}", None)
                st.session_state.feedback_ids     = [0]
                st.session_state.feedback_next_id = 1
                st.rerun()

    st.divider()
    st.caption(
        "Feedback is private — only the Rho team can see it. "
        "For urgent issues, email nsacramento2@gmail.com."
    )

    # ── Admin panel (only visible to nsacramento2@gmail.com) ──────────────────
    if st.session_state.get("user_email") == "nsacramento2@gmail.com":
        st.divider()
        st.subheader("Admin — All Feedback")

        try:
            from rho.modules.feedback import get_all_feedback
            entries = get_all_feedback(limit=500)
        except Exception as e:
            st.error(f"Could not load feedback: {e}")
            entries = []

        if not entries:
            st.info("No feedback submitted yet.")
        else:
            # Summary stats
            total   = len(entries)
            rated   = [e for e in entries if e.get("rating")]
            avg_rating = round(sum(e["rating"] for e in rated) / len(rated), 1) if rated else None

            s1, s2, s3 = st.columns(3)
            s1.metric("Total submissions", total)
            s2.metric("Avg rating", f"{avg_rating} / 5" if avg_rating else "—")
            s3.metric("Features mentioned", len(set(e["feature"] for e in entries)))

            # CSV download
            import io
            csv_lines = ["Date,Feature,Rating,Message"]
            for e in entries:
                date    = (e.get("created_at") or "")[:10]
                feature = e.get("feature", "").replace(",", ";")
                rating  = str(e.get("rating") or "")
                message = (e.get("message") or "").replace('"', "'").replace("\n", " ")
                csv_lines.append(f'{date},"{feature}",{rating},"{message}"')
            csv_bytes = "\n".join(csv_lines).encode("utf-8")

            st.download_button(
                label="Download all feedback (CSV)",
                data=csv_bytes,
                file_name="rho_feedback.csv",
                mime="text/csv",
                type="primary",
            )

            st.divider()

            # Per-feature breakdown
            from_feature = {}
            for e in entries:
                f = e.get("feature", "Other")
                from_feature.setdefault(f, []).append(e)

            for feature, items in sorted(from_feature.items(),
                                         key=lambda x: -len(x[1])):
                f_ratings = [i["rating"] for i in items if i.get("rating")]
                f_avg = round(sum(f_ratings) / len(f_ratings), 1) if f_ratings else None
                avg_str = f"  ·  avg {f_avg}/5" if f_avg else ""

                with st.expander(f"{feature}  ({len(items)} submissions{avg_str})"):
                    for item in items:
                        date   = (item.get("created_at") or "")[:10]
                        rating = item.get("rating")
                        stars  = f"{rating} out of 5" if rating else "no rating"
                        st.markdown(
                            f"<div style='padding:8px 0;border-bottom:1px solid #e2e8f0;'>"
                            f"<span style='font-size:11px;color:#94a3b8;'>{date}</span>"
                            f"&nbsp;&nbsp;<span style='color:#b45309;font-size:12px;'>{stars}</span><br/>"
                            f"{item.get('message', '')}"
                            f"</div>",
                            unsafe_allow_html=True,
                        )


# ── User Guide ────────────────────────────────────────────────────────────────

def page_guide():
    st.markdown("## How to Use Rho")
    st.caption("A VFR flight planning co-pilot built for student pilots. "
               "Rho consolidates weather, airspace, communications, and training tracking "
               "into one workflow — from initial brief through post-flight debrief.")
    st.divider()

    steps = [
        ("01", "Set Up Your Profile",
         "Establishes who you are in the system and seeds your default aircraft across all flights.",
         "Go to **Profile**, enter your full name, select your role (student or instructor), "
         "and choose your default aircraft type and tail number. "
         "This information pre-fills your brief forms and ties your training history to your account."),

        ("02", "Run a Pre-Flight Brief",
         "The core of Rho. Pulls live weather, airspace, and comms data for your specific route "
         "so you can make an informed go/no-go decision before you leave the ground.",
         "Go to **Fly > Pre-Flight Brief**, select origin and destination airports by state, set your "
         "planned cruise altitude, and choose your aircraft for the flight. "
         "Hit **Generate Brief** to pull live METAR and TAF weather, active SIGMETs and G-AIRMETs, "
         "airspace along your route with penetration warnings, runway and crosswind analysis, "
         "and all tower, ground, ATIS, and UNICOM frequencies for both airports."),

        ("03", "Make Your GO / NO-GO Decision",
         "Keeps the decision authority with you — the pilot in command — while giving you "
         "objective weather data to back it up.",
         "Rho evaluates conditions against VFR student pilot minimums and flags a recommendation: "
         "**GO**, **CAUTION**, or **NO-GO**. Review the full brief, download your kneeboard "
         "and nav log PDFs, then make your call. "
         "Pressing GO creates an active flight record you can complete after landing. "
         "NO-GO archives the brief for your records without starting a flight."),

        ("04", "Complete Your Flight Log",
         "Captures the actual flight for your logbook and builds toward your Part 61.109 "
         "aeronautical experience requirements.",
         "After landing, go to **Fly > Flight Log**, find your active flight, and open the debrief form. "
         "Log actual flight time, conditions (day/night, hood, cross-country), takeoffs and landings, "
         "and any notes. Rho updates your running Part 61.109 hour totals automatically. "
         "This is for personal tracking only. It is not an FAA-approved or official logbook, so keep your signed one too."),

        ("05", "Log Your ACS Skills",
         "Tracks training progress task by task so you and your instructor can see where you are "
         "ready and where you still need work.",
         "After each flight, rate yourself on the ACS tasks you practiced — Normal Takeoff, "
         "Steep Turns, Short-Field Landing, and so on — using a 1–3 proficiency scale. "
         "Open **Skills Progress** to see the matrix: it shows every task across every flight as a color-coded grid. "
         "Your instructor can also leave independent ratings per flight via a connected instructor account, "
         "and Rho flags any gaps between your self-ratings and theirs."),
    ]

    for num, title, purpose, instructions in steps:
        col_num, col_body = st.columns([1, 10])
        with col_num:
            st.markdown(
                f"<div style='font-size:1.6rem;font-weight:800;color:#4a6fa5;"
                f"text-align:center;padding-top:0.2rem'>{num}</div>",
                unsafe_allow_html=True)
        with col_body:
            st.markdown(f"**{title}**")
            st.caption(purpose)
            st.markdown(instructions)
        st.divider()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Kneeboard PDF**")
        st.markdown("Your one in-flight document. Page 1: route, course, altitude check, ETE and fuel, "
                    "frequencies in the order you'll use them, weather and favored runway for both "
                    "airports, and airspace crossings with who to call. Page 2: runway diagrams, "
                    "radio scripts, V-speeds, emergency and lost-comms procedures.")
    with c2:
        st.markdown("**Nav Log PDF**")
        st.markdown("True and magnetic course, wind correction, ground speed, ETE, and fuel planning "
                    "for each leg, with blank ETA/ATA columns to fill in flight. Blank forms to fill in by hand "
                    "are in Fly > Tools.")

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("**Procedures**")
        st.markdown("Step-by-step flows for maneuvers, the pattern and emergencies, with diagrams, ACS standards, "
                    "V-speeds, and typical power/flap numbers for your aircraft. Add the ones you use most to your "
                    "favorites and they stay at the top here and on Home.")
    with c4:
        st.markdown("**Techniques**")
        st.markdown("Landings in every condition, airport signs and markings, airspace, radio calls, navigation, weather, "
                    "paperwork, aerodynamics and aeromedical, as short cards. "
                    "Your brief recommends the ones today's conditions call for.")

    st.markdown("**My Files**")
    st.markdown("Your own notes, checklists and documents. Add your airplane's full checklist and tick through it "
                "section by section. Other Rho users can't open what you put here.")

    st.divider()
    st.markdown("**A few things worth knowing**")
    st.markdown(
        "Airport dropdowns load by US state — select a state first, then pick your airport from the list. "
        "Aircraft type is selected per flight at brief time, not fixed to your profile, since many students "
        "train in multiple aircraft. "
        "The menu has five sections: Home, Train (procedures, techniques, games, references), Fly (brief, flight log, tools), "
        "Skills Progress (ACS skills), and My Files. Profile, this Guide, and Feedback are in the Account menu at the top right. "
        "Instructors connect to student accounts via an invite link generated in the Profile page. "
        "Weather (METAR, TAF, SIGMET, G-AIRMET, pilot reports) and TFRs are fetched live each time you generate a brief. You add winds aloft yourself from the official map."
    )



# ── Training library: Procedures + Techniques ────────────────────────────────

def _open_training(key, reason=None):
    """Callback: jump from the brief to a procedure/technique, opened and highlighted."""
    st.session_state.current_page = "procedures" if key in PROCEDURE_KEYS else "techniques"
    st.session_state.lib_focus = {"key": key, "reason": reason}


def _training_aircraft(key_suffix):
    """Aircraft selector for the library — defaults to the profile aircraft."""
    opts = ["(none)"] + list(AIRCRAFT_OPTIONS.keys())
    default = AIRCRAFT_DISPLAY.get(st.session_state.get("aircraft_type") or "", "(none)")
    idx = opts.index(default) if default in opts else 0
    sel = st.selectbox("Show speeds for", opts, index=idx, key=f"lib_ac_{key_suffix}",
                       help="Fills V-speeds into the steps. Defaults to your profile aircraft.")
    return get_aircraft(AIRCRAFT_OPTIONS[sel]) if sel != "(none)" else None


def _render_visuals(item, ac):
    for name in item.get("visual") or []:
        svg = get_visual(name, ac)
        if svg:
            src = base64.b64encode(svg.encode("utf-8")).decode("ascii")
            st.markdown(f"<div class='rho-fig'><img alt='{item['title']} diagram' "
                        f"src='data:image/svg+xml;base64,{src}'></div>", unsafe_allow_html=True)


def _md_table(head, rows):
    return "\n".join(["| " + " | ".join(h or " " for h in head) + " |", "|" + " --- |" * len(head)]
                     + ["| " + " | ".join(row) + " |" for row in rows])


def _render_card_item(item, ac, focus_reason=None):
    """Reference card: diagram, tables, then short sections."""
    f = lambda t: training_fill(t, ac)
    if focus_reason:
        st.info(f"**For your flight:** {focus_reason}")
    st.markdown(f"*{f(item['summary'])}*")
    _render_visuals(item, ac)
    if item.get("vspeeds"):
        if ac:
            names = [("vr", "Vr", "Rotate"), ("vx", "Vx", "Best angle of climb"), ("vy", "Vy", "Best rate of climb"), ("vg", "Vg", "Best glide"),
                     ("vs0", "Vs0", "Stall, landing flaps"), ("vs1", "Vs1", "Stall, clean"), ("va", "Va", "Maneuvering, at max weight"),
                     ("vfe", "Vfe", "Max with full flaps"), ("vno", "Vno", "Max structural cruise"), ("vne", "Vne", "Never exceed")]
            st.markdown(_md_table([ac["display"], "Meaning", "Knots"], [[v, d, str(ac[k])] for k, v, d in names if ac.get(k)]))
            st.caption("Typical published speeds. The POH in your airplane wins: years and models differ.")
        else:
            st.info("Pick your airplane at the top of this page to see its speeds.")
    for tb in item.get("tables") or []:
        if tb.get("title"):
            st.markdown(f"**{tb['title']}**")
        st.markdown(_md_table(tb["head"], tb["rows"]))
    secs = item.get("sections") or []
    if len(secs) > 1:
        cols = st.columns(2)
        half = sum(len(b) + 2 for _, b in secs) / 2.0
        used = 0
        for head, bullets in secs:
            with cols[0 if used < half else 1]:
                st.markdown(f"**{head}**")
                st.markdown("\n".join(f"- {f(x)}" for x in bullets))
            used += len(bullets) + 2
    else:
        for head, bullets in secs:
            st.markdown(f"**{head}**")
            st.markdown("\n".join(f"- {f(x)}" for x in bullets))
    acs = f"ACS {item['acs']}  ·  " if item.get("acs") else ""
    st.caption(f"{acs}{item['source']}  ·  Training reference only. Your POH and CFI govern.")


# ── Favorites ─────────────────────────────────────────────────────────────────

def _favorites():
    """This account's short list (loaded once per session). Guests have none."""
    if is_guest():
        return []
    if st.session_state.get("favorites") is None:
        try:
            favs = get_favorites()
        except Exception:
            favs = []
        st.session_state.favorites = [k for k in favs if k in TRAINING_ITEMS]
    return st.session_state.favorites


def _toggle_favorite(key):
    favs = list(_favorites())
    new = [k for k in favs if k != key] if key in favs else favs + [key]
    try:
        save_favorites(new)
        st.session_state.favorites = new
        st.session_state.fav_error = None
    except Exception as e:
        st.session_state.fav_error = f"Your favorites didn't save: {e}"


def _render_favorite_buttons(where):
    """One-tap buttons that open each favorite."""
    favs = _favorites()
    if not favs:
        return
    st.markdown("**Favorites**")
    for i in range(0, len(favs), 3):
        cols = st.columns(3)
        for col, key in zip(cols, favs[i:i + 3]):
            col.button(TRAINING_ITEMS[key]["title"].split(" (")[0], key=f"fav_{where}_{key}",
                       use_container_width=True, on_click=_open_training, args=(key,))


def _render_procedure_item(item, ac, focus_reason=None):
    """Compact layout: numbered steps up front (punchy checklist style)."""
    f = lambda t: training_fill(t, ac)
    if focus_reason:
        st.info(f"**For your flight:** {focus_reason}")
    st.markdown(f"*{f(item['summary'])}*")
    _render_visuals(item, ac)
    c1, c2 = st.columns([3, 2])
    with c1:
        n = 1
        if item.get("phases"):
            for label, steps in item["phases"]:
                st.markdown(f"**{label}**")
                st.markdown("\n".join(f"{n + i}. {f(x)}" for i, x in enumerate(steps)))
                n += len(steps)
        else:
            st.markdown("\n".join(f"{i}. {f(x)}" for i, x in enumerate(item["steps"], 1)))
        if item.get("recovery"):
            st.markdown("**Recover**")
            st.markdown("\n".join(f"{i}. {f(x)}" for i, x in enumerate(item["recovery"], 1)))
    with c2:
        with st.container(border=True):
            st.markdown("**ACS standards**" if item.get("acs") else "**Standards**")
            st.markdown("\n".join(f"- {f(x)}" for x in item.get("standards") or []))
        if item.get("watch"):
            with st.container(border=True):
                st.markdown("**Watch for**")
                st.markdown("\n".join(f"- {f(x)}" for x in item["watch"]))
    nums = ("Power and flap numbers are typical for the " + ac["display"] + " — your school's numbers win."
            if training_has_numbers(ac) else
            "Power/flap numbers show \"per POH\" for this aircraft — use your POH and school's numbers.")
    acs = f"ACS {item['acs']}  ·  " if item.get("acs") else ""
    st.caption(f"{acs}{nums}  ·  {item['source']}  ·  Your POH and CFI govern.")


def _render_training_item(item, ac, focus_reason=None):
    if item.get("kind") == "vfr_mins":
        return _render_vfr_mins_reference(item, focus_reason)
    if item.get("sections") or item.get("tables"):
        return _render_card_item(item, ac, focus_reason)
    if "why" not in item:
        return _render_procedure_item(item, ac, focus_reason)
    f = lambda t: training_fill(t, ac)
    if focus_reason:
        st.info(f"**For your flight:** {focus_reason}")
    st.markdown(f"*{f(item['summary'])}*")
    st.markdown(f"**Why it matters** — {f(item['why'])}")
    _render_visuals(item, ac)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**Setup**")
        st.markdown("\n".join(f"- {f(x)}" for x in item.get("setup") or []))
        st.markdown("**Procedure**")
        st.markdown("\n".join(f"{i}. {f(x)}" for i, x in enumerate(item["steps"], 1)))
    with c2:
        with st.container(border=True):
            st.markdown("**ACS standards** (Private Pilot)")
            st.markdown("\n".join(f"- {f(x)}" for x in item.get("standards") or []))
        with st.container(border=True):
            st.markdown("**Common errors**")
            st.markdown("\n".join(f"- {f(x)}" for x in item.get("errors") or []))
    if item.get("safety"):
        st.warning(f(item["safety"]))
    acs = f"ACS task {item['acs']}  ·  " if item.get("acs") else ""
    st.caption(f"{acs}Source: {item['source']}  ·  Training reference only — your POH and CFI govern.")


def _render_library(title, intro, items, key_suffix):
    st.header(title)
    st.caption(intro)
    fc1, fc2 = st.columns([2, 1])
    with fc2:
        ac = _training_aircraft(key_suffix)
    with fc1:
        q = st.text_input("Search", placeholder="e.g. stall, crosswind, flaps",
                          key=f"lib_q_{key_suffix}").strip().lower()

    focus = st.session_state.get("lib_focus") or {}
    focus_key = focus.get("key")
    favs = _favorites()
    if st.session_state.get("fav_error"):
        st.error(st.session_state.fav_error)

    hits = [i for i in items if not q or q in training_all_text(i).lower()]
    by_key = {i["key"]: i for i in hits}
    groups = []
    if focus_key in by_key:
        groups.append((None, [by_key[focus_key]]))
    groups.append(("Favorites", [by_key[k] for k in favs if k in by_key and k != focus_key]))
    done = set(favs) | {focus_key}
    for cat in dict.fromkeys(i["cat"] for i in items):
        groups.append((cat, [i for i in hits if i["cat"] == cat and i["key"] not in done]))

    for name, group in groups:
        if not group:
            continue
        if name:
            st.markdown(f"#### {name}")
        for item in group:
            is_focus = item["key"] == focus_key
            label = f"{item['title']}" + (f"  ·  ACS {item['acs']}" if item.get("acs") else "")
            with st.expander(label, expanded=is_focus or (bool(q) and len(hits) == 1)):
                _render_training_item(item, ac, focus.get("reason") if is_focus else None)
                if is_guest():
                    st.button("Add to favorites", key=f"favtog_{item['key']}", on_click=_gate,
                              args=("Build your short list", "Favorites put the maneuvers you're working on one tap away, right on your home page."))
                    continue
                st.button("Remove from favorites" if item["key"] in favs else "Add to favorites",
                          key=f"favtog_{item['key']}", on_click=_toggle_favorite, args=(item["key"],))
    if not hits:
        st.caption("Nothing matches that search.")


def page_procedures():
    _render_library(
        "Procedures",
        "Flows, maneuvers, the pattern and emergencies, step by step, with diagrams and the ACS standards "
        "you'll be graded on. Add the ones you use most to your favorites.",
        PROCEDURES, "proc",
    )


def page_techniques():
    _render_library(
        "Techniques",
        "How to handle the conditions, and the ground knowledge behind them: landings, airports, airspace, radio, "
        "weather, paperwork, aerodynamics and decisions. Your pre-flight brief links here when "
        "today's conditions call for one.",
        TECHNIQUES, "tech",
    )



def page_references():
    st.header("References")
    st.caption("The websites pilots use most. They open in a new tab. Rho doesn't run these sites, "
               "so check dates and official sources before you rely on them.")
    for group, links in REFERENCE_LINKS:
        st.markdown(f"#### {group}")
        rows = "".join(
            f"<div style='padding:9px 2px;border-bottom:1px solid #dbe2ea;'>"
            f"<a href='{url}' target='_blank' rel='noopener noreferrer' style='font-weight:700;color:#1d4ed8;'>{name}</a>"
            f"<div style='font-size:0.86rem;color:#475569;'>{what}</div></div>"
            for name, url, what in links)
        st.markdown(rows, unsafe_allow_html=True)


GAMES = [
    ("signs", "Airport Signs", "Taxi a real airport from the cockpit. Read the signs, one decision at a time.", "airport-signs"),
    ("airspace", "Airspace", "Fly through real airspace and learn what each class needs, from 18,000 ft to the ground.", "airspace"),
    ("metar", "Crack the METAR", "Decode real METARs, TAFs and pilot reports, one piece at a time.", "crack-the-metar"),
    ("clouds", "Cloud Builder", "Mix height, air, lift and moisture, and see which cloud you get.", "cloud-builder"),
]
SITE = "https://rhocopilot.com"
GAME_NOTE = ("**For practice only.** These games are not official study material for any FAA knowledge test, checkride or other exam, and they can contain mistakes. "
             "Study from current FAA publications and charts, and with your instructor.")


def page_games():
    ss = st.session_state
    game = next((g for g in GAMES if g[0] == ss.get("game")), None)
    if game is None:
        st.header("Games")
        st.caption("Short games for the things that are hard to memorize. No account needed.")
        st.info(GAME_NOTE)
        for row in (GAMES[:2], GAMES[2:]):
            for col, (key, title, what, _) in zip(st.columns(2), row):
                with col, st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.caption(what)
                    if st.button("Play", key=f"play_{key}", type="primary", use_container_width=True):
                        ss.game = key
                        st.rerun()
        with st.popover("Share this page"):
            st.code(f"{SITE}/games", language=None)
        return
    with st.container(horizontal=True, key="gamebar"):
        if st.button("All games", key="games_back"):
            ss.game = None
            st.rerun()
        with st.popover("Share"):
            st.caption("Anyone can play with this link. No account needed.")
            st.code(f"{SITE}/{game[3]}", language=None)
    st.header(game[1])
    {"signs": show_signs_game, "airspace": show_airspace_game, "clouds": show_cloud_builder, "metar": lambda: show_metar_game(US_STATES)}[game[0]]()
    st.divider()
    st.caption(GAME_NOTE)


def _render_source_check():
    """Live check of every source, from this server."""
    with st.spinner("Checking every source..."):
        rows, when = check_sources()
    bad = [n for n, ok, _ in rows if not ok]
    if bad:
        st.error(f"**{len(bad)} of {len(rows)} sources have a problem:** {', '.join(bad)}")
    else:
        st.success(f"**All {len(rows)} sources are working.**")
    html = "".join(
        f"<div style='display:flex;gap:10px;padding:8px 2px;border-bottom:1px solid #dbe2ea;font-size:0.9rem;'>"
        f"<b style='color:{'#15803d' if ok else '#991b1b'};min-width:76px;'>{'Working' if ok else 'Problem'}</b>"
        f"<div><b>{name}</b><br><span style='color:#475569;'>{html_escape(detail)}</span></div></div>"
        for name, ok, detail in rows)
    st.markdown(html, unsafe_allow_html=True)
    st.caption(f"Checked {when}. This shows that each source answers with sensible data. It can't prove that every value is right.")


def page_sources():
    st.header("Data Sources")
    st.caption("Where Rho gets its information, how current it is, and what to trust when they disagree. "
               "The official source always wins.")
    if st.button("Check every source now", key="src_check", type="primary"):
        st.session_state.src_checked = True
    if st.session_state.get("src_checked"):
        _render_source_check()
    tag = {OFFICIAL: ("#dcfce7", "#166534"), OTHER: ("#fef3c7", "#92400e")}
    for group, items in SOURCES:
        st.markdown(f"#### {group}")
        html = ""
        for data, source, url, status, current, governs in items:
            bg, fg = tag.get(status, ("#e2e8f0", "#334155"))
            name = (f"<a href='{url}' target='_blank' rel='noopener noreferrer' style='color:#1d4ed8;'>{source}</a>" if url else source)
            html += (f"<div style='padding:10px 2px;border-bottom:1px solid #dbe2ea;line-height:1.5;'>"
                     f"<b>{data}</b> <span style='background:{bg};color:{fg};font-weight:700;font-size:11px;padding:1px 7px;"
                     f"border-radius:4px;white-space:nowrap;'>{status}</span>"
                     f"<div style='font-size:0.88rem;'>From: {name}</div>"
                     f"<div style='font-size:0.86rem;color:#475569;'>{current}. <b>Trust first:</b> {governs}.</div></div>")
        st.markdown(html, unsafe_allow_html=True)


def _open_sources():
    """Callback: jump to the Data Sources page."""
    st.session_state.current_page = "sources"


def _vfr_mins_table_html(highlight=None):
    hl = set(highlight or [])
    rows = ""
    for r in VFR_MINIMUMS:
        on = (not hl) or r["cls"] in hl
        bg = "#fff7ed" if (hl and r["cls"] in hl) else "white"
        op = "1" if on else "0.45"
        rows += (f"<tr style='background:{bg};opacity:{op};'>"
                 f"<td style='padding:4px 8px;font-weight:700;'>Class {r['cls']}</td>"
                 f"<td style='padding:4px 8px;'>{r['where']}</td>"
                 f"<td style='padding:4px 8px;font-weight:600;white-space:nowrap;'>{r['vis']}</td>"
                 f"<td style='padding:4px 8px;'>{r['clouds']}</td></tr>")
    return ("<table style='width:100%;font-size:12px;border-collapse:collapse;border:1px solid #e2e8f0;'>"
            "<tr style='background:#f1f5f9;'><th style='text-align:left;padding:4px 8px;'>Airspace</th>"
            "<th style='text-align:left;padding:4px 8px;'>Where</th>"
            "<th style='text-align:left;padding:4px 8px;'>Visibility</th>"
            "<th style='text-align:left;padding:4px 8px;'>Cloud clearance</th></tr>"
            f"{rows}</table>")


def _render_vfr_mins_reference(item, focus_reason=None):
    if focus_reason:
        st.info(f"**For your flight:** {focus_reason}")
    st.markdown(f"*{item['summary']}*")
    png = generate_vfr_mins_png()
    if png:
        st.image(png, use_container_width=True)
    st.markdown(_vfr_mins_table_html(), unsafe_allow_html=True)
    st.markdown("\n".join(f"- {n}" for n in VFR_MIN_NOTES))
    st.caption(f"ACS {item['acs']}  ·  Source: {item['source']}  ·  The sectional and the regulations govern.")


def _render_brief_vfr_mins(brief):
    vm = brief.get("vfr_mins")
    if not vm:
        return
    rows = vm.get("rows") or []
    problem = any(r.get("status") != "OK" for r in rows)
    title = "VFR Weather Minimums — today's check" + (" — needs a look" if problem else " — meets minimums")
    with st.expander(title, expanded=problem):
        stat_style = {"OK": ("#dcfce7", "#166534", "MEETS"), "TIGHT": ("#fef3c7", "#92400e", "TIGHT"),
                      "BELOW": ("#fee2e2", "#991b1b", "BELOW"), "UNKNOWN": ("#e2e8f0", "#334155", "UNKNOWN")}
        html = ("<table style='width:100%;font-size:12px;border-collapse:collapse;margin-bottom:0.5rem;'>"
                "<tr style='background:#f1f5f9;'><th style='text-align:left;padding:4px 8px;'>Airport</th>"
                "<th style='text-align:left;padding:4px 8px;'>Surface airspace</th>"
                "<th style='text-align:left;padding:4px 8px;'>Reported</th>"
                "<th style='text-align:left;padding:4px 8px;'>Status</th>"
                "<th style='text-align:left;padding:4px 8px;'>Why</th></tr>")
        for r in rows:
            bg, fg, lbl = stat_style.get(r["status"], stat_style["OK"])
            html += (f"<tr><td style='padding:4px 8px;font-weight:700;'>{r['airport']}</td>"
                     f"<td style='padding:4px 8px;'>{r['surface']}</td>"
                     f"<td style='padding:4px 8px;white-space:nowrap;'>{r['reported']}</td>"
                     f"<td style='padding:4px 8px;'><span style='background:{bg};color:{fg};font-weight:700;"
                     f"font-size:10px;padding:1px 6px;border-radius:4px;'>{lbl}</span></td>"
                     f"<td style='padding:4px 8px;'>{r['notes']}</td></tr>")
        st.markdown(html + "</table>", unsafe_allow_html=True)
        png = generate_vfr_mins_png(vm.get("highlight"))
        if png:
            st.image(png, use_container_width=True,
                     caption="Highlighted: airspace classes at your airports and along your route.")
        st.markdown(_vfr_mins_table_html(vm.get("highlight")), unsafe_allow_html=True)
        st.caption("Checks assume a 1,000 ft AGL pattern and use the reported ceiling (broken/overcast). "
                   "Scattered layers also need clearance — look at the sky. Verify airspace on the sectional.")
        st.button("Open the full reference →", key="vfr_mins_ref",
                  on_click=_open_training, args=("vfr_minimums", None))

def _render_brief_techniques(brief, comms_o, comms_d, layouts):
    """'Techniques for this flight' — recommendations with links into the library."""
    try:
        recs = recommend_for_brief(brief, comms_o, comms_d, layouts)
    except Exception:
        recs = []
    if not recs:
        return
    st.subheader("Techniques for This Flight")
    st.caption("Based on today's wind, runways, airports, and weather. Tap to open the technique.")
    for i, r in enumerate(recs):
        item = TRAINING_ITEMS.get(r["key"])
        if not item:
            continue
        c_txt, c_btn = st.columns([5, 1])
        with c_txt:
            tag = ("<span style='background:#fef3c7;color:#92400e;font-weight:700;font-size:10px;"
                   "padding:1px 6px;border-radius:4px;'>TODAY</span>" if r["level"] == "key" else
                   "<span style='background:#f1f5f9;color:#475569;font-weight:700;font-size:10px;"
                   "padding:1px 6px;border-radius:4px;'>REVIEW</span>")
            st.markdown(
                f"{tag} &nbsp;<b>{item['title']}</b> "
                f"<span style='color:#6b7280;'>· {r['airport']}</span><br/>"
                f"<span style='font-size:12px;color:#374151;'>{r['reason']}</span>",
                unsafe_allow_html=True,
            )
        with c_btn:
            st.button("Open →", key=f"tech_link_{i}_{r['key']}", use_container_width=True,
                      on_click=_open_training, args=(r["key"], f"{r['airport']}: {r['reason']}"))


# ── Main ──────────────────────────────────────────────────────────────────────

# Every page has its own address, so links can be shared and the Back button works.
# (page, game) -> address. Rho draws the pages itself; Streamlit only handles the address.
ADDRESSES = {("home", None): "", ("preflight", None): "preflight", ("logbook", None): "flight-log", ("tools", None): "tools",
             ("procedures", None): "procedures", ("techniques", None): "techniques", ("references", None): "references",
             ("skills", None): "skills-progress", ("my_files", None): "my-files", ("profile", None): "profile", ("guide", None): "guide",
             ("sources", None): "data-sources", ("feedback", None): "feedback", ("instructor", None): "students",
             ("games", None): "games", **{("games", g[0]): g[3] for g in GAMES}}


def _sync_address():
    """Keep the address bar and the open page in step. Whichever one changed wins."""
    ss = st.session_state
    pages = {}
    for where, slug in ADDRESSES.items():
        def show():
            pass
        show.__name__ = f"p_{slug.replace('-', '_') or 'home'}"
        title = next((g[1] for g in GAMES if g[0] == where[1]), None) or {"home": "Student Pilot Co-Pilot"}.get(where[0], (slug or "home").replace("-", " ").title())
        pages[where] = st.Page(show, title=f"Rho: {title}", icon=None, url_path=slug or "home", default=not slug)
    now = st.navigation(list(pages.values()), position="hidden")
    here = next(w for w, p in pages.items() if p is now or p.url_path == now.url_path)
    if ss.get("_address") != here:                       # opened a link, or pressed Back
        ss._address = here
        ss.current_page, ss.game = here[0], here[1]
        ss.lib_focus = None
        return
    want = (ss.current_page, ss.get("game") if ss.current_page == "games" else None)
    if want != here and want in pages:                   # moved with a button inside Rho
        ss._address = want
        st.switch_page(pages[want])


def main():
    ss = st.session_state

    # Public health page for the daily check: rhocopilot.com/?status=1
    if st.query_params.get("status") == "1":
        st.header("Rho source check")
        _render_source_check()
        return
    _sync_address()

    # ── Stay signed in: restore after a refresh, renew before it expires ──────
    if not ss.authenticated and not ss._restore_attempted:
        ss._restore_attempted = True
        saved = session_cookie.read()
        if saved:
            status, email = restore_session(saved)
            if status == "ok":
                _signed_in(email)
                ss.disclaimer_accepted = True      # returning user, already agreed
            elif status == "retry":                # service trouble: keep the saved sign-in
                ss.auth_view = "signin"
                ss.auth_notice = "Rho couldn't reach the sign-in service. Refresh the page in a minute, or sign in below."
                ss._keep_cookie = True
    elif ss.authenticated and keep_fresh() == "invalid":
        ss.clear()
        ss.auth_view = "signin"
        ss.auth_notice = "You were signed out. Please sign in again."
        ss._restore_attempted = True
        st.rerun()

    # A shared link to the games goes straight in: no landing page
    if not ss.authenticated and not ss.guest and not ss.auth_view and ss.current_page == "games" and not ss.get("_keep_cookie"):
        ss.guest = True

    # The browser's copy always follows this session (empty once signed out)
    if ss.authenticated:
        ss._keep_cookie = False
        session_cookie.write(current_token())
    elif not ss.get("_keep_cookie"):
        session_cookie.write(None)

    if not ss.authenticated and (ss.auth_view or not ss.guest):
        show_auth()
        return

    if not ss.disclaimer_accepted:
        show_disclaimer()
        return

    page = show_nav()

    gate = ss.pop("gate", None)
    if gate and is_guest():
        _account_prompt(*gate)

    if is_guest() and page in ACCOUNT_PAGES:
        page_locked(page)
    elif page == "home":
        page_home()
    elif page == "preflight":
        page_preflight()
    elif page == "logbook":
        page_logbook()
    elif page == "skills":
        page_skills()
    elif page == "profile":
        page_profile()
    elif page == "instructor":
        page_instructor()
    elif page == "tools":
        page_tools()
    elif page == "feedback":
        page_feedback()
    elif page == "guide":
        page_guide()
    elif page == "procedures":
        page_procedures()
    elif page == "techniques":
        page_techniques()
    elif page == "references":
        page_references()
    elif page == "sources":
        page_sources()
    elif page == "games":
        page_games()
    elif page == "my_files":
        page_my_files()


if __name__ == "__main__":
    main()
