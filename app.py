"""
app.py - Stylish 3D Streamlit dashboard: Lean Manufacturing Readiness Assessment using Fuzzy Logic.
Run with:  streamlit run app.py
"""
from __future__ import annotations

import os

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import learning_videos as lv
import report_generator as rg
import scenario_analysis as sa
import visualization as viz
from assessment import INDICATORS, SCALE, indicators_of, run_assessment
from company_data import (INDUSTRIES, PRACTICE_KEYS, PRODUCTION_SYSTEMS, SIZES, CompanyData, CompanyProfile, LeanPractices,
                          ProductionData, validate)
from fuzzy_model import DIMENSIONS, IN_PARAMS, OUT_PARAMS, RULES, classify
from recommendations import HORIZONS

BASE = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(BASE, "outputs", "assessment_history.csv")
VIDEOS_DIR = os.path.join(BASE, "assets", "videos")
PAGES = [
    "1. Home / Overview",
    "2. Learn the 3 Pillars (Videos)",
    "3. Company Profile",
    "4. Manufacturing Data",
    "5. Lean Assessment Questionnaire",
    "6. Fuzzy Logic & 3D Surface",
    "7. Readiness Dashboard",
    "8. Improvement Roadmap",
    "9. Assessment History & Reports",
]
NA = "Not Available"
KPI_FIELDS = [
    ("volume", "Production volume", "units per month", 0.0, None),
    ("lead", "Production lead time", "days (order to dispatch)", 0.0, None),
    ("down", "Average downtime", "% of scheduled production time (0-100)", 0.0, 100.0),
    ("defect", "Rejection / defect rate", "% of output rejected or reworked (0-100)", 0.0, 100.0),
    ("wip", "Inventory / work-in-progress", "days of supply (WIP + stock)", 0.0, None),
]

st.set_page_config(page_title="Lean Readiness 3D • Fuzzy Logic", page_icon="🏭", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
}

