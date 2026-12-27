"""
learning_videos.py - Curated educational videos, pillar explanations, and local video discovery
for the 3 Lean Manufacturing Readiness pillars.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

VIDEO_EXTS = (".mp4", ".webm", ".mov", ".m4v", ".ogg")


@dataclass(frozen=True)
class VideoLesson:
    title: str
    channel: str
    url: str
    focus: str


@dataclass(frozen=True)
class PillarGuide:
    dim: int
    key: str
    title: str
    short_title: str
    accent: str
    gradient: str
    badge: str
    summary: str
    why_it_matters: str
    checklist: tuple[str, ...]
    videos: tuple[VideoLesson, ...]


PILLAR_GUIDES: tuple[PillarGuide, ...] = (
    PillarGuide(
        dim=0,
        key="5s",
        title="Pillar 1: 5S & Workplace Organization",
        short_title="5S & Workplace",
        accent="#00E5FF",
        gradient="linear-gradient(135deg, #00E5FF 0%, #2563EB 100%)",
        badge="Pillar A • S1–S5",
        summary=(
            "5S (Sort, Set in Order, Shine, Standardize, Sustain) builds a clean, visual, "
            "self-explaining shop floor where tools, materials, and abnormalities are spotted in seconds."
        ),
        why_it_matters="Eliminates wasted search time, prevents safety hazards, and exposes leaks or defects early.",
        checklist=(
            "S1 Sort (Seiri): Remove unneeded tools, scrap, and old fixtures using red-tagging.",
            "S2 Set in Order (Seiton): Label racks, shadow boards, and floor lanes so everything has one home.",
            "S3 Shine (Seiso): Make daily cleaning and inspection part of normal machine care.",
            "S4 Standardize (Seiketsu): Post visual 'normal condition' photos and 5S checklists at stations.",
            "S5 Sustain (Shitsuke): Run regular 5S audits and follow up so habits never slide back.",
        ),
        videos=(
            VideoLesson(
                "5S Explained | Complete Beginner's Guide to Lean Workplace Organization",
                "Maintenance Knowledge Hub",
                "https://www.youtube.com/watch?v=M5ZN5xuOUAc",
                "Full walkthrough of Sort, Set in Order, Shine, Standardize, and Sustain on the shop floor.",
            ),
            VideoLesson(
                "What is 5S Methodology? | 5S in Lean Manufacturing Explained in 10 Minutes",
                "Let's Talk Quality",
                "https://www.youtube.com/watch?v=vIqt6ZcW7pE",
                "Practical examples of visual controls, shadow boards, and 5S audit discipline.",
            ),
        ),
    ),
    PillarGuide(
        dim=1,
        key="process",
        title="Pillar 2: Process Discipline",
        short_title="Process Discipline",
        accent="#A855F7",
        gradient="linear-gradient(135deg, #A855F7 0%, #EC4899 100%)",
        badge="Pillar B • P1–P5",
        summary=(
            "Process Discipline measures how reliably work flows through your plant: standardized operations, "
            "recognizing the 7 Wastes (TIMWOOD), smooth material movement, stable cycle times, and built-in quality."
        ),
        why_it_matters="Turns firefighting into predictable, low-defect, smooth-flowing production.",
        checklist=(
            "P1 Standardized Work: Current, step-by-step work instructions posted and followed across shifts.",
            "P2 Waste Identification: Teams actively spot and reduce the 7 Wastes (TIMWOOD / Muda).",
            "P3 Material & Workflow Efficiency: Minimal travel distance, low WIP queues, balanced stations.",
            "P4 Process Consistency: Repeatable cycle times, stable setups, and controlled process parameters.",
            "P5 Quality Control & Defect Prevention: Poka-yoke (mistake-proofing), source checks, and root-cause fixes.",
        ),
        videos=(
            VideoLesson(
                "Lean Manufacturing - Standardized Work",
                "Vector Solutions Industrial",
                "https://www.youtube.com/watch?v=TxK9lYS6jKM",
                "How documented standard work creates repeatable cycle times and a baseline for improvement.",
            ),
            VideoLesson(
                "The Seven Wastes - Lean Manufacturing",
                "EMS Consulting Group",
                "https://www.youtube.com/watch?v=mAYMcSUDcX0",
                "Clear breakdown of Taiichi Ohno's 7 Wastes (defects, waiting, overproduction, transport, inventory, motion, over-processing).",
            ),
            VideoLesson(
                "7 Wastes in Manufacturing Explained",
                "Luvitex Engineering",
                "https://www.youtube.com/watch?v=FM8F8BejRrQ",
                "Shop-floor examples of identifying and eliminating non-value-added activities.",
            ),
        ),
    ),
    PillarGuide(
        dim=2,
        key="people",
        title="Pillar 3: People & Continuous Improvement",
        short_title="People & CI",
        accent="#F59E0B",
        gradient="linear-gradient(135deg, #F59E0B 0%, #10B981 100%)",
        badge="Pillar C • C1–C5",
        summary=(
            "Tools alone don't sustain Lean—people do. This pillar checks Lean awareness, structured training, "
            "daily Kaizen participation, responsive suggestion systems, and visible leadership commitment."
        ),
        why_it_matters="Empowers every operator to spot problems and drive continuous, lasting improvement.",
        checklist=(
            "C1 Employee Lean Awareness: Operators understand value, waste, and flow in everyday terms.",
            "C2 Employee Training: Regular, tracked training in Lean tools and structured problem solving.",
            "C3 Kaizen Participation: Shop-floor teams routinely join small-step improvement activities.",
            "C4 Suggestion System: Easy submission, fast feedback, and visible recognition for ideas.",
            "C5 Management Commitment: Leaders walk the floor (Gemba), review KPIs, and fund improvements.",
        ),
        videos=(
            VideoLesson(
                "What is Kaizen? A Continuous Improvement Culture",
                "Lean Smarts",
                "https://www.youtube.com/watch?v=0dZYC2XBF2U",
                "How Kaizen culture engages frontline workers in daily problem solving.",
            ),
            VideoLesson(
                "Kaizen in Lean Manufacturing | Continuous Improvement Explained with Real Examples",
                "ITA Mech Engineering",
                "https://www.youtube.com/watch?v=XqckxL0SxJQ",
                "Real shop-floor Kaizen examples, waste removal, and sustaining team habits.",
            ),
            VideoLesson(
                "Kaizen Explained | Continuous Improvement in Industry",
                "Maintenance Knowledge Hub",
                "https://www.youtube.com/watch?v=SWiwLQE2Y0o",
                "PDCA cycle, Gemba walks, and leadership engagement for continuous improvement.",
            ),
        ),
    ),
)


def local_videos_for(base_dir: str, pillar_key: str) -> list[str]:
    """Return sorted paths to any local video files placed under assets/videos/ matching a pillar key or general folder."""
    vdir = os.path.join(base_dir, "assets", "videos")
    if not os.path.isdir(vdir):
        return []
    found = []
    # Check pillar subfolder first (e.g., assets/videos/5s/)
    sub = os.path.join(vdir, pillar_key)
    if os.path.isdir(sub):
        for fn in sorted(os.listdir(sub)):
            if fn.lower().endswith(VIDEO_EXTS):
                found.append(os.path.join(sub, fn))
    # Also check prefix matches directly inside assets/videos/ (e.g., 5s_intro.mp4)
    for fn in sorted(os.listdir(vdir)):
        p = os.path.join(vdir, fn)
        if os.path.isfile(p) and fn.lower().endswith(VIDEO_EXTS) and fn.lower().startswith(pillar_key.lower()):
            found.append(p)
    return found


def all_custom_videos(base_dir: str) -> list[str]:
    """Return any uncategorized local videos placed directly inside assets/videos/."""
    vdir = os.path.join(base_dir, "assets", "videos")
    if not os.path.isdir(vdir):
        return []
    prefixes = tuple(g.key for g in PILLAR_GUIDES)
    out = []
    for fn in sorted(os.listdir(vdir)):
        p = os.path.join(vdir, fn)
        if os.path.isfile(p) and fn.lower().endswith(VIDEO_EXTS) and not fn.lower().startswith(prefixes):
            out.append(p)
    return out
