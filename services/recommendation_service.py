"""
LearnMate Recommendation Service
Generates additional resource recommendations and suggests next steps.
"""

import logging
from typing import Any, Dict, List, Optional

from services.watsonx_service import generate_json
from utils.helpers import build_profile_summary

logger = logging.getLogger(__name__)


def recommend_next_steps(
    profile: Dict,
    completed_topics: List[str],
    domain: str,
) -> Dict[str, Any]:
    """Recommend what to study next after completing current topics."""
    prompt = f"""You are LearnMate recommending next learning steps.

Student Profile:
{build_profile_summary(profile)}

Domain: {domain}
Recently completed topics: {', '.join(completed_topics[-5:]) if completed_topics else 'none yet'}

Recommend the next 3-5 topics to study and explain why.

Return JSON:
{{
  "next_topics": [
    {{"topic": "topic name", "reason": "why now", "estimated_hours": 4, "difficulty": "beginner|intermediate|advanced"}}
  ],
  "motivational_note": "encouragement message",
  "estimated_days_to_complete": 7
}}"""
    return generate_json(prompt, max_tokens=600)


def recommend_additional_resources(
    topic: str,
    domain: str,
    learning_style: str,
) -> List[Dict]:
    """Get extra resources for a specific struggling topic."""
    prompt = f"""You are LearnMate finding extra help resources.

A student is struggling with: {topic}
Domain: {domain}
Learning Style: {learning_style}

Find 3 high-quality, free resources specifically for this topic.

Return JSON array:
[
  {{
    "title": "resource title",
    "type": "video|article|practice|documentation",
    "url": "https://actual-free-url.com",
    "platform": "YouTube|freeCodeCamp|Khan Academy|MDN|W3Schools|official docs",
    "why_helpful": "how this addresses the student's struggle",
    "estimated_minutes": 30
  }}
]"""
    result = generate_json(prompt, max_tokens=600)
    return result if isinstance(result, list) else []


def generate_career_guidance(
    profile: Dict,
    domain: str,
    completion_rate: float,
) -> Dict[str, Any]:
    """Generate career guidance based on progress."""
    prompt = f"""You are LearnMate providing career guidance.

Student: {profile.get('name', 'Student')}
Domain: {domain}
Career Goal: {profile.get('career_goals', 'Not specified')}
Learning Progress: {completion_rate:.1f}% of roadmap complete
Experience Level: {profile.get('experience_level', 'Beginner')}

Provide actionable career guidance. Be realistic — do NOT guarantee employment.

Return JSON:
{{
  "career_paths": ["path 1", "path 2", "path 3"],
  "recommended_certifications": [
    {{"name": "cert name", "provider": "provider", "url": "https://url.com", "is_free": false}}
  ],
  "portfolio_suggestions": ["project idea 1", "project idea 2"],
  "networking_advice": "1-2 sentences",
  "job_readiness_estimate": "not guaranteed, depends on consistent effort",
  "disclaimer": "Career outcomes depend on individual effort, market conditions, and other factors. This is educational guidance only."
}}"""
    return generate_json(prompt, max_tokens=800)
