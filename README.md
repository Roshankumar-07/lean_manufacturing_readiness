# Lean Manufacturing Readiness Assessment using Fuzzy Logic

IM244AI – Operations Management Laboratory (PBL), Dept. of Industrial Engineering & Management, RV College of Engineering, Bengaluru, 2026–27.

A company-specific Streamlit application. The user enters company information and rates 15 Lean indicators; a Mamdani fuzzy inference system (scikit-fuzzy, 27 rules, centroid defuzzification) returns a readiness score (0–100), dimension analysis, strengths and weaknesses, prioritized recommendations, a three-stage roadmap, and PDF/CSV reports.

## Quick start

```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
python -m pytest tests -q                            # optional: run the 33 tests (pip install pytest)
```

Tested on Python 3.12 with the pinned versions in `requirements.txt`.

## Using the app

1. **Home:** overview; optionally load an *illustrative sample* (clearly labelled as demonstration data).
2. **Company Profile** and **Manufacturing Data:** enter your data. Optional KPIs can be marked *Not Available* (never estimated).
3. **Questionnaire:** answer all 15 indicators (1 = Very Poor … 5 = Excellent).
4. **Fuzzy Logic Analysis:** membership functions, 27-rule base, your fuzzification and rule activation.
5. **Dashboard:** score, gauge, radar, heatmap, baseline-vs-fuzzy, sensitivity, priorities, scenario comparison. Save to history.
6. **Recommendations:** strengths, weaknesses, prioritized actions, roadmap.
7. **History and Reports:** PDF report and CSV downloads, saved assessments, scenario testing and model validation.

## Structure

```
app.py  fuzzy_model.py  assessment.py  company_data.py  recommendations.py
visualization.py  report_generator.py  scenario_analysis.py
data/sample_assessments.csv        illustrative scenarios (sample data)
assets/diagrams/                   workflow, framework, architecture, rule example
assets/images/                     put hero.jpg here (+ ATTRIBUTION.md)
outputs/charts, outputs/reports    generated charts / reports
tests/test_model.py                33 tests
PROJECT_DOCUMENTATION.md           full technical documentation
PROJECT_PROPOSAL.md / .pdf         one-page project proposal
```

## Important notes

* The fuzzy inputs come only from the 15 indicators. KPIs and profile data customize recommendations and consistency notes.
* Readiness categories (0–39 Low, 40–69 Moderate, 70–100 High) are proposed project-defined thresholds.
* The model has **not** been validated against real-world data. Known limitations (small non-monotonic effects, plateaus, score range of about 14–86) are documented in `PROJECT_DOCUMENTATION.md` §12.
* Photographs: none are bundled. Add `assets/images/hero.jpg` from a properly licensed source and record it in `assets/images/ATTRIBUTION.md`.
* Assessment history is stored in `outputs/assessment_history.csv`.
