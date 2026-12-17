"""
LearnMate Assessment Agent
Generates domain-specific MCQ + short-answer assessments using IBM Granite,
evaluates student responses, scores them, and identifies skill gaps.
"""

import json
import logging
from typing import Any, Dict, List

from services.watsonx_service import generate_json
from utils.helpers import build_profile_summary

logger = logging.getLogger(__name__)


# ─── Question Generation ──────────────────────────────────────────────────────

def generate_assessment_questions(
    profile: Dict,
    domain: str,
    mcq_count: int = 5,
    short_count: int = 2,
) -> Dict[str, Any]:
    """
    Generate MCQ and short-answer questions for the given domain.
    Returns a dict with keys: mcq, short_answer.
    """
    level = profile.get("experience_level", "Beginner")
    skills = ", ".join(profile.get("existing_skills", [])) or "none listed"

    prompt = (
        f"Create a skill assessment for a {level} student studying {domain}.\n"
        f"Student's existing skills: {skills}\n\n"
        f"Generate {mcq_count} multiple-choice questions and {short_count} short-answer questions.\n\n"
        "Return a JSON object with this exact structure:\n"
        '{"mcq": [{"id": 1, "question": "...", "options": {"A": "...", "B": "...", "C": "...", "D": "..."}, '
        '"correct_answer": "A", "topic": "...", "difficulty": "beginner"}], '
        '"short_answer": [{"id": 6, "question": "...", "topic": "...", "difficulty": "beginner", '
        '"ideal_answer_points": ["point 1", "point 2"]}]}'
    )

    questions = generate_json(prompt, max_tokens=2500)
    questions = _normalise_questions(questions)
    _validate_question_structure(questions)
    return questions


def _normalise_questions(questions: Any) -> Dict:
    """Ensure the questions dict has the right shape, fixing common model quirks."""
    if not isinstance(questions, dict):
        raise ValueError("Questions response is not a JSON object.")

    # Some models wrap in a 'questions' or 'assessment' key
    for wrapper in ("questions", "assessment", "data", "result"):
        if wrapper in questions and isinstance(questions[wrapper], dict):
            questions = questions[wrapper]
            break

    # Ensure both keys exist
    if "mcq" not in questions:
        # Try alternate key names
        for key in ("multiple_choice", "mcqs", "multiple_choice_questions"):
            if key in questions:
                questions["mcq"] = questions.pop(key)
                break
        else:
            questions["mcq"] = []

    if "short_answer" not in questions:
        for key in ("short_answers", "short", "open_ended"):
            if key in questions:
                questions["short_answer"] = questions.pop(key)
                break
        else:
            questions["short_answer"] = []

    # Re-number IDs if missing
    for i, q in enumerate(questions.get("mcq", []), start=1):
        if "id" not in q:
            q["id"] = i
        if "options" not in q:
            q["options"] = {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}
        if "correct_answer" not in q:
            q["correct_answer"] = "A"
        if "topic" not in q:
            q["topic"] = "General"
        if "difficulty" not in q:
            q["difficulty"] = "beginner"

    mcq_count = len(questions.get("mcq", []))
    for i, q in enumerate(questions.get("short_answer", []), start=mcq_count + 1):
        if "id" not in q:
            q["id"] = i
        if "ideal_answer_points" not in q:
            q["ideal_answer_points"] = []
        if "topic" not in q:
            q["topic"] = "General"
        if "difficulty" not in q:
            q["difficulty"] = "beginner"

    return questions


def _validate_question_structure(questions: Dict) -> None:
    """Raise ValueError if the question structure is fundamentally malformed."""
    if not isinstance(questions, dict):
        raise ValueError("Questions must be a JSON object.")
    if "mcq" not in questions or "short_answer" not in questions:
        raise ValueError("Questions object must contain 'mcq' and 'short_answer' keys.")
    if len(questions.get("mcq", [])) == 0 and len(questions.get("short_answer", [])) == 0:
        raise ValueError("No questions were generated. Please try again.")


# ─── Response Evaluation ──────────────────────────────────────────────────────

