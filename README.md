# Lean Manufacturing Readiness Assessment using Fuzzy Logic

IM244AI – Operations Management Laboratory (PBL), Dept. of Industrial Engineering & Management, RV College of Engineering, Bengaluru, 2026–27.

A company-specific Streamlit application with a 3D glassmorphic UI, **Dark / Light Mode** toggle, **3-Pillar Video Learning Center**, and interactive **3D WebGL visualizations**. The user enters company information and rates 15 Lean indicators; a Mamdani fuzzy inference system (`scikit-fuzzy`, 27 rules, centroid defuzzification) returns a readiness score (0–100), dimension analysis, strengths and weaknesses, prioritized recommendations, a three-stage roadmap, and PDF/CSV reports.

## Quick start

```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
python -m pytest tests -q                            # optional: run the 33 tests (pip install pytest)
```

Tested on Python 3.12 and Python 3.14 with the pinned versions in `requirements.txt`.

## Using the app

1. **Home / Overview:** project summary, 3-pillar visual cards, interactive 3D fuzzy surface preview, and quick illustrative sample loader.
2. **Learn the 3 Pillars (Videos):** shop-floor photo guides, 5-indicator checklists, curated explainer videos for **5S**, **Process Discipline**, and **People & Continuous Improvement**, plus local/uploaded video support.
3. **Company Profile** and **Manufacturing Data:** enter your data. Optional KPIs can be marked *Not Available* (never estimated).
4. **Lean Assessment Questionnaire:** answer all 15 indicators (1 = Very Poor … 5 = Excellent), with inline pillar photos and explainer videos.
5. **Fuzzy Logic & 3D Surface:** membership functions, 27-rule base, interactive 3D inference surface, fuzzification, and rule activation.
6. **Readiness Dashboard:** 3D score orb, interactive 3D readiness surface & 3D pillar space, gauge, radar, bar, heatmap, baseline-vs-fuzzy, sensitivity, priorities, and scenario comparison. Save to history.
7. **Improvement Roadmap:** strengths, weaknesses, prioritized actions, and three-horizon roadmap.
8. **Assessment History and Reports:** PDF report and CSV downloads, saved assessments, scenario testing, and logical model validation.

## Structure

```
app.py  fuzzy_model.py  assessment.py  company_data.py  recommendations.py
visualization.py  report_generator.py  scenario_analysis.py  learning_videos.py
.streamlit/config.toml           default theme configuration
data/sample_assessments.csv        illustrative scenarios (sample data)
assets/diagrams/                   workflow, framework, architecture, rule example
assets/images/                     hero.jpg & pillar images (+ ATTRIBUTION.md)
assets/videos/                     optional local training videos (5s/, process/, people/)
outputs/charts, outputs/reports    generated charts / reports
tests/test_model.py                33 unit tests
PROJECT_DOCUMENTATION.md           full technical documentation
PROJECT_PROPOSAL.md / .pdf         one-page project proposal
```

## Important notes

* The fuzzy inputs come only from the 15 indicators. KPIs and profile data customize recommendations and consistency notes.
* Readiness categories (0–39 Low, 40–69 Moderate, 70–100 High) are proposed project-defined thresholds.
* The model has **not** been validated against real-world data. Known limitations (small non-monotonic effects, plateaus, score range of about 14–86) are documented in `PROJECT_DOCUMENTATION.md` §12.
* Assessment history is stored locally in `outputs/assessment_history.csv` (git-ignored).
