# Lean Manufacturing Readiness Assessment using Fuzzy Logic

**Course:** IM244AI – Operations Management Laboratory (PBL) | **Department:** Industrial Engineering & Management
**Institution:** RV College of Engineering, Bengaluru | **Academic year:** 2026–27 | **Team size:** 3

Team members: *(add names and USNs)*

All numerical results in this document were produced by the code in this project (`python -m pytest tests -q` passes: 33 tests). Scenario data are **illustrative sample data**, not real company results.

---

## 1. Introduction

Lean manufacturing aims to deliver value while removing waste. Companies often ask a practical question before starting a Lean programme: *how ready are we?* Readiness depends on several qualitative factors (workplace discipline, process discipline, people and management) that are naturally described in words such as "poor", "average" or "good". Fuzzy logic (Zadeh, 1965) represents such linguistic judgements mathematically, so it suits readiness assessment better than a hard threshold.

This project builds a company-specific web application. A manufacturing professional enters company information and rates 15 Lean indicators. A Mamdani fuzzy inference system converts the ratings into a readiness score (0–100), which is accompanied by dimension analysis, strengths, weaknesses, a prioritized roadmap and exportable reports.

## 2. Problem Definition

Simple checklists add up scores and treat 4.9 and 5.1 out of 10 as completely different, hide interactions between dimensions, and rarely say *what to do first*. The problem is to design a transparent, reproducible method that (i) takes a company's own responses, (ii) aggregates them into a small number of interpretable dimensions, (iii) infers an overall readiness level with a rule base a Lean practitioner can read, and (iv) turns the result into specific, prioritized actions.

## 3. Objectives

1. Define a three-dimension, 15-indicator Lean readiness framework.
2. Implement a Mamdani fuzzy inference system (3 inputs, 27 rules) with scikit-fuzzy.
3. Build a Streamlit decision-support application driven by the company's actual inputs.
4. Generate strengths, weaknesses, priorities and a three-stage roadmap from the responses.
5. Compare the fuzzy output with an equal-weight arithmetic baseline.
6. Test the model logically (determinism, bounds, monotonicity, invalid inputs) and report limitations honestly.
7. Export a PDF report and CSV files.

## 4. Proposed Assessment Framework

| Dimension | Indicators (each rated 1–5) |
|---|---|
| **A. 5S & Workplace Organization** | S1 Sort, S2 Set in Order, S3 Shine, S4 Standardize, S5 Sustain |
| **B. Process Discipline** | P1 Standardized work, P2 Waste identification, P3 Material & workflow efficiency, P4 Process consistency, P5 Quality control & defect prevention |
| **C. People & Continuous Improvement** | C1 Lean awareness, C2 Training, C3 Kaizen participation, C4 Suggestion system, C5 Management commitment |

Scale: 1 Very Poor, 2 Poor, 3 Average, 4 Good, 5 Excellent. Each question carries a short "what to look for" explanation in the application.

![Assessment framework](assets/diagrams/framework.png)

**Data separation.** Only the 15 indicators feed the fuzzy model. Company profile data (industry, size, products, shifts) and operational KPIs (lead time, downtime %, defect %, WIP days, volume) are *supporting evidence*: they customize recommendations and trigger consistency notes. KPIs are deliberately excluded from the fuzzy calculation because no defensible, industry-independent normalization exists for them. Missing KPIs are stored as "Not Available" and never estimated.

![Architecture](assets/diagrams/architecture.png)

## 5. Lean Manufacturing Concepts

* **Lean thinking** centres on specifying value, mapping the value stream, creating flow, establishing pull and pursuing perfection (Womack & Jones, 2003).
* **Waste (muda).** The Toyota Production System identifies seven wastes: overproduction, waiting, transport, over-processing, inventory, motion and defects (Ohno, 1988).
* **5S** (Sort, Set in order, Shine, Standardize, Sustain) creates the orderly, visible workplace on which stable standard work depends.
* **Standardized work** is the documented best-known method; it is the baseline for improvement.
* **Quality at source / poka-yoke** prevents defects where they arise (Shingo, 1986).
* **Kaizen** is continuous, incremental improvement involving all employees; it needs trained people, suggestion channels and management commitment (Liker, 2004).

