"""Run with:  python -m pytest tests -q   (from the project root)"""
import itertools
import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import assessment as A
import company_data as CD
import fuzzy_model as F
import recommendations as R
import report_generator as RG
import scenario_analysis as SA


# ------------------------------------------------------------------ membership functions / rules
def test_input_partition_sums_to_one():
    total = sum(F.MF_IN.values())
    assert np.allclose(total, 1.0)


def test_membership_values_at_known_points():
    m = F.fuzzify(3.5)
    assert m["Low"] == pytest.approx(0.5) and m["Medium"] == pytest.approx(0.5) and m["High"] == pytest.approx(0.0)
    assert F.fuzzify(5.0)["Medium"] == pytest.approx(1.0)
    assert F.fuzzify(0.0)["Low"] == pytest.approx(1.0) and F.fuzzify(10.0)["High"] == pytest.approx(1.0)


def test_rule_base_complete_and_correct():
    assert len(F.RULES) == 27
    assert len({r.levels for r in F.RULES}) == 27
    counts = {t: sum(1 for r in F.RULES if r.consequent == t) for t in F.OUT_TERMS}
    assert counts == {"Low Readiness": 10, "Moderate Readiness": 13, "High Readiness": 4}
    for r in F.RULES:
        t = sum(r.levels)
        assert r.consequent == ("Low Readiness" if t <= 2 else "Moderate Readiness" if t <= 4 else "High Readiness")


def test_rule_base_monotone_by_construction():
    rank = {n: i for i, n in enumerate(F.OUT_TERMS)}
    lookup = {r.levels: rank[r.consequent] for r in F.RULES}
    for lv in lookup:
        for i in range(3):
            if lv[i] < 2:
                up = list(lv); up[i] += 1
                assert lookup[tuple(up)] >= lookup[lv]


# ------------------------------------------------------------------ engine
def test_known_scores():
    assert F.score_only(0, 0, 0) == pytest.approx(14.0, abs=0.05)
    assert F.score_only(5, 5, 5) == pytest.approx(55.0, abs=0.05)
    assert F.score_only(10, 10, 10) == pytest.approx(86.0, abs=0.05)


def test_matches_skfuzzy_control_implementation():
    for s in [(2, 3, 4), (6.3, 4.2, 7.7), (9, 2, 5), (0, 10, 5), (7, 7, 7), (3.3, 3.3, 3.3)]:
        assert F.evaluate(*s).score == pytest.approx(F.evaluate_ctrl(*s), abs=0.05)


def test_deterministic_and_bounded():
    assert F.score_only(6.3, 4.2, 7.7) == F.score_only(6.3, 4.2, 7.7)
    grid = np.arange(0, 10.01, 1.0)
    vals = [F.score_only(*s) for s in itertools.product(grid, repeat=3)]
    assert min(vals) >= 0 and max(vals) <= 100


def test_high_beats_low():
    assert F.score_only(9, 9, 9) > F.score_only(1, 1, 1) + 50


@pytest.mark.parametrize("bad", [(None, 5, 5), (float("nan"), 5, 5), (-0.1, 5, 5), (5, 10.1, 5), ("x", 5, 5), (True, 5, 5), (float("inf"), 5, 5)])
def test_invalid_scores_rejected(bad):
    with pytest.raises(ValueError):
        F.evaluate(*bad)


def test_classification_thresholds():
    assert F.classify(39.99) == "Low Readiness" and F.classify(40) == "Moderate Readiness"
    assert F.classify(69.99) == "Moderate Readiness" and F.classify(70) == "High Readiness"


def test_category_never_drops_when_input_rises():
    """Documented limitation: strict score monotonicity can fail slightly; category-level on the 1-point grid must hold."""
    m = SA.monotonicity_check(step=1.0)
    assert m["category_violations"] == 0
    assert m["worst_change"] >= -SA.STRICT_TOL


# ------------------------------------------------------------------ assessment
def _all(v):
    return {i: v for i in A.IDS}


