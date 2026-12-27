"""report_generator.py - PDF (ReportLab) and CSV exports for one assessment bundle."""
from __future__ import annotations

import io

import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

import visualization as viz
from assessment import INDICATORS, SCALE
from company_data import PRACTICE_KEYS
from fuzzy_model import DIMENSIONS, IN_TERMS, classify
from recommendations import HORIZONS

PROJECT_TITLE = "Lean Manufacturing Readiness Assessment using Fuzzy Logic"
COURSE = "IM244AI - Operations Management Laboratory | Dept. of Industrial Engineering & Management | RV College of Engineering, Bengaluru | 2026-27"
NAVY, TEAL = colors.HexColor("#12355B"), colors.HexColor("#1B998B")
CAT_RGB = {"Low Readiness": colors.HexColor("#C8553D"), "Moderate Readiness": colors.HexColor("#E09A00"), "High Readiness": colors.HexColor("#2E8B57")}

_REPL = {"\u2013": "-", "\u2014": "-", "\u2192": "->", "\u2265": ">=", "\u2264": "<=", "\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u00d7": "x"}


def _c(text) -> str:
    s = str(text)
    for k, v in _REPL.items():
        s = s.replace(k, v)
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _plain(text) -> str:
    s = str(text)
    for k, v in _REPL.items():
        s = s.replace(k, v)
    return s.encode("latin-1", "replace").decode("latin-1")


def _styles():
    ss = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=ss["Title"], textColor=NAVY, fontSize=20, leading=24, spaceAfter=4),
        "sub": ParagraphStyle("s", parent=ss["Normal"], textColor=colors.grey, fontSize=8.5, alignment=TA_CENTER, leading=11),
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], textColor=NAVY, fontSize=14, spaceBefore=10, spaceAfter=5),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], textColor=TEAL, fontSize=11, spaceBefore=6, spaceAfter=3),
        "body": ParagraphStyle("b", parent=ss["Normal"], fontSize=9.2, leading=12.5),
        "small": ParagraphStyle("sm", parent=ss["Normal"], fontSize=8, leading=10.5, textColor=colors.HexColor("#444444")),
        "bullet": ParagraphStyle("bl", parent=ss["Normal"], fontSize=9.2, leading=12.5, leftIndent=12, bulletIndent=2),
        "cell": ParagraphStyle("c", parent=ss["Normal"], fontSize=8.3, leading=10.5),
    }


def _img(fig, width_cm):
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=160, bbox_inches="tight"); plt.close(fig); buf.seek(0)
    from reportlab.lib.utils import ImageReader
    ir = ImageReader(buf); w, h = ir.getSize()
    buf.seek(0)
    return Image(buf, width=width_cm * cm, height=width_cm * cm * h / w)


