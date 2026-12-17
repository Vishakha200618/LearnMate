"""
LearnMate Progress Tracker Module
Streamlit UI for tracking topics, projects, and learning progress.
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Dict, Any, List

from database.db import (
    get_progress, get_active_roadmap, get_projects,
    update_topic_status,
)
from services.progress_service import (
    get_full_progress_summary, mark_topic,
    add_student_project, update_student_project,
    get_progress_analytics,
)
from utils.helpers import format_date, status_badge


def render_progress(profile: Dict[str, Any]):
    """Render the progress tracking page."""
    st.markdown("## 📊 Progress Tracker")
    st.markdown("Track your learning journey, mark completed topics, and manage your projects.")

    email = profile["email"]
    active_roadmap = get_active_roadmap(email)

    if not active_roadmap:
        st.info("📌 No active roadmap found. Generate your learning roadmap first.")
        if st.button("Go to Learning Roadmap →"):
            st.session_state["current_page"] = "🗺️ Learning Roadmap"
            st.rerun()
        return

    rd = active_roadmap.get("roadmap_data", {})
    summary = get_full_progress_summary(email, rd)
    analytics = get_progress_analytics(email, rd)

    # Progress overview cards
    _render_overview_cards(summary)

    # Charts
    _render_charts(analytics, summary)

    # Topic tracker
    st.markdown("---")
    _render_topic_tracker(email, active_roadmap, summary)

    # Projects
    st.markdown("---")
    _render_projects_section(email)


def _render_overview_cards(summary: Dict):
    """Display metric cards at the top of the page."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(
            "Overall Progress",
            f"{summary['overall_pct']:.1f}%",
            delta=None,
        )
    with col2:
        st.metric("Topics Completed", summary["completed_count"])
    with col3:
        st.metric("In Progress", summary["in_progress_count"])
    with col4:
        st.metric("Projects", f"{summary['completed_projects']}/{summary['total_projects']}")

    # Progress bar
    pct = summary["overall_pct"]
    st.progress(int(pct), text=f"Overall Completion: {pct:.1f}%")