def evaluate_responses(
    profile: Dict,
    domain: str,
    questions: Dict,
    answers: Dict,
) -> Dict[str, Any]:
    """
    Score student responses using IBM Granite.
    answers format: {"1": "A", "6": "student wrote this answer ..."}
    """
    qa_text = _format_qa_pairs(questions, answers)
    level = profile.get("experience_level", "Beginner")

    prompt = (
        f"Evaluate a {level} student's {domain} assessment responses.\n\n"
        f"{qa_text}\n\n"
        "Score each question and identify strengths, weaknesses, and skill gaps.\n\n"
        "Return a JSON object:\n"
        '{"total_score": 72.0, "max_score": 100, '
        '"strengths": ["strength 1"], "weaknesses": ["weakness 1"], '
        '"skill_gaps": ["gap 1"], '
        '"overall_feedback": "2-3 sentence feedback", '
        '"recommended_level": "beginner"}'
    )

    evaluation = generate_json(prompt, max_tokens=1000)
    evaluation = _normalise_evaluation(evaluation)
    return evaluation


def _normalise_evaluation(evaluation: Any) -> Dict:
    """Fill in missing evaluation fields with safe defaults."""
    if not isinstance(evaluation, dict):
        evaluation = {}

    evaluation.setdefault("total_score", 50.0)
    evaluation.setdefault("max_score", 100)
    evaluation.setdefault("strengths", ["Attempted the assessment"])
    evaluation.setdefault("weaknesses", ["Review the core concepts"])
    evaluation.setdefault("skill_gaps", ["Foundational knowledge"])
    evaluation.setdefault("overall_feedback", "Complete the assessment to receive detailed feedback.")
    evaluation.setdefault("recommended_level", "beginner")

    # Clamp score
    try:
        evaluation["total_score"] = max(0.0, min(100.0, float(evaluation["total_score"])))
    except (TypeError, ValueError):
        evaluation["total_score"] = 50.0

    return evaluation


def _format_qa_pairs(questions: Dict, answers: Dict) -> str:
    """Format questions and answers into a readable string for the evaluation prompt."""
    lines = []
    for q in questions.get("mcq", []):
        qid = str(q["id"])
        student_ans = answers.get(qid, "No answer")
        correct = q.get("correct_answer", "?")
        lines.append(
            f"MCQ {qid}: {q['question']}\n"
            f"  Correct: {correct} | Student answered: {student_ans}"
        )
    for q in questions.get("short_answer", []):
        qid = str(q["id"])
        student_ans = answers.get(qid, "No answer")
        ideal = "; ".join(q.get("ideal_answer_points", []))[:200]
        lines.append(
            f"Short Answer {qid}: {q['question']}\n"
            f"  Ideal points: {ideal}\n"
            f"  Student: {student_ans[:300]}"
        )
    return "\n\n".join(lines)


# ─── Score Summary ────────────────────────────────────────────────────────────

def build_score_summary(evaluation: Dict, questions: Dict) -> Dict[str, Any]:
    """Build a human-readable score summary from the evaluation dict."""
    total = float(evaluation.get("total_score", 0))
    max_score = float(evaluation.get("max_score", 100))
    pct = round((total / max_score * 100) if max_score > 0 else total, 1)
    pct = min(100.0, pct)

    return {
        "total_score": total,
        "max_score": max_score,
        "percentage": pct,
        "grade": _pct_to_grade(pct),
        "level": evaluation.get("recommended_level", "beginner"),
        "strengths": evaluation.get("strengths", []),
        "weaknesses": evaluation.get("weaknesses", []),
        "skill_gaps": evaluation.get("skill_gaps", []),
        "overall_feedback": evaluation.get("overall_feedback", ""),
        "mcq_count": len(questions.get("mcq", [])),
        "short_count": len(questions.get("short_answer", [])),
    }


def _pct_to_grade(pct: float) -> str:
    if pct >= 90: return "A+"
    elif pct >= 80: return "A"
    elif pct >= 70: return "B"
    elif pct >= 60: return "C"
    elif pct >= 50: return "D"
    return "F"