def _table(data, widths, header=True, zebra=True):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C4D0")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("FONTSIZE", (0, 0), (-1, -1), 8.3), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    if zebra:
        for i in range(1, len(data)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F2F6FA")))
    t.setStyle(TableStyle(st)); return t


def build_pdf(b: dict, comparison_df: pd.DataFrame | None = None) -> bytes:
    S = _styles(); buf = io.BytesIO()
    co = b["company"]; res = b["fuzzy"]; scores = b["scores"]; recs = b["recs"]
    name = co.profile.name if co is not None else "Illustrative sample"

    def footer(canvas, doc):
        canvas.saveState(); canvas.setFont("Helvetica", 7.5); canvas.setFillColor(colors.grey)
        canvas.drawString(1.8 * cm, 1.1 * cm, _plain(f"{PROJECT_TITLE} | {name} | Assessment date {b['date']}"))
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Page {doc.page}"); canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm, bottomMargin=1.8 * cm,
                            title=f"Lean Readiness Report - {name}", author="IM244AI PBL Team")
    W = A4[0] - 3.6 * cm
    st = []
    st += [Paragraph(_c(PROJECT_TITLE), S["title"]), Paragraph(_c(COURSE), S["sub"]), Spacer(1, 8)]
    st.append(Paragraph(_c(f"Company Assessment Report: {name}"), S["h1"]))
    if b["is_sample"]:
        st.append(Paragraph("<b>ILLUSTRATIVE SAMPLE DATA</b> - this report is generated from demonstration inputs, not from a real company.", S["body"]))
    st.append(Paragraph(_c(f"Assessment date: {b['date']}"), S["body"]))

    # ---- A. Company overview
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("A. Company Overview", S["h1"]))
    if co is not None:
        p, q = co.profile, co.production
        na = lambda v, u="": "Not Available" if v is None else f"{v:g}{u}"
        rows = [["Field", "Value", "Field", "Value"],
                ["Company", p.name, "Industry", p.industry],
                ["Size", p.size, "Location", p.location or "Not provided"],
                ["Employees", str(p.employees), "Shifts", str(p.shifts)],
                ["Production system", q.system, "Volume (units/month)", na(q.volume_per_month)],
                ["Lead time (days)", na(q.lead_time_days), "Downtime (% sched. time)", na(q.downtime_pct)],
                ["Defect rate (% output)", na(q.defect_rate_pct), "WIP / inventory (days)", na(q.wip_days)]]
        rows = [[Paragraph(_c(c), S["cell"]) if i else c for c in r] for i, r in enumerate(rows)]
        st.append(_table(rows, [3.4 * cm, 5.2 * cm, 3.8 * cm, 4.8 * cm]))
        st.append(Paragraph(_c(f"Products: {p.products or 'Not provided'}.  Processes: {p.processes or 'Not provided'}."), S["small"]))
        prac = []
        for k, label in PRACTICE_KEYS.items():
            v = getattr(co.practices, k); prac.append(f"{label}: {'Not Available' if v is None else ('Yes' if v else 'No')}")
        st.append(Paragraph(_c("Declared Lean practices - " + "; ".join(prac) + "."), S["small"]))

    # ---- B. Overall readiness
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("B. Overall Lean Readiness", S["h1"]))
    big = ParagraphStyle("big", parent=S["body"], fontSize=26, leading=30, textColor=CAT_RGB[res.category], alignment=TA_CENTER)
    st += [Paragraph(f"<b>{res.score:.1f} / 100</b>", big),
           Paragraph("<b>" + _c(res.category) + "</b> " + _c("(project-defined categories: 0-39 Low, 40-69 Moderate, 70-100 High)"),
                     ParagraphStyle("c2", parent=S["body"], alignment=TA_CENTER)),
           Paragraph(_c(f"Equal-weight arithmetic baseline (comparison only): {b['baseline']:.1f}/100 ({classify(b['baseline'])})."),
                     ParagraphStyle("c3", parent=S["small"], alignment=TA_CENTER)),
           _img(viz.fig_gauge(res.score), 8.0)]
    st[-1].hAlign = "CENTER"

    # ---- C. Dimension analysis
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("C. Dimension-Wise Analysis", S["h1"]))
    rows = [["Dimension", "Mean rating (1-5)", "Score (0-10)", "Low", "Medium", "High"]]
    from fuzzy_model import DIM_SHORT
    for i, d in enumerate(DIMENSIONS):
        m = res.memberships[DIM_SHORT[i]]
        rows.append([Paragraph(_c(d), S["cell"]), f"{b['means'][i]:.2f}", f"{scores[i]:.2f}"] + [f"{m[t]:.2f}" for t in IN_TERMS])
    st.append(_table(rows, [6.2 * cm, 2.6 * cm, 2.3 * cm, 1.8 * cm, 1.9 * cm, 1.8 * cm]))
    st.append(Spacer(1, 4))
    t2 = Table([[_img(viz.fig_dimension_bar(scores), 8.4), _img(viz.fig_radar(scores), 7.0)]], colWidths=[W * 0.55, W * 0.45])
    st.append(t2)
    st.append(_img(viz.fig_heatmap(b["responses"]), 15.5))
    ind_rows = [["ID", "Indicator", "Rating", "Meaning"]]
    for i in INDICATORS:
        r = b["responses"][i.iid]; ind_rows.append([i.iid, Paragraph(_c(i.name), S["cell"]), str(r), SCALE[r]])
    st.append(KeepTogether([Paragraph("Indicator ratings", S["h2"]), _table(ind_rows, [1.3 * cm, 7.5 * cm, 2 * cm, 3 * cm])]))

    # ---- D/E. Strengths and weaknesses
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("D. Strengths", S["h1"]))
    strong_dims = [DIMENSIONS[i] for i in range(3) if scores[i] >= 7]
    if strong_dims:
        st.append(Paragraph(_c("Dimensions scoring 7 or more out of 10: " + "; ".join(strong_dims) + "."), S["body"]))
    if b["strengths"]:
        for i in b["strengths"]:
            st.append(Paragraph(_c(f"{i.name} - rated {b['responses'][i.iid]}/5 ({SCALE[b['responses'][i.iid]]})"), S["bullet"], bulletText="-"))
    elif not strong_dims:
        st.append(Paragraph("No indicator was rated Good or Excellent (4 or 5).", S["body"]))
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("E. Weaknesses", S["h1"]))
    weak_dims = [DIMENSIONS[i] for i in range(3) if scores[i] < 4]
    if weak_dims:
        st.append(Paragraph(_c("Dimensions scoring below 4 out of 10: " + "; ".join(weak_dims) + "."), S["body"]))
    if b["weaknesses"]:
        for i in b["weaknesses"]:
            st.append(Paragraph(_c(f"{i.name} - rated {b['responses'][i.iid]}/5 ({SCALE[b['responses'][i.iid]]})"), S["bullet"], bulletText="-"))
    elif not weak_dims:
        st.append(Paragraph("No indicator was rated Poor or Very Poor (1 or 2).", S["body"]))
    for n in b["consistency"]:
        st.append(Paragraph(_c("Self-assessment reliability note: " + n), S["small"]))

    # ---- F. Fuzzy interpretation
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("F. Fuzzy Logic Interpretation", S["h1"]))
    for line in b["interpretation"]:
        st.append(Paragraph(_c(line), S["bullet"], bulletText="-"))
    st.append(_img(viz.fig_output_mfs(res), 12.5)); st[-1].hAlign = "CENTER"
    fired = res.fired[:6]
    rows = [["Rule", "Statement", "Firing strength"]] + [[f"R{r.rid}", Paragraph(_c(r.text), S["cell"]), f"{a:.2f}"] for r, a in fired]
    st.append(KeepTogether([Paragraph("Strongest fired rules", S["h2"]), _table(rows, [1.4 * cm, 12.6 * cm, 2.6 * cm])]))
    st.append(Paragraph("Sensitivity of the fuzzy score to each dimension", S["h2"]))
    st.append(_img(viz.fig_sensitivity(scores), 11.5)); st[-1].hAlign = "CENTER"

    # ---- G. Priorities
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("G. Improvement Priorities", S["h1"]))
    if recs["priorities"]:
        rows = [["#", "Indicator", "Dimension", "Rating", "Urgency"]]
        for p in recs["priorities"][:10]:
            rows.append([str(p["rank"]), Paragraph(_c(f"{p['id']} {p['indicator']}"), S["cell"]), Paragraph(_c(p["dimension"]), S["cell"]),
                         str(p["rating"]), p["urgency"]])
        st.append(_table(rows, [1 * cm, 5.2 * cm, 6 * cm, 1.8 * cm, 2.4 * cm]))
        st.append(Paragraph("Ranking: larger gap to 'Excellent' first; ties broken by the fuzzy improvement potential of the dimension "
                            "(change in readiness score if that dimension alone were raised to 8/10).", S["small"]))
        st.append(_img(viz.fig_priority(recs["priorities"], recs["dimension_potential"]), 16)); st[-1].hAlign = "CENTER"
    else:
        st.append(Paragraph("No indicator is rated 3 or lower; no urgent improvement priority was identified.", S["body"]))

    # ---- H. Recommendations
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("H. Customized Recommendations", S["h1"]))
    for n in recs["context_notes"] + recs["kpi_notes"] + recs["strength_notes"]:
        st.append(Paragraph(_c(n), S["bullet"], bulletText="-"))
    # ---- I. Roadmap
    st.append(CondPageBreak(6 * cm)); st.append(Paragraph("I. Improvement Roadmap", S["h1"]))
    for h in HORIZONS:
        items = recs["roadmap"][h]
        st.append(Paragraph(_c(h), S["h2"]))
        if not items:
            st.append(Paragraph("No actions required at this horizon based on current ratings.", S["small"]))
        for it in items:
            st.append(Paragraph(_c(it), S["bullet"], bulletText="-"))
    st.append(Paragraph("These recommendations are practical starting points based on the assessment responses. They do not guarantee any particular "
                        "improvement in performance.", S["small"]))

    # ---- Comparison
    if comparison_df is not None and len(comparison_df):
        st.append(PageBreak()); st.append(Paragraph("Comparison Results", S["h1"]))
        cols = [c for c in comparison_df.columns if c in ("Scenario", "Company", "Fuzzy score (0-100)", "Fuzzy category", "Baseline (0-100)", "Weakest dimension")]
        rows = [cols] + [[Paragraph(_c(v), S["cell"]) for v in r] for r in comparison_df[cols].astype(str).values.tolist()]
        st.append(_table(rows, [W / len(cols)] * len(cols)))
        st.append(_img(viz.fig_baseline_vs_fuzzy(comparison_df), 15.5))

    st.append(Spacer(1, 10))
    st.append(Paragraph("Method and limitations", S["h2"]))
    st.append(Paragraph(_c("Scores come from a Mamdani fuzzy inference system (3 inputs x 3 terms, 27 IF-THEN rules, min/max operators, centroid defuzzification) "
                           "built on 15 self-assessed indicators. Readiness categories are proposed project-defined thresholds. The model has not been "
                           "validated against real-world performance data; results reflect the ratings entered and should be confirmed by a shop-floor "
                           "audit. Operational KPIs are used as supporting evidence only and do not enter the fuzzy calculation."), S["small"]))
    doc.build(st, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


# ----------------------------------------------------------------- CSV exports
def _csv(df) -> str:
    return df.to_csv(index=False)


def assessment_row(b: dict) -> dict:
    co = b["company"]; res = b["fuzzy"]
    row = {"date": b["date"], "company": co.profile.name if co is not None else "Illustrative sample",
           "industry": co.profile.industry if co is not None else "", "sample_data": b["is_sample"]}
    for i, d in enumerate(["score_5s", "score_process", "score_people"]):
        row[d] = round(b["scores"][i], 3)
    row.update({"fuzzy_score": round(res.score, 2), "fuzzy_category": res.category, "baseline_score": round(b["baseline"], 2)})
    for k, v in b["responses"].items():
        row[k] = v
    return row


def build_assessment_csv(b): return _csv(pd.DataFrame([assessment_row(b)]))


def build_dimension_csv(b):
    from fuzzy_model import DIM_SHORT
    rows = []
    for i, d in enumerate(DIMENSIONS):
        m = b["fuzzy"].memberships[DIM_SHORT[i]]
        rows.append({"dimension": d, "mean_rating_1_5": round(b["means"][i], 3), "score_0_10": round(b["scores"][i], 3),
                     **{f"mu_{t}": round(m[t], 4) for t in IN_TERMS}})
    return _csv(pd.DataFrame(rows))


def build_fuzzy_csv(b):
    res = b["fuzzy"]
    rows = [{"rule": f"R{r.rid}", "statement": r.text, "output_term": r.consequent, "firing_strength": round(a, 4)} for r, a in res.rule_strengths]
    df = pd.DataFrame(rows).sort_values("firing_strength", ascending=False)
    df.loc[len(df)] = ["RESULT", f"Centroid readiness score = {res.score:.2f} ({res.category})", "", round(res.score, 2)]
    return _csv(df)


def build_recommendations_csv(b):
    rows = []
    recs = b["recs"]
    for p in recs["priorities"]:
        for horizon, text in p["actions"]:
            rows.append({"priority_rank": p["rank"], "indicator": f"{p['id']} {p['indicator']}", "rating": p["rating"], "urgency": p["urgency"],
                         "horizon": horizon, "action": text})
    for n in recs["context_notes"] + recs["kpi_notes"]:
        rows.append({"priority_rank": "", "indicator": "Context", "rating": "", "urgency": "", "horizon": "", "action": n})
    return _csv(pd.DataFrame(rows, columns=["priority_rank", "indicator", "rating", "urgency", "horizon", "action"]))


def build_comparison_csv(df): return _csv(df)