/* Cosmic aurora canvas */
.stApp {
    background:
        radial-gradient(circle at 12% 10%, rgba(0, 229, 255, 0.16) 0%, transparent 38%),
        radial-gradient(circle at 88% 18%, rgba(168, 85, 247, 0.18) 0%, transparent 40%),
        radial-gradient(circle at 50% 92%, rgba(236, 72, 153, 0.12) 0%, transparent 42%),
        linear-gradient(160deg, #070B1A 0%, #0D142E 52%, #091024 100%);
    color: #F1F5F9;
}

.block-container { padding-top: 1.3rem; max-width: 1280px; }

/* Glassmorphic sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(13, 20, 46, 0.94) 0%, rgba(9, 13, 31, 0.97) 100%);
    border-right: 1px solid rgba(0, 229, 255, 0.22);
    box-shadow: 6px 0 30px rgba(0, 0, 0, 0.45);
}

/* 3D Animated Hero */
.hero-3d {
    position: relative;
    background: linear-gradient(135deg, rgba(16, 30, 72, 0.9) 0%, rgba(36, 20, 74, 0.88) 55%, rgba(10, 56, 76, 0.9) 100%);
    border: 1px solid rgba(0, 229, 255, 0.38);
    border-radius: 22px;
    padding: 32px 36px;
    margin-bottom: 22px;
    box-shadow:
        0 22px 45px -12px rgba(0, 0, 0, 0.72),
        0 0 36px rgba(0, 229, 255, 0.16),
        inset 0 1px 0 rgba(255, 255, 255, 0.22);
    transform: perspective(1200px) rotateX(0.8deg);
    transition: transform 0.35s ease, box-shadow 0.35s ease;
    overflow: hidden;
}
.hero-3d::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0; height: 4px;
    background: linear-gradient(90deg, #00E5FF, #A855F7, #EC4899, #FFB703, #06D6A0);
}
.hero-3d:hover {
    transform: perspective(1200px) translateY(-4px) rotateX(1.6deg);
    box-shadow:
        0 28px 55px -12px rgba(0, 0, 0, 0.82),
        0 0 48px rgba(168, 85, 247, 0.28),
        inset 0 1px 0 rgba(255, 255, 255, 0.3);
}
.hero-3d h1 {
    margin: 0 0 8px 0;
    font-size: 2.2rem;
    font-weight: 800;
    background: linear-gradient(90deg, #FFFFFF 0%, #7DD3FC 45%, #E879F9 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero-3d p { margin: 0; color: #CBD5E1; font-size: 1.03rem; line-height: 1.55; }

/* 3D Glass Cards */
.card-3d {
    background: linear-gradient(155deg, rgba(22, 34, 74, 0.82) 0%, rgba(13, 21, 48, 0.88) 100%);
    border: 1px solid rgba(148, 163, 184, 0.24);
    border-radius: 18px;
    padding: 20px 22px;
    height: 100%;
    backdrop-filter: blur(14px);
    box-shadow:
        0 16px 32px -10px rgba(0, 0, 0, 0.65),
        inset 0 1px 0 rgba(255, 255, 255, 0.16);
    transform: perspective(900px) translateZ(0);
    transition: transform 0.28s ease, box-shadow 0.28s ease, border-color 0.28s ease;
}
.card-3d:hover {
    transform: perspective(900px) translateY(-6px) rotateX(2.5deg) rotateY(-1.5deg);
    border-color: rgba(0, 229, 255, 0.6);
    box-shadow:
        0 24px 42px -10px rgba(0, 0, 0, 0.78),
        0 0 28px rgba(0, 229, 255, 0.22),
        inset 0 1px 0 rgba(255, 255, 255, 0.26);
}
.card-3d h4 { margin: 0 0 8px 0; font-size: 1.08rem; font-weight: 700; color: #F8FAFC; }
.card-3d p { margin: 0; color: #CBD5E1; font-size: 0.92rem; line-height: 1.5; }

/* Pillar 3D Showcase Cards */
.pillar-3d {
    position: relative;
    background: linear-gradient(155deg, rgba(20, 31, 68, 0.88) 0%, rgba(11, 18, 42, 0.94) 100%);
    border-radius: 18px;
    padding: 20px 22px;
    border: 1px solid rgba(255, 255, 255, 0.14);
    box-shadow: 0 18px 36px -12px rgba(0, 0, 0, 0.75), inset 0 1px 0 rgba(255, 255, 255, 0.18);
    transition: transform 0.28s ease, box-shadow 0.28s ease;
    overflow: hidden;
    margin-bottom: 10px;
}
.pillar-3d:hover {
    transform: perspective(1000px) translateY(-6px) rotateX(2deg);
}
.pillar-bar {
    position: absolute; top: 0; left: 0; right: 0; height: 5px;
}
.pillar-badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #090D1F;
    margin-bottom: 10px;
}

/* 3D Glowing Score Box */
.score-orb {
    text-align: center;
    border-radius: 22px;
    padding: 24px 16px;
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.28);
    box-shadow:
        0 20px 44px -10px rgba(0, 0, 0, 0.75),
        inset 0 2px 12px rgba(255, 255, 255, 0.28);
    transform: perspective(900px) rotateX(2deg);
}
.score-orb .num { font-size: 3.4rem; font-weight: 800; line-height: 1.02; text-shadow: 0 4px 18px rgba(0, 0, 0, 0.45); }
.score-orb .sub { font-size: 0.88rem; opacity: 0.88; margin-top: 2px; }
.score-orb .cat {
    display: inline-block;
    margin-top: 10px;
    padding: 4px 14px;
    border-radius: 999px;
    background: rgba(9, 13, 31, 0.35);
    font-size: 1.05rem;
    font-weight: 700;
}

.sample-banner {
    background: linear-gradient(90deg, rgba(255, 183, 3, 0.2), rgba(236, 72, 153, 0.16));
    border: 1px solid rgba(255, 183, 3, 0.55);
    color: #FDE68A;
    padding: 12px 16px;
    border-radius: 12px;
    margin-bottom: 14px;
}

.glow-pill {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    background: rgba(0, 229, 255, 0.15);
    border: 1px solid rgba(0, 229, 255, 0.45);
    color: #7DD3FC;
    margin-right: 8px;
    margin-bottom: 8px;
}

/* Vibrant buttons */
div.stButton > button {
    background: linear-gradient(135deg, #00B4D8 0%, #7C3AED 100%);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 12px;
    font-weight: 600;
    box-shadow: 0 8px 20px -6px rgba(124, 58, 237, 0.6);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}
div.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 26px -6px rgba(0, 229, 255, 0.65);
    border-color: rgba(0, 229, 255, 0.7);
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------- session state
DEFAULTS = {
    "c_name": "", "c_industry": INDUSTRIES[0], "c_size": SIZES[1], "c_location": "",
    "c_products": "", "c_processes": "", "c_employees": 50, "c_shifts": 1,
    "p_system": PRODUCTION_SYSTEMS[1], "is_sample": False, "saved_last": None,
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
for key, *_ in KPI_FIELDS:
    st.session_state.setdefault(f"k_{key}", 0.0)
    st.session_state.setdefault(f"k_{key}_na", True)
for pk in PRACTICE_KEYS:
    st.session_state.setdefault(f"pr_{pk}", NA)
for ind in INDICATORS:
    st.session_state.setdefault(f"q_{ind.iid}", None)
st.session_state.setdefault("page", PAGES[0])
st.session_state.setdefault("session_videos", [])  # [(pillar_key, filename, bytes)]
for k in list(st.session_state.keys()):
    if k.split("_")[0] in ("c", "p", "k", "pr", "q") and not k.startswith("page"):
        st.session_state[k] = st.session_state[k]


def build_company() -> CompanyData:
    s = st.session_state
    prof = CompanyProfile(
        s["c_name"], s["c_industry"], s["c_size"], s["c_location"],
        s["c_products"], s["c_processes"], int(s["c_employees"]), int(s["c_shifts"]),
    )
    vals = {key: (None if s[f"k_{key}_na"] else float(s[f"k_{key}"])) for key, *_ in KPI_FIELDS}
    prod = ProductionData(s["p_system"], vals["volume"], vals["lead"], vals["down"], vals["defect"], vals["wip"])
    flags = {pk: {"Yes": True, "No": False}.get(s[f"pr_{pk}"]) for pk in PRACTICE_KEYS}
    return CompanyData(prof, prod, LeanPractices(**flags))


def answered() -> dict:
    return {i.iid: st.session_state[f"q_{i.iid}"] for i in INDICATORS}


def get_bundle():
    """Return (bundle, problems). bundle is None while inputs are invalid or incomplete."""
    problems = []
    resp = answered()
    missing = [k for k, v in resp.items() if v is None]
    if missing:
        problems.append(f"Questionnaire incomplete: {len(missing)} of 15 indicators still unanswered ({', '.join(missing)}).")
    co = build_company()
    problems += validate(co)
    if problems:
        return None, problems
    return run_assessment(co, resp, is_sample=bool(st.session_state["is_sample"])), []


def sample_banner():
    if st.session_state["is_sample"]:
        st.markdown(
            '<div class="sample-banner"><b>Illustrative sample data.</b> The values currently loaded are demonstration inputs, '
            'not a real company. Results are labelled accordingly.</div>',
            unsafe_allow_html=True,
        )
        if st.button("Treat the entries as my own data (clear sample label)"):
            st.session_state["is_sample"] = False
            st.rerun()


def require_bundle():
    b, problems = get_bundle()
    if b is None:
        st.warning("Complete the inputs to see this page.")
        for p in problems:
            st.markdown(f"- {p}")
        st.info("Use pages 3–5 to enter your data, or load an illustrative sample on the Home page.")
        return None
    return b


def load_sample(name: str):
    resp = sa.SCENARIOS[name]
    s = st.session_state
    s.update({
        "c_name": f"Illustrative Sample - {name}", "c_industry": INDUSTRIES[1], "c_size": SIZES[2],
        "c_location": "Bengaluru (sample)", "c_products": "Sample machined components",
        "c_processes": "Machining, assembly, inspection", "c_employees": 120, "c_shifts": 2,
        "p_system": PRODUCTION_SYSTEMS[1], "is_sample": True,
    })
    for key, *_ in KPI_FIELDS:
        s[f"k_{key}_na"] = True
    for pk in PRACTICE_KEYS:
        s[f"pr_{pk}"] = NA
    for iid, v in resp.items():
        s[f"q_{iid}"] = v


def reset_all():
    s = st.session_state
    for k, v in DEFAULTS.items():
        s[k] = v
    for key, *_ in KPI_FIELDS:
        s[f"k_{key}"] = 0.0
        s[f"k_{key}_na"] = True
    for pk in PRACTICE_KEYS:
        s[f"pr_{pk}"] = NA
    for ind in INDICATORS:
        s[f"q_{ind.iid}"] = None


def cat_gradient(c: str) -> str:
    return {
        "Low Readiness": "linear-gradient(135deg, #FF4D6D 0%, #B91C1C 100%)",
        "Moderate Readiness": "linear-gradient(135deg, #F59E0B 0%, #D97706 100%)",
        "High Readiness": "linear-gradient(135deg, #06D6A0 0%, #059669 100%)",
    }[c]


def render_pillar_videos(guide: lv.PillarGuide, compact: bool = False):
    """Render curated YouTube lessons + any local/uploaded videos for a given Lean pillar."""
    local_paths = lv.local_videos_for(BASE, guide.key)
    uploaded_for_pillar = [item for item in st.session_state["session_videos"] if item[0] == guide.key]

    if local_paths or uploaded_for_pillar:
        st.markdown("#### 📁 Your Uploaded / Local Training Videos")
        for p in local_paths:
            st.caption(f"Local video: `{os.path.basename(p)}`")
            st.video(p)
        for _, fname, data in uploaded_for_pillar:
            st.caption(f"Uploaded video: `{fname}`")
            st.video(data)

    lessons = guide.videos[:1] if compact else guide.videos
    cols = st.columns(1 if compact else min(2, len(lessons)))
    for idx, lesson in enumerate(lessons):
        with cols[idx % len(cols)]:
            st.markdown(f"**🎥 {lesson.title}**  \n*Channel: {lesson.channel}* — {lesson.focus}")
            st.video(lesson.url)


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🏭 Lean Readiness 3D")
    st.caption("IM244AI • Operations Management Lab\nRV College of Engineering, Bengaluru")
    st.radio("Navigate", PAGES, key="page", label_visibility="collapsed")
    done = sum(1 for v in answered().values() if v is not None)
    st.progress(done / 15, text=f"Questionnaire: {done}/15 answered")
    st.caption("Company: " + (st.session_state["c_name"] or "not entered"))
    if st.session_state["is_sample"]:
        st.caption("Mode: illustrative sample data")
    if st.button("✨ Start new blank assessment", width="stretch"):
        reset_all()
        st.rerun()

page = st.session_state["page"]


# ================================================================ 1. HOME
def page_home():
    hero = next(
        (os.path.join(BASE, "assets", "images", f) for f in ("hero.jpg", "hero.jpeg", "hero.png")
         if os.path.exists(os.path.join(BASE, "assets", "images", f))),
        None,
    )
    if hero:
        st.image(hero, width="stretch")

    st.markdown(
        '<div class="hero-3d">'
        '<span class="glow-pill">Mamdani Fuzzy Logic</span>'
        '<span class="glow-pill">Interactive 3D Analytics</span>'
        '<span class="glow-pill">3-Pillar Video Academy</span>'
        '<h1>Lean Manufacturing Readiness Assessment</h1>'
        '<p>Evaluate your shop floor across the three core Lean pillars—<b>5S &amp; Workplace Organization</b>, '
        '<b>Process Discipline</b>, and <b>People &amp; Continuous Improvement</b>—with interactive 3D visualizations, '
        'guided video lessons, and instant PDF/CSV reports.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    c1.markdown(
        '<div class="card-3d" style="border-top: 3px solid #00E5FF;">'
        '<h4>🎬 1. Learn the 3 Pillars</h4>'
        '<p>New to 5S, 7 Wastes, Standardized Work, or Kaizen? Watch short explainer videos before or during the assessment.</p>'
        '</div>',
        unsafe_allow_html=True,
    )
    c2.markdown(
        '<div class="card-3d" style="border-top: 3px solid #A855F7;">'
        '<h4>📋 2. Rate 15 Indicators</h4>'
        '<p>Score 5 shop-floor indicators per pillar (1–5) alongside optional KPIs (never estimated if marked Not Available).</p>'
        '</div>',
        unsafe_allow_html=True,
    )
    c3.markdown(
        '<div class="card-3d" style="border-top: 3px solid #06D6A0;">'
        '<h4>🧊 3. Explore in 3D &amp; Export</h4>'
        '<p>Spin your 3D Fuzzy Readiness Surface, inspect rule firings, get a 3-horizon roadmap, and download PDF/CSV reports.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    st.markdown("")
    st.subheader("The 3 Lean Pillars You Will Be Assessed On")
    pcols = st.columns(3)
    for col, guide in zip(pcols, lv.PILLAR_GUIDES):
        with col:
            st.markdown(
                f'<div class="pillar-3d">'
                f'<div class="pillar-bar" style="background:{guide.gradient};"></div>'
                f'<span class="pillar-badge" style="background:{guide.accent};">{guide.badge}</span>'
                f'<h4>{guide.short_title}</h4>'
                f'<p style="color:#CBD5E1;font-size:0.9rem;line-height:1.5;">{guide.summary}</p>'
                f'<p style="color:#94A3B8;font-size:0.83rem;margin-top:8px;"><b>Why it matters:</b> {guide.why_it_matters}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
            if st.button(f"🎬 Watch {guide.short_title} Videos", key=f"home_vid_{guide.key}", width="stretch"):
                st.session_state["page"] = PAGES[1]
                st.rerun()

    st.markdown("")
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Project information")
        st.markdown(
            "**Course:** IM244AI – Operations Management Laboratory (PBL)  \n"
            "**Department:** Industrial Engineering & Management  \n"
            "**Institution:** RV College of Engineering, Bengaluru  \n"
            "**Academic year:** 2026–27"
        )
        st.info(
            "Fuzzy inputs come only from the 15 questionnaire indicators. Operational KPIs tailor recommendations without "
            "entering the fuzzy math. Categories (0–39 Low, 40–69 Moderate, 70–100 High) are project-defined thresholds."
        )
    with right:
        st.subheader("⚡ Try it instantly in 3D")
        st.caption("Load an illustrative scenario to unlock the 3D Readiness Surface and Dashboard immediately.")
        name = st.selectbox("Illustrative scenario", list(sa.SCENARIOS))
        if st.button("🚀 Load illustrative sample", width="stretch"):
            load_sample(name)
            st.success("Sample loaded! Open Readiness Dashboard (page 7).")
            st.rerun()

    st.subheader("Methodology & 3D Preview")
    t1, t2, t3, t4 = st.tabs(["🧊 3D Fuzzy Surface", "Fuzzy workflow", "Assessment framework", "System architecture"])
    with t1:
        st.plotly_chart(viz.p_3d_fuzzy_surface(), width="stretch")
    with t2:
        st.pyplot(viz.diagram_workflow())
    with t3:
        st.pyplot(viz.diagram_framework())
    with t4:
        st.pyplot(viz.diagram_architecture())
    plt.close("all")


# ================================================================ 2. LEARN THE 3 PILLARS (VIDEOS)
def page_learn():
    st.markdown(
        '<div class="hero-3d">'
        '<span class="glow-pill">Video Learning Center</span>'
        '<span class="glow-pill">Beginner Friendly</span>'
        '<h1>Learn the 3 Lean Pillars Before You Rate</h1>'
        '<p>Not sure what <b>5S</b>, <b>Process Discipline</b>, or <b>People &amp; Continuous Improvement</b> look like on a factory floor? '
        'Watch the short video lessons below—or upload your own plant training videos—so every questionnaire rating is accurate.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    tabs = st.tabs([f"{g.short_title} ({g.badge})" for g in lv.PILLAR_GUIDES] + ["📤 Upload / Your Videos"])
    for tab, guide in zip(tabs[:3], lv.PILLAR_GUIDES):
        with tab:
            st.markdown(
                f'<div class="pillar-3d">'
                f'<div class="pillar-bar" style="background:{guide.gradient};"></div>'
                f'<span class="pillar-badge" style="background:{guide.accent};">{guide.badge}</span>'
                f'<h3>{guide.title}</h3>'
                f'<p style="color:#E2E8F0;font-size:0.98rem;">{guide.summary}</p>'
                f'<p style="color:#7DD3FC;font-size:0.9rem;margin-top:8px;"><b>Impact:</b> {guide.why_it_matters}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
            with st.expander("📋 What the 5 questionnaire items check in this pillar", expanded=True):
                for item in guide.checklist:
                    st.markdown(f"- {item}")
            render_pillar_videos(guide, compact=False)

    with tabs[3]:
        st.subheader("Upload or Manage Your Own Training Videos")
        st.caption(
            "Have shop-floor walkthroughs or training clips? Upload `.mp4`, `.webm`, or `.mov` videos below to watch them "
            "inside the corresponding pillar tab, or drop files directly into `assets/videos/<5s|process|people>/`."
        )
        pillar_choice = st.selectbox(
            "Assign uploaded video to pillar",
            options=[g.key for g in lv.PILLAR_GUIDES] + ["general"],
            format_func=lambda k: next((g.title for g in lv.PILLAR_GUIDES if g.key == k), "General Lean Training"),
        )
        up = st.file_uploader("Choose a video file", type=["mp4", "webm", "mov", "m4v"])
        save_disk = st.checkbox("Save video into assets/videos/ so it stays after refresh", value=True)
        if up is not None:
            data = up.getvalue()
            if st.button("➕ Add video to Learning Center"):
                if save_disk:
                    target_dir = VIDEOS_DIR if pillar_choice == "general" else os.path.join(VIDEOS_DIR, pillar_choice)
                    os.makedirs(target_dir, exist_ok=True)
                    with open(os.path.join(target_dir, up.name), "wb") as f:
                        f.write(data)
                    st.success(f"Saved `{up.name}` to `assets/videos/{'' if pillar_choice == 'general' else pillar_choice + '/'}`!")
                else:
                    st.session_state["session_videos"].append((pillar_choice, up.name, data))
                    st.success(f"Added `{up.name}` for this session!")
                st.rerun()

        custom_files = lv.all_custom_videos(BASE)
        session_general = [item for item in st.session_state["session_videos"] if item[0] == "general"]
        if custom_files or session_general:
            st.markdown("#### General Videos")
            for p in custom_files:
                st.caption(f"Local video: `{os.path.basename(p)}`")
                st.video(p)
            for _, fname, data in session_general:
                st.caption(f"Uploaded video: `{fname}`")
                st.video(data)
        else:
            st.info("No custom general videos uploaded yet. Pillar-specific uploads appear automatically in their respective pillar tab.")


# ================================================================ 3. COMPANY PROFILE
def page_profile():
    st.header("🏢 Company Profile")
    sample_banner()
    c1, c2 = st.columns(2)
    c1.text_input("Company name *", key="c_name", placeholder="e.g. Sri Lakshmi Precision Components Pvt Ltd")
    c2.selectbox("Industry / manufacturing sector", INDUSTRIES, key="c_industry")
    c1.selectbox("Company size", SIZES, key="c_size")
    c2.text_input("Location", key="c_location", placeholder="City, State")
    c1.number_input("Number of employees (headcount) *", min_value=0, max_value=200000, step=1, key="c_employees")
    c2.number_input("Number of production shifts per day *", min_value=1, max_value=4, step=1, key="c_shifts")
    st.text_area("Products manufactured", key="c_products", placeholder="Main product families")
    st.text_area("Manufacturing processes", key="c_processes", placeholder="e.g. CNC machining, welding, assembly, painting")
    errs = [e for e in validate(build_company()) if "Company name" in e or "employees" in e or "shifts" in e]
    for e in errs:
        st.error(e)
    if not errs:
        st.success("Profile looks valid. Continue to Manufacturing Data.")


# ================================================================ 4. MANUFACTURING DATA
def page_manufacturing():
    st.header("⚙️ Manufacturing Data")
    sample_banner()
    st.subheader("Production information")
    st.selectbox(
        "Production system", PRODUCTION_SYSTEMS, key="p_system",
        help="Job: one-off/custom items. Batch: groups of identical items. Mass: high-volume repetitive. Continuous: non-stop flow process.",
    )
    st.caption("All operational figures below are optional. Tick *Not Available* if unknown; missing data is never estimated.")
    cols = st.columns(2)
    for n, (key, label, unit, lo, hi) in enumerate(KPI_FIELDS):
        with cols[n % 2]:
            na = st.checkbox(f"{label}: Not Available", key=f"k_{key}_na")
            kw = dict(min_value=lo, step=0.5 if key != "volume" else 10.0, key=f"k_{key}", disabled=na, help=f"Unit: {unit}")
            if hi is not None:
                kw["max_value"] = hi
            st.number_input(f"{label} ({unit})", **kw)
    st.subheader("Existing Lean practices (self-declared)")
    cols = st.columns(3)
    for n, (pk, label) in enumerate(PRACTICE_KEYS.items()):
        with cols[n % 3]:
            st.selectbox(label, ["Yes", "No", NA], key=f"pr_{pk}")
    errs = [e for e in validate(build_company()) if "Company name" not in e and "employees" not in e and "shifts" not in e]
    for e in errs:
        st.error(e)
    st.info("These answers are cross-checked against your questionnaire ratings and used to tailor recommendations.")


# ================================================================ 5. QUESTIONNAIRE
def page_questionnaire():
    st.header("📋 Lean Assessment Questionnaire")
    sample_banner()
    st.markdown(
        "Rate each indicator from **1 (Very Poor)** to **5 (Excellent)** based on what you actually observe on the shop floor. "
        "Unsure what a pillar covers? Open the **Watch video & guide** panel inside each tab."
    )
    tabs = st.tabs([f"{chr(65 + d)}. {DIMENSIONS[d]}" for d in range(3)])
    for d, tab in enumerate(tabs):
        guide = lv.PILLAR_GUIDES[d]
        with tab:
            st.markdown(
                f'<div class="pillar-3d">'
                f'<div class="pillar-bar" style="background:{guide.gradient};"></div>'
                f'<span class="pillar-badge" style="background:{guide.accent};">{guide.badge}</span>'
                f'<h4>{guide.title}</h4>'
                f'<p style="color:#CBD5E1;font-size:0.9rem;">{guide.summary}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
            with st.expander(f"🎬 Don't know {guide.short_title}? Watch explainer video & examples"):
                render_pillar_videos(guide, compact=True)
                st.caption("Want more videos or to upload your own? Visit page 2: Learn the 3 Pillars (Videos).")

            for ind in indicators_of(d):
                st.markdown(f"**{ind.iid} — {ind.name}**")
                st.caption(ind.question + "  \n*What to look for:* " + ind.explanation)
                st.radio(
                    ind.name, [1, 2, 3, 4, 5], key=f"q_{ind.iid}", horizontal=True, index=None,
                    format_func=lambda v: f"{v} - {SCALE[v]}", label_visibility="collapsed",
                )
                st.divider()

    done = sum(1 for v in answered().values() if v is not None)
    if done == 15:
        st.success("All 15 indicators answered! Open Fuzzy Logic & 3D Surface or Readiness Dashboard.")
    else:
        st.warning(f"{15 - done} indicator(s) still unanswered.")


# ================================================================ 6. FUZZY ANALYSIS & 3D SURFACE
def page_fuzzy():
    st.header("🧠 Fuzzy Logic Analysis & 3D Inference Surface")
    sample_banner()
    st.markdown("**Mamdani inference:** fuzzification → 27 IF-THEN rules (AND = min) → clipping → max aggregation → centroid defuzzification.")
    c1, c2 = st.columns(2)
    c1.plotly_chart(viz.p_mfs("input"), width="stretch")
    c2.plotly_chart(viz.p_mfs("output"), width="stretch")
    st.caption(
        "Input terms: Low trapezoid " + str(IN_PARAMS["Low"][1]) + ", Medium triangle " + str(IN_PARAMS["Medium"][1]) +
        ", High trapezoid " + str(IN_PARAMS["High"][1]) + ". Output terms: " +
        "; ".join(f"{k} {v[1]}" for k, v in OUT_PARAMS.items()) + "."
    )

    b = get_bundle()[0]
    st.subheader("🧊 Interactive 3D Fuzzy Inference Surface")
    st.plotly_chart(viz.p_3d_fuzzy_surface(b["scores"] if b else None), width="stretch")

    with st.expander("Rule base: all 27 rules and how they were generated"):
        st.markdown("Low, Medium, High = ordinal levels 0, 1, 2. Total 0–2 → Low readiness; 3–4 → Moderate; 5–6 → High.")
        st.dataframe(
            pd.DataFrame([
                {
                    "Rule": f"R{r.rid}", "5S": r.antecedent[0], "Process": r.antecedent[1],
                    "People": r.antecedent[2], "Level total": sum(r.levels), "Readiness": r.consequent,
                }
                for r in RULES
            ]),
            width="stretch", hide_index=True,
        )

    st.subheader("Example IF-THEN rule visualisation")
    st.pyplot(viz.diagram_rule_example(b["fuzzy"] if b else None))
    if not b:
        st.caption("Illustrative example (sample inputs 6.5 / 4.0 / 7.5). Complete your inputs to see your company's rule activation.")
        plt.close("all")
        return

    res = b["fuzzy"]
    st.subheader("Your company: fuzzification, rule activation and defuzzification")
    mrows = [
        {"Dimension": DIMENSIONS[i], "Score (0-10)": round(res.inputs[i], 2), **{t: round(res.memberships[n][t], 3) for t in ("Low", "Medium", "High")}}
        for i, n in enumerate(["5S", "Process", "People"])
    ]
    st.dataframe(pd.DataFrame(mrows), width="stretch", hide_index=True)
    st.dataframe(
        pd.DataFrame([{"Rule": f"R{r.rid}", "Statement": r.text, "Firing strength": round(a, 3)} for r, a in res.fired]),
        width="stretch", hide_index=True,
    )
    st.pyplot(viz.fig_output_mfs(res))
    for line in b["interpretation"]:
        st.markdown(f"- {line}")
    plt.close("all")


# ================================================================ 7. DASHBOARD
def page_dashboard():
    st.header("📊 3D Readiness Dashboard")
    sample_banner()
    b = require_bundle()
    if b is None:
        return
    res = b["fuzzy"]
    scores = b["scores"]
    sdf = sa.run_all()

    k1, k2, k3 = st.columns([1.35, 1, 1])
    k1.markdown(
        f'<div class="score-orb" style="background:{cat_gradient(res.category)}">'
        f'<div class="num">{res.score:.1f}</div>'
        f'<div class="sub">Fuzzy Readiness Score (out of 100)</div>'
        f'<div class="cat">{res.category}</div></div>',
        unsafe_allow_html=True,
    )
    with k2:
        st.metric("Equal-weight baseline", f"{b['baseline']:.1f}", f"{res.score - b['baseline']:+.1f} fuzzy vs baseline")
    with k3:
        weakest = DIMENSIONS[scores.index(min(scores))]
        st.metric("Weakest Lean pillar", weakest.split(" & ")[0], f"{min(scores):.2f} / 10", delta_color="off")

    st.caption(
        f"{b['company'].profile.name} • assessed {b['date']}" + (" • ILLUSTRATIVE SAMPLE DATA" if b["is_sample"] else "") +
        " • Categories: 0–39 Low, 40–69 Moderate, 70–100 High (project-defined)."
    )

    st.subheader("🧊 Interactive 3D Lean Analytics")
    d3_1, d3_2 = st.columns(2)
    d3_1.plotly_chart(viz.p_3d_fuzzy_surface(scores), width="stretch")
    d3_2.plotly_chart(viz.p_3d_pillar_space(scores, sdf), width="stretch")

    c1, c2 = st.columns(2)
    c1.plotly_chart(viz.p_gauge(res.score), width="stretch")
    c2.plotly_chart(viz.p_radar(scores), width="stretch")

    c3, c4 = st.columns(2)
    c3.plotly_chart(viz.p_bar(scores), width="stretch")
    c4.plotly_chart(viz.p_heatmap(b["responses"]), width="stretch")

    st.subheader("Baseline vs fuzzy scoring")
    cmp_df = pd.DataFrame([{
        "Company": b["company"].profile.name, "Fuzzy score (0-100)": round(res.score, 1),
        "Fuzzy category": res.category, "Baseline (0-100)": round(b["baseline"], 1),
    }])
    st.plotly_chart(viz.p_comparison(cmp_df), width="stretch")
    st.caption(
        "The fuzzy score is non-linear and compensatory between dimensions; the baseline is the plain mean × 10. "
        "Centroid defuzzification spans roughly 14–86 for this membership design."
    )

    st.subheader("Sensitivity analysis")
    st.plotly_chart(viz.p_sensitivity(scores), width="stretch")

    st.subheader("Improvement priority")
    if b["recs"]["priorities"]:
        st.plotly_chart(viz.p_priority(b["recs"]["priorities"]), width="stretch")
    else:
        st.success("No indicator is rated 3 or lower.")

    st.subheader("Comparison with illustrative scenarios")
    cur = pd.DataFrame([{
        "Scenario": "YOUR COMPANY" + (" (sample)" if b["is_sample"] else ""),
        "Fuzzy score (0-100)": round(res.score, 1), "Fuzzy category": res.category, "Baseline (0-100)": round(b["baseline"], 1),
    }])
    allc = pd.concat([cur, sdf[["Scenario", "Fuzzy score (0-100)", "Fuzzy category", "Baseline (0-100)"]]], ignore_index=True)
    st.plotly_chart(viz.p_comparison(allc), width="stretch")
    st.caption("Scenario bars are illustrative sample data, not real companies.")

    if st.button("💾 Save this assessment to history"):
        row = rg.assessment_row(b)
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        df = pd.DataFrame([row])
        if os.path.exists(HISTORY):
            old = pd.read_csv(HISTORY)
            df = pd.concat([old, df], ignore_index=True)
        df.to_csv(HISTORY, index=False)
        st.success("Saved! Open Assessment History & Reports (page 9) to compare and export.")


# ================================================================ 8. RECOMMENDATIONS
def page_recs():
    st.header("🚀 Improvement Recommendations & Roadmap")
    sample_banner()
    b = require_bundle()
    if b is None:
        return
    recs = b["recs"]
    scores = b["scores"]
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Strengths")
        strong_dims = [DIMENSIONS[i] for i in range(3) if scores[i] >= 7]
        for d in strong_dims:
            st.markdown(f"- **{d}** scores {scores[DIMENSIONS.index(d)]:.1f}/10")
        for i in b["strengths"]:
            st.markdown(f"- {i.name}: {SCALE[b['responses'][i.iid]]} ({b['responses'][i.iid]}/5)")
        if not strong_dims and not b["strengths"]:
            st.write("No indicator was rated Good or Excellent.")
        for n in recs["strength_notes"]:
            st.caption(n)
    with c2:
        st.subheader("Weaknesses")
        weak_dims = [DIMENSIONS[i] for i in range(3) if scores[i] < 4]
        for d in weak_dims:
            st.markdown(f"- **{d}** scores only {scores[DIMENSIONS.index(d)]:.1f}/10")
        for i in b["weaknesses"]:
            st.markdown(f"- {i.name}: {SCALE[b['responses'][i.iid]]} ({b['responses'][i.iid]}/5)")
        if not weak_dims and not b["weaknesses"]:
            st.write("No indicator was rated Poor or Very Poor.")
    for n in b["consistency"]:
        st.warning("Self-assessment reliability note: " + n)
    if recs["context_notes"] or recs["kpi_notes"]:
        st.subheader("Company-specific context")
        for n in recs["context_notes"] + recs["kpi_notes"]:
            st.markdown(f"- {n}")

    st.subheader("Prioritised improvement areas")
    if recs["priorities"]:
        st.dataframe(
            pd.DataFrame([
                {"Rank": p["rank"], "Indicator": f"{p['id']} {p['indicator']}", "Dimension": p["dimension"],
                 "Rating": p["rating"], "Urgency": p["urgency"]}
                for p in recs["priorities"]
            ]),
            width="stretch", hide_index=True,
        )
        st.caption("Ranked by gap to 'Excellent'; ties broken by the fuzzy score change if that dimension alone reached 8/10.")
    else:
        st.success("No indicator is rated 3 or lower. Focus on sustaining performance.")

    st.subheader("Improvement roadmap")
    cols = st.columns(3)
    for col, h in zip(cols, HORIZONS):
        with col:
            st.markdown(f"**{h}**")
            if not recs["roadmap"][h]:
                st.caption("No actions required at this horizon.")
            for item in recs["roadmap"][h]:
                st.markdown(f"- {item}")
    st.caption("Recommendations are practical starting points derived from your ratings. Need a refresher on any pillar? Check page 2 (Learn the 3 Pillars).")


# ================================================================ 9. HISTORY & REPORTS
def page_reports():
    st.header("📄 Assessment History and Reports")
    sample_banner()
    b, _ = get_bundle()
    st.subheader("Downloads for the current assessment")
    if b is None:
        st.info("Complete the inputs to enable report downloads.")
    else:
        sdf = sa.run_all()
        c1, c2, c3 = st.columns(3)
        stem = (b["company"].profile.name or "assessment").replace(" ", "_")[:40]
        c1.download_button("PDF assessment report", rg.build_pdf(b, sdf), f"{stem}_lean_readiness.pdf", "application/pdf", width="stretch")
        c2.download_button("CSV: assessment data", rg.build_assessment_csv(b), f"{stem}_assessment.csv", "text/csv", width="stretch")
        c3.download_button("CSV: dimension results", rg.build_dimension_csv(b), f"{stem}_dimensions.csv", "text/csv", width="stretch")
        c4, c5, c6 = st.columns(3)
        c4.download_button("CSV: fuzzy analysis", rg.build_fuzzy_csv(b), f"{stem}_fuzzy.csv", "text/csv", width="stretch")
        c5.download_button("CSV: recommendations", rg.build_recommendations_csv(b), f"{stem}_recommendations.csv", "text/csv", width="stretch")
        c6.download_button("CSV: scenario comparison", rg.build_comparison_csv(sdf), "scenario_comparison.csv", "text/csv", width="stretch")

    st.subheader("Saved assessments")
    if os.path.exists(HISTORY):
        h = pd.read_csv(HISTORY)
        st.dataframe(
            h[["date", "company", "industry", "sample_data", "score_5s", "score_process", "score_people",
               "fuzzy_score", "fuzzy_category", "baseline_score"]],
            width="stretch", hide_index=True,
        )
        if len(h) >= 1:
            cdf = h.rename(columns={
                "company": "Company", "fuzzy_score": "Fuzzy score (0-100)",
                "fuzzy_category": "Fuzzy category", "baseline_score": "Baseline (0-100)",
            })
            st.plotly_chart(viz.p_comparison(cdf[["Company", "Fuzzy score (0-100)", "Fuzzy category", "Baseline (0-100)"]]), width="stretch")
        c1, c2 = st.columns(2)
        c1.download_button("Download history CSV", h.to_csv(index=False), "assessment_history.csv", "text/csv")
        if c2.button("Clear saved history"):
            os.remove(HISTORY)
            st.rerun()
    else:
        st.caption("No saved assessments yet. Use *Save this assessment to history* on the Readiness Dashboard.")

    st.subheader("Scenario testing (illustrative sample data)")
    sdf = sa.run_all()
    st.dataframe(sdf, width="stretch", hide_index=True)
    st.plotly_chart(viz.p_comparison(sdf), width="stretch")
    for line in sa.explain_differences(sdf):
        st.markdown(f"- {line}")

    st.subheader("Logical model validation")
    st.dataframe(sa.validate_model(), width="stretch", hide_index=True)
    st.caption("These are logical consistency checks only. No empirical validation or accuracy is claimed because no real-world reference data is available.")


{
    PAGES[0]: page_home,
    PAGES[1]: page_learn,
    PAGES[2]: page_profile,
    PAGES[3]: page_manufacturing,
    PAGES[4]: page_questionnaire,
    PAGES[5]: page_fuzzy,
    PAGES[6]: page_dashboard,
    PAGES[7]: page_recs,
    PAGES[8]: page_reports,
}[page]()
