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


# ─── Prompt Template ──────────────────────────────────────────────────────────

_ROADMAP_PROMPT = """You are LearnMate, an expert AI learning coach. Create a personalized learning roadmap.

Student Profile:
{profile_summary}

Assessment Results:
{assessment_summary}

Target Domain: {domain}
Available Study Time: {weekly_hours} hours/week for {duration_weeks} weeks

Design a structured, phased learning roadmap. Include realistic free resources.

Return ONLY a JSON object in this exact format:
{{
  "title": "Roadmap title",
  "domain": "{domain}",
  "total_weeks": {duration_weeks},
  "overview": "2-3 sentence overview of the learning journey",
  "expected_outcomes": ["outcome 1", "outcome 2", "outcome 3"],
  "phases": [
    {{
      "name": "Phase 1: Foundations",
      "duration_weeks": 3,
      "objective": "phase objective",
      "prerequisites": ["prereq 1"],
      "topics": ["topic 1", "topic 2", "topic 3"],
      "resources": [
        {{
          "title": "resource name",
          "type": "video|article|course|book|documentation",
          "url": "https://actual-url.com",
          "platform": "YouTube|Coursera|edX|freeCodeCamp|MDN|official docs",
          "is_free": true,
          "estimated_hours": 4
        }}
      ],
      "exercises": ["exercise 1", "exercise 2"],
      "project": {{
        "title": "mini project title",
        "description": "project description",
        "skills_practiced": ["skill 1", "skill 2"]
      }},
      "estimated_hours": 20,
      "completion_criteria": "what defines completion of this phase"
    }}
  ],
  "capstone_project": {{
    "title": "capstone project title",
    "description": "detailed description",
    "technologies": ["tech 1", "tech 2"],
    "deliverables": ["deliverable 1", "deliverable 2"]
  }},
  "career_paths": ["career path 1", "career path 2"]
}}"""


_ADAPTATION_PROMPT = """You are LearnMate, an adaptive AI learning coach. A student needs roadmap adjustments.

Current Roadmap Overview: {roadmap_overview}
Domain: {domain}

Student Situation:
{situation}

Current Progress:
- Completed phases: {completed_phases}
- Current phase: {current_phase}
- Completion rate: {completion_rate}%
- Student feedback: {feedback}

Analyze the situation and decide what adaptations are needed.

Return ONLY a JSON object:
{{
  "reasoning": "explain why these changes are recommended",
  "adaptation_type": "add_resources|restructure_phase|add_prerequisites|accelerate|none_needed",
  "urgency": "high|medium|low",
  "changes": [
    {{
      "type": "add_topic|add_resource|add_prerequisite|reorder|extend_time",
      "phase_index": 0,
      "detail": "specific change description",
      "reason": "why this change helps"
    }}
  ],
  "encouragement": "motivational message for the student",
  "next_recommended_action": "specific next step"
}}"""


# ─── Roadmap Generation ───────────────────────────────────────────────────────

def generate_roadmap(
    profile: Dict,
    assessment: Optional[Dict],
    domain: str,
) -> Dict[str, Any]:
    """
    Generate a full personalized learning roadmap.
    Returns the complete roadmap dict.
    Raises RuntimeError if IBM Granite is unavailable.
    """
    profile_summary = build_profile_summary(profile)
    assessment_summary = build_assessment_summary(assessment)

    prompt = _ROADMAP_PROMPT.format(
        profile_summary=profile_summary,
        assessment_summary=assessment_summary,
        domain=domain,
        weekly_hours=profile.get("weekly_hours", 5),
        duration_weeks=profile.get("learning_duration_weeks", 12),
    )

    roadmap = generate_json(prompt, max_tokens=3000)
    _validate_roadmap_structure(roadmap)
    return roadmap


def _validate_roadmap_structure(roadmap: Dict) -> None:
    """Raise ValueError if the roadmap is structurally invalid."""
    if not isinstance(roadmap, dict):
        raise ValueError("Roadmap must be a JSON object.")
    required = {"title", "domain", "phases", "expected_outcomes"}
    missing = required - set(roadmap.keys())
    if missing:
        raise ValueError(f"Roadmap missing required fields: {missing}")
    if not isinstance(roadmap.get("phases"), list) or len(roadmap["phases"]) == 0:
        raise ValueError("Roadmap must contain at least one phase.")
    for i, phase in enumerate(roadmap["phases"]):
        if "name" not in phase or "topics" not in phase:
            raise ValueError(f"Phase {i} missing 'name' or 'topics'.")


# ─── Roadmap Adaptation ───────────────────────────────────────────────────────

def analyze_for_adaptation(
    roadmap: Dict,
    progress_summary: Dict,
    student_feedback: str,
) -> Dict[str, Any]:
    """
    Analyze student progress and feedback to determine if the roadmap
    should be adapted. Returns an adaptation recommendation dict.
    """
    domain = roadmap.get("domain", "General")
    overview = roadmap.get("overview", "")
    phases = roadmap.get("phases", [])

    completed_phases = [
        p["name"] for i, p in enumerate(phases)
        if progress_summary.get(f"phase_{i}", {}).get("completion_pct", 0) >= 100
    ]
    current_phase_idx = len(completed_phases)
    current_phase = phases[current_phase_idx]["name"] if current_phase_idx < len(phases) else "Completed"
    completion_rate = progress_summary.get("overall_pct", 0)

    # Build situation description
    situation_parts = []
    if progress_summary.get("struggling_topics"):
        situation_parts.append(f"Student is struggling with: {', '.join(progress_summary['struggling_topics'])}")
    if progress_summary.get("ahead_of_schedule"):
        situation_parts.append("Student is completing topics ahead of schedule.")
    if not situation_parts:
        situation_parts.append("Student is progressing normally.")

    prompt = _ADAPTATION_PROMPT.format(
        roadmap_overview=overview,
        domain=domain,
        situation="\n".join(situation_parts),
        completed_phases=", ".join(completed_phases) or "none yet",
        current_phase=current_phase,
        completion_rate=completion_rate,
        feedback=student_feedback or "No specific feedback provided.",
    )

    adaptation = generate_json(prompt, max_tokens=1500)
    return adaptation


# ─── Resource Enrichment ──────────────────────────────────────────────────────

def enrich_phase_resources(
    phase: Dict,
    domain: str,
    struggle_topics: List[str],
) -> List[Dict]:
    """Generate additional resources for topics a student is struggling with."""
    prompt = f"""You are LearnMate. A student is struggling with these topics in {domain}:
{', '.join(struggle_topics)}

Phase: {phase.get('name', 'Unknown')}

Suggest 3 additional FREE learning resources specifically for these struggling topics.

Return ONLY a JSON array:
[
  {{
    "title": "resource name",
    "type": "video|article|course|documentation",
    "url": "https://actual-url.com",
    "platform": "YouTube|freeCodeCamp|Khan Academy|MDN|official docs",
    "is_free": true,
    "why_helpful": "one sentence explaining how this helps"
  }}
]"""

    resources = generate_json(prompt, max_tokens=800)
    if isinstance(resources, list):
        return resources
    return []
