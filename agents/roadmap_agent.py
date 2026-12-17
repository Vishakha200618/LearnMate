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
    Generate a full personalized learning roadmap using a two-pass approach
    to stay within token limits:
      Pass 1 — skeleton: phases with names, topics, objectives (~800 tokens)
      Pass 2 — enrich each phase with resources and projects (~600 tokens each)
    """
    level = profile.get("experience_level", "Beginner")
    weekly_hours = profile.get("weekly_hours", 5)
    duration_weeks = profile.get("learning_duration_weeks", 12)
    skills = ", ".join(profile.get("existing_skills", [])) or "none"
    goals = profile.get("career_goals", "general career development")
    num_phases = 3 if duration_weeks <= 8 else 4

    gaps = ""
    if assessment and assessment.get("skill_gaps"):
        gaps = "Skill gaps: " + ", ".join(assessment["skill_gaps"][:3])

    # ── Pass 1: Generate compact skeleton ─────────────────────────────────────
    skeleton_prompt = (
        f"Create a {duration_weeks}-week {domain} learning roadmap for a {level} student.\n"
        f"Career goal: {goals[:120]}\n"
        f"Existing skills: {skills[:100]}\n"
        f"{gaps}\n\n"
        f"Return a JSON object with ONLY these keys:\n"
        f"title (string), domain (string), total_weeks (number), "
        f"overview (1 sentence), expected_outcomes (array of 3 strings), "
        f"career_paths (array of 2 strings), "
        f"capstone_project (object with: title, description, technologies array, deliverables array), "
        f"phases (array of exactly {num_phases} objects, each with: "
        f"name, duration_weeks, objective, prerequisites array, "
        f"topics array of 4-5 strings, exercises array of 2 strings, "
        f"completion_criteria string)."
    )

    skeleton = generate_json(skeleton_prompt, max_tokens=1800)
    skeleton = _normalise_roadmap(skeleton, domain, duration_weeks)

    # ── Pass 2: Enrich each phase with resources + project ────────────────────
    for i, phase in enumerate(skeleton.get("phases", [])):
        topics_str = ", ".join(phase.get("topics", [])[:4])
        resource_prompt = (
            f"For a {level} student learning {domain}, phase: '{phase.get('name', '')}'\n"
            f"Topics: {topics_str}\n\n"
            f"Return a JSON object with two keys:\n"
            f"resources (array of 2 objects, each: title, type, url, platform, is_free=true, estimated_hours),\n"
            f"project (object with: title, description, skills_practiced array of 2 strings)."
        )
        try:
            enrichment = generate_json(resource_prompt, max_tokens=700)
            if isinstance(enrichment, dict):
                if "resources" in enrichment and isinstance(enrichment["resources"], list):
                    phase["resources"] = enrichment["resources"]
                if "project" in enrichment and isinstance(enrichment["project"], dict):
                    phase["project"] = enrichment["project"]
        except Exception as e:
            logger.warning("Phase %d enrichment failed (non-fatal): %s", i, e)
            # Fallback resources so the roadmap is never empty
            phase.setdefault("resources", _fallback_resources(domain))
            phase.setdefault("project", _fallback_project(phase.get("name", f"Phase {i+1}"), domain))

    _validate_roadmap_structure(skeleton)
    return skeleton


def _fallback_resources(domain: str) -> List[Dict]:
    """Return basic free resources if enrichment fails."""
    return [
        {
            "title": f"{domain} - Full Tutorial",
            "type": "video",
            "url": "https://www.youtube.com",
            "platform": "YouTube",
            "is_free": True,
            "estimated_hours": 4,
        },
        {
            "title": f"{domain} Documentation",
            "type": "documentation",
            "url": "https://www.google.com",
            "platform": "Web",
            "is_free": True,
            "estimated_hours": 2,
        },
    ]


def _fallback_project(phase_name: str, domain: str) -> Dict:
    """Return a basic project if enrichment fails."""
    return {
        "title": f"{phase_name} Practice Project",
        "description": f"Apply the {domain} concepts from this phase in a hands-on project.",
        "skills_practiced": [domain, "Problem Solving"],
    }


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
