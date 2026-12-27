"""
recommendations.py - rule-based, indicator-driven, context-aware recommendations.

Selection logic
  * An indicator is a priority if its rating <= 3 (gap = 5 - rating >= 2).
  * Priority rank: larger gap first; ties broken by the dimension's fuzzy improvement
    potential (gain in readiness score if that dimension rises by 1 point).
  * Actions carry a horizon: Immediate / Short-term / Long-term.
  * Context (production system, industry, optional KPIs) adds specific notes.
No improvement percentages are promised.
"""
from __future__ import annotations

from assessment import BY_ID, IDS, INDICATORS, validate_responses, dimension_scores
from fuzzy_model import DIMENSIONS, improvement_potential

IMM, SHORT, LONG = "Immediate Actions", "Short-Term Improvements", "Long-Term Lean Development"
HORIZONS = [IMM, SHORT, LONG]

# indicator -> list of (horizon, action)
ACTIONS = {
    "S1": [(IMM, "Run a red-tag campaign: tag every item not needed for current work, set a quarantine area and a 2-week disposal deadline."),
           (SHORT, "Define 'needed vs not needed' criteria per work area and fix a monthly sort review.")],
    "S2": [(IMM, "Mark fixed locations for tools, materials and carts with labels, outlines or floor markings in one pilot area."),
           (SHORT, "Introduce shadow boards, point-of-use storage and min/max markers; extend area by area."),
           (LONG, "Embed visual management (andon, boards, signals) as a standard part of every line layout.")],
    "S3": [(IMM, "Assign cleaning zones with owners and a 5-10 minute start/end-of-shift cleaning routine."),
           (SHORT, "Link cleaning to inspection: use it to find leaks, wear and abnormalities; log findings.")],
    "S4": [(SHORT, "Write one-page 5S standards with 'normal condition' photos and checklists for each area."),
           (SHORT, "Display 5S standards at the workplace and include them in new-hire induction.")],
    "S5": [(IMM, "Start a weekly 5S walk with a simple scoring sheet and visible results board."),
           (SHORT, "Set a monthly cross-area 5S audit with corrective-action follow-up."),
           (LONG, "Make 5S audit results part of supervisor performance reviews and recognition.")],
    "P1": [(IMM, "Document the standard method for the highest-volume or most problematic operation using photos and step sequence."),
           (SHORT, "Roll out standard work instructions to all critical operations, with sign-off by operators."),
           (LONG, "Create a controlled revision process so standards are updated after every improvement.")],
    "P2": [(IMM, "Train supervisors on the seven wastes and do a gemba walk to list the waste seen in one value stream."),
           (SHORT, "Create value-stream or process maps for the main product family and keep a waste-reduction action log."),
           (LONG, "Use value-stream mapping yearly to set flow-improvement targets.")],
    "P3": [(SHORT, "Map material movement on the layout and cut unnecessary handling, travel and waiting between stations."),
           (SHORT, "Limit WIP between stations (visual limits or kanban cards) in the most congested area."),
           (LONG, "Re-layout towards cellular or flow-oriented arrangement where the product mix supports it.")],
    "P4": [(SHORT, "Record and review cycle time and key process parameters per shift to find the main sources of variation."),
           (SHORT, "Standardize machine set-ups and changeovers with checklists."),
           (LONG, "Introduce statistical process monitoring (control charts) on critical characteristics.")],
    "P5": [(IMM, "Define quality checks at the point of production so defects are stopped at the source."),
           (SHORT, "Introduce simple error-proofing (poka-yoke) for the top recurring defect and apply structured root-cause analysis (5 Why)."),
           (LONG, "Build a quality-management routine: defect Pareto reviews and preventive-action tracking.")],
    "C1": [(IMM, "Hold short Lean awareness sessions for supervisors and operators covering value, waste and flow."),
           (SHORT, "Use floor-level examples from your own plant so the concepts connect to daily work.")],
    "C2": [(SHORT, "Create a training plan and skill matrix for Lean basics (5S, standard work, problem solving)."),
           (LONG, "Develop internal Lean champions or trainers who coach on the shop floor.")],
    "C3": [(IMM, "Run a first small Kaizen event or weekly improvement huddle on a specific, visible problem."),
           (SHORT, "Schedule recurring Kaizen cycles with shop-floor participation and a shared tracker."),
           (LONG, "Make daily kaizen part of team routines, with recognition for results.")],
    "C4": [(IMM, "Place a simple suggestion box or form at each area and commit to replying within a fixed number of days."),
           (SHORT, "Track suggestions received vs implemented and display the results."),
           (LONG, "Recognize contributors and link the system to the Kaizen programme.")],
    "C5": [(IMM, "Management to take part in a weekly shop-floor (gemba) walk and listen for problems."),
           (SHORT, "Include Lean/improvement KPIs in monthly management reviews and assign a sponsor."),
           (LONG, "Allocate regular time and budget for improvement as part of the annual plan.")],
}

STRENGTH_ACTIONS = {
    0: "Sustain the 5S gains with periodic audits and use the well-organised areas as model areas for the rest of the plant.",
    1: "Use the strong process discipline as a base for deeper flow improvement (pull systems, changeover reduction).",
    2: "Leverage employee engagement by giving teams ownership of improvement projects and cross-area Kaizen.",
}

SYSTEM_NOTES = {
    "Job production": "In job production, focus standardization on set-ups, tooling and the routing of repeat work, because every job differs.",
    "Batch production": "In batch production, changeover and set-up standardization and batch-size review are usually high-value Lean topics.",
    "Mass production": "In mass production, line balancing, takt-based flow and stopping defects at the source matter most.",
    "Continuous production": "In continuous production, focus on process stability, planned maintenance and parameter control rather than handling waste.",
}

