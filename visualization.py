"""
visualization.py - Matplotlib (static, used in the PDF and docs) and Plotly (interactive dashboard) charts,
plus custom technical diagrams. All titles, axes, units and legends are labelled.
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

from assessment import INDICATORS, IDS, dimension_scores, baseline_score
from fuzzy_model import (X_IN, Y_OUT, MF_IN, MF_OUT, IN_TERMS, OUT_TERMS, DIMENSIONS, DIM_SHORT, RULES,
                         THRESH_MODERATE, THRESH_HIGH, classify, sensitivity_curve, score_only)

NAVY, TEAL, AMBER, RED, GREEN, GREY, LIGHT = "#12355B", "#1B998B", "#F4A300", "#C8553D", "#2E8B57", "#6B7280", "#EAF0F6"
CAT_COLOR = {"Low Readiness": RED, "Moderate Readiness": AMBER, "High Readiness": GREEN}
TERM_COLORS = [RED, AMBER, GREEN]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "bold"})


def _short(d):
    return ["5S & Workplace", "Process Discipline", "People & CI"][DIMENSIONS.index(d)] if d in DIMENSIONS else d


# ===================================================================== Matplotlib charts
def fig_input_mfs():
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
    for ax, name in zip(axes, DIMENSIONS):
        for t, c in zip(IN_TERMS, TERM_COLORS):
            ax.plot(X_IN, MF_IN[t], color=c, lw=2, label=t)
            ax.fill_between(X_IN, MF_IN[t], alpha=0.12, color=c)
        ax.set_title(name, fontsize=9.5); ax.set_xlabel("Dimension score (0-10 points)")
        ax.set_xlim(0, 10); ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("Membership degree (0-1)"); axes[0].legend(title="Linguistic term", loc="center right", fontsize=8)
    fig.suptitle("Input membership functions (identical for the three dimensions)", fontweight="bold", y=1.02)
    fig.tight_layout(); return fig


def fig_output_mfs(result=None):
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for t, c in zip(OUT_TERMS, TERM_COLORS):
        ax.plot(Y_OUT, MF_OUT[t], color=c, lw=2, label=t)
    if result is not None:
        ax.fill_between(Y_OUT, result.aggregated, color=NAVY, alpha=0.35, label="Aggregated output")
        ax.axvline(result.score, color=NAVY, ls="--", lw=1.8, label=f"Centroid = {result.score:.1f}")
    for x in (THRESH_MODERATE, THRESH_HIGH):
        ax.axvline(x, color=GREY, ls=":", lw=1)
    ax.set_xlabel("Lean Manufacturing Readiness Score (0-100 points)"); ax.set_ylabel("Membership degree (0-1)")
    ax.set_title("Output membership functions" + (" and aggregated result" if result is not None else ""))
    ax.set_xlim(0, 100); ax.set_ylim(0, 1.05); ax.legend(fontsize=8, loc="upper center", ncol=3)
    fig.tight_layout(); return fig


def fig_gauge(score, title="Lean Manufacturing Readiness Score"):
    fig, ax = plt.subplots(figsize=(5.2, 3.2), subplot_kw={"projection": "polar"})
    ax.set_theta_offset(np.pi); ax.set_theta_direction(-1)
    for lo, hi, c in [(0, 40, RED), (40, 70, AMBER), (70, 100, GREEN)]:
        ax.barh(1, np.radians((hi - lo) * 1.8), left=np.radians(lo * 1.8), height=0.35, color=c, alpha=0.85)
    ax.plot([0, np.radians(score * 1.8)], [0, 1.0], color=NAVY, lw=3)
    ax.scatter([0], [0], s=80, color=NAVY, zorder=5)
    ax.set_ylim(0, 1.4); ax.set_xlim(0, np.pi); ax.set_yticks([]); ax.set_xticks(np.radians(np.array([0, 40, 70, 100]) * 1.8))
    ax.set_xticklabels(["0", "40", "70", "100"]); ax.spines["polar"].set_visible(False); ax.grid(False)
    ax.set_title(f"{title}\n{score:.1f} / 100  -  {classify(score)}", fontsize=10.5, pad=-30)
    fig.tight_layout(); return fig


def fig_dimension_bar(scores):
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    cols = [TEAL if s >= 7 else (AMBER if s >= 4 else RED) for s in scores]
    b = ax.barh([_short(d) for d in DIMENSIONS][::-1], scores[::-1], color=cols[::-1])
    for r, s in zip(b, scores[::-1]):
        ax.text(s + 0.1, r.get_y() + r.get_height() / 2, f"{s:.2f}", va="center")
    ax.set_xlim(0, 10.8); ax.set_xlabel("Normalised dimension score (0-10 points)")
    ax.set_title("Dimension-wise Lean scores"); fig.tight_layout(); return fig


def fig_radar(scores, title="Lean dimensions radar (0-10 points)"):
    ang = np.linspace(0, 2 * np.pi, 4)
    vals = list(scores) + [scores[0]]
    fig, ax = plt.subplots(figsize=(4.4, 4.2), subplot_kw={"polar": True})
    ax.plot(ang, vals, color=NAVY, lw=2, label="Company"); ax.fill(ang, vals, color=TEAL, alpha=0.3)
    ax.set_xticks(ang[:-1]); ax.set_xticklabels(["5S &\nWorkplace", "Process\nDiscipline", "People &\nCI"])
    ax.set_ylim(0, 10); ax.set_yticks([2, 4, 6, 8, 10]); ax.set_title(title, fontsize=10, pad=18)
    ax.legend(loc="lower right", bbox_to_anchor=(1.15, -0.05), fontsize=8); fig.tight_layout(); return fig


def fig_heatmap(responses):
    M = np.array([[responses[i.iid] for i in INDICATORS if i.dim == d] for d in range(3)])
    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    im = ax.imshow(M, cmap="RdYlGn", vmin=1, vmax=5, aspect="auto")
    names = [[i.name for i in INDICATORS if i.dim == d] for d in range(3)]
    ax.set_xticks(range(5)); ax.set_xticklabels([f"Indicator {k+1}" for k in range(5)])
    ax.set_yticks(range(3)); ax.set_yticklabels([_short(d) for d in DIMENSIONS])
    for r in range(3):
        for c in range(5):
            ax.text(c, r, f"{M[r, c]}\n{names[r][c][:16]}", ha="center", va="center", fontsize=7.5)
    ax.set_title("Indicator-level heatmap (1 = Very Poor ... 5 = Excellent)")
    fig.colorbar(im, ax=ax, label="Rating (1-5)", fraction=0.03); fig.tight_layout(); return fig


def fig_comparison(df, title="Readiness comparison (fuzzy score)"):
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    labels = df.iloc[:, 0].astype(str).tolist(); vals = df["Fuzzy score (0-100)"].tolist()
    cols = [CAT_COLOR[c] for c in df["Fuzzy category"]]
    b = ax.bar(labels, vals, color=cols)
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, v + 1, f"{v:.1f}", ha="center")
    for x in (THRESH_MODERATE, THRESH_HIGH):
        ax.axhline(x, color=GREY, ls=":", lw=1)
    ax.set_ylim(0, 105); ax.set_ylabel("Fuzzy readiness score (0-100 points)"); ax.set_title(title)
    plt.setp(ax.get_xticklabels(), rotation=15, ha="right"); fig.tight_layout(); return fig


def fig_baseline_vs_fuzzy(df):
    fig, ax = plt.subplots(figsize=(8.5, 3.6)); n = len(df); x = np.arange(n); w = 0.38
    ax.bar(x - w / 2, df["Baseline (0-100)"], w, color=GREY, label="Equal-weight baseline")
    ax.bar(x + w / 2, df["Fuzzy score (0-100)"], w, color=TEAL, label="Mamdani fuzzy score")
    ax.set_xticks(x); ax.set_xticklabels(df.iloc[:, 0].astype(str), rotation=15, ha="right")
    ax.set_ylabel("Readiness score (0-100 points)"); ax.set_ylim(0, 105)
    ax.set_title("Baseline scoring versus fuzzy scoring"); ax.legend(fontsize=8); fig.tight_layout(); return fig


def fig_sensitivity(scores):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for i, c in zip(range(3), [NAVY, TEAL, AMBER]):
        x, y = sensitivity_curve(scores, i)
        ax.plot(x, y, color=c, lw=2, label=f"Vary {DIM_SHORT[i]} (others held at current values)")
        ax.scatter([scores[i]], [score_only(*scores)], color=c, zorder=5, s=35)
    for v in (THRESH_MODERATE, THRESH_HIGH):
        ax.axhline(v, color=GREY, ls=":", lw=1)
    ax.set_xlabel("Dimension score varied (0-10 points)"); ax.set_ylabel("Fuzzy readiness score (0-100 points)")
    ax.set_title("One-at-a-time sensitivity analysis (dots = current position)"); ax.set_ylim(0, 100); ax.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout(); return fig


def fig_priority(priorities, potential):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw={"width_ratios": [1.4, 1]})
    top = priorities[:8][::-1]
    if top:
        axes[0].barh([f"{p['id']} {p['indicator']}"[:30] for p in top], [p["gap"] for p in top],
                     color=[RED if p["urgency"] == "High" else AMBER for p in top])
    axes[0].set_xlabel("Gap to excellent (5 - rating, rating points)"); axes[0].set_title("Indicator improvement priority")
    axes[0].set_xlim(0, 4.2)
    axes[1].barh([_short(d) for d in DIMENSIONS][::-1], potential[::-1], color=[TEAL if v >= 0 else RED for v in potential[::-1]])
    axes[1].axvline(0, color="black", lw=0.8)
    axes[1].set_xlabel("Fuzzy score change if dimension reaches 8/10 (points)"); axes[1].set_title("Dimension improvement potential")
    fig.tight_layout(); return fig


# ===================================================================== Diagrams
def _box(ax, x, y, w, h, text, fc=LIGHT, ec=NAVY, fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03", fc=fc, ec=ec, lw=1.5))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)


def _arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, color=NAVY, lw=1.5))


def _canvas(w=11, h=3.6, title=""):
    fig, ax = plt.subplots(figsize=(w, h)); ax.set_xlim(-0.02, 1.02); ax.set_ylim(0, 1); ax.axis("off")
    ax.set_title(title, fontweight="bold", fontsize=11); return fig, ax


def diagram_workflow():
    fig, ax = _canvas(title="Fuzzy logic workflow (Mamdani inference)")
    steps = ["Crisp inputs\n3 dimension scores\n(0-10)", "Fuzzification\nLow / Medium / High\nmembership", "Rule evaluation\n27 IF-THEN rules\nAND = min",
             "Implication\nclip output sets\nat firing strength", "Aggregation\nunion of clipped sets\n(max)", "Defuzzification\ncentroid\n-> score 0-100"]
    w, gap = 0.125, 0.045
    for k, s in enumerate(steps):
        x = 0.01 + k * (w + gap)
        _box(ax, x, 0.3, w, 0.4, s, fc=LIGHT if k not in (0, 5) else "#D6EFEA", fs=8.5, bold=False)
        if k < len(steps) - 1:
            _arrow(ax, x + w + 0.003, 0.5, x + w + gap - 0.003, 0.5)
    fig.tight_layout(); return fig


def diagram_framework():
    fig, ax = _canvas(11, 4.8, "Assessment framework: 15 indicators -> 3 dimensions -> fuzzy readiness")
    dims = [("5S & Workplace\nOrganization", ["1 Sort", "2 Set in Order", "3 Shine", "4 Standardize", "5 Sustain"]),
            ("Process\nDiscipline", ["1 Standardized work", "2 Waste identification", "3 Material & workflow", "4 Process consistency", "5 Quality & defect prevention"]),
            ("People &\nContinuous Improvement", ["1 Lean awareness", "2 Training", "3 Kaizen participation", "4 Suggestion system", "5 Management commitment"])]
    for k, (d, inds) in enumerate(dims):
        y = 0.69 - k * 0.32
        _box(ax, 0.01, y, 0.30, 0.27, "\n".join(inds), fs=7.8)
        _box(ax, 0.37, y + 0.04, 0.19, 0.19, d + "\nS = 0-10", fc="#D6EFEA", fs=8.5, bold=True)
        _arrow(ax, 0.325, y + 0.135, 0.355, y + 0.135)
        _arrow(ax, 0.575, y + 0.135, 0.625, 0.5 + (1 - k) * 0.08)
    _box(ax, 0.64, 0.36, 0.17, 0.28, "Mamdani\nFuzzy Inference\n27 rules", fs=9, bold=True)
    _arrow(ax, 0.825, 0.5, 0.865, 0.5)
    _box(ax, 0.88, 0.36, 0.11, 0.28, "Readiness\nscore 0-100\n+ category", fc="#FBE9C6", fs=8.5, bold=True)
    fig.tight_layout(); return fig


def diagram_architecture():
    fig, ax = _canvas(11, 4.4, "Lean readiness evaluation architecture")
    _box(ax, 0.01, 0.62, 0.15, 0.28, "Company form\nprofile, production\nKPIs, practices", fs=8)
    _box(ax, 0.01, 0.14, 0.15, 0.28, "Questionnaire\n15 indicators\n(1-5 scale)", fs=8)
    _box(ax, 0.22, 0.62, 0.15, 0.28, "company_data.py\nvalidation,\nNot Available", fs=8)
    _box(ax, 0.22, 0.14, 0.15, 0.28, "assessment.py\naggregation to\n3 scores (0-10)", fs=8)
    _box(ax, 0.43, 0.38, 0.16, 0.26, "fuzzy_model.py\nMamdani engine", fc="#D6EFEA", fs=9, bold=True)
    _box(ax, 0.66, 0.72, 0.15, 0.18, "recommendations.py", fs=8)
    _box(ax, 0.66, 0.41, 0.15, 0.18, "scenario_analysis.py", fs=8)
    _box(ax, 0.66, 0.10, 0.15, 0.18, "visualization.py", fs=8)
    _box(ax, 0.87, 0.56, 0.12, 0.3, "app.py\nStreamlit\ndashboard", fs=8, bold=True)
    _box(ax, 0.87, 0.14, 0.12, 0.3, "report_generator\nPDF / CSV", fs=8, bold=True)
    for a_ in [(0.165, 0.76, 0.215, 0.76), (0.165, 0.28, 0.215, 0.28), (0.375, 0.30, 0.43, 0.44), (0.375, 0.74, 0.43, 0.58),
               (0.595, 0.55, 0.655, 0.78), (0.595, 0.51, 0.655, 0.50), (0.595, 0.45, 0.655, 0.20),
               (0.825, 0.81, 0.865, 0.74), (0.825, 0.50, 0.865, 0.62), (0.825, 0.20, 0.865, 0.26), (0.825, 0.50, 0.865, 0.36)]:
        _arrow(ax, *a_)
    fig.tight_layout(); return fig


def diagram_rule_example(result=None):
    """Visualise one fired rule: antecedent memberships (min) and clipped consequent."""
    if result is None:
        from fuzzy_model import evaluate
        result = evaluate(6.5, 4.0, 7.5)
    r, a = result.fired[0]
    fig, axes = plt.subplots(1, 4, figsize=(11, 2.9))
    for d in range(3):
        ax = axes[d]; term = r.antecedent[d]
        ax.plot(X_IN, MF_IN[term], color=NAVY); ax.fill_between(X_IN, MF_IN[term], alpha=0.12, color=NAVY)
        mu = result.memberships[DIM_SHORT[d]][term]
        ax.axvline(result.inputs[d], color=RED, ls="--"); ax.scatter([result.inputs[d]], [mu], color=RED, zorder=5)
        ax.set_title(f"{DIM_SHORT[d]} is {term}\nmu = {mu:.2f}", fontsize=9); ax.set_ylim(0, 1.05); ax.set_xlabel("Score (0-10)")
    ax = axes[3]; term = r.consequent
    ax.plot(Y_OUT, MF_OUT[term], color=GREY, ls=":"); ax.fill_between(Y_OUT, np.fmin(a, MF_OUT[term]), color=TEAL, alpha=0.5)
    ax.set_title(f"THEN {term.replace(' Readiness','')}\nclipped at min = {a:.2f}", fontsize=9); ax.set_xlabel("Readiness (0-100)"); ax.set_ylim(0, 1.05)
    fig.suptitle(f"Example rule R{r.rid} (strongest fired rule): {r.text}", fontsize=9.5, fontweight="bold", y=1.04)
    fig.tight_layout(); return fig


# ===================================================================== Plotly (interactive + 3D)
CYAN, VIOLET, PINK, EMERALD, GOLD, CORAL = "#0EA5E9", "#7C3AED", "#EC4899", "#10B981", "#F59E0B", "#EF4444"
PILLAR_COLORS = [CYAN, VIOLET, GOLD]


def _theme_tokens(dark_mode: bool):
    if dark_mode:
        return dict(
            template="plotly_dark",
            plot_bg="rgba(17, 25, 48, 0.65)",
            scene_bg="rgba(17, 25, 48, 0.72)",
            text="#E2E8F0",
            title="#F8FAFC",
            grid="rgba(148, 163, 184, 0.16)",
            border="#F8FAFC",
            gauge_bg="rgba(15, 23, 42, 0.75)",
        )
    return dict(
        template="plotly_white",
        plot_bg="rgba(255, 255, 255, 0.78)",
        scene_bg="rgba(241, 245, 249, 0.85)",
        text="#1E293B",
        title="#0F172A",
        grid="rgba(15, 23, 42, 0.10)",
        border="#0F172A",
        gauge_bg="rgba(248, 250, 252, 0.9)",
    )


def _style_plotly(fig, height=340, margin=None, dark_mode: bool = True):
    tk = _theme_tokens(dark_mode)
    fig.update_layout(
        template=tk["template"],
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=tk["plot_bg"],
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", color=tk["text"], size=11),
        title_font=dict(size=14, color=tk["title"]),
        height=height,
        margin=margin or dict(t=50, b=32, l=28, r=16),
    )
    fig.update_xaxes(automargin=True, gridcolor=tk["grid"], zerolinecolor=tk["grid"])
    fig.update_yaxes(automargin=True, gridcolor=tk["grid"], zerolinecolor=tk["grid"])
    return fig


def p_gauge(score, dark_mode: bool = True):
    tk = _theme_tokens(dark_mode)
    cat = classify(score)
    bar_col = EMERALD if score >= THRESH_HIGH else GOLD if score >= THRESH_MODERATE else CORAL
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=round(score, 1),
        delta={"reference": 70, "increasing": {"color": EMERALD}, "decreasing": {"color": GOLD}},
        number={"suffix": " / 100", "font": {"color": tk["title"], "size": 34}},
        title={"text": f"Lean Readiness • {cat}", "font": {"color": tk["text"], "size": 15}},
        gauge={
            "axis": {"range": [0, 100], "tickvals": [0, 40, 70, 100], "tickcolor": tk["text"]},
            "bar": {"color": bar_col, "thickness": 0.34},
            "bgcolor": tk["gauge_bg"],
            "borderwidth": 1,
            "bordercolor": "rgba(14, 165, 233, 0.38)",
            "steps": [
                {"range": [0, 40], "color": "rgba(239, 68, 68, 0.22)"},
                {"range": [40, 70], "color": "rgba(245, 158, 11, 0.22)"},
                {"range": [70, 100], "color": "rgba(16, 185, 129, 0.22)"},
            ],
            "threshold": {"line": {"color": CYAN, "width": 3}, "thickness": 0.8, "value": score},
        },
    ))
    return _style_plotly(fig, height=320, margin=dict(t=64, b=14, l=28, r=28), dark_mode=dark_mode)


def p_bar(scores, dark_mode: bool = True):
    tk = _theme_tokens(dark_mode)
    fig = go.Figure(go.Bar(
        x=[_short(d) for d in DIMENSIONS],
        y=scores,
        marker=dict(color=PILLAR_COLORS, line=dict(color=tk["border"], width=1.1)),
        text=[f"{s:.2f} / 10" for s in scores],
        textposition="outside",
        textfont=dict(color=tk["title"], size=12),
    ))
    fig.update_layout(
        title="Dimension-wise Lean Pillar Scores",
        yaxis=dict(title="Score (0–10 points)", range=[0, 11.4]),
        xaxis_title="Lean Pillar",
    )
    return _style_plotly(fig, height=340, dark_mode=dark_mode)


def p_radar(scores, dark_mode: bool = True):
    tk = _theme_tokens(dark_mode)
    names = ["5S & Workplace", "Process Discipline", "People & CI"]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=[7, 7, 7, 7], theta=names + [names[0]],
        mode="lines", name="High readiness target (7.0)",
        line=dict(color=EMERALD, dash="dot", width=2),
    ))
    fig.add_trace(go.Scatterpolar(
        r=list(scores) + [scores[0]], theta=names + [names[0]],
        fill="toself", fillcolor="rgba(14, 165, 233, 0.24)",
        name="Your Company", line=dict(color=CYAN, width=3),
        marker=dict(size=8, color=PINK),
    ))
    fig.update_layout(
        title="3-Pillar Balance Radar (0–10 points)",
        polar=dict(
            bgcolor=tk["plot_bg"],
            radialaxis=dict(range=[0, 10], gridcolor=tk["grid"], tickfont=dict(color=tk["text"])),
            angularaxis=dict(gridcolor=tk["grid"], tickfont=dict(color=tk["title"], size=12)),
        ),
        legend=dict(orientation="h", y=-0.16),
    )
    return _style_plotly(fig, height=360, margin=dict(t=58, b=45, l=42, r=42), dark_mode=dark_mode)


def p_heatmap(responses, dark_mode: bool = True):
    z = [[responses[i.iid] for i in INDICATORS if i.dim == d] for d in range(3)]
    txt = [[i.name for i in INDICATORS if i.dim == d] for d in range(3)]
    fig = go.Figure(go.Heatmap(
        z=z,
        x=[f"Q{k+1}" for k in range(5)],
        y=[_short(d) for d in DIMENSIONS],
        text=txt,
        texttemplate="<b>%{z}</b><br>%{text}",
        textfont=dict(size=10),
        zmin=1,
        zmax=5,
        colorscale=[[0.0, CORAL], [0.5, GOLD], [1.0, EMERALD]],
        colorbar=dict(title="Rating (1–5)"),
    ))
    fig.update_layout(title="15-Indicator Shop-Floor Heatmap")
    return _style_plotly(fig, height=330, dark_mode=dark_mode)


def p_comparison(df, baseline=True, dark_mode: bool = True):
    fig = go.Figure()
    fig.add_bar(
        x=df.iloc[:, 0], y=df["Fuzzy score (0-100)"],
        name="Mamdani Fuzzy Score", marker_color=CYAN,
        text=[f"{v:.1f}" for v in df["Fuzzy score (0-100)"]], textposition="outside",
    )
    if baseline:
        fig.add_bar(
            x=df.iloc[:, 0], y=df["Baseline (0-100)"],
            name="Equal-weight Baseline", marker_color=VIOLET,
            text=[f"{v:.1f}" for v in df["Baseline (0-100)"]], textposition="outside",
        )
    for v, c in ((THRESH_MODERATE, GOLD), (THRESH_HIGH, EMERALD)):
        fig.add_hline(y=v, line_dash="dot", line_color=c, opacity=0.75)
    fig.update_layout(
        barmode="group", title="Fuzzy vs Baseline Readiness Comparison",
        yaxis=dict(title="Readiness score (0–100)", range=[0, 110]),
        xaxis_title="Company / Scenario",
        legend=dict(orientation="h", y=-0.28),
    )
    return _style_plotly(fig, height=390, margin=dict(t=52, b=75, l=42, r=24), dark_mode=dark_mode)


def p_sensitivity(scores, dark_mode: bool = True):
    tk = _theme_tokens(dark_mode)
    fig = go.Figure()
    for i, c in zip(range(3), PILLAR_COLORS):
        x, y = sensitivity_curve(scores, i)
        fig.add_scatter(x=x, y=y, mode="lines", name=f"Vary {DIM_SHORT[i]}", line=dict(color=c, width=3.5))
        fig.add_scatter(
            x=[scores[i]], y=[score_only(*scores)], mode="markers",
            marker=dict(color=c, size=11, line=dict(color=tk["border"], width=2)), showlegend=False,
        )
    for v, c in ((THRESH_MODERATE, GOLD), (THRESH_HIGH, EMERALD)):
        fig.add_hline(y=v, line_dash="dot", line_color=c, opacity=0.6)
    fig.update_layout(
        title="One-at-a-Time Sensitivity Curves (dots = current position)",
        xaxis_title="Dimension score varied (0–10 points)",
        yaxis=dict(title="Fuzzy readiness score (0–100)", range=[0, 100]),
        legend=dict(orientation="h", y=-0.22),
    )
    return _style_plotly(fig, height=390, margin=dict(t=52, b=62, l=42, r=24), dark_mode=dark_mode)


def p_priority(priorities, dark_mode: bool = True):
    tk = _theme_tokens(dark_mode)
    top = priorities[:10][::-1]
    fig = go.Figure(go.Bar(
        y=[f"{p['id']} • {p['indicator'][:20]}" for p in top],
        x=[p["gap"] for p in top],
        orientation="h",
        marker=dict(color=[CORAL if p["urgency"] == "High" else GOLD for p in top], line=dict(color=tk["border"], width=0.8)),
        text=[f"Gap {p['gap']}" for p in top],
        textposition="outside",
    ))
    fig.update_layout(
        title="Improvement Priority (Gap to 5/5 Excellent)",
        xaxis=dict(title="Gap = 5 − rating", range=[0, 4.8]),
        yaxis_title="Indicator",
    )
    return _style_plotly(fig, height=max(280, 42 * len(top) + 120), margin=dict(t=50, b=36, l=20, r=28), dark_mode=dark_mode)


def p_mfs(kind="input", dark_mode: bool = True):
    fig = go.Figure()
    cols = [CORAL, GOLD, EMERALD]
    if kind == "input":
        for t, c in zip(IN_TERMS, cols):
            fig.add_scatter(x=X_IN, y=MF_IN[t], name=t, line=dict(color=c, width=3.5), fill="tozeroy")
        fig.update_layout(title="Input Membership Functions (5S, Process, People)", xaxis_title="Dimension score (0–10)")
    else:
        for t, c in zip(OUT_TERMS, cols):
            fig.add_scatter(x=Y_OUT, y=MF_OUT[t], name=t, line=dict(color=c, width=3.5), fill="tozeroy")
        fig.update_layout(title="Output Readiness Membership Functions", xaxis_title="Readiness score (0–100)")
    fig.update_layout(yaxis_title="Membership degree (0–1)")
    return _style_plotly(fig, height=330, dark_mode=dark_mode)


def p_3d_fuzzy_surface(scores=None, dark_mode: bool = True):
    """Interactive 3D Fuzzy Readiness Surface with realistic studio lighting."""
    tk = _theme_tokens(dark_mode)
    people_val = float(scores[2]) if scores is not None else 5.0
    grid = np.linspace(0, 10, 21)
    Z = np.array([[score_only(x, y, people_val) for x in grid] for y in grid])
    fig = go.Figure()
    fig.add_trace(go.Surface(
        x=grid, y=grid, z=Z,
        colorscale="Turbo",
        opacity=0.95,
        lighting=dict(ambient=0.52, diffuse=0.82, specular=0.45, roughness=0.32, fresnel=0.25),
        lightposition=dict(x=120, y=180, z=160),
        colorbar=dict(title="Readiness", len=0.75),
        contours=dict(z=dict(show=True, usecolormap=True, highlightcolor=tk["border"], project_z=True)),
        name="Fuzzy Surface",
    ))
    if scores is not None:
        cur_z = score_only(*scores)
        fig.add_trace(go.Scatter3d(
            x=[scores[0]], y=[scores[1]], z=[cur_z + 1.8],
            mode="markers+text",
            text=[f"YOU ({cur_z:.1f})"],
            textposition="top center",
            textfont=dict(color=tk["title"], size=12),
            marker=dict(size=9, color=CYAN, symbol="diamond", line=dict(color=tk["border"], width=2)),
            name="Your Company",
        ))
    fig.update_layout(
        title=f"3D Fuzzy Readiness Surface (People & CI fixed at {people_val:.1f}/10 — drag to rotate)",
        scene=dict(
            xaxis=dict(title="5S & Workplace (0–10)", backgroundcolor=tk["scene_bg"], gridcolor=tk["grid"]),
            yaxis=dict(title="Process Discipline (0–10)", backgroundcolor=tk["scene_bg"], gridcolor=tk["grid"]),
            zaxis=dict(title="Readiness (0–100)", range=[0, 100], backgroundcolor=tk["scene_bg"], gridcolor=tk["grid"]),
            camera=dict(eye=dict(x=1.45, y=-1.55, z=1.15)),
        ),
    )
    return _style_plotly(fig, height=420, margin=dict(t=52, b=12, l=0, r=0), dark_mode=dark_mode)


def p_3d_pillar_space(scores, scenarios_df=None, dark_mode: bool = True):
    """Interactive 3D Scatter of your company + benchmark scenarios across all 3 Lean pillars."""
    tk = _theme_tokens(dark_mode)
    fig = go.Figure()
    if scenarios_df is not None and len(scenarios_df) > 0:
        cols = [CAT_COLOR.get(c, CYAN) for c in scenarios_df["Fuzzy category"]]
        fig.add_trace(go.Scatter3d(
            x=scenarios_df["5S (0-10)"],
            y=scenarios_df["Process (0-10)"],
            z=scenarios_df["People (0-10)"],
            mode="markers+text",
            text=scenarios_df["Scenario"],
            textposition="top center",
            textfont=dict(size=10, color=tk["text"]),
            marker=dict(size=7, color=cols, opacity=0.9, line=dict(color=tk["border"], width=1)),
            name="Illustrative Scenarios",
        ))
    fig.add_trace(go.Scatter3d(
        x=[scores[0]], y=[scores[1]], z=[scores[2]],
        mode="markers+text",
        text=["YOUR COMPANY"],
        textposition="top center",
        textfont=dict(size=12, color=CYAN),
        marker=dict(size=12, color=CYAN, symbol="diamond", line=dict(color=tk["border"], width=2)),
        name="Your Company",
    ))
    fig.add_trace(go.Scatter3d(
        x=[scores[0], scores[0]], y=[scores[1], scores[1]], z=[0, scores[2]],
        mode="lines", line=dict(color=CYAN, width=4, dash="dash"), showlegend=False,
    ))
    fig.update_layout(
        title="3D Lean Pillar Space (5S × Process × People — drag to spin)",
        scene=dict(
            xaxis=dict(title="5S (0–10)", range=[0, 10], backgroundcolor=tk["scene_bg"], gridcolor=tk["grid"]),
            yaxis=dict(title="Process (0–10)", range=[0, 10], backgroundcolor=tk["scene_bg"], gridcolor=tk["grid"]),
            zaxis=dict(title="People & CI (0–10)", range=[0, 10], backgroundcolor=tk["scene_bg"], gridcolor=tk["grid"]),
            camera=dict(eye=dict(x=1.5, y=1.4, z=1.15)),
        ),
        legend=dict(orientation="h", y=-0.06),
    )
    return _style_plotly(fig, height=420, margin=dict(t=52, b=14, l=0, r=0), dark_mode=dark_mode)


# ===================================================================== batch export
def save_static_assets(outdir_charts="outputs/charts", outdir_diagrams="assets/diagrams"):
    import os
    os.makedirs(outdir_charts, exist_ok=True); os.makedirs(outdir_diagrams, exist_ok=True)
    made = []
    for name, fn in [("workflow", diagram_workflow), ("framework", diagram_framework), ("architecture", diagram_architecture),
                     ("rule_example", diagram_rule_example)]:
        p = f"{outdir_diagrams}/{name}.png"; f = fn(); f.savefig(p, dpi=170, bbox_inches="tight"); plt.close(f); made.append(p)
    for name, fn in [("input_mfs", fig_input_mfs), ("output_mfs", fig_output_mfs)]:
        p = f"{outdir_charts}/{name}.png"; f = fn(); f.savefig(p, dpi=170, bbox_inches="tight"); plt.close(f); made.append(p)
    return made