def test_aggregation_extremes():
    assert A.dimension_scores(_all(1)) == [0.0, 0.0, 0.0]
    assert A.dimension_scores(_all(5)) == [10.0, 10.0, 10.0]
    assert A.dimension_scores(_all(3)) == [5.0, 5.0, 5.0]
    assert A.baseline_score([10, 10, 10]) == 100 and A.baseline_score([0, 0, 0]) == 0


def test_questionnaire_has_15_indicators_in_3_dimensions():
    assert len(A.INDICATORS) == 15
    assert [len(A.indicators_of(d)) for d in range(3)] == [5, 5, 5]


@pytest.mark.parametrize("mutate", [lambda r: r.pop("S1"), lambda r: r.update(S1=0), lambda r: r.update(S1=6), lambda r: r.update(S1=2.5),
                                    lambda r: r.update(S1=None), lambda r: r.update(S1="3"), lambda r: r.update(S1=True)])
def test_bad_responses_rejected(mutate):
    r = _all(3); mutate(r)
    with pytest.raises(ValueError):
        A.dimension_scores(r)


# ------------------------------------------------------------------ company data
def _company(**kw):
    c = CD.CompanyData(CD.CompanyProfile("ACME", employees=50, shifts=1), CD.ProductionData(), CD.LeanPractices())
    for k, v in kw.items():
        setattr(c.production, k, v)
    return c


def test_company_validation():
    assert CD.validate(_company()) == []
    assert any("name" in e for e in CD.validate(CD.CompanyData()))
    assert CD.validate(_company(defect_rate_pct=101)) and CD.validate(_company(downtime_pct=-1))
    assert CD.validate(_company(lead_time_days=0)) and CD.validate(_company(wip_days=-3))
    assert CD.validate(_company(defect_rate_pct=None, lead_time_days=None)) == []   # Not Available accepted


def test_consistency_notes():
    resp = _all(1)
    notes = CD.consistency_notes(CD.LeanPractices(follows_5s=True), resp)
    assert len(notes) == 1
    assert CD.consistency_notes(CD.LeanPractices(follows_5s=None), resp) == []


# ------------------------------------------------------------------ recommendations / scenarios / reports
def test_recommendations_follow_weak_indicators():
    resp = _all(5); resp["P5"] = 1; resp["C4"] = 2
    out = R.generate(resp)
    assert [p["id"] for p in out["priorities"]] == ["P5", "C4"]
    assert out["priorities"][0]["urgency"] == "High"
    assert not R.generate(_all(5))["priorities"]


def test_missing_kpis_never_invented():
    out = R.generate(_all(2), _company())
    assert out["kpi_notes"] == []
    out = R.generate(_all(2), _company(defect_rate_pct=9.0))
    assert any("9%" in n for n in out["kpi_notes"])


def test_scenarios():
    df = SA.run_all()
    assert len(df) == 5
    row = df.set_index("Scenario")
    assert row.loc["High readiness", "Fuzzy category"] == "High Readiness"
    assert row.loc["Low readiness", "Fuzzy category"] == "Low Readiness"
    assert row.loc["Moderate readiness", "Fuzzy category"] == "Moderate Readiness"
    assert row.loc["Strong 5S, weak process", "Weakest dimension"] == "Process Discipline"
    assert row.loc["Strong process, weak people", "Weakest dimension"] == "People & Continuous Improvement"


def test_validation_table_has_no_failures():
    v = SA.validate_model()
    assert "FAIL" not in set(v["Result"])


def test_pdf_and_csv_exports():
    b = A.run_assessment(_company(defect_rate_pct=6.0), SA.SCENARIOS["Moderate readiness"], is_sample=True)
    pdf = RG.build_pdf(b, SA.run_all())
    assert pdf[:4] == b"%PDF" and len(pdf) > 20000
    assert "fuzzy_score" in RG.build_assessment_csv(b)
    assert "R1" in RG.build_fuzzy_csv(b) and "action" in RG.build_recommendations_csv(b)
    assert RG.build_dimension_csv(b).count("\n") == 4