INDUSTRY_NOTES = {
    "Automotive & Auto Components": "Auto-sector customers typically expect disciplined standard work and quality records; link improvements to customer quality requirements.",
    "Machinery & Capital Goods": "For make-to-order machinery, tooling, fixture and work-instruction organisation reduces searching and rework.",
    "Electrical & Electronics": "For electronics assembly, ESD-safe 5S layout and error-proofing at assembly stations are practical starting points.",
    "Textiles & Apparel": "In apparel and textiles, bundle flow, line balancing and WIP between stitching stages are common waste areas.",
    "Food & Beverage Processing": "In food processing, 5S ties directly to hygiene and food-safety routines; build cleaning standards into the 5S standard.",
    "Pharmaceuticals & Chemicals": "In regulated settings, align standard work and 5S with documented GMP procedures so Lean does not conflict with compliance.",
    "Metals, Casting & Forging": "In casting and forging, tooling/die management, scrap tracking and housekeeping around heavy equipment are typical first targets.",
    "Plastics & Rubber": "In moulding, die/mould changeover standardization and scrap tracking are typical Lean topics.",
    "Furniture & Wood Products": "In wood products, material handling, offcut management and dust control fit naturally into 5S.",
    "Aerospace & Defence": "In aerospace, tie standard work to traceability and quality documentation requirements.",
}

# Screening triggers chosen for THIS project (not industry benchmarks)
KPI_TRIGGERS = {"defect_rate_pct": 5.0, "downtime_pct": 10.0, "wip_days": 10.0, "lead_time_days": 14.0}


def kpi_notes(prod) -> list:
    """Use available KPIs to make recommendations more specific. Missing KPIs are skipped."""
    notes = []
    if prod is None:
        return notes
    if prod.defect_rate_pct is not None and prod.defect_rate_pct >= KPI_TRIGGERS["defect_rate_pct"]:
        notes.append(f"Reported defect/rejection rate is {prod.defect_rate_pct:g}%: prioritise quality-at-source, a defect Pareto "
                     "and root-cause analysis (indicator P5).")
    if prod.downtime_pct is not None and prod.downtime_pct >= KPI_TRIGGERS["downtime_pct"]:
        notes.append(f"Reported downtime is {prod.downtime_pct:g}% of scheduled time: record downtime causes, standardize set-ups/changeovers "
                     "and start basic autonomous maintenance (links to S3, P4).")
    if prod.wip_days is not None and prod.wip_days >= KPI_TRIGGERS["wip_days"]:
        notes.append(f"WIP/inventory cover is {prod.wip_days:g} days: review batch sizes and introduce WIP limits between stations (indicator P3).")
    if prod.lead_time_days is not None and prod.lead_time_days >= KPI_TRIGGERS["lead_time_days"]:
        notes.append(f"Production lead time is {prod.lead_time_days:g} days: map the value stream to separate waiting time from processing time (indicator P2/P3).")
    return notes


def generate(responses: dict, company=None) -> dict:
    """
    Build the recommendation package.
    Returns dict: priorities (ranked list), roadmap {horizon: [text...]}, context_notes, strength_notes, kpi_notes.
    """
    r = validate_responses(responses)
    scores = dimension_scores(r)
    potential = improvement_potential(scores)
    priorities = []
    for ind in INDICATORS:
        rating = r[ind.iid]
        gap = 5 - rating
        if rating <= 3:
            priorities.append({
                "id": ind.iid, "indicator": ind.name, "dimension": DIMENSIONS[ind.dim], "rating": rating, "gap": gap,
                "dim_potential": potential[ind.dim],
                "urgency": "High" if rating <= 2 else "Medium",
                "actions": ACTIONS[ind.iid],
            })
    priorities.sort(key=lambda p: (-p["gap"], -p["dim_potential"], p["id"]))
    for n, p in enumerate(priorities, 1):
        p["rank"] = n

    roadmap = {h: [] for h in HORIZONS}
    seen = set()
    for p in priorities:
        for horizon, text in p["actions"]:
            # lower-rated indicators contribute all actions; mid-rated (3) only immediate/short-term
            if p["rating"] == 3 and horizon == LONG and len(priorities) > 6:
                continue
            if text in seen:
                continue
            seen.add(text)
            roadmap[horizon].append(f"[{p['id']}] {text}")
    strengths = [i for i in range(3) if scores[i] >= 7.0]
    strength_notes = [STRENGTH_ACTIONS[i] for i in strengths]
    if not priorities:
        roadmap[LONG].append("No indicator is rated 3 or lower. Focus on sustaining results, benchmarking against best practice and "
                             "raising the 4-rated indicators to 5.")
    context = []
    prod = getattr(company, "production", None)
    prof = getattr(company, "profile", None)
    kn = kpi_notes(prod)
    if prod is not None and prod.system in SYSTEM_NOTES:
        context.append(SYSTEM_NOTES[prod.system])
    if prof is not None and prof.industry in INDUSTRY_NOTES:
        context.append(INDUSTRY_NOTES[prof.industry])
    if prof is not None and prof.employees and prof.employees < 50 and priorities:
        context.append("With a small workforce, start with one pilot area and one improvement at a time; use short daily huddles instead of formal committees.")
    if prof is not None and prof.shifts and prof.shifts >= 2 and priorities:
        context.append(f"With {prof.shifts} shifts, make sure standards, cleaning routines and handover notes are the same on every shift.")
    return {"priorities": priorities, "roadmap": roadmap, "context_notes": context,
            "strength_notes": strength_notes, "kpi_notes": kn, "dimension_potential": potential}
