"""
LearnMate Learning Agent
The core agentic workflow: multi-step reasoning, decision-making,
progress monitoring, and adaptive recommendations.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from services.watsonx_service import generate_text, generate_json
from database.db import (
    get_student, get_active_roadmap, get_progress, get_assessments_for_student,
    log_agent_action, get_agent_logs,
)
from utils.helpers import (
    build_profile_summary, build_assessment_summary,
    calculate_completion_rate, group_progress_by_phase,
)

logger = logging.getLogger(__name__)


# ─── Agent Actions Enum ───────────────────────────────────────────────────────

class AgentAction:
    ANALYZE_PROFILE = "analyze_profile"
    IDENTIFY_GAPS = "identify_skill_gaps"
    CREATE_PLAN = "create_learning_plan"
    RECOMMEND_RESOURCES = "recommend_resources"
    MONITOR_PROGRESS = "monitor_progress"
    EVALUATE_PERFORMANCE = "evaluate_performance"
    MODIFY_ROADMAP = "modify_roadmap"
    EXPLAIN_DECISION = "explain_decision"
    ADAPT_RECOMMENDATION = "adapt_recommendation"


# ─── Agent Step ───────────────────────────────────────────────────────────────

class AgentStep:
    """Represents a single reasoning step in the agent's workflow."""

    def __init__(self, action: str, thought: str, result: Any = None):
        self.action = action
        self.thought = thought
        self.result = result
        self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict:
        return {
            "action": self.action,
            "thought": self.thought,
            "result": self.result,
            "timestamp": self.timestamp,
        }


# ─── Core Agent ───────────────────────────────────────────────────────────────

