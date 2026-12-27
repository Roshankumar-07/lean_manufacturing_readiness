"""
fuzzy_model.py - Mamdani Fuzzy Inference System for Lean Manufacturing Readiness.

Inputs  : three dimension scores on [0, 10]
          (5S & Workplace Organization, Process Discipline, People & Continuous Improvement)
Output  : Lean Manufacturing Readiness Score on [0, 100]

Pipeline (all steps use scikit-fuzzy primitives and are exposed for explanation):
  1. Fuzzification        mu_term(x) via fuzz.interp_membership on trapmf/trimf curves
  2. Rule evaluation      27 IF-THEN rules, AND = min  (firing strength alpha_r)
  3. Implication          clip consequent MF at alpha_r  (min)
  4. Aggregation          max over all clipped consequents
  5. Defuzzification      centroid  (fuzz.defuzz, mode='centroid')

`evaluate_ctrl` re-implements the same system with skfuzzy.control as an
independent cross-check (used in tests).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from itertools import product

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# --------------------------------------------------------------------------
# Variable definitions
# --------------------------------------------------------------------------
DIMENSIONS = ["5S & Workplace Organization", "Process Discipline", "People & Continuous Improvement"]
DIM_SHORT = ["5S", "Process", "People"]

X_IN = np.linspace(0, 10, 201)       # input universe  (step 0.05)
Y_OUT = np.linspace(0, 100, 1001)    # output universe (step 0.1)

IN_TERMS = ["Low", "Medium", "High"]
OUT_TERMS = ["Low Readiness", "Moderate Readiness", "High Readiness"]

# (type, parameters) - input terms form a Ruspini partition (sum of memberships = 1)
IN_PARAMS = {
    "Low": ("trap", [0, 0, 2, 5]),
    "Medium": ("tri", [2, 5, 8]),
    "High": ("trap", [5, 8, 10, 10]),
}
OUT_PARAMS = {
    "Low Readiness": ("trap", [0, 0, 10, 40]),
    "Moderate Readiness": ("tri", [25, 55, 85]),
    "High Readiness": ("trap", [60, 90, 100, 100]),
}


def _mf(universe, spec):
    kind, p = spec
    return fuzz.trapmf(universe, p) if kind == "trap" else fuzz.trimf(universe, p)


MF_IN = {t: _mf(X_IN, s) for t, s in IN_PARAMS.items()}
MF_OUT = {t: _mf(Y_OUT, s) for t, s in OUT_PARAMS.items()}

# Classification thresholds (proposed, project-defined categories)
THRESH_MODERATE = 40.0
THRESH_HIGH = 70.0


def classify(score: float) -> str:
    """Project-defined readiness categories: <40 Low, 40-<70 Moderate, >=70 High."""
    if score < THRESH_MODERATE:
        return "Low Readiness"
    if score < THRESH_HIGH:
        return "Moderate Readiness"
    return "High Readiness"


# --------------------------------------------------------------------------
# Rule base (27 rules, ordinal generation)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Rule:
    rid: int
    levels: tuple          # (l1, l2, l3) each in {0,1,2} -> Low, Medium, High
    consequent: str        # one of OUT_TERMS

    @property
    def antecedent(self):
        return tuple(IN_TERMS[l] for l in self.levels)

    @property
    def text(self) -> str:
        a = self.antecedent
        return (f"IF 5S is {a[0]} AND Process is {a[1]} AND People is {a[2]} "
                f"THEN Readiness is {self.consequent.replace(' Readiness', '')}")


def output_for_total(total: int) -> str:
    """Total 0-2 -> Low, 3-4 -> Moderate, 5-6 -> High."""
    if total <= 2:
        return OUT_TERMS[0]
    if total <= 4:
        return OUT_TERMS[1]
    return OUT_TERMS[2]


def build_rules() -> list:
    return [Rule(i + 1, lv, output_for_total(sum(lv))) for i, lv in enumerate(product(range(3), repeat=3))]


RULES = build_rules()


# --------------------------------------------------------------------------
# Inference
# --------------------------------------------------------------------------
@dataclass
class FuzzyResult:
    inputs: tuple
    score: float
    category: str
    memberships: dict                       # {dimension short name: {term: mu}}
    rule_strengths: list                    # [(Rule, alpha)] for all 27 rules
    output_strength: dict                   # {output term: max alpha}
    aggregated: np.ndarray = field(repr=False, default=None)

    @property
    def fired(self):
        """Rules with alpha > 0, strongest first."""
        return sorted([(r, a) for r, a in self.rule_strengths if a > 1e-9], key=lambda t: -t[1])


def _validate(scores):
    if scores is None or len(scores) != 3:
        raise ValueError("Exactly three dimension scores are required.")
    out = []
    for name, s in zip(DIMENSIONS, scores):
        if s is None or isinstance(s, bool):
            raise ValueError(f"Missing score for '{name}'.")
        try:
            v = float(s)
        except (TypeError, ValueError):
            raise ValueError(f"Score for '{name}' is not numeric: {s!r}")
        if math.isnan(v) or math.isinf(v):
            raise ValueError(f"Score for '{name}' is not a finite number.")
        if not 0.0 <= v <= 10.0:
            raise ValueError(f"Score for '{name}' = {v} is outside the valid range 0-10.")
        out.append(v)
    return tuple(out)


def fuzzify(score: float) -> dict:
    return {t: float(fuzz.interp_membership(X_IN, MF_IN[t], score)) for t in IN_TERMS}


def evaluate(s1, s2, s3) -> FuzzyResult:
    """Run the full Mamdani inference for three dimension scores (each 0-10)."""
    scores = _validate((s1, s2, s3))
    mu = [fuzzify(s) for s in scores]
    strengths = []
    for r in RULES:
        alpha = min(mu[d][IN_TERMS[l]] for d, l in enumerate(r.levels))   # AND = min
        strengths.append((r, alpha))
    out_strength = {t: 0.0 for t in OUT_TERMS}
    aggregated = np.zeros_like(Y_OUT)
    for r, alpha in strengths:
        out_strength[r.consequent] = max(out_strength[r.consequent], alpha)
        aggregated = np.fmax(aggregated, np.fmin(alpha, MF_OUT[r.consequent]))  # clip + max-aggregate
    score = float(fuzz.defuzz(Y_OUT, aggregated, "centroid"))
    score = min(100.0, max(0.0, score))
    return FuzzyResult(
        inputs=scores, score=score, category=classify(score),
        memberships={DIM_SHORT[i]: mu[i] for i in range(3)},
        rule_strengths=strengths, output_strength=out_strength, aggregated=aggregated,
    )


def score_only(s1, s2, s3) -> float:
    return evaluate(s1, s2, s3).score


def improvement_potential(scores, target: float = 8.0) -> list:
    """Gain in fuzzy score when each dimension alone is raised to `target` (default 8/10 = 'High').
    Dimensions already at or above the target give 0. Tiny numerical noise is rounded away."""
    base = score_only(*scores)
    gains = []
    for i in range(3):
        s = list(scores)
        s[i] = max(s[i], target)
        gains.append(round(score_only(*s) - base, 6))
    return gains


def sensitivity_curve(scores, dim_index: int, points: int = 41):
    """Vary one dimension 0..10 holding the others fixed; return (x, fuzzy score)."""
    xs = np.linspace(0, 10, points)
    ys = []
    for x in xs:
        s = list(scores)
        s[dim_index] = float(x)
        ys.append(score_only(*s))
    return xs, np.array(ys)


def interpret(result: FuzzyResult, top: int = 3) -> list:
    """Plain-language explanation of how memberships and rules produced the score."""
    lines = []
    for name, full in zip(DIM_SHORT, DIMENSIONS):
        m = result.memberships[name]
        parts = ", ".join(f"{t} {m[t]:.2f}" for t in IN_TERMS if m[t] > 1e-9)
        lines.append(f"{full} = {result.inputs[DIM_SHORT.index(name)]:.2f}/10 is fuzzified as: {parts}.")
    for r, a in result.fired[:top]:
        lines.append(f"Rule R{r.rid} fired with strength {a:.2f}: {r.text}.")
    os_ = ", ".join(f"{t.replace(' Readiness', '')} {v:.2f}" for t, v in result.output_strength.items() if v > 1e-9)
    lines.append(f"Aggregated output activation: {os_}. Centroid defuzzification gives {result.score:.1f}/100 "
                 f"({result.category}).")
    return lines


# --------------------------------------------------------------------------
# Independent cross-check with skfuzzy.control
# --------------------------------------------------------------------------
_CTRL_CACHE = {}


def _ctrl_system():
    if "sim" in _CTRL_CACHE:
        return _CTRL_CACHE["sim"]
    ants = []
    for name in DIM_SHORT:
        a = ctrl.Antecedent(X_IN, name)
        for t in IN_TERMS:
            a[t] = MF_IN[t]
        ants.append(a)
    out = ctrl.Consequent(Y_OUT, "Readiness", defuzzify_method="centroid")
    for t in OUT_TERMS:
        out[t] = MF_OUT[t]
    rules = [ctrl.Rule(ants[0][r.antecedent[0]] & ants[1][r.antecedent[1]] & ants[2][r.antecedent[2]],
                       out[r.consequent]) for r in RULES]
    _CTRL_CACHE["sys"] = ctrl.ControlSystem(rules)
    _CTRL_CACHE["sim"] = None
    return None


def evaluate_ctrl(s1, s2, s3) -> float:
    """Same system via skfuzzy.control (fresh simulation each call to avoid state carry-over)."""
    scores = _validate((s1, s2, s3))
    _ctrl_system()
    sim = ctrl.ControlSystemSimulation(_CTRL_CACHE["sys"])
    for name, s in zip(DIM_SHORT, scores):
        sim.input[name] = s
    sim.compute()
    return float(sim.output["Readiness"])
