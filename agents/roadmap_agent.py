"""
LearnMate Roadmap Agent
Generates personalized learning roadmaps using IBM Granite
based on student profiles and assessment results.
"""

import logging
from typing import Any, Dict, List, Optional

from services.watsonx_service import generate_json
from utils.helpers import build_profile_summary, build_assessment_summary

logger = logging.getLogger(__name__)


# ─── Roadmap Generation ───────────────────────────────────────────────────────

def generate_roadmap(
    profile: Dict,
    assessment: Optional[Dict],
    domain: str,
) -> Dict[str, Any]:
    """
    Generate a full personalized learning roadmap.
    Returns the complete roadmap dict.
    """
    level = profile.get("experience_level", "Beginner")
    weekly_hours = profile.get("weekly_hours", 5)
    duration_weeks = profile.get("learning_duration_weeks", 12)
    skills = ", ".join(profile.get("existing_skills", [])) or "none"
    goals = profile.get("career_goals", "general career development")

    gaps = ""
    if assessment and assessment.get("skill_gaps"):
        gaps = "Skill gaps to address: " + ", ".join(assessment["skill_gaps"][:5])

    prompt = (
        f"Create a {duration_weeks}-week personalized learning roadmap for a {level} student.\n"
        f"Domain: {domain}\n"
        f"Career goal: {goals}\n"
        f"Existing skills: {skills}\n"
        f"Study time: {weekly_hours} hours/week\n"
        f"{gaps}\n\n"
        "Create 3-4 learning phases with topics, free online resources, exercises, and a mini-project each.\n\n"
        "Return a JSON object with keys: title, domain, total_weeks, overview, expected_outcomes (array), "
        "phases (array of: name, duration_weeks, objective, prerequisites, topics, resources, exercises, project, completion_criteria), "
        "capstone_project (title, description, technologies, deliverables), career_paths (array).\n"
        "Each resource must have: title, type, url, platform, is_free (true), estimated_hours.\n"
        "Each project must have: title, description, skills_practiced."
    )

    roadmap = generate_json(prompt, max_tokens=3500)
    roadmap = _normalise_roadmap(roadmap, domain, duration_weeks)
    _validate_roadmap_structure(roadmap)
    return roadmap


def _normalise_roadmap(roadmap: Any, domain: str, duration_weeks: int) -> Dict:
    """Fill in missing roadmap fields with safe defaults."""
    if not isinstance(roadmap, dict):
        roadmap = {}

    # Unwrap common wrapper keys
    for wrapper in ("roadmap", "learning_roadmap", "result", "data"):
        if wrapper in roadmap and isinstance(roadmap[wrapper], dict):
            roadmap = roadmap[wrapper]
            break

    roadmap.setdefault("title", f"{domain} Learning Roadmap")
    roadmap.setdefault("domain", domain)
    roadmap.setdefault("total_weeks", duration_weeks)
    roadmap.setdefault("overview", f"A personalized {domain} learning journey.")
    roadmap.setdefault("expected_outcomes", [f"Gain proficiency in {domain}"])
    roadmap.setdefault("career_paths", [f"{domain} Professional"])
    roadmap.setdefault("capstone_project", {
        "title": f"{domain} Capstone Project",
        "description": "Apply all learned skills in a comprehensive project.",
        "technologies": [],
        "deliverables": ["Working project", "Documentation"],
    })

    # Normalise phases
    phases = roadmap.get("phases", [])
    if not isinstance(phases, list):
        phases = []
    for i, phase in enumerate(phases):
        if not isinstance(phase, dict):
            phases[i] = {"name": f"Phase {i+1}", "topics": []}
            phase = phases[i]
        phase.setdefault("name", f"Phase {i+1}")
        phase.setdefault("duration_weeks", max(1, duration_weeks // max(len(phases), 1)))
        phase.setdefault("objective", f"Complete phase {i+1} topics")
        phase.setdefault("prerequisites", [])
        phase.setdefault("topics", [])
        phase.setdefault("resources", [])
        phase.setdefault("exercises", [])
        phase.setdefault("project", None)
        phase.setdefault("completion_criteria", "Complete all topics and exercises")

        # Normalise resources
        for r in phase.get("resources", []):
            if isinstance(r, dict):
                r.setdefault("title", "Learning Resource")
                r.setdefault("type", "article")
                r.setdefault("url", "https://www.google.com")
                r.setdefault("platform", "Web")
                r.setdefault("is_free", True)
                r.setdefault("estimated_hours", 2)

    roadmap["phases"] = phases
    return roadmap


def _validate_roadmap_structure(roadmap: Dict) -> None:
    """Raise ValueError if the roadmap is structurally invalid."""
    if not isinstance(roadmap, dict):
        raise ValueError("Roadmap must be a JSON object.")
    if not isinstance(roadmap.get("phases"), list) or len(roadmap["phases"]) == 0:
        raise ValueError("Roadmap must contain at least one phase.")


# ─── Roadmap Adaptation ───────────────────────────────────────────────────────

def analyze_for_adaptation(
    roadmap: Dict,
    progress_summary: Dict,
    student_feedback: str,
) -> Dict[str, Any]:
    """
    Analyze student progress and feedback to determine roadmap adaptations.
    """
    domain = roadmap.get("domain", "General")
    completion_rate = progress_summary.get("overall_pct", 0)
    struggling = progress_summary.get("struggling_topics", [])

    prompt = (
        f"A student learning {domain} has completed {completion_rate:.0f}% of their roadmap.\n"
        f"Student feedback: {student_feedback}\n"
        + (f"Struggling topics: {', '.join(struggling)}\n" if struggling else "")
        + "\nAnalyze the situation and recommend specific adaptations to their learning plan.\n\n"
        "Return a JSON object with keys: reasoning, adaptation_type, urgency (high/medium/low), "
        "changes (array of: type, detail, reason), encouragement, next_recommended_action."
    )

    try:
        adaptation = generate_json(prompt, max_tokens=800)
        if not isinstance(adaptation, dict):
            adaptation = {}
    except Exception as e:
        logger.warning("Adaptation analysis failed: %s", e)
        adaptation = {}

    adaptation.setdefault("reasoning", "Based on your feedback, some adjustments are recommended.")
    adaptation.setdefault("adaptation_type", "none_needed")
    adaptation.setdefault("urgency", "low")
    adaptation.setdefault("changes", [])
    adaptation.setdefault("encouragement", "Keep going! Consistency is the key to success.")
    adaptation.setdefault("next_recommended_action", "Continue with your current phase topics.")
    return adaptation


# ─── Resource Enrichment ──────────────────────────────────────────────────────

def enrich_phase_resources(
    phase: Dict,
    domain: str,
    struggle_topics: List[str],
) -> List[Dict]:
    """Generate additional resources for topics a student is struggling with."""
    prompt = (
        f"A student is struggling with these {domain} topics: {', '.join(struggle_topics)}.\n"
        "Suggest 3 free online learning resources to help.\n\n"
        "Return a JSON array where each item has: title, type, url, platform, is_free (true), why_helpful."
    )

    try:
        resources = generate_json(prompt, max_tokens=600)
        if isinstance(resources, list):
            return resources
        # If wrapped in a dict
        if isinstance(resources, dict):
            for key in ("resources", "items", "results"):
                if key in resources and isinstance(resources[key], list):
                    return resources[key]
    except Exception as e:
        logger.warning("Resource enrichment failed: %s", e)
    return []