class LearningAgent:
    """
    Agentic AI workflow for personalized learning coaching.
    Implements multi-step reasoning: analyze → plan → recommend → monitor → adapt.
    """

    def __init__(self, student_email: str):
        self.student_email = student_email
        self.steps: List[AgentStep] = []
        self.profile: Optional[Dict] = None
        self.assessment: Optional[Dict] = None
        self.roadmap: Optional[Dict] = None
        self.progress: List[Dict] = []

    def _add_step(self, action: str, thought: str, result: Any = None) -> AgentStep:
        step = AgentStep(action, thought, result)
        self.steps.append(step)
        # Persist to DB
        log_agent_action(
            self.student_email,
            action=action,
            reasoning=thought,
            output_data=result if isinstance(result, (dict, list)) else {"text": str(result)},
        )
        return step

    def _load_context(self) -> bool:
        """Load all context needed for agent reasoning."""
        self.profile = get_student(self.student_email)
        if not self.profile:
            return False
        assessments = get_assessments_for_student(self.student_email)
        self.assessment = assessments[0] if assessments else None
        self.roadmap = get_active_roadmap(self.student_email)
        self.progress = get_progress(self.student_email)
        return True

    # ── Step 1: Profile Analysis ──────────────────────────────────────────────

    def analyze_profile(self) -> AgentStep:
        """Step 1: Analyze student profile to understand learning context."""
        if not self.profile:
            self._load_context()

        profile_text = build_profile_summary(self.profile)
        prompt = f"""You are LearnMate, an AI learning coach performing profile analysis.

{profile_text}

Analyze this student profile. Identify:
1. Key strengths based on existing skills and experience
2. Alignment between interests and career goals
3. Realistic expectations given weekly study hours
4. Learning style preferences and how to best serve them

Return a JSON object:
{{
  "key_strengths": ["strength 1", "strength 2"],
  "goal_alignment": "analysis of interest-career alignment",
  "realistic_assessment": "assessment of timeline feasibility",
  "personalization_notes": ["note 1", "note 2"],
  "recommended_approach": "1-2 sentence recommendation"
}}"""

        try:
            result = generate_json(prompt, max_tokens=800)
            thought = (
                f"I analyzed {self.profile.get('name', 'the student')}'s profile. "
                f"They are a {self.profile.get('experience_level', 'beginner')} with "
                f"{self.profile.get('weekly_hours', 5)} hours/week available. "
                f"Career goal: {self.profile.get('career_goals', 'not specified')}."
            )
        except Exception as e:
            result = {"error": str(e)}
            thought = f"Profile analysis encountered an issue: {e}"

        return self._add_step(AgentAction.ANALYZE_PROFILE, thought, result)

    # ── Step 2: Skill Gap Identification ──────────────────────────────────────

    def identify_skill_gaps(self) -> AgentStep:
        """Step 2: Identify concrete skill gaps from assessment and profile."""
        assessment_text = build_assessment_summary(self.assessment)
        profile_text = build_profile_summary(self.profile)

        prompt = f"""You are LearnMate identifying skill gaps for personalized learning.

{profile_text}

Assessment Results:
{assessment_text}

Identify specific skill gaps that must be addressed for the student to reach their career goals.
Prioritize gaps by importance and urgency.

Return a JSON object:
{{
  "critical_gaps": ["most important gap 1", "most important gap 2"],
  "secondary_gaps": ["less critical gap 1"],
  "existing_strengths_to_build_on": ["strength 1", "strength 2"],
  "gap_analysis_reasoning": "explanation of the gap analysis",
  "priority_order": ["gap 1 to fix first", "gap 2", "gap 3"]
}}"""

        try:
            result = generate_json(prompt, max_tokens=800)
            critical = result.get("critical_gaps", [])
            thought = (
                f"I identified {len(critical)} critical skill gaps. "
                f"The most important gaps to address are: {', '.join(critical[:2]) or 'general fundamentals'}."
            )
        except Exception as e:
            result = {"error": str(e)}
            thought = f"Skill gap identification encountered an issue: {e}"

        return self._add_step(AgentAction.IDENTIFY_GAPS, thought, result)

    # ── Step 3: Learning Plan Creation ────────────────────────────────────────

    def create_learning_plan(self) -> AgentStep:
        """Step 3: Create a high-level learning plan summary."""
        profile_text = build_profile_summary(self.profile)
        has_roadmap = self.roadmap is not None

        prompt = f"""You are LearnMate creating a personalized learning plan.

{profile_text}

Has existing roadmap: {has_roadmap}
Domains of interest: {', '.join(self.profile.get('interests', ['General']))}

Create a concise learning plan strategy.

Return a JSON object:
{{
  "plan_title": "plan title",
  "strategy": "2-3 sentence learning strategy",
  "milestones": [
    {{"week": 4, "milestone": "first milestone", "metric": "how to measure"}},
    {{"week": 8, "milestone": "second milestone", "metric": "how to measure"}},
    {{"week": 12, "milestone": "final milestone", "metric": "how to measure"}}
  ],
  "daily_schedule_suggestion": "suggested daily routine",
  "success_factors": ["factor 1", "factor 2"],
  "risk_factors": ["risk 1", "risk 2"],
  "mitigation_strategies": ["strategy 1", "strategy 2"]
}}"""

        try:
            result = generate_json(prompt, max_tokens=900)
            thought = (
                f"I created a {self.profile.get('learning_duration_weeks', 12)}-week learning plan. "
                f"Key success factors: {', '.join(result.get('success_factors', [])[:2])}."
            )
        except Exception as e:
            result = {"error": str(e)}
            thought = f"Learning plan creation encountered an issue: {e}"

        return self._add_step(AgentAction.CREATE_PLAN, thought, result)

    # ── Step 4: Resource Recommendation ───────────────────────────────────────

    def recommend_resources(self) -> AgentStep:
        """Step 4: Recommend specific learning resources based on current phase."""
        if not self.roadmap:
            thought = "No active roadmap found. Resources will be recommended after roadmap generation."
            return self._add_step(AgentAction.RECOMMEND_RESOURCES, thought, {})

        phases = self.roadmap.get("roadmap_data", {}).get("phases", [])
        progress_rows = self.progress

        # Find current phase
        current_phase = None
        for i, phase in enumerate(phases):
            phase_rows = [r for r in progress_rows if r.get("phase_index") == i]
            completed = sum(1 for r in phase_rows if r.get("status") == "completed")
            if phase_rows and completed < len(phase_rows):
                current_phase = phase
                break

        if not current_phase and phases:
            current_phase = phases[-1]

        phase_name = current_phase.get("name", "Current Phase") if current_phase else "General"
        topics = current_phase.get("topics", []) if current_phase else []

        prompt = f"""You are LearnMate recommending learning resources.

Student: {self.profile.get('name', 'Student')}
Learning Style: {self.profile.get('learning_style', 'Mixed')}
Current Phase: {phase_name}
Topics to cover: {', '.join(topics[:5])}

Recommend 4 specific, free, and accessible learning resources for these topics.

Return a JSON object:
{{
  "recommendations": [
    {{
      "title": "resource title",
      "type": "video|article|course|documentation|practice",
      "url": "https://actual-url.com",
      "platform": "platform name",
      "why_recommended": "1 sentence explaining why",
      "estimated_hours": 3,
      "priority": "high|medium|low"
    }}
  ],
  "study_tip": "personalized study tip based on learning style"
}}"""

        try:
            result = generate_json(prompt, max_tokens=1000)
            count = len(result.get("recommendations", []))
            thought = (
                f"I recommended {count} resources for the current phase '{phase_name}'. "
                f"Resources are tailored for {self.profile.get('learning_style', 'mixed')} learning style."
            )
        except Exception as e:
            result = {"error": str(e)}
            thought = f"Resource recommendation encountered an issue: {e}"

        return self._add_step(AgentAction.RECOMMEND_RESOURCES, thought, result)

    # ── Step 5: Progress Monitoring ───────────────────────────────────────────

    def monitor_progress(self) -> AgentStep:
        """Step 5: Analyze student progress and generate insights."""
        if not self.progress:
            thought = "No progress data found. Student has not started the roadmap yet."
            return self._add_step(AgentAction.MONITOR_PROGRESS, thought, {"status": "not_started"})

        total = len(self.progress)
        completed = sum(1 for r in self.progress if r.get("status") == "completed")
        in_prog = sum(1 for r in self.progress if r.get("status") == "in_progress")
        pct = round((completed / total * 100) if total > 0 else 0, 1)

        result = {
            "total_topics": total,
            "completed": completed,
            "in_progress": in_prog,
            "pending": total - completed - in_prog,
            "completion_rate": pct,
            "is_on_track": pct >= _expected_progress_pct(self.profile),
        }

        thought = (
            f"Progress monitoring: {pct}% complete ({completed}/{total} topics). "
            f"{'On track ✓' if result['is_on_track'] else 'Falling behind — adaptation may be needed'}."
        )
        return self._add_step(AgentAction.MONITOR_PROGRESS, thought, result)

    # ── Step 6: Performance Evaluation ───────────────────────────────────────

    def evaluate_performance(self) -> AgentStep:
        """Step 6: Evaluate overall performance and provide coaching feedback."""
        assessment_text = build_assessment_summary(self.assessment)
        progress_pct = calculate_completion_rate(self.progress)

        prompt = f"""You are LearnMate evaluating a student's overall performance.

Student: {self.profile.get('name', 'Student')}
Assessment: {assessment_text}
Roadmap Progress: {progress_pct:.1f}% complete
Experience Level: {self.profile.get('experience_level', 'Beginner')}
Weeks into program: estimated based on {self.profile.get('learning_duration_weeks', 12)} week plan

Provide a comprehensive performance evaluation with actionable coaching advice.

Return a JSON object:
{{
  "performance_rating": "excellent|good|satisfactory|needs_improvement",
  "key_achievements": ["achievement 1", "achievement 2"],
  "areas_for_improvement": ["area 1", "area 2"],
  "coaching_message": "2-3 sentence personalized motivational message",
  "next_30_day_focus": "what to focus on in the next 30 days",
  "celebration_points": ["positive point 1", "positive point 2"]
}}"""

        try:
            result = generate_json(prompt, max_tokens=800)
            rating = result.get("performance_rating", "satisfactory")
            thought = (
                f"Performance evaluation: {rating}. "
                f"Assessment score: {self.assessment.get('score', 0) if self.assessment else 'N/A'}. "
                f"Roadmap progress: {progress_pct:.1f}%."
            )
        except Exception as e:
            result = {"error": str(e)}
            thought = f"Performance evaluation encountered an issue: {e}"

        return self._add_step(AgentAction.EVALUATE_PERFORMANCE, thought, result)

    # ── Step 7: Explain Decision ──────────────────────────────────────────────

    def explain_decision(self, decision_context: str) -> AgentStep:
        """Step 7: Explain a specific AI decision in plain language."""
        prompt = f"""You are LearnMate explaining an AI recommendation to a student.

Context: {decision_context}
Student: {self.profile.get('name', 'Student')}
Experience Level: {self.profile.get('experience_level', 'Beginner')}

Explain this decision/recommendation in clear, friendly language that a student can understand.
Avoid technical jargon. Focus on the student's benefit.

Return a JSON object:
{{
  "explanation": "plain-language explanation (2-3 sentences)",
  "reasoning_steps": ["step 1", "step 2", "step 3"],
  "student_benefit": "how this helps the student",
  "alternatives_considered": ["alternative 1", "alternative 2"],
  "confidence": "high|medium|low",
  "human_oversight_note": "note reminding student they can override this recommendation"
}}"""

        try:
            result = generate_json(prompt, max_tokens=600)
            thought = f"Explaining decision: {decision_context[:100]}..."
        except Exception as e:
            result = {"error": str(e)}
            thought = f"Decision explanation encountered an issue: {e}"

        return self._add_step(AgentAction.EXPLAIN_DECISION, thought, result)

    # ── Full Workflow ─────────────────────────────────────────────────────────

    def run_full_workflow(self) -> Dict[str, Any]:
        """
        Execute the complete agentic workflow in sequence:
        analyze → identify gaps → plan → recommend → monitor → evaluate.
        Returns all steps and a final summary.
        """
        self.steps = []  # Reset
        self._load_context()

        if not self.profile:
            return {
                "success": False,
                "error": "Student profile not found. Please complete onboarding first.",
                "steps": [],
            }

        # Execute all steps
        step1 = self.analyze_profile()
        step2 = self.identify_skill_gaps()
        step3 = self.create_learning_plan()
        step4 = self.recommend_resources()
        step5 = self.monitor_progress()
        step6 = self.evaluate_performance()

        return {
            "success": True,
            "student_name": self.profile.get("name", "Student"),
            "steps": [s.to_dict() for s in self.steps],
            "summary": {
                "profile_analysis": step1.result,
                "skill_gaps": step2.result,
                "learning_plan": step3.result,
                "resources": step4.result,
                "progress": step5.result,
                "performance": step6.result,
            },
        }


# ─── Helper ───────────────────────────────────────────────────────────────────

def _expected_progress_pct(profile: Optional[Dict]) -> float:
    """Rough estimate of where the student should be based on time elapsed."""
    if not profile:
        return 0.0
    total_weeks = profile.get("learning_duration_weeks", 12)
    # Without tracking start date precisely, assume 30% is a healthy floor
    return 30.0
