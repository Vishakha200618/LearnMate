"""
LearnMate Database Access Layer
Provides all CRUD operations for SQLite persistence.
"""

import sqlite3
import json
import logging
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

from config import DB_PATH
from database.models import ALL_TABLES

logger = logging.getLogger(__name__)


# ─── Connection Management ────────────────────────────────────────────────────

@contextmanager
def get_connection():
    """Provide a transactional SQLite connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_database() -> None:
    """Create all tables if they do not exist."""
    with get_connection() as conn:
        for ddl in ALL_TABLES:
            conn.execute(ddl)
    logger.info("Database initialized at %s", DB_PATH)


# ─── Student CRUD ─────────────────────────────────────────────────────────────

def upsert_student(profile: Dict[str, Any]) -> bool:
    """Insert or update a student profile. Returns True on success."""
    sql_insert = """
        INSERT INTO students
            (name, email, education, academic_year, interests, existing_skills,
             experience_level, career_goals, learning_style, weekly_hours,
             learning_duration_weeks, updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(email) DO UPDATE SET
            name=excluded.name,
            education=excluded.education,
            academic_year=excluded.academic_year,
            interests=excluded.interests,
            existing_skills=excluded.existing_skills,
            experience_level=excluded.experience_level,
            career_goals=excluded.career_goals,
            learning_style=excluded.learning_style,
            weekly_hours=excluded.weekly_hours,
            learning_duration_weeks=excluded.learning_duration_weeks,
            updated_at=excluded.updated_at
    """
    try:
        with get_connection() as conn:
            conn.execute(sql_insert, (
                profile.get("name"),
                profile.get("email"),
                profile.get("education"),
                profile.get("academic_year"),
                json.dumps(profile.get("interests", [])),
                json.dumps(profile.get("existing_skills", [])),
                profile.get("experience_level"),
                profile.get("career_goals"),
                profile.get("learning_style"),
                profile.get("weekly_hours"),
                profile.get("learning_duration_weeks"),
                datetime.now().isoformat(),
            ))
        return True
    except Exception as e:
        logger.error("upsert_student error: %s", e)
        return False


def get_student(email: str) -> Optional[Dict[str, Any]]:
    """Fetch a student profile by email."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM students WHERE email=?", (email,)
        ).fetchone()
    if not row:
        return None
    student = dict(row)
    student["interests"] = json.loads(student.get("interests") or "[]")
    student["existing_skills"] = json.loads(student.get("existing_skills") or "[]")
    return student


def get_all_students() -> List[Dict[str, Any]]:
    """Return all student profiles."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM students ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


# ─── Assessment CRUD ──────────────────────────────────────────────────────────

def save_assessment(data: Dict[str, Any]) -> int:
    """Persist an assessment record. Returns the new row id."""
    sql = """
        INSERT INTO assessments
            (student_email, domain, questions, answers, score,
             strengths, weaknesses, skill_gaps, feedback)
        VALUES (?,?,?,?,?,?,?,?,?)
    """
    with get_connection() as conn:
        cur = conn.execute(sql, (
            data["student_email"],
            data["domain"],
            json.dumps(data.get("questions", [])),
            json.dumps(data.get("answers", {})),
            data.get("score", 0.0),
            json.dumps(data.get("strengths", [])),
            json.dumps(data.get("weaknesses", [])),
            json.dumps(data.get("skill_gaps", [])),
            data.get("feedback", ""),
        ))
        return cur.lastrowid


def get_latest_assessment(email: str) -> Optional[Dict[str, Any]]:
    """Return the most recent assessment for a student."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM assessments WHERE student_email=? ORDER BY completed_at DESC LIMIT 1",
            (email,)
        ).fetchone()
    if not row:
        return None
    result = dict(row)
    for field in ("questions", "answers", "strengths", "weaknesses", "skill_gaps"):
        result[field] = json.loads(result.get(field) or "[]")
    return result


def get_assessments_for_student(email: str) -> List[Dict[str, Any]]:
    """Return all assessments for a student, newest first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM assessments WHERE student_email=? ORDER BY completed_at DESC",
            (email,)
        ).fetchall()
    results = []
    for row in rows:
        r = dict(row)
        for field in ("questions", "answers", "strengths", "weaknesses", "skill_gaps"):
            r[field] = json.loads(r.get(field) or "[]")
        results.append(r)
    return results


# ─── Roadmap CRUD ─────────────────────────────────────────────────────────────

def save_roadmap(data: Dict[str, Any]) -> int:
    """Save a new roadmap version. Returns new row id."""
    # Deactivate previous roadmaps for same student+domain
    with get_connection() as conn:
        conn.execute(
            "UPDATE roadmaps SET is_active=0 WHERE student_email=? AND domain=?",
            (data["student_email"], data["domain"])
        )
        cur = conn.execute(
            """INSERT INTO roadmaps
                (student_email, domain, roadmap_data, version, agent_reasoning)
               VALUES (?,?,?,?,?)""",
            (
                data["student_email"],
                data["domain"],
                json.dumps(data.get("roadmap_data", {})),
                data.get("version", 1),
                data.get("agent_reasoning", ""),
            )
        )
        return cur.lastrowid


def get_active_roadmap(email: str) -> Optional[Dict[str, Any]]:
    """Return the currently active roadmap for a student."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM roadmaps WHERE student_email=? AND is_active=1 ORDER BY created_at DESC LIMIT 1",
            (email,)
        ).fetchone()
    if not row:
        return None
    result = dict(row)
    result["roadmap_data"] = json.loads(result.get("roadmap_data") or "{}")
    return result


