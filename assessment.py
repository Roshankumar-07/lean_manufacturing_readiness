"""
assessment.py - 15-indicator Lean questionnaire and transparent aggregation.

Aggregation (equal weights, documented):
    m_d = (1/5) * sum of the five 1-5 responses of dimension d
    S_d = (m_d - 1) / 4 * 10          -> normalised dimension score in [0, 10]
    Baseline B = (S_1 + S_2 + S_3) / 3 * 10   -> comparison only, never the main result
"""
from __future__ import annotations

from dataclasses import dataclass

from fuzzy_model import DIMENSIONS

SCALE = {1: "Very Poor", 2: "Poor", 3: "Average", 4: "Good", 5: "Excellent"}


@dataclass(frozen=True)
class Indicator:
    iid: str
    dim: int          # 0=5S, 1=Process, 2=People
    name: str
    question: str
    explanation: str


INDICATORS = [
    # ---- A. 5S and Workplace Organization
    Indicator("S1", 0, "Sort (Seiri)", "How well are unnecessary items (tools, materials, WIP, old fixtures) removed from work areas?",
              "Red-tagging, a defined disposal process, and only needed items at the point of use indicate a high rating."),
    Indicator("S2", 0, "Set in Order (Seiton)", "How systematically are tools, materials and equipment arranged and labelled?",
              "Fixed locations, shadow boards, floor markings and labels that let anyone find or return an item in seconds."),
    Indicator("S3", 0, "Shine (Seiso)", "How clean and well-maintained are workstations, machines and floors?",
              "Cleaning is part of daily routine, with defined responsibilities; leaks and dirt are treated as signals of problems."),
    Indicator("S4", 0, "Standardize (Seiketsu)", "How well are standard procedures for keeping the workplace organised documented and visible?",
              "Written/visual 5S standards, checklists and agreed 'normal condition' photos exist for every area."),
    Indicator("S5", 0, "Sustain (Shitsuke)", "How consistently are 5S practices maintained over time, with audits and follow-up?",
              "Regular scheduled audits, scoring, corrective actions and no slide-back after the initial clean-up."),
    # ---- B. Process Discipline
    Indicator("P1", 1, "Standardized work", "How widely are documented standard work instructions used and followed on the shop floor?",
              "Operators follow the same agreed method, sequence and cycle time; instructions are current and at the workstation."),
    Indicator("P2", 1, "Waste identification", "How well does the company identify and track production waste (defects, waiting, overproduction, transport, inventory, motion, over-processing)?",
              "Teams can name the seven wastes, walk the process to find them, and keep a log of waste-reduction actions."),
    Indicator("P3", 1, "Material & workflow efficiency", "How smooth and efficient are material flow and workflow (layout, handling, queues, stoppages)?",
              "Short travel distances, limited waiting and WIP, balanced stations, and visible flow of material."),
    Indicator("P4", 1, "Process consistency", "How consistent and predictable are process outcomes from shift to shift and batch to batch?",
              "Low variation in cycle time and output, stable set-ups, and process parameters that are controlled and recorded."),
    Indicator("P5", 1, "Quality control & defect prevention", "How effective are quality controls and defect-prevention methods (checks at source, error-proofing, root-cause analysis)?",
              "Problems are caught where they occur, mistake-proofing (poka-yoke) is used, and defects trigger root-cause action."),
    # ---- C. People and Continuous Improvement
    Indicator("C1", 2, "Employee Lean awareness", "How well do employees understand Lean principles and why they matter for their own work?",
              "Operators and supervisors can explain value, waste and flow in their own words."),
    Indicator("C2", 2, "Employee training", "How regular and effective is training in Lean tools and problem solving?",
              "Planned training for new and existing staff, with skills records and on-the-job coaching."),
    Indicator("C3", 2, "Kaizen participation", "How actively do employees take part in Kaizen / small-improvement activities?",
              "Improvement events or daily kaizen are routine and involve shop-floor staff, not only engineers."),
    Indicator("C4", 2, "Suggestion system", "How effective is the employee suggestion system (ease of submitting, review, feedback, implementation)?",
              "Suggestions are easy to give, answered promptly, and a visible share is implemented and recognised."),
    Indicator("C5", 2, "Management commitment", "How strongly does management lead, resource and take part in Lean and improvement efforts?",
              "Leaders visit the shop floor, review improvement KPIs regularly, and allocate time and budget."),
]

IDS = [i.iid for i in INDICATORS]
BY_ID = {i.iid: i for i in INDICATORS}


def indicators_of(dim: int):
    return [i for i in INDICATORS if i.dim == dim]


def validate_responses(responses: dict) -> dict:
    """Return clean {id: int}. Raises ValueError for missing/invalid answers."""
    if not isinstance(responses, dict):
        raise ValueError("Responses must be a dict of indicator id -> rating.")
    missing = [i for i in IDS if i not in responses or responses[i] is None]
    if missing:
        raise ValueError(f"Missing responses for: {', '.join(missing)}")
    clean = {}
    for k in IDS:
        v = responses[k]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v) or int(v) not in SCALE:
            raise ValueError(f"Invalid rating for {k}: {v!r}. Use an integer 1-5.")
        clean[k] = int(v)
    return clean


def dimension_means(responses: dict) -> list:
    r = validate_responses(responses)
    return [sum(r[i.iid] for i in indicators_of(d)) / 5 for d in range(3)]


def dimension_scores(responses: dict) -> list:
    """Normalised dimension scores S_d in [0, 10]."""
    return [(m - 1) / 4 * 10 for m in dimension_means(responses)]


def baseline_score(scores) -> float:
    """Equal-weight arithmetic baseline on 0-100 (comparison only)."""
    return sum(scores) / 3 * 10


def indicator_gaps(responses: dict) -> dict:
    r = validate_responses(responses)
    return {k: 5 - v for k, v in r.items()}


def strengths_weaknesses(responses: dict, strong_at: int = 4, weak_at: int = 2):
    """Indicators rated >= 4 are strengths; <= 2 weaknesses. Rating 3 is neutral ('average')."""
    r = validate_responses(responses)
    strong = [BY_ID[k] for k in IDS if r[k] >= strong_at]
    weak = [BY_ID[k] for k in IDS if r[k] <= weak_at]
    return strong, weak


def run_assessment(company, responses: dict, is_sample: bool = False) -> dict:
    """Run the complete pipeline and return one result bundle used by the dashboard, PDF and CSV."""
    import datetime as _dt
    import fuzzy_model as fm
    import recommendations as rc
    from company_data import consistency_notes

    r = validate_responses(responses)
    means = dimension_means(r)
    scores = dimension_scores(r)
    res = fm.evaluate(*scores)
    strong, weak = strengths_weaknesses(r)
    return {
        "date": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "company": company, "responses": r, "means": means, "scores": scores,
        "fuzzy": res, "baseline": baseline_score(scores),
        "interpretation": fm.interpret(res),
        "strengths": strong, "weaknesses": weak,
        "recs": rc.generate(r, company),
        "consistency": consistency_notes(company.practices, r) if company is not None else [],
        "is_sample": is_sample,
    }
