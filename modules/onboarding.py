"""
LearnMate Onboarding Module
Streamlit UI for collecting student profile information.
"""

import streamlit as st
from typing import Dict, Any, Optional

from database.db import upsert_student, get_student
from utils.guardrails import validate_name, validate_email, validate_input
from config import EXPERIENCE_LEVELS, LEARNING_STYLES, DOMAINS


def render_onboarding():
    """Render the student onboarding / profile editing form."""
    st.markdown("## 👤 Student Profile")
    st.markdown("Complete your profile to receive personalized learning recommendations.")

    email = st.session_state.get("student_email", "")
    existing = get_student(email) if email else None

    with st.form("onboarding_form", clear_on_submit=False):
        st.markdown("### 📋 Personal Information")
        col1, col2 = st.columns(2)

        with col1:
            name = st.text_input(
                "Full Name *",
                value=existing.get("name", "") if existing else "",
                placeholder="e.g. Alex Johnson",
                max_chars=100,
            )
            email_input = st.text_input(
                "Email Address *",
                value=existing.get("email", "") if existing else "",
                placeholder="e.g. alex@example.com",
                max_chars=150,
            )
            education = st.text_input(
                "Highest Education Level",
                value=existing.get("education", "") if existing else "",
                placeholder="e.g. Bachelor's in Computer Science",
                max_chars=200,
            )

        with col2:
            academic_year = st.text_input(
                "Academic Year / Status",
                value=existing.get("academic_year", "") if existing else "",
                placeholder="e.g. 3rd Year, Working Professional, Graduate",
                max_chars=100,
            )
            experience_level = st.selectbox(
                "Experience Level *",
                options=EXPERIENCE_LEVELS,
                index=EXPERIENCE_LEVELS.index(existing.get("experience_level", "Beginner"))
                if existing and existing.get("experience_level") in EXPERIENCE_LEVELS else 0,
            )
            learning_style = st.selectbox(
                "Preferred Learning Style",
                options=LEARNING_STYLES,
                index=LEARNING_STYLES.index(existing.get("learning_style", "Mixed"))
                if existing and existing.get("learning_style") in LEARNING_STYLES else 3,
            )

        st.markdown("### 🎯 Learning Goals")
        interests = st.multiselect(
            "Domains of Interest *",
            options=DOMAINS,
            default=existing.get("interests", []) if existing else [],
            help="Select one or more domains you want to learn",
        )

        career_goals = st.text_area(
            "Career Goals *",
            value=existing.get("career_goals", "") if existing else "",
            placeholder="e.g. I want to become a Machine Learning Engineer at a top tech company.",
            max_chars=500,
            height=100,
        )

        st.markdown("### 🛠️ Skills & Availability")
        existing_skills_raw = st.text_area(
            "Existing Skills (comma-separated)",
            value=", ".join(existing.get("existing_skills", [])) if existing else "",
            placeholder="e.g. Python, HTML, SQL, Excel",
            max_chars=500,
            height=80,
        )

        col3, col4 = st.columns(2)
        with col3:
            weekly_hours = st.slider(
                "Available Weekly Study Hours",
                min_value=1,
                max_value=40,
                value=existing.get("weekly_hours", 10) if existing else 10,
                help="How many hours per week can you dedicate to learning?",
            )
        with col4:
            learning_duration = st.slider(
                "Target Learning Duration (weeks)",
                min_value=4,
                max_value=52,
                value=existing.get("learning_duration_weeks", 12) if existing else 12,
                help="How many weeks do you plan to follow this roadmap?",
            )

        st.markdown("---")
        submitted = st.form_submit_button(
            "💾 Save Profile",
            use_container_width=True,
            type="primary",
        )

        if submitted:
            _handle_form_submission(
                name=name,
                email=email_input,
                education=education,
                academic_year=academic_year,
                interests=interests,
                existing_skills_raw=existing_skills_raw,
                experience_level=experience_level,
                career_goals=career_goals,
                learning_style=learning_style,
                weekly_hours=weekly_hours,
                learning_duration=learning_duration,
            )


def _handle_form_submission(**kwargs):
    """Validate and persist student profile data."""
    errors = []

    name = kwargs["name"].strip()
    email = kwargs["email"].strip().lower()
    career_goals = kwargs["career_goals"].strip()

    # Validation
    valid_name, name_err = validate_name(name)
    if not valid_name:
        errors.append(name_err)

    valid_email, email_err = validate_email(email)
    if not valid_email:
        errors.append(email_err)

    if not kwargs["interests"]:
        errors.append("Please select at least one domain of interest.")

    if career_goals:
        valid_goals, goals_err = validate_input(career_goals)
        if not valid_goals:
            errors.append(goals_err)

    if errors:
        for err in errors:
            st.error(err)
        return

    # Parse skills
    skills_raw = kwargs["existing_skills_raw"]
    existing_skills = [s.strip() for s in skills_raw.split(",") if s.strip()] if skills_raw else []

    profile = {
        "name": name,
        "email": email,
        "education": kwargs["education"].strip(),
        "academic_year": kwargs["academic_year"].strip(),
        "interests": kwargs["interests"],
        "existing_skills": existing_skills,
        "experience_level": kwargs["experience_level"],
        "career_goals": career_goals,
        "learning_style": kwargs["learning_style"],
        "weekly_hours": kwargs["weekly_hours"],
        "learning_duration_weeks": kwargs["learning_duration"],
    }

    success = upsert_student(profile)
    if success:
        st.session_state["student_email"] = email
        st.session_state["student_profile"] = profile
        st.success(f"✅ Profile saved successfully! Welcome, {name}!")
        st.balloons()
    else:
        st.error("❌ Failed to save profile. Please try again.")


def get_or_prompt_profile() -> Optional[Dict[str, Any]]:
    """
    Return the current student profile from session or DB.
    If none exists, prompt the user to complete onboarding.
    """
    email = st.session_state.get("student_email")
    if email:
        profile = get_student(email)
        if profile:
            st.session_state["student_profile"] = profile
            return profile

    st.info("👋 Please complete your profile first to get started.")
    if st.button("Go to My Profile →"):
        st.session_state["current_page"] = "👤 My Profile"
        st.rerun()
    return None
