"""
LearnMate Assessment Agent
Generates domain-specific MCQ + short-answer assessments using IBM Granite,
evaluates student responses, scores them, and identifies skill gaps.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from services.watsonx_service import generate_text, generate_json
from utils.guardrails import validate_input, sanitise_input, validate_output
from utils.helpers import build_profile_summary

logger = logging.getLogger(__name__)


# ─── Prompt Templates ─────────────────────────────────────────────────────────

_GENERATE_QUESTIONS_PROMPT = """You are LearnMate, an AI learning coach. Generate a skill assessment for the following student.

Student Profile:
{profile_summary}

Domain to assess: {domain}
Experience level: {experience_level}

Generate exactly {mcq_count} multiple-choice questions and {short_count} short-answer questions.

Return ONLY a JSON object in this exact format:
{{
  "mcq": [
    {{
      "id": 1,
      "question": "question text",
      "options": {{"A": "option A", "B": "option B", "C": "option C", "D": "option D"}},
      "correct_answer": "A",
      "topic": "sub-topic name",
      "difficulty": "beginner|intermediate|advanced"
    }}
  ],
  "short_answer": [
    {{
      "id": 6,
      "question": "question text",
      "topic": "sub-topic name",
      "difficulty": "beginner|intermediate|advanced",
      "ideal_answer_points": ["key point 1", "key point 2", "key point 3"]
    }}
  ]
}}"""


_EVALUATE_RESPONSES_PROMPT = """You are LearnMate, an AI learning coach evaluating a student's assessment responses.

Student Profile:
{profile_summary}

Domain: {domain}

Questions and Student Responses:
{qa_pairs}

Evaluate each response objectively. For MCQs, check if the selected answer matches the correct answer.
For short-answer questions, assess how well the student covered the ideal answer points.

Return ONLY a JSON object in this exact format:
{{
  "mcq_scores": [
    {{"id": 1, "correct": true, "points": 10}}
  ],
  "short_answer_scores": [
    {{"id": 6, "score": 8, "max_score": 10, "feedback": "brief feedback"}}
  ],
  "total_score": 75.0,
  "max_score": 100,
  "strengths": ["strength 1", "strength 2"],
  "weaknesses": ["weakness 1", "weakness 2"],
  "skill_gaps": ["gap 1", "gap 2"],
  "overall_feedback": "2-3 sentence personalised feedback",
  "recommended_level": "beginner|intermediate|advanced"
}}"""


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
    Raises RuntimeError if IBM Granite is not available.
    """
    profile_summary = build_profile_summary(profile)
    prompt = _GENERATE_QUESTIONS_PROMPT.format(
        profile_summary=profile_summary,
        domain=domain,
        experience_level=profile.get("experience_level", "Beginner"),
        mcq_count=mcq_count,
        short_count=short_count,
    )

    questions = generate_json(prompt, max_tokens=2048)
    _validate_question_structure(questions)
    return questions


def _validate_question_structure(questions: Dict) -> None:
    """Raise ValueError if the question structure is malformed."""
    if not isinstance(questions, dict):
        raise ValueError("Questions must be a JSON object.")
    if "mcq" not in questions or "short_answer" not in questions:
        raise ValueError("Questions object must contain 'mcq' and 'short_answer' keys.")
    for q in questions.get("mcq", []):
        required = {"id", "question", "options", "correct_answer", "topic"}
        missing = required - set(q.keys())
        if missing:
            raise ValueError(f"MCQ missing fields: {missing}")
    for q in questions.get("short_answer", []):
        required = {"id", "question", "topic", "ideal_answer_points"}
        missing = required - set(q.keys())
        if missing:
            raise ValueError(f"Short-answer missing fields: {missing}")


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
    Returns evaluation dict with scores, strengths, weaknesses, skill_gaps.
    """
    qa_pairs = _format_qa_pairs(questions, answers)
    profile_summary = build_profile_summary(profile)

    prompt = _EVALUATE_RESPONSES_PROMPT.format(
        profile_summary=profile_summary,
        domain=domain,
        qa_pairs=qa_pairs,
    )

    evaluation = generate_json(prompt, max_tokens=1500)
    _validate_evaluation_structure(evaluation)
    return evaluation


def _format_qa_pairs(questions: Dict, answers: Dict) -> str:
    """Format questions and answers into a readable string for the evaluation prompt."""
    lines = []

    for q in questions.get("mcq", []):
        qid = str(q["id"])
        student_ans = answers.get(qid, "No answer provided")
        lines.append(
            f"MCQ {qid}: {q['question']}\n"
            f"  Options: {json.dumps(q['options'])}\n"
            f"  Correct: {q['correct_answer']}\n"
            f"  Student answered: {student_ans}\n"
        )

    for q in questions.get("short_answer", []):
        qid = str(q["id"])
        student_ans = answers.get(qid, "No answer provided")
        ideal = "; ".join(q.get("ideal_answer_points", []))
        lines.append(
            f"Short Answer {qid}: {q['question']}\n"
            f"  Ideal answer points: {ideal}\n"
            f"  Student answered: {student_ans}\n"
        )

    return "\n".join(lines)


def _validate_evaluation_structure(evaluation: Dict) -> None:
    """Validate that the evaluation dict has required keys."""
    required = {"total_score", "strengths", "weaknesses", "skill_gaps", "overall_feedback"}
    missing = required - set(evaluation.keys())
    if missing:
        raise ValueError(f"Evaluation missing required fields: {missing}")
    # Clamp score
    evaluation["total_score"] = max(0.0, min(100.0, float(evaluation.get("total_score", 0))))


# ─── Score Summary ────────────────────────────────────────────────────────────

def build_score_summary(evaluation: Dict, questions: Dict) -> Dict[str, Any]:
    """Build a human-readable score summary from the evaluation dict."""
    total = evaluation.get("total_score", 0)
    max_score = evaluation.get("max_score", 100)
    pct = round((total / max_score) * 100 if max_score > 0 else total, 1)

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
    if pct >= 90:
        return "A+"
    elif pct >= 80:
        return "A"
    elif pct >= 70:
        return "B"
    elif pct >= 60:
        return "C"
    elif pct >= 50:
        return "D"
    return "F"
