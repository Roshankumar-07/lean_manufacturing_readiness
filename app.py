"""
app.py - Streamlit dashboard: Lean Manufacturing Readiness Assessment using Fuzzy Logic.
Run with:  streamlit run app.py
"""
from __future__ import annotations

import os

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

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
PAGES = ["1. Home / Project Overview", "2. Company Profile", "3. Manufacturing Data", "4. Lean Assessment Questionnaire",
         "5. Fuzzy Logic Analysis", "6. Readiness Dashboard", "7. Improvement Recommendations", "8. Assessment History and Reports"]
NA = "Not Available"
KPI_FIELDS = [("volume", "Production volume", "units per month", 0.0, None), ("lead", "Production lead time", "days (order to dispatch)", 0.0, None),
              ("down", "Average downtime", "% of scheduled production time (0-100)", 0.0, 100.0),
              ("defect", "Rejection / defect rate", "% of output rejected or reworked (0-100)", 0.0, 100.0),
              ("wip", "Inventory / work-in-progress", "days of supply (WIP + stock)", 0.0, None)]

st.set_page_config(page_title="Lean Readiness Assessment", page_icon="🏭", layout="wide")

CSS = """
<style>
html, body, [class*="css"] { font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; }
.block-container { padding-top: 1.4rem; max-width: 1250px; }
.hero { background: linear-gradient(120deg,#12355B 0%,#1B6A8E 60%,#1B998B 100%); color:#fff; padding:28px 32px; border-radius:14px; margin-bottom:18px; }
.hero h1 { color:#fff; margin:0 0 6px 0; font-size:2rem; } .hero p { margin:0; opacity:.92; font-size:1.02rem; }
.hero-img { border-radius:14px; margin-bottom:18px; }
.card { background:#F4F7FA; border:1px solid #D5DEE8; border-radius:12px; padding:16px 18px; height:100%; }
.card h4 { margin:0 0 6px 0; color:#12355B; }
.score-box { text-align:center; border-radius:14px; padding:18px 10px; color:#fff; }
.score-box .num { font-size:3.2rem; font-weight:800; line-height:1.05; } .score-box .cat { font-size:1.15rem; font-weight:600; }
.pill { display:inline-block; padding:3px 11px; border-radius:20px; font-size:.82rem; font-weight:600; color:#fff; margin-right:6px; }
.sample-banner { background:#FFF3CD; border:1px solid #F0C36D; color:#6b4e00; padding:10px 14px; border-radius:10px; margin-bottom:12px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------- session state
DEFAULTS = {"c_name": "", "c_industry": INDUSTRIES[0], "c_size": SIZES[1], "c_location": "", "c_products": "", "c_processes": "",
            "c_employees": 50, "c_shifts": 1, "p_system": PRODUCTION_SYSTEMS[1], "is_sample": False, "saved_last": None}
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
# keep widget state alive when a page (and its widgets) is not rendered
for k in list(st.session_state.keys()):
    if k.split("_")[0] in ("c", "p", "k", "pr", "q") and not k.startswith("page"):
        st.session_state[k] = st.session_state[k]


def build_company() -> CompanyData:
    s = st.session_state
    prof = CompanyProfile(s["c_name"], s["c_industry"], s["c_size"], s["c_location"], s["c_products"], s["c_processes"],
                          int(s["c_employees"]), int(s["c_shifts"]))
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
        st.markdown('<div class="sample-banner"><b>Illustrative sample data.</b> The values currently loaded are demonstration inputs, '
                    'not a real company. Results are labelled accordingly.</div>', unsafe_allow_html=True)
        if st.button("Treat the entries as my own data (clear sample label)"):
            st.session_state["is_sample"] = False; st.rerun()


def require_bundle():
    b, problems = get_bundle()
    if b is None:
        st.warning("Complete the inputs to see this page.")
        for p in problems:
            st.markdown(f"- {p}")
        st.info("Use pages 2-4 to enter your data, or load an illustrative sample on the Home page.")
        return None
    return b


def load_sample(name: str):
    resp = sa.SCENARIOS[name]
    s = st.session_state
    s.update({"c_name": f"Illustrative Sample - {name}", "c_industry": INDUSTRIES[1], "c_size": SIZES[2], "c_location": "Bengaluru (sample)",
              "c_products": "Sample machined components", "c_processes": "Machining, assembly, inspection", "c_employees": 120, "c_shifts": 2,
              "p_system": PRODUCTION_SYSTEMS[1], "is_sample": True})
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
        s[f"k_{key}"] = 0.0; s[f"k_{key}_na"] = True
    for pk in PRACTICE_KEYS:
        s[f"pr_{pk}"] = NA
    for ind in INDICATORS:
        s[f"q_{ind.iid}"] = None


def cat_color(c):
    return viz.CAT_COLOR[c]


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🏭 Lean Readiness")
    st.caption("IM244AI - Operations Management Laboratory\nDept. of Industrial Engineering & Management, RVCE")
    st.radio("Navigate", PAGES, key="page", label_visibility="collapsed")
    done = sum(1 for v in answered().values() if v is not None)
    st.progress(done / 15, text=f"Questionnaire: {done}/15 answered")
    st.caption("Company name: " + (st.session_state["c_name"] or "not entered"))
    if st.session_state["is_sample"]:
        st.caption("Mode: illustrative sample data")
    if st.button("Start a new blank assessment", width="stretch"):
        reset_all(); st.rerun()

page = st.session_state["page"]


# ================================================================ 1. HOME
def page_home():
    hero = next((os.path.join(BASE, "assets", "images", f) for f in ("hero.jpg", "hero.jpeg", "hero.png")
                 if os.path.exists(os.path.join(BASE, "assets", "images", f))), None)
    if hero:
        st.image(hero, width="stretch")
    st.markdown('<div class="hero"><h1>Lean Manufacturing Readiness Assessment</h1>'
                '<p>A Mamdani fuzzy-logic decision-support tool that evaluates a manufacturing company\'s Lean readiness across '
                '5S, Process Discipline and People &amp; Continuous Improvement.</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="card"><h4>1. Enter company data</h4>Company profile, production information and existing Lean practices. '
                'Optional KPIs can be marked <i>Not Available</i> and are never estimated.</div>', unsafe_allow_html=True)
    c2.markdown('<div class="card"><h4>2. Rate 15 indicators</h4>Five indicators in each of three dimensions on a 1-5 scale, with a short '
                'explanation for every question.</div>', unsafe_allow_html=True)
    c3.markdown('<div class="card"><h4>3. Get your assessment</h4>Fuzzy readiness score (0-100), dimension analysis, strengths and weaknesses, '
                'prioritized roadmap, PDF and CSV exports.</div>', unsafe_allow_html=True)
    st.markdown("")
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Project information")
        st.markdown("**Course:** IM244AI - Operations Management Laboratory (PBL)  \n**Department:** Industrial Engineering & Management  \n"
                    "**Institution:** RV College of Engineering, Bengaluru  \n**Academic year:** 2026-27")
        st.markdown("The three fuzzy inputs are computed only from the 15 questionnaire indicators. Operational KPIs are supporting evidence "
                    "used to customise recommendations; they do not enter the fuzzy calculation. Readiness categories (0-39 Low, 40-69 Moderate, "
                    "70-100 High) are proposed project-defined thresholds, and the model has not been validated against real-world data.")
    with right:
        st.subheader("Try it quickly")
        st.caption("Load an illustrative sample (clearly labelled as demonstration data) to explore every page.")
        name = st.selectbox("Illustrative scenario", list(sa.SCENARIOS))
        if st.button("Load illustrative sample", width="stretch"):
            load_sample(name); st.success("Sample loaded. Open the Dashboard (page 6)."); st.rerun()
    st.subheader("Methodology at a glance")
    t1, t2, t3 = st.tabs(["Fuzzy workflow", "Assessment framework", "System architecture"])
    with t1:
        st.pyplot(viz.diagram_workflow())
    with t2:
        st.pyplot(viz.diagram_framework())
    with t3:
        st.pyplot(viz.diagram_architecture())
    plt.close("all")


# ================================================================ 2. COMPANY PROFILE
def page_profile():
    st.header("Company Profile")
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


# ================================================================ 3. MANUFACTURING DATA
def page_manufacturing():
    st.header("Manufacturing Data")
    sample_banner()
    st.subheader("Production information")
    st.selectbox("Production system", PRODUCTION_SYSTEMS, key="p_system",
                 help="Job: one-off/custom items. Batch: groups of identical items. Mass: high-volume repetitive. Continuous: non-stop flow process.")
    st.caption("All operational figures below are optional. Tick *Not Available* if the figure is unknown; the application never estimates missing data.")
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
    st.info("These answers are cross-checked against your questionnaire ratings and used to tailor recommendations. They are not fuzzy inputs.")


# ================================================================ 4. QUESTIONNAIRE
def page_questionnaire():
    st.header("Lean Assessment Questionnaire")
    sample_banner()
    st.markdown("Rate each indicator from **1 (Very Poor)** to **5 (Excellent)** based on what you actually observe on the shop floor. "
                "All 15 indicators are required.")
    tabs = st.tabs([f"{chr(65 + d)}. {DIMENSIONS[d]}" for d in range(3)])
    for d, tab in enumerate(tabs):
        with tab:
            for ind in indicators_of(d):
                st.markdown(f"**{ind.iid} - {ind.name}**")
                st.caption(ind.question + "  \n*What to look for:* " + ind.explanation)
                st.radio(ind.name, [1, 2, 3, 4, 5], key=f"q_{ind.iid}", horizontal=True, index=None,
                         format_func=lambda v: f"{v} - {SCALE[v]}", label_visibility="collapsed")
                st.divider()
    done = sum(1 for v in answered().values() if v is not None)
    if done == 15:
        st.success("All 15 indicators answered. Open the Fuzzy Logic Analysis or Dashboard page.")
    else:
        st.warning(f"{15 - done} indicator(s) still unanswered.")


# ================================================================ 5. FUZZY ANALYSIS
def page_fuzzy():
    st.header("Fuzzy Logic Analysis")
    sample_banner()
    st.markdown("**Mamdani inference:** fuzzification -> 27 IF-THEN rules (AND = min) -> clipping (implication) -> max aggregation -> centroid defuzzification.")
    c1, c2 = st.columns(2)
    c1.plotly_chart(viz.p_mfs("input"), width="stretch")
    c2.plotly_chart(viz.p_mfs("output"), width="stretch")
    st.caption("Input terms: Low trapezoid " + str(IN_PARAMS["Low"][1]) + ", Medium triangle " + str(IN_PARAMS["Medium"][1]) + ", High trapezoid " +
               str(IN_PARAMS["High"][1]) + ". Output terms: " + "; ".join(f"{k} {v[1]}" for k, v in OUT_PARAMS.items()) + ".")
    with st.expander("Rule base: all 27 rules and how they were generated"):
        st.markdown("Low, Medium, High = ordinal levels 0, 1, 2. Total 0-2 -> Low readiness; 3-4 -> Moderate; 5-6 -> High. All rules have weight 1.")
        st.dataframe(pd.DataFrame([{"Rule": f"R{r.rid}", "5S": r.antecedent[0], "Process": r.antecedent[1], "People": r.antecedent[2],
                                    "Level total": sum(r.levels), "Readiness": r.consequent} for r in RULES]), width="stretch", hide_index=True)
    st.subheader("Example IF-THEN rule visualisation")
    b = get_bundle()[0]
    st.pyplot(viz.diagram_rule_example(b["fuzzy"] if b else None))
    if not b:
        st.caption("Illustrative example (sample inputs 6.5 / 4.0 / 7.5). Complete your inputs to see your own company's rule activation.")
        plt.close("all"); return
    res = b["fuzzy"]
    st.subheader("Your company: fuzzification, rule activation and defuzzification")
    mrows = [{"Dimension": DIMENSIONS[i], "Score (0-10)": round(res.inputs[i], 2),
              **{t: round(res.memberships[n][t], 3) for t in ("Low", "Medium", "High")}} for i, n in enumerate(["5S", "Process", "People"])]
    st.dataframe(pd.DataFrame(mrows), width="stretch", hide_index=True)
    st.dataframe(pd.DataFrame([{"Rule": f"R{r.rid}", "Statement": r.text, "Firing strength": round(a, 3)} for r, a in res.fired]),
                 width="stretch", hide_index=True)
    st.pyplot(viz.fig_output_mfs(res))
    for line in b["interpretation"]:
        st.markdown(f"- {line}")
    plt.close("all")


# ================================================================ 6. DASHBOARD
def page_dashboard():
    st.header("Readiness Dashboard")
    sample_banner()
    b = require_bundle()
    if b is None:
        return
    res = b["fuzzy"]; scores = b["scores"]
    k1, k2, k3 = st.columns([1.3, 1, 1])
    k1.markdown(f'<div class="score-box" style="background:{cat_color(res.category)}"><div class="num">{res.score:.1f}</div>'
                f'<div>out of 100</div><div class="cat">{res.category}</div></div>', unsafe_allow_html=True)
    k2.metric("Equal-weight baseline", f"{b['baseline']:.1f}", f"{res.score - b['baseline']:+.1f} fuzzy vs baseline")
    weakest = DIMENSIONS[scores.index(min(scores))]
    k3.metric("Weakest dimension", weakest.split(" & ")[0], f"{min(scores):.2f} / 10", delta_color="off")
    st.caption(f"{b['company'].profile.name} - assessed {b['date']}" + (" - ILLUSTRATIVE SAMPLE DATA" if b["is_sample"] else "")
               + ". Categories: 0-39 Low, 40-69 Moderate, 70-100 High (project-defined).")
    c1, c2 = st.columns(2)
    c1.plotly_chart(viz.p_gauge(res.score), width="stretch")
    c2.plotly_chart(viz.p_radar(scores), width="stretch")
    c3, c4 = st.columns(2)
    c3.plotly_chart(viz.p_bar(scores), width="stretch")
    c4.plotly_chart(viz.p_heatmap(b["responses"]), width="stretch")
    st.subheader("Baseline vs fuzzy scoring")
    cmp_df = pd.DataFrame([{"Company": b["company"].profile.name, "Fuzzy score (0-100)": round(res.score, 1), "Fuzzy category": res.category,
                            "Baseline (0-100)": round(b["baseline"], 1)}])
    st.plotly_chart(viz.p_comparison(cmp_df), width="stretch")
    st.caption("The fuzzy score is non-linear and compensatory between dimensions; the baseline is the plain mean of the three dimension scores x 10. "
               "Centroid defuzzification keeps fuzzy scores between about 14 and 86 for this membership design.")
    st.subheader("Sensitivity analysis")
    st.plotly_chart(viz.p_sensitivity(scores), width="stretch")
    st.subheader("Improvement priority")
    if b["recs"]["priorities"]:
        st.plotly_chart(viz.p_priority(b["recs"]["priorities"]), width="stretch")
    else:
        st.success("No indicator is rated 3 or lower.")
    st.subheader("Comparison with illustrative scenarios")
    sdf = sa.run_all()
    cur = pd.DataFrame([{"Scenario": "YOUR COMPANY" + (" (sample)" if b["is_sample"] else ""), "Fuzzy score (0-100)": round(res.score, 1),
                         "Fuzzy category": res.category, "Baseline (0-100)": round(b["baseline"], 1)}])
    allc = pd.concat([cur, sdf[["Scenario", "Fuzzy score (0-100)", "Fuzzy category", "Baseline (0-100)"]]], ignore_index=True)
    st.plotly_chart(viz.p_comparison(allc), width="stretch")
    st.caption("Scenario bars are illustrative sample data, not real companies.")
    if st.button("Save this assessment to history"):
        row = rg.assessment_row(b)
        os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
        df = pd.DataFrame([row])
        if os.path.exists(HISTORY):
            old = pd.read_csv(HISTORY)
            df = pd.concat([old, df], ignore_index=True)
        df.to_csv(HISTORY, index=False)
        st.success("Saved. See page 8 for history and comparison.")


# ================================================================ 7. RECOMMENDATIONS
def page_recs():
    st.header("Improvement Recommendations")
    sample_banner()
    b = require_bundle()
    if b is None:
        return
    recs = b["recs"]; scores = b["scores"]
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
        st.dataframe(pd.DataFrame([{"Rank": p["rank"], "Indicator": f"{p['id']} {p['indicator']}", "Dimension": p["dimension"],
                                    "Rating": p["rating"], "Urgency": p["urgency"]} for p in recs["priorities"]]), width="stretch", hide_index=True)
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
    st.caption("Recommendations are practical starting points derived from your ratings. They do not guarantee any particular improvement.")


# ================================================================ 8. HISTORY & REPORTS
def page_reports():
    st.header("Assessment History and Reports")
    sample_banner()
    b, problems = get_bundle()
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
        st.dataframe(h[["date", "company", "industry", "sample_data", "score_5s", "score_process", "score_people", "fuzzy_score",
                        "fuzzy_category", "baseline_score"]], width="stretch", hide_index=True)
        if len(h) >= 1:
            cdf = h.rename(columns={"company": "Company", "fuzzy_score": "Fuzzy score (0-100)", "fuzzy_category": "Fuzzy category",
                                    "baseline_score": "Baseline (0-100)"})
            st.plotly_chart(viz.p_comparison(cdf[["Company", "Fuzzy score (0-100)", "Fuzzy category", "Baseline (0-100)"]]), width="stretch")
        c1, c2 = st.columns(2)
        c1.download_button("Download history CSV", h.to_csv(index=False), "assessment_history.csv", "text/csv")
        if c2.button("Clear saved history"):
            os.remove(HISTORY); st.rerun()
    else:
        st.caption("No saved assessments yet. Use *Save this assessment to history* on the Dashboard page.")
    st.subheader("Scenario testing (illustrative sample data)")
    sdf = sa.run_all()
    st.dataframe(sdf, width="stretch", hide_index=True)
    st.plotly_chart(viz.p_comparison(sdf), width="stretch")
    for line in sa.explain_differences(sdf):
        st.markdown(f"- {line}")
    st.subheader("Logical model validation")
    st.dataframe(sa.validate_model(), width="stretch", hide_index=True)
    st.caption("These are logical consistency checks only. No empirical validation or accuracy is claimed because no real-world reference data is available.")


{PAGES[0]: page_home, PAGES[1]: page_profile, PAGES[2]: page_manufacturing, PAGES[3]: page_questionnaire, PAGES[4]: page_fuzzy,
 PAGES[5]: page_dashboard, PAGES[6]: page_recs, PAGES[7]: page_reports}[page]()