## 6. Fuzzy Logic Fundamentals

A fuzzy set A on a universe X assigns each x a membership degree μ_A(x) ∈ [0,1] (Zadeh, 1965). A linguistic variable (here "5S score") has terms such as Low, Medium and High, each a fuzzy set. A Mamdani system (Mamdani & Assilian, 1975) has four steps: fuzzification of crisp inputs, evaluation of IF–THEN rules, aggregation of rule outputs, and defuzzification to a crisp number. See Ross (2010) for a textbook treatment.

![Fuzzy workflow](assets/diagrams/workflow.png)

## 7. Mathematical Formulation

**7.1 Questionnaire aggregation (equal weights).** For dimension *d* with responses *r*<sub>d,1..5</sub> ∈ {1,…,5}:

$$m_d=\frac{1}{5}\sum_{i=1}^{5} r_{d,i},\qquad S_d=\frac{m_d-1}{4}\times 10\in[0,10]$$

Equal weights are used because the project has no empirical basis for unequal weights.

**7.2 Baseline (comparison only).** $B=\dfrac{S_1+S_2+S_3}{3}\times 10 \in [0,100]$.

**7.3 Inference.** For rule *r* with antecedent terms *A*<sub>r,1..3</sub> and consequent *C*<sub>r</sub>:

1. Fuzzification: μ<sub>A,d</sub> = membership of *S*<sub>d</sub> in each term.
2. Firing strength (AND = min): $\alpha_r=\min_{d}\mu_{A_{r,d}}(S_d)$
3. Implication (clipping): $\mu'_r(y)=\min\big(\alpha_r,\mu_{C_r}(y)\big)$
4. Aggregation (max): $\mu_{agg}(y)=\max_r \mu'_r(y)$
5. Defuzzification (centroid):

$$Y^*=\frac{\int_0^{100} y\,\mu_{agg}(y)\,dy}{\int_0^{100}\mu_{agg}(y)\,dy}$$

(computed numerically on a 0.1-point grid with `skfuzzy.defuzz`).

**7.4 Classification (proposed, project-defined).** Low Readiness: $Y^*<40$; Moderate: $40\le Y^*<70$; High: $Y^*\ge 70$. These thresholds are a modelling choice, not an established standard.

**7.5 Priority metrics.** Indicator gap $g_i=5-r_i$. Dimension improvement potential is the change in $Y^*$ if that dimension alone were raised to 8/10. Recommendations are ranked by $g_i$, ties broken by that potential.

## 8. Membership Functions

Input terms are identical for the three dimensions (universe 0–10) and form a Ruspini partition (memberships sum to 1 everywhere, verified in `tests/test_model.py`).

| Term | Shape | Parameters |
|---|---|---|
| Low | trapezoid | (0, 0, 2, 5) |
| Medium | triangle | (2, 5, 8) |
| High | trapezoid | (5, 8, 10, 10) |

Output terms (universe 0–100):

| Term | Shape | Parameters |
|---|---|---|
| Low Readiness | trapezoid | (0, 0, 10, 40) |
| Moderate Readiness | triangle | (25, 55, 85) |
| High Readiness | trapezoid | (60, 90, 100, 100) |

![Input membership functions](outputs/charts/input_mfs.png)
![Output membership functions](outputs/charts/output_mfs.png)

I tested alternative breakpoints in a small random search (40 candidates, scored on rule-violation counts). The values above gave the fewest strict-monotonicity violations, so they were kept.

## 9. Fuzzy Rule Base

Low, Medium, High are mapped to ordinal levels 0, 1, 2 and the level total *T* = ℓ₁+ℓ₂+ℓ₃ determines the output: T ≤ 2 → Low, 3–4 → Moderate, 5–6 → High. All 3³ = 27 combinations become explicit rules, each of the form

`IF 5S is High AND Process is Low AND People is Medium THEN Readiness is Moderate`

| T | Output | Number of rules |
|---|---|---|
| 0–2 | Low | 10 |
| 3–4 | Moderate | 13 |
| 5–6 | High | 4 |

