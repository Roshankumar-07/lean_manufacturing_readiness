"""
company_data.py - typed company inputs, validation and 'Not Available' handling.

Operational KPIs are SUPPORTING EVIDENCE only: they customise recommendations and
feed consistency checks but never enter the fuzzy calculation. Missing KPIs are
stored as None and are never imputed.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional

INDUSTRIES = ["Automotive & Auto Components", "Machinery & Capital Goods", "Electrical & Electronics",
              "Textiles & Apparel", "Food & Beverage Processing", "Pharmaceuticals & Chemicals",
              "Metals, Casting & Forging", "Plastics & Rubber", "Furniture & Wood Products",
              "Aerospace & Defence", "Other Manufacturing"]
SIZES = ["Micro (<10 employees)", "Small (10-49)", "Medium (50-249)", "Large (250+)"]
PRODUCTION_SYSTEMS = ["Job production", "Batch production", "Mass production", "Continuous production"]
PRACTICE_KEYS = {
    "follows_5s": "Follows 5S",
    "standard_work": "Has standardized work",
    "kaizen": "Conducts Kaizen activities",
    "lean_training": "Employees receive Lean training",
    "waste_identification": "Practices waste identification",
    "visual_management": "Uses visual management",
}


@dataclass
class CompanyProfile:
    name: str = ""
    industry: str = INDUSTRIES[0]
    size: str = SIZES[1]
    location: str = ""
    products: str = ""
    processes: str = ""
    employees: int = 0
    shifts: int = 1


@dataclass
class ProductionData:
    system: str = PRODUCTION_SYSTEMS[1]
    volume_per_month: Optional[float] = None      # units / month
    lead_time_days: Optional[float] = None        # days (order to dispatch)
    downtime_pct: Optional[float] = None          # % of scheduled production time
    defect_rate_pct: Optional[float] = None       # % of output rejected / reworked
    wip_days: Optional[float] = None              # days of WIP + inventory cover


@dataclass
class LeanPractices:
    """Each flag: True / False / None (Not Available)."""
    follows_5s: Optional[bool] = None
    standard_work: Optional[bool] = None
    kaizen: Optional[bool] = None
    lean_training: Optional[bool] = None
    waste_identification: Optional[bool] = None
    visual_management: Optional[bool] = None


@dataclass
class CompanyData:
    profile: CompanyProfile = field(default_factory=CompanyProfile)
    production: ProductionData = field(default_factory=ProductionData)
    practices: LeanPractices = field(default_factory=LeanPractices)

    def to_flat(self) -> dict:
        d = {}
        for prefix, obj in (("company", self.profile), ("prod", self.production), ("practice", self.practices)):
            for k, v in asdict(obj).items():
                d[f"{prefix}_{k}"] = "Not Available" if v is None else v
        return d


def validate(data: CompanyData) -> list:
    """Return a list of human-readable error strings (empty list = valid)."""
    e = []
    p, q = data.profile, data.production
    if not p.name or not p.name.strip():
        e.append("Company name is required.")
    if p.employees is None or int(p.employees) < 1:
        e.append("Number of employees must be at least 1 (headcount).")
    if p.shifts is None or not 1 <= int(p.shifts) <= 4:
        e.append("Number of production shifts must be between 1 and 4.")
    if q.system not in PRODUCTION_SYSTEMS:
        e.append("Select a valid production system.")

    def chk(val, label, lo, hi=None, lo_strict=False):
        if val is None:
            return
        try:
            v = float(val)
        except (TypeError, ValueError):
            e.append(f"{label} must be a number."); return
        if v != v:
            e.append(f"{label} must be a number."); return
        if (v <= lo if lo_strict else v < lo):
            e.append(f"{label} must be {'greater than' if lo_strict else 'at least'} {lo}.")
        if hi is not None and v > hi:
            e.append(f"{label} must not exceed {hi}.")

    chk(q.volume_per_month, "Production volume (units/month)", 0)
    chk(q.lead_time_days, "Lead time (days)", 0, lo_strict=True)
    chk(q.downtime_pct, "Average downtime (% of scheduled time)", 0, 100)
    chk(q.defect_rate_pct, "Rejection / defect rate (% of output)", 0, 100)
    chk(q.wip_days, "WIP / inventory (days of supply)", 0)
    return e


# Which questionnaire indicators each declared practice should be consistent with
PRACTICE_INDICATORS = {
    "follows_5s": ["S1", "S2", "S3", "S4", "S5"],
    "standard_work": ["P1"],
    "kaizen": ["C3"],
    "lean_training": ["C2"],
    "waste_identification": ["P2"],
    "visual_management": ["S2"],
}


def consistency_notes(practices: LeanPractices, responses: dict) -> list:
    """Flag mismatches between declared practices and questionnaire answers (reliability notes)."""
    notes = []
    for key, inds in PRACTICE_INDICATORS.items():
        flag = getattr(practices, key)
        if flag is None:
            continue
        mean = sum(responses[i] for i in inds) / len(inds)
        label = PRACTICE_KEYS[key]
        if flag and mean < 2.5:
            notes.append(f"'{label}' was answered Yes, but the related indicator(s) {', '.join(inds)} average "
                         f"{mean:.1f}/5. The practice may exist on paper but not be effective on the shop floor.")
        if (not flag) and mean > 4.0:
            notes.append(f"'{label}' was answered No, but the related indicator(s) {', '.join(inds)} average "
                         f"{mean:.1f}/5. Please re-check whether the practice is in fact in place.")
    return notes