def _render_charts(analytics: Dict, summary: Dict):
    """Render Plotly charts for progress visualization."""
    col1, col2 = st.columns(2)

    with col1:
        # Phase completion bar chart
        if analytics["phase_names"]:
            fig_phase = go.Figure(go.Bar(
                x=analytics["phase_pcts"],
                y=analytics["phase_names"],
                orientation="h",
                marker=dict(
                    color=analytics["phase_pcts"],
                    colorscale=[[0, "#E2E8F0"], [0.5, "#7C3AED"], [1, "#3B82F6"]],
                    cmin=0,
                    cmax=100,
                ),
                text=[f"{p:.0f}%" for p in analytics["phase_pcts"]],
                textposition="outside",
            ))
            fig_phase.update_layout(
                title="Phase Completion",
                xaxis=dict(range=[0, 110], ticksuffix="%"),
                height=300,
                margin=dict(l=10, r=30, t=40, b=10),
                plot_bgcolor="white",
                paper_bgcolor="white",
            )
            st.plotly_chart(fig_phase, use_container_width=True)
        else:
            st.info("No phase data available yet.")

    with col2:
        # Topic status pie chart
        if any(analytics["status_values"]):
            fig_pie = go.Figure(go.Pie(
                labels=analytics["status_labels"],
                values=analytics["status_values"],
                marker=dict(colors=["#10B981", "#3B82F6", "#E2E8F0"]),
                hole=0.4,
                textinfo="percent+label",
            ))
            fig_pie.update_layout(
                title="Topic Status Distribution",
                height=300,
                margin=dict(l=10, r=10, t=40, b=10),
                showlegend=False,
                paper_bgcolor="white",
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No progress data yet.")

    # Weekly activity chart
    if analytics["weeks"] and any(analytics["weekly_counts"]):
        fig_weekly = go.Figure(go.Bar(
            x=analytics["weeks"],
            y=analytics["weekly_counts"],
            marker=dict(color="#7C3AED"),
        ))
        fig_weekly.update_layout(
            title="Weekly Learning Activity (Topics Completed)",
            xaxis_title="Week",
            yaxis_title="Topics Completed",
            height=250,
            margin=dict(l=10, r=10, t=40, b=10),
            plot_bgcolor="white",
            paper_bgcolor="white",
        )
        st.plotly_chart(fig_weekly, use_container_width=True)


def _render_topic_tracker(email: str, active_roadmap: Dict, summary: Dict):
    """Render the per-topic status update section."""
    st.markdown("### 📚 Topic Progress")

    rd = active_roadmap.get("roadmap_data", {})
    phases = rd.get("phases", [])
    progress_rows = get_progress(email)

    if not progress_rows:
        st.info("No topics found. Your progress will appear here after roadmap generation.")
        return

    # Group by phase
    for phase_idx, phase in enumerate(phases):
        phase_rows = [r for r in progress_rows if r.get("phase_index") == phase_idx]
        if not phase_rows:
            continue

        completed = sum(1 for r in phase_rows if r.get("status") == "completed")
        total = len(phase_rows)
        pct = int((completed / total * 100) if total > 0 else 0)

        with st.expander(f"📌 {phase.get('name', f'Phase {phase_idx+1}')} — {pct}% complete"):
            for row in phase_rows:
                col1, col2, col3 = st.columns([3, 2, 2])
                with col1:
                    st.markdown(f"**{row['topic']}**")
                with col2:
                    st.markdown(
                        status_badge(row.get("status", "pending")),
                        unsafe_allow_html=True,
                    )
                with col3:
                    new_status = st.selectbox(
                        "Status",
                        options=["pending", "in_progress", "completed"],
                        index=["pending", "in_progress", "completed"].index(
                            row.get("status", "pending")
                        ),
                        key=f"status_{row['id']}",
                        label_visibility="collapsed",
                    )
                    if new_status != row.get("status", "pending"):
                        success, msg = mark_topic(row["id"], new_status)
                        if success:
                            st.toast(msg, icon="✅")
                            st.rerun()
                        else:
                            st.error(msg)

                if row.get("completed_at"):
                    st.caption(f"Completed: {format_date(row['completed_at'])}")
                st.markdown("---")


def _render_projects_section(email: str):
    """Render project management section."""
    st.markdown("### 🛠️ My Projects")

    projects = get_projects(email)

    # Add new project
    with st.expander("➕ Add New Project"):
        with st.form("add_project_form"):
            title = st.text_input("Project Title *", max_chars=200)
            description = st.text_area("Description", max_chars=500, height=80)
            tech_raw = st.text_input("Technologies (comma-separated)", max_chars=200)
            domain = st.text_input("Domain", max_chars=100)
            github_url = st.text_input("GitHub URL (optional)", max_chars=300)
            status = st.selectbox("Status", ["planning", "in_progress", "completed"])

            if st.form_submit_button("Add Project", type="primary"):
                if not title.strip():
                    st.error("Project title is required.")
                else:
                    techs = [t.strip() for t in tech_raw.split(",") if t.strip()]
                    success, msg = add_student_project(email, {
                        "title": title.strip(),
                        "description": description.strip(),
                        "technologies": techs,
                        "domain": domain.strip(),
                        "github_url": github_url.strip(),
                        "status": status,
                    })
                    if success:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    if not projects:
        st.info("No projects yet. Add your first project above!")
        return

    # Display projects
    for project in projects:
        with st.expander(f"📁 {project['title']} — {project.get('status', 'planning').replace('_', ' ').title()}"):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Domain:** {project.get('domain', 'N/A')}")
                st.markdown(f"**Description:** {project.get('description', 'N/A')}")
                techs = project.get("technologies", [])
                if techs:
                    st.markdown(f"**Technologies:** {', '.join(techs)}")
            with col2:
                if project.get("github_url"):
                    st.markdown(f"**GitHub:** [{project['github_url']}]({project['github_url']})")
                st.markdown(f"**Started:** {format_date(project.get('started_at'))}")
                if project.get("completed_at"):
                    st.markdown(f"**Completed:** {format_date(project['completed_at'])}")

            # Quick status update
            new_status = st.selectbox(
                "Update Status",
                ["planning", "in_progress", "completed"],
                index=["planning", "in_progress", "completed"].index(
                    project.get("status", "planning")
                ),
                key=f"proj_status_{project['id']}",
            )
            if new_status != project.get("status"):
                update_data = {"status": new_status}
                if new_status == "completed":
                    from utils.helpers import now_iso
                    update_data["completed_at"] = now_iso()
                success, msg = update_student_project(project["id"], update_data)
                if success:
                    st.toast(msg, icon="✅")
                    st.rerun()
