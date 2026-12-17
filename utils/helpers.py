"""
LearnMate Helper Utilities
Shared formatting, calculation, and display helpers.
"""

import json
import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


# ─── Date / Time ──────────────────────────────────────────────────────────────

def now_iso() -> str:
    return datetime.now().isoformat()


def format_date(iso_str: Optional[str]) -> str:
    if not iso_str:
        return "—"
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%d %b %Y")
    except ValueError:
        return iso_str


def days_since(iso_str: Optional[str]) -> int:
    if not iso_str:
        return 0
    try:
        dt = datetime.fromisoformat(iso_str)
        return (datetime.now() - dt).days
    except ValueError:
        return 0


# ─── Progress Calculations ────────────────────────────────────────────────────

def calculate_completion_rate(progress_rows: List[Dict]) -> float:
    """Return overall completion percentage (0–100)."""
    if not progress_rows:
        return 0.0
    completed = sum(1 for r in progress_rows if r.get("status") == "completed")
    return round((completed / len(progress_rows)) * 100, 1)


def group_progress_by_phase(progress_rows: List[Dict], phases: List[Dict]) -> List[Dict]:
    """Group progress rows by phase and compute per-phase metrics."""
    result = []
    for phase_idx, phase in enumerate(phases):
        phase_rows = [r for r in progress_rows if r.get("phase_index") == phase_idx]
        total = len(phase_rows)
        completed = sum(1 for r in phase_rows if r.get("status") == "completed")
        in_progress = sum(1 for r in phase_rows if r.get("status") == "in_progress")
        result.append({
            "phase_index": phase_idx,
            "phase_name": phase.get("name", f"Phase {phase_idx + 1}"),
            "total_topics": total,
            "completed": completed,
            "in_progress": in_progress,
            "pending": total - completed - in_progress,
            "completion_pct": round((completed / total * 100) if total > 0 else 0, 1),
        })
    return result


def weekly_activity(progress_rows: List[Dict], weeks: int = 8) -> List[Dict]:
    """Return per-week completed topic counts for the last N weeks."""
    today = datetime.now().date()
    result = []
    for week_offset in range(weeks - 1, -1, -1):
        week_start = today - timedelta(days=today.weekday() + week_offset * 7)
        week_end = week_start + timedelta(days=6)
        count = 0
        for row in progress_rows:
            if row.get("status") == "completed" and row.get("completed_at"):
                try:
                    completed_date = datetime.fromisoformat(row["completed_at"]).date()
                    if week_start <= completed_date <= week_end:
                        count += 1
                except ValueError:
                    pass
        result.append({
            "week": week_start.strftime("W%d %b"),
            "completed": count,
        })
    return result


# ─── Score Formatting ─────────────────────────────────────────────────────────

def score_to_grade(score: float) -> str:
    """Convert numeric score (0–100) to letter grade."""
    if score >= 90:
        return "A+"
    elif score >= 80:
        return "A"
    elif score >= 70:
        return "B"
    elif score >= 60:
        return "C"
    elif score >= 50:
        return "D"
    return "F"


def score_to_level(score: float) -> str:
    """Map score to experience level label."""
    if score >= 75:
        return "Advanced"
    elif score >= 50:
        return "Intermediate"
    return "Beginner"


# ─── Text Helpers ─────────────────────────────────────────────────────────────

def truncate(text: str, max_len: int = 200) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def list_to_bullets(items: List[str]) -> str:
    return "\n".join(f"• {item}" for item in items)


def safe_json_loads(text: str, default: Any = None) -> Any:
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def extract_number(text: str) -> Optional[float]:
    """Extract the first number found in a string."""
    match = re.search(r"\d+\.?\d*", str(text))
    return float(match.group()) if match else None


# ─── Profile Summary ──────────────────────────────────────────────────────────

def build_profile_summary(profile: Dict) -> str:
    """Build a concise text summary of a student profile for LLM context."""
    interests = ", ".join(profile.get("interests", [])) or "not specified"
    skills = ", ".join(profile.get("existing_skills", [])) or "none listed"
    return (
        f"Student: {profile.get('name', 'Unknown')}\n"
        f"Education: {profile.get('education', 'N/A')} ({profile.get('academic_year', 'N/A')})\n"
        f"Interests: {interests}\n"
        f"Existing Skills: {skills}\n"
        f"Experience Level: {profile.get('experience_level', 'Beginner')}\n"
        f"Career Goals: {profile.get('career_goals', 'N/A')}\n"
        f"Learning Style: {profile.get('learning_style', 'Mixed')}\n"
        f"Weekly Study Hours: {profile.get('weekly_hours', 5)}\n"
        f"Target Duration: {profile.get('learning_duration_weeks', 12)} weeks"
    )


def build_assessment_summary(assessment: Dict) -> str:
    """Build a concise assessment summary for LLM context."""
    if not assessment:
        return "No assessment completed yet."
    strengths = ", ".join(assessment.get("strengths", [])) or "none identified"
    weaknesses = ", ".join(assessment.get("weaknesses", [])) or "none identified"
    gaps = ", ".join(assessment.get("skill_gaps", [])) or "none identified"
    return (
        f"Domain: {assessment.get('domain', 'N/A')}\n"
        f"Score: {assessment.get('score', 0):.1f}/100\n"
        f"Strengths: {strengths}\n"
        f"Weaknesses: {weaknesses}\n"
        f"Skill Gaps: {gaps}"
    )


# ─── Status Badge CSS ─────────────────────────────────────────────────────────

STATUS_COLORS = {
    "completed": "#10B981",
    "in_progress": "#3B82F6",
    "pending": "#94A3B8",
    "planning": "#F59E0B",
}


def status_badge(status: str) -> str:
    color = STATUS_COLORS.get(status, "#94A3B8")
    label = status.replace("_", " ").title()
    return f'<span style="background:{color};color:white;padding:2px 10px;border-radius:12px;font-size:12px">{label}</span>'