def get_roadmap_history(email: str) -> List[Dict[str, Any]]:
    """Return all roadmap versions for a student."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, domain, version, is_active, created_at FROM roadmaps WHERE student_email=? ORDER BY created_at DESC",
            (email,)
        ).fetchall()
    return [dict(r) for r in rows]


# ─── Progress CRUD ────────────────────────────────────────────────────────────

def init_progress_for_roadmap(email: str, roadmap_id: int, phases: List[Dict]) -> None:
    """Seed progress rows for all topics in a new roadmap."""
    with get_connection() as conn:
        # Remove old progress rows for prior active roadmaps
        conn.execute(
            "DELETE FROM progress WHERE student_email=? AND roadmap_id!=?",
            (email, roadmap_id)
        )
        for phase_idx, phase in enumerate(phases):
            for topic in phase.get("topics", []):
                conn.execute(
                    """INSERT OR IGNORE INTO progress
                        (student_email, roadmap_id, phase_index, topic, status)
                       VALUES (?,?,?,?,?)""",
                    (email, roadmap_id, phase_idx, topic, "pending")
                )


def get_progress(email: str) -> List[Dict[str, Any]]:
    """Return all progress rows for a student."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM progress WHERE student_email=? ORDER BY phase_index, id",
            (email,)
        ).fetchall()
    return [dict(r) for r in rows]


def update_topic_status(progress_id: int, status: str, notes: str = "") -> bool:
    """Update status of a single progress row."""
    completed_at = datetime.now().isoformat() if status == "completed" else None
    try:
        with get_connection() as conn:
            conn.execute(
                "UPDATE progress SET status=?, notes=?, completed_at=? WHERE id=?",
                (status, notes, completed_at, progress_id)
            )
        return True
    except Exception as e:
        logger.error("update_topic_status error: %s", e)
        return False


# ─── Projects CRUD ────────────────────────────────────────────────────────────

def save_project(data: Dict[str, Any]) -> int:
    """Insert a new project record."""
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO projects
                (student_email, title, description, domain, technologies, status, github_url, notes)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                data["student_email"],
                data["title"],
                data.get("description", ""),
                data.get("domain", ""),
                json.dumps(data.get("technologies", [])),
                data.get("status", "planning"),
                data.get("github_url", ""),
                data.get("notes", ""),
            )
        )
        return cur.lastrowid


def update_project(project_id: int, updates: Dict[str, Any]) -> bool:
    """Update project fields."""
    allowed = {"title", "description", "status", "github_url", "notes", "completed_at"}
    fields = {k: v for k, v in updates.items() if k in allowed}
    if not fields:
        return False
    set_clause = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [project_id]
    with get_connection() as conn:
        conn.execute(f"UPDATE projects SET {set_clause} WHERE id=?", values)
    return True


def get_projects(email: str) -> List[Dict[str, Any]]:
    """Return all projects for a student."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM projects WHERE student_email=? ORDER BY started_at DESC",
            (email,)
        ).fetchall()
    results = []
    for row in rows:
        r = dict(row)
        r["technologies"] = json.loads(r.get("technologies") or "[]")
        results.append(r)
    return results


# ─── Chat History CRUD ────────────────────────────────────────────────────────

def save_chat_message(email: str, role: str, content: str) -> None:
    """Append a message to the student's chat history."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (student_email, role, content) VALUES (?,?,?)",
            (email, role, content)
        )


def get_chat_history(email: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Return recent chat messages for a student."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM chat_history WHERE student_email=? ORDER BY created_at DESC LIMIT ?",
            (email, limit)
        ).fetchall()
    return list(reversed([dict(r) for r in rows]))


def clear_chat_history(email: str) -> None:
    """Remove all chat messages for a student."""
    with get_connection() as conn:
        conn.execute("DELETE FROM chat_history WHERE student_email=?", (email,))


# ─── Agent Logs CRUD ──────────────────────────────────────────────────────────

def log_agent_action(email: str, action: str, reasoning: str,
                     input_data: Any = None, output_data: Any = None) -> None:
    """Record an agent reasoning step."""
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO agent_logs
                (student_email, action, reasoning, input_data, output_data)
               VALUES (?,?,?,?,?)""",
            (
                email,
                action,
                reasoning,
                json.dumps(input_data) if input_data else None,
                json.dumps(output_data) if output_data else None,
            )
        )


def get_agent_logs(email: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Return recent agent reasoning logs for a student."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM agent_logs WHERE student_email=? ORDER BY created_at DESC LIMIT ?",
            (email, limit)
        ).fetchall()
    return [dict(r) for r in rows]
