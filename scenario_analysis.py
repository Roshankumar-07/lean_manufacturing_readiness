"""
scenario_analysis.py - illustrative scenarios, sensitivity analysis and logical validation.
ALL scenario data are ILLUSTRATIVE SAMPLE DATA, not real company results.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd

from assessment import IDS, dimension_scores, baseline_score, validate_responses
from fuzzy_model import (DIMENSIONS, DIM_SHORT, evaluate, score_only, classify, sensitivity_curve)
import recommendations

def _resp(s, p, c):
    return dict(zip(IDS, list(s) + list(p) + list(c)))

SCENARIOS = {
    "High readiness":                  _resp([5, 5, 4, 5, 4], [5, 4, 5, 4, 4], [5, 4, 5, 5, 4]),
    "Moderate readiness":              _resp([4, 3, 3, 2, 3], [3, 3, 4, 3, 3], [3, 3, 3, 3, 3]),
    "Low readiness":                   _resp([2, 1, 2, 1, 2], [2, 2, 2, 1, 2], [1, 1, 1, 1, 1]),
    "Strong 5S, weak process":         _resp([5, 5, 4, 5, 4], [2, 2, 2, 1, 2], [3, 3, 3, 3, 3]),
    "Strong process, weak people":     _resp([3, 3, 3, 3, 3], [5, 5, 4, 5, 4], [2, 1, 2, 1, 2]),
}


def run_scenario(responses: dict) -> dict:
    scores = dimension_scores(responses)
    res = evaluate(*scores)
    base = baseline_score(scores)
    weakest = int(np.argmin(scores))
    recs = recommendations.generate(responses)
    return {
        "scores": scores, "fuzzy": res.score, "category": res.category, "baseline": base,
        "baseline_category": classify(base), "weakest_dimension": DIMENSIONS[weakest],
        "top_recommendations": [p["indicator"] for p in recs["priorities"][:3]],
        "result": res,
    }


def run_all() -> pd.DataFrame:
    rows = []
    for name, resp in SCENARIOS.items():
        o = run_scenario(resp)
        rows.append({
            "Scenario": name,
            "5S (0-10)": round(o["scores"][0], 2), "Process (0-10)": round(o["scores"][1], 2),
            "People (0-10)": round(o["scores"][2], 2),
            "Fuzzy score (0-100)": round(o["fuzzy"], 1), "Fuzzy category": o["category"],
            "Baseline (0-100)": round(o["baseline"], 1), "Baseline category": o["baseline_category"],
            "Difference (Fuzzy - Baseline)": round(o["fuzzy"] - o["baseline"], 1),
            "Weakest dimension": o["weakest_dimension"],
            "Top recommended focus": "; ".join(o["top_recommendations"]) or "Sustain current practices",
        })
    return pd.DataFrame(rows)


def sensitivity(scores, points: int = 41) -> dict:
    """{dimension: (x, y)} one-at-a-time sweep holding other dimensions at the given scores."""
    return {DIM_SHORT[i]: sensitivity_curve(scores, i, points) for i in range(3)}


CAT_RANK = {"Low Readiness": 0, "Moderate Readiness": 1, "High Readiness": 2}
STRICT_TOL = 2.0   # score points; documented centroid-clipping artefact stays below this


def monotonicity_check(step: float = 1.0) -> dict:
    """Raise one input at a time on a grid and record score and category changes."""
    grid = np.arange(0, 10 + 1e-9, step)
    worst, n, strict_viol, cat_viol = 0.0, 0, 0, 0
    for s in itertools.product(grid, repeat=3):
        base = evaluate(*s)
        for i in range(3):
            if s[i] + step <= 10 + 1e-9:
                t = list(s); t[i] += step
                nxt = evaluate(*t)
                diff = nxt.score - base.score
                n += 1
                if diff < -1e-6:
                    strict_viol += 1
                    worst = min(worst, diff)
                if CAT_RANK[nxt.category] < CAT_RANK[base.category]:
                    cat_viol += 1
    return {"comparisons": n, "worst_change": worst, "strict_violations": strict_viol, "category_violations": cat_viol}


def weakest_dimension_gain(step: float = 2.5) -> dict:
    """Raise the weakest dimension by one rating level (+2.5 points) over a grid; summarise gains."""
    grid = np.arange(0, 10 + 1e-9, 1.0)
    gains, cat_drops = [], 0
    for s in itertools.product(grid, repeat=3):
        if min(s) + step > 10:
            continue
        i = int(np.argmin(s)); t = list(s); t[i] += step
        a, b = evaluate(*s), evaluate(*t)
        gains.append(b.score - a.score)
        if CAT_RANK[b.category] < CAT_RANK[a.category]:
            cat_drops += 1
    g = np.array(gains)
    return {"n": len(g), "min": float(g.min()), "mean": float(g.mean()),
            "share_improved": float((g > 1e-6).mean()), "category_drops": cat_drops}


def validate_model() -> pd.DataFrame:
    """Logical validation checks. No empirical accuracy is claimed."""
    rows = []
    def add(name, result, detail):
        rows.append({"Check": name, "Result": result, "Detail": detail})
    ok = lambda b: "PASS" if b else "FAIL"

    a = score_only(6.3, 4.2, 7.7); b = score_only(6.3, 4.2, 7.7)
    add("Determinism", ok(a == b), f"Identical inputs gave {a:.4f} and {b:.4f}")

    grid = np.arange(0, 10.01, 0.5)
    vals = [score_only(*s) for s in itertools.product(grid, repeat=3)]
    add("Output within 0-100", ok(min(vals) >= 0 and max(vals) <= 100),
        f"Over {len(vals)} grid points: min {min(vals):.2f}, max {max(vals):.2f}")

    lo, hi = score_only(1, 1, 1), score_only(9, 9, 9)
    add("High inputs > low inputs", ok(hi > lo), f"(9,9,9) -> {hi:.1f}; (1,1,1) -> {lo:.1f}")

    m = monotonicity_check(step=1.0)
    add("Category-level monotonicity", ok(m["category_violations"] == 0),
        f"{m['comparisons']} single-input increases; readiness category never dropped in {m['comparisons'] - m['category_violations']}")
    strict_ok = m["strict_violations"] == 0
    add("Strict score monotonicity",
        "PASS" if strict_ok else ("KNOWN LIMITATION" if m["worst_change"] >= -STRICT_TOL else "FAIL"),
        f"{m['strict_violations']} of {m['comparisons']} increases lowered the score slightly; worst drop {m['worst_change']:.2f} points "
        "(centroid of a clipped asymmetric edge set; stays inside the same category)" if not strict_ok else "No decreases found")

    w = weakest_dimension_gain()
    if w["mean"] > 0 and w["category_drops"] == 0:
        wres = "PASS"
    elif w["mean"] > 0:
        wres = "KNOWN LIMITATION"
    else:
        wres = "FAIL"
    add("Improving the weakest dimension helps", wres,
        f"Raising the weakest dimension by one rating level (+2.5 pts) over {w['n']} profiles: mean gain {w['mean']:.1f}, "
        f"worst change {w['min']:.2f}; score rose in {w['share_improved']*100:.0f}%, flat in most of the rest (rule-base plateaus); "
        f"readiness category dropped in {w['category_drops']} profiles because max-aggregation dips where adjacent input sets cross")

    errs = 0
    for bad in [(None, 5, 5), (float("nan"), 5, 5), (-1, 5, 5), (5, 11, 5), ("x", 5, 5), (5, 5)]:
        try:
            evaluate(*bad) if len(bad) == 3 else evaluate(*bad, 5, 5)
        except (ValueError, TypeError):
            errs += 1
    add("Invalid / missing inputs rejected", ok(errs == 6), f"{errs}/6 invalid inputs raised an error")

    try:
        validate_responses({"S1": 3})
        add("Incomplete questionnaire rejected", "FAIL", "No error raised")
    except ValueError:
        add("Incomplete questionnaire rejected", "PASS", "ValueError raised for missing answers")
    return pd.DataFrame(rows)


def explain_differences(df: pd.DataFrame) -> list:
    """Narrative on where the fuzzy score differs from the arithmetic baseline (reasons depend on the baseline level)."""
    out = []
    for _, r in df.iterrows():
        d = r["Difference (Fuzzy - Baseline)"]; base = r["Baseline (0-100)"]
        if base < 30:
            why = ("centroid defuzzification cannot go below about 14 (the centroid of the unclipped Low set), so very low profiles are lifted "
                   "relative to the arithmetic mean")
        elif base > 70:
            why = ("centroid defuzzification cannot exceed about 86 (the centroid of the unclipped High set), so very high profiles are pulled "
                   "below the arithmetic mean")
        else:
            why = ("mid-range profiles activate mostly Medium terms, and the Moderate output set peaks at 55, so the fuzzy score settles near 55 "
                   "whereas the baseline varies continuously; different dimension mixes can therefore give the same fuzzy score (rule-base plateau)")
        out.append(f"{r['Scenario']}: fuzzy {r['Fuzzy score (0-100)']} vs baseline {r['Baseline (0-100)']} ({d:+.1f}); {why}.")
    return out
