"""
LearnMate Progress Service
Business logic for progress tracking, analytics, and reporting.
"""

import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from database.db import (
    get_progress, update_topic_status, get_projects,
    save_project, update_project, get_roadmap_history,
)
from utils.helpers import (
    calculate_completion_rate, group_progress_by_phase,
    weekly_activity, format_date,
)

logger = logging.getLogger(__name__)


def get_full_progress_summary(email: str, roadmap_data: Dict) -> Dict[str, Any]:
    """
    Return a comprehensive progress summary for dashboard display.
    """
    progress_rows = get_progress(email)
    phases = roadmap_data.get("phases", []) if roadmap_data else []

    overall_pct = calculate_completion_rate(progress_rows)
    phase_data = group_progress_by_phase(progress_rows, phases)
    activity = weekly_activity(progress_rows, weeks=8)
    projects = get_projects(email)

    completed_topics = [r["topic"] for r in progress_rows if r.get("status") == "completed"]
    pending_topics = [r["topic"] for r in progress_rows if r.get("status") == "pending"]
    in_progress_topics = [r["topic"] for r in progress_rows if r.get("status") == "in_progress"]

    return {
        "overall_pct": overall_pct,
        "total_topics": len(progress_rows),
        "completed_count": len(completed_topics),
        "pending_count": len(pending_topics),
        "in_progress_count": len(in_progress_topics),
        "completed_topics": completed_topics,
        "pending_topics": pending_topics,
        "in_progress_topics": in_progress_topics,
        "phase_data": phase_data,
        "weekly_activity": activity,
        "projects": projects,
        "total_projects": len(projects),
        "completed_projects": sum(1 for p in projects if p.get("status") == "completed"),
    }


def mark_topic(progress_id: int, status: str, notes: str = "") -> Tuple[bool, str]:
    """
    Update a topic's status with validation.
    Returns (success, message).
    """
    valid_statuses = {"pending", "in_progress", "completed"}
    if status not in valid_statuses:
        return False, f"Invalid status '{status}'. Must be one of: {valid_statuses}"

    success = update_topic_status(progress_id, status, notes)
    if success:
        status_label = status.replace("_", " ").title()
        return True, f"Topic marked as {status_label}"
    return False, "Failed to update topic status. Please try again."


def get_phase_completion_data(progress_rows: List[Dict], phases: List[Dict]) -> List[Dict]:
    """Return per-phase completion data for Plotly charts."""
    return group_progress_by_phase(progress_rows, phases)


def identify_struggling_topics(progress_rows: List[Dict], days_threshold: int = 7) -> List[str]:
    """
    Identify topics that have been 'in_progress' for longer than the threshold.
    These indicate areas where the student may need extra help.
    """
    struggling = []
    cutoff = datetime.now() - timedelta(days=days_threshold)
    for row in progress_rows:
        if row.get("status") == "in_progress" and row.get("created_at"):
            try:
                created = datetime.fromisoformat(row["created_at"])
                if created < cutoff:
                    struggling.append(row["topic"])
            except ValueError:
                pass
    return struggling


def identify_fast_progress(progress_rows: List[Dict], phases: List[Dict]) -> bool:
    """Return True if student is completing phases ahead of expected schedule."""
    phase_data = group_progress_by_phase(progress_rows, phases)
    if not phase_data:
        return False
    # If more than 50% of topics are completed early, consider ahead of schedule
    total = sum(p["total_topics"] for p in phase_data)
    completed = sum(p["completed"] for p in phase_data)
    return completed > 0 and (completed / total) > 0.6


def add_student_project(email: str, project_data: Dict) -> Tuple[bool, str]:
    """Add a new project for a student."""
    required = {"title"}
    if not all(k in project_data and project_data[k] for k in required):
        return False, "Project title is required."
    project_data["student_email"] = email
    project_id = save_project(project_data)
    return True, f"Project '{project_data['title']}' added (ID: {project_id})."


def update_student_project(project_id: int, updates: Dict) -> Tuple[bool, str]:
    """Update a project's details."""
    success = update_project(project_id, updates)
    if success:
        return True, "Project updated successfully."
    return False, "Failed to update project."


def get_progress_analytics(email: str, roadmap_data: Dict) -> Dict[str, Any]:
    """
    Return analytics data ready for Plotly chart rendering.
    """
    progress_rows = get_progress(email)
    phases = roadmap_data.get("phases", []) if roadmap_data else []
    phase_data = group_progress_by_phase(progress_rows, phases)
    activity = weekly_activity(progress_rows, weeks=8)
    projects = get_projects(email)

    # Phase completion bar chart data
    phase_names = [p["phase_name"] for p in phase_data]
    phase_pcts = [p["completion_pct"] for p in phase_data]

    # Weekly activity data
    weeks = [a["week"] for a in activity]
    weekly_counts = [a["completed"] for a in activity]

    # Status distribution for pie chart
    total = len(progress_rows)
    completed = sum(1 for r in progress_rows if r.get("status") == "completed")
    in_prog = sum(1 for r in progress_rows if r.get("status") == "in_progress")
    pending = total - completed - in_prog

    # Project status
    proj_planning = sum(1 for p in projects if p.get("status") == "planning")
    proj_in_prog = sum(1 for p in projects if p.get("status") == "in_progress")
    proj_done = sum(1 for p in projects if p.get("status") == "completed")

    return {
        "phase_names": phase_names,
        "phase_pcts": phase_pcts,
        "weeks": weeks,
        "weekly_counts": weekly_counts,
        "status_labels": ["Completed", "In Progress", "Pending"],
        "status_values": [completed, in_prog, pending],
        "project_labels": ["Planning", "In Progress", "Completed"],
        "project_values": [proj_planning, proj_in_prog, proj_done],
    }