**Assumptions and consequences.**

* The rule base is *compensatory*: only the sum matters, so a strong dimension partly offsets a weak one. A company with strong 5S and weak process discipline can therefore receive the same score as a uniformly average company (55 in the scenarios below).
* It is *conservative* for High readiness: all four High rules need at least two High inputs.
* It is monotone by construction (checked in the tests). The full table of 27 rules is shown on page 5 of the application and exported with each assessment.

![Example rule](assets/diagrams/rule_example.png)

## 10. Python Implementation

| File | Role |
|---|---|
| `fuzzy_model.py` | Membership functions, 27 rules, step-by-step Mamdani inference with scikit-fuzzy primitives, explanation trace, improvement potential, sensitivity curve. `evaluate_ctrl()` re-implements the same system with `skfuzzy.control` as an independent cross-check (agreement within 0.05 points is tested). |
| `assessment.py` | The 15 indicators with explanations, validation, aggregation, baseline, `run_assessment()` pipeline. |
| `company_data.py` | Typed company inputs, range/unit validation, "Not Available" handling, declared-practice vs. questionnaire consistency notes. |
| `recommendations.py` | Indicator-driven action library, ranking, context notes (production system, industry, size, shifts) and KPI notes. |
| `scenario_analysis.py` | Five illustrative scenarios, sensitivity, logical validation. |
| `visualization.py` | Matplotlib charts/diagrams (PDF, docs) and Plotly charts (dashboard). |
| `report_generator.py` | ReportLab PDF and CSV exports. |
| `app.py` | Streamlit interface with eight pages. |

Run: `pip install -r requirements.txt` then `streamlit run app.py`.

**KPI screening triggers** used in recommendations (defect ≥ 5 %, downtime ≥ 10 %, WIP ≥ 10 days, lead time ≥ 14 days) are project-chosen review triggers, *not* industry benchmarks.

## 11. Results and Analysis

### 11.1 Scenario testing (illustrative sample data)

| Scenario | 5S | Process | People | Fuzzy score | Category | Baseline | Fuzzy − Baseline | Weakest dimension |
|---|---|---|---|---|---|---|---|---|
| High readiness | 9.0 | 8.5 | 9.0 | 86.0 | High | 88.3 | −2.3 | Process Discipline |
| Moderate readiness | 5.0 | 5.5 | 5.0 | 55.0 | Moderate | 51.7 | +3.3 | 5S & Workplace Organization |
| Low readiness | 1.5 | 2.0 | 0.0 | 14.0 | Low | 11.7 | +2.3 | People & Continuous Improvement |
| Strong 5S, weak process | 9.0 | 2.0 | 5.0 | 55.0 | Moderate | 53.3 | +1.7 | Process Discipline |
| Strong process, weak people | 5.0 | 9.0 | 1.5 | 55.0 | Moderate | 51.7 | +3.3 | People & Continuous Improvement |

![Scenario comparison](outputs/charts/scenario_comparison.png)
![Baseline vs fuzzy](outputs/charts/baseline_vs_fuzzy.png)

### 11.2 Why fuzzy and baseline differ

* **Range compression.** Centroid defuzzification of the unclipped Low and High sets gives 14 and 86, so fuzzy scores stay between about 14 and 86 even for all-1 or all-5 responses. Very low profiles are lifted and very high profiles are pulled down relative to the baseline.
* **Plateaus.** The mid-range scenarios all give 55, because the Moderate output set peaks at 55. The fuzzy score therefore does not distinguish *how* the readiness is composed; the dimension scores, weakest-dimension finding and recommendations do.
* **Non-linearity.** Between plateaus the fuzzy score changes steeply (see the sensitivity graph), so small changes near a category boundary can change the classification.

![Sensitivity example](outputs/charts/sensitivity_example.png)

### 11.3 Recommendations

For each scenario the engine returns ranked weak indicators and a three-stage roadmap. For example, in the "Strong 5S, weak process" scenario the top-ranked items are P4 (Process consistency, rated 1), then P1, P2, P3 and P5 (rated 2), and the roadmap proposes documenting standard work, training supervisors on the seven wastes, and defining quality checks at source as immediate actions. No improvement percentage is promised.

