# Project Proposal (one page)

**Title:** Lean Manufacturing Readiness Assessment using Fuzzy Logic
**Course:** IM244AI – Operations Management Laboratory | **Department:** Industrial Engineering & Management
**Institution:** RV College of Engineering, Bengaluru | **Academic year:** 2026–27
**Team (3 students):** *(names and USNs)* | **Faculty guide:** *(name)*

**Problem.** Companies starting Lean need to know where they stand, but checklist scores hide interactions between dimensions and give no clear priorities.

**Objectives.** (1) Define a 15-indicator, three-dimension Lean readiness framework (5S & Workplace Organization, Process Discipline, People & Continuous Improvement). (2) Build a Mamdani fuzzy inference system (3 inputs, 27 rules, centroid output 0–100). (3) Develop a company-specific Streamlit application. (4) Produce strengths, weaknesses, prioritized recommendations and a three-stage roadmap. (5) Compare with an equal-weight baseline and test the model logically.

**Methodology.** Company profile, production data and 15 questionnaire ratings (1–5) are collected. Ratings are normalized to three 0–10 dimension scores, fuzzified (Low/Medium/High), evaluated by 27 IF–THEN rules (min/max operators) and defuzzified by centroid. Readiness classes (0–39 Low, 40–69 Moderate, 70–100 High) are project-defined. Operational KPIs support recommendations but are not fuzzy inputs.

**Tools.** Python, Streamlit, NumPy, Pandas, scikit-fuzzy, Matplotlib, Plotly, ReportLab.

**Deliverables.** Working web application, PDF/CSV assessment reports, five illustrative scenarios with comparison and sensitivity analysis, test suite, project documentation.

**Proposed schedule.** Framework and model design; fuzzy engine and testing; questionnaire and forms; dashboard and recommendations; reports and scenario analysis; testing, documentation, submission.

**Limitations (stated up front).** Self-assessed data; project-defined thresholds; no empirical validation against real-world data is claimed.

**Key references.** Zadeh (1965); Mamdani & Assilian (1975); Womack & Jones (2003); Ohno (1988).