## 12. Model Testing and Limitations

### 12.1 Logical validation (reproduced by `scenario_analysis.validate_model()`)

| Check | Result | Detail |
|---|---|---|
| Determinism | PASS | identical inputs give identical outputs |
| Output within 0–100 | PASS | 9,261 grid points: min 14.00, max 86.00 |
| High inputs > low inputs | PASS | (9,9,9) → 86.0; (1,1,1) → 14.0 |
| Category-level monotonicity | PASS | no readiness category drop in 3,630 single-input increases |
| Strict score monotonicity | **KNOWN LIMITATION** | 99 of 3,630 one-point increases lowered the score slightly; worst drop 1.56 points, never across a category |
| Improving the weakest dimension helps | **KNOWN LIMITATION** | raising it by one rating level (+2.5 pts) over 1,304 profiles: mean gain 9.0; score rose in 78 %, flat in most of the rest; the category dropped in 18 profiles |
| Invalid / missing inputs rejected | PASS | 6 of 6 invalid inputs raise an error |
| Incomplete questionnaire rejected | PASS | missing answers raise an error |

### 12.2 Limitations

1. **Non-monotonic artefacts.** Two mechanisms cause small local decreases: the centroid of a *clipped* asymmetric edge set shifts with clipping height (drops ≤ 1.6 points), and max-aggregation dips where adjacent input sets cross while two rules map to the same output term (18 profiles in the grid where the category fell after a +2.5-point improvement). A product-implication or bounded-sum aggregation would remove these, at the cost of departing from the standard min/max Mamdani operators requested for this project. This is a candidate for future work.
2. **Plateaus and compensation** of the ordinal rule base (Section 9).
3. **Self-assessment bias.** Ratings are subjective; the application flags mismatches between declared practices and ratings but cannot verify them.
4. **Equal weights** and **project-defined thresholds** (40/70) are assumptions.
5. **No empirical validation.** There is no real-world reference data, so **no accuracy or predictive validity is claimed**. The logical checks above test internal consistency only.
6. **Rule-base and membership design** were chosen for interpretability; other designs are possible.

## 13. Conclusion and Future Scope

The project delivers a working, company-specific Lean readiness assessment built on a transparent Mamdani fuzzy model with a full 27-rule base, an interpretable questionnaire, prioritized recommendations and exportable reports. Its logical behaviour is documented, including its limitations.

**Future scope:** collect real assessments (with consent) and compare scores against independent expert audits; calibrate membership functions and weights (for example by AHP or expert elicitation); try product implication or Sugeno-type outputs; use operational KPIs in the model once justified normalizations exist; add trend tracking per company; add a multilingual interface.

## 14. References

The references below are standard, widely cited works. They could not be looked up online while building this project, so **please verify edition, year and page details against the originals before submission.**

1. Zadeh, L. A. (1965). Fuzzy sets. *Information and Control*, 8(3), 338–353.
2. Mamdani, E. H., & Assilian, S. (1975). An experiment in linguistic synthesis with a fuzzy logic controller. *International Journal of Man-Machine Studies*, 7(1), 1–13.
3. Ross, T. J. (2010). *Fuzzy Logic with Engineering Applications* (3rd ed.). Wiley.
4. Womack, J. P., & Jones, D. T. (2003). *Lean Thinking: Banish Waste and Create Wealth in Your Corporation* (revised ed.). Free Press.
5. Womack, J. P., Jones, D. T., & Roos, D. (1990). *The Machine That Changed the World*. Rawson Associates.
6. Ohno, T. (1988). *Toyota Production System: Beyond Large-Scale Production*. Productivity Press.
7. Liker, J. K. (2004). *The Toyota Way: 14 Management Principles from the World's Greatest Manufacturer*. McGraw-Hill.
8. Shingo, S. (1986). *Zero Quality Control: Source Inspection and the Poka-Yoke System*. Productivity Press.
9. scikit-fuzzy documentation and source: https://github.com/scikit-fuzzy/scikit-fuzzy
10. Streamlit documentation: https://docs.streamlit.io
