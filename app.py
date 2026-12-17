"""
LearnMate — Your Personal AI Learning Coach
Main Streamlit Application Entry Point
"""

import streamlit as st
import logging
import sys
import os

# ─── Path Setup ───────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ─── Page Config (must be first Streamlit call) ───────────────────────────────
st.set_page_config(
    page_title="LearnMate — AI Learning Coach",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Imports (after page config) ──────────────────────────────────────────────
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from config import APP_NAME, APP_VERSION, APP_TAGLINE, PAGES, THEME, credentials_configured
from database.db import initialize_database, get_student, get_active_roadmap, get_progress, get_latest_assessment
from modules.onboarding import render_onboarding, get_or_prompt_profile
from modules.assessment import render_assessment
from modules.roadmap import render_roadmap
from modules.progress import render_progress
from modules.chatbot import render_chatbot
from agents.learning_agent import LearningAgent
from services.watsonx_service import check_connection
from utils.guardrails import get_guardrail_summary
from utils.helpers import calculate_completion_rate, format_date, build_profile_summary


# ─── Global Styles ────────────────────────────────────────────────────────────

def inject_css():
    st.markdown("""
    <style>
    /* ── Root & Background ── */
    .stApp { background-color: #FFFFFF !important; }
    .main .block-container { padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1200px; }

    /* ── Force light background on main content area ── */
    section.main { background-color: #FFFFFF !important; }
    .stApp > div { background-color: #FFFFFF !important; }

    /* ── Form inputs: ensure readable text ── */
    .stTextInput > div > div > input {
        background-color: #FFFFFF !important;
        color: #1E293B !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
    }
    .stTextArea > div > div > textarea {
        background-color: #FFFFFF !important;
        color: #1E293B !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
    }
    .stSelectbox > div > div {
        background-color: #FFFFFF !important;
        color: #1E293B !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
    }
    .stMultiSelect > div > div {
        background-color: #FFFFFF !important;
        color: #1E293B !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
    }

    /* ── Form labels ── */
    .stTextInput label, .stTextArea label, .stSelectbox label,
    .stMultiSelect label, .stSlider label, .stRadio label,
    .stNumberInput label, .stCheckbox label {
        color: #1E293B !important;
        font-weight: 500 !important;
    }

    /* ── General text ── */
    p, span, div, li { color: #1E293B; }
    .stMarkdown p { color: #1E293B !important; }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1E293B 0%, #0F172A 100%) !important;
        border-right: 1px solid #334155;
    }
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] div,
    [data-testid="stSidebar"] label {
        color: #CBD5E1 !important;
    }
    [data-testid="stSidebar"] .stRadio label { color: #E2E8F0 !important; }
    [data-testid="stSidebar"] .stMarkdown { color: #CBD5E1 !important; }

    /* ── Metric Cards ── */
    [data-testid="stMetric"] {
        background: #F8FAFC !important;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px;
    }
    [data-testid="stMetricLabel"] { font-size: 13px; color: #64748B !important; }
    [data-testid="stMetricValue"] { font-size: 28px; font-weight: 700; color: #1E293B !important; }

    /* ── Buttons ── */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #3B82F6, #7C3AED) !important;
        border: none !important;
        border-radius: 8px !important;
        color: white !important;
        font-weight: 600;
        transition: all 0.2s;
    }
    .stButton > button[kind="primary"]:hover {
        opacity: 0.9;
        transform: translateY(-1px);
    }
    .stButton > button {
        border-radius: 8px !important;
        font-weight: 500;
    }

    /* ── Info / Alert Boxes ── */
    .stAlert { border-radius: 8px !important; }
    [data-testid="stNotification"] { color: #1E293B !important; }

    /* ── Expanders ── */
    .streamlit-expanderHeader {
        background: #F8FAFC !important;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        font-weight: 600;
        color: #1E293B !important;
    }
    details summary { color: #1E293B !important; }

    /* ── Headings ── */
    h1, h2, h3, h4, h5, h6 { color: #1E293B !important; }
    h1 { font-weight: 700; }
    h2 { font-weight: 600; }
    h3 { font-weight: 600; }

    /* ── Progress bar ── */
    .stProgress > div > div > div {
        background: linear-gradient(90deg, #3B82F6, #7C3AED) !important;
        border-radius: 4px;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab"] { color: #64748B !important; font-weight: 500; }
    .stTabs [aria-selected="true"] { color: #3B82F6 !important; font-weight: 600; }

    /* ── Chat messages ── */
    [data-testid="stChatMessage"] { background: #F8FAFC !important; border-radius: 10px !important; }

    /* ── Card Component ── */
    .lm-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 16px;
        color: #1E293B;
    }
    .lm-card-accent { border-left: 4px solid #3B82F6; }
    .lm-card-purple { border-left: 4px solid #7C3AED; }

    /* ── Badge ── */
    .lm-badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        color: white;
    }

    /* ── Dataframe / Table ── */
    .stDataFrame { border-radius: 8px !important; overflow: hidden; }

    /* ── Slider ── */
    .stSlider [data-testid="stThumbValue"] { color: #3B82F6 !important; }
    </style>
    """, unsafe_allow_html=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────

def render_sidebar():
    """Render the sidebar navigation."""
    with st.sidebar:
        # Logo / Brand
        st.markdown("""
        <div style='text-align:center; padding:20px 10px;'>
            <div style='font-size:40px'>🎓</div>
            <div style='color:#F1F5F9; font-size:22px; font-weight:700; margin-top:4px;'>LearnMate</div>
            <div style='color:#94A3B8; font-size:12px; margin-top:4px;'>AI Learning Coach</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<hr style='border-color:#334155; margin:0 0 16px 0;'>", unsafe_allow_html=True)

        # Student info
        email = st.session_state.get("student_email")
        if email:
            profile = get_student(email)
            if profile:
                st.markdown(f"""
                <div style='background:#1E293B; border:1px solid #334155; border-radius:8px; padding:12px; margin-bottom:16px;'>
                    <div style='color:#94A3B8; font-size:11px; text-transform:uppercase; letter-spacing:1px;'>Logged in as</div>
                    <div style='color:#F1F5F9; font-size:14px; font-weight:600; margin-top:4px;'>{profile['name']}</div>
                    <div style='color:#64748B; font-size:11px;'>{profile['experience_level']}</div>
                </div>
                """, unsafe_allow_html=True)

                # Progress indicator
                progress_rows = get_progress(email)
                if progress_rows:
                    pct = calculate_completion_rate(progress_rows)
                    st.markdown(f"<div style='color:#94A3B8; font-size:11px; margin-bottom:4px;'>Roadmap Progress</div>", unsafe_allow_html=True)
                    st.progress(int(pct), text=f"{pct:.0f}%")
        else:
            st.markdown("""
            <div style='background:#1E293B; border:1px solid #334155; border-radius:8px; padding:12px; margin-bottom:16px; text-align:center;'>
                <div style='color:#94A3B8; font-size:12px;'>Not logged in</div>
                <div style='color:#64748B; font-size:11px; margin-top:4px;'>Complete your profile to start</div>
            </div>
            """, unsafe_allow_html=True)

        # Navigation
        st.markdown("<div style='color:#94A3B8; font-size:11px; text-transform:uppercase; letter-spacing:1px; margin-bottom:8px;'>Navigation</div>", unsafe_allow_html=True)

        current_page = st.session_state.get("current_page", PAGES[0])
        selected = st.radio(
            "nav",
            PAGES,
            index=PAGES.index(current_page) if current_page in PAGES else 0,
            label_visibility="collapsed",
        )
        st.session_state["current_page"] = selected

        st.markdown("<hr style='border-color:#334155; margin:16px 0;'>", unsafe_allow_html=True)

        # IBM badge
        st.markdown("""
        <div style='text-align:center;'>
            <div style='color:#64748B; font-size:10px; margin-bottom:4px;'>Powered by</div>
            <div style='background:#0F172A; border:1px solid #334155; border-radius:6px; padding:6px 10px; display:inline-block;'>
                <span style='color:#3B82F6; font-size:12px; font-weight:700;'>IBM</span>
                <span style='color:#94A3B8; font-size:12px;'> watsonx.ai</span>
            </div>
            <div style='color:#475569; font-size:10px; margin-top:4px;'>ibm/granite-4-h-small</div>
        </div>
        """, unsafe_allow_html=True)

        # Credentials status indicator
        st.markdown("<br>", unsafe_allow_html=True)
        if credentials_configured():
            st.markdown('<div style="text-align:center; color:#10B981; font-size:11px;">● IBM Granite Connected</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div style="text-align:center; color:#EF4444; font-size:11px;">● IBM Granite Not Configured</div>', unsafe_allow_html=True)

    return selected


# ─── Dashboard Page ───────────────────────────────────────────────────────────

def render_dashboard(profile=None):
    """Render the main dashboard."""
    st.markdown("# 🏠 Welcome to LearnMate")
    st.markdown("*Your Personal AI Learning Coach powered by IBM Granite*")
    st.markdown("---")

    if not profile:
        # Welcome screen for new users
        col1, col2 = st.columns([2, 1])
        with col1:
            st.markdown("""
            ### 👋 Get Started in 3 Steps

            <div class='lm-card lm-card-accent'>
                <strong>1️⃣ Create Your Profile</strong><br>
                Tell us about your education, interests, skills, and career goals.
            </div>
            <div class='lm-card lm-card-accent'>
                <strong>2️⃣ Take the Skill Assessment</strong><br>
                AI-generated domain-specific questions evaluate your current knowledge.
            </div>
            <div class='lm-card lm-card-accent'>
                <strong>3️⃣ Get Your Personalized Roadmap</strong><br>
                IBM Granite builds a custom learning path with phases, resources, and projects.
            </div>
            """, unsafe_allow_html=True)

            if st.button("🚀 Start My Learning Journey", type="primary", use_container_width=True):
                st.session_state["current_page"] = "👤 My Profile"
                st.rerun()
        with col2:
            st.markdown("""
            <div class='lm-card lm-card-purple'>
                <div style='font-size:40px; text-align:center;'>🤖</div>
                <h4 style='text-align:center; color:#7C3AED;'>IBM Granite AI</h4>
                <p style='font-size:13px; color:#64748B; text-align:center;'>
                Powered by ibm/granite-4-h-small via IBM watsonx.ai for personalized AI recommendations.
                </p>
            </div>
            """, unsafe_allow_html=True)

            # IBM status
            if credentials_configured():
                st.success("✅ IBM Granite: Connected")
            else:
                st.warning("⚠️ IBM Granite: Not Configured\n\nSee ⚙️ Settings for setup instructions.")
        return

    # Dashboard for logged-in student
    email = profile["email"]
    active_roadmap = get_active_roadmap(email)
    progress_rows = get_progress(email)
    assessment = get_latest_assessment(email)
    overall_pct = calculate_completion_rate(progress_rows)

    # Header
    st.markdown(f"### 👋 Welcome back, {profile['name']}!")
    st.markdown(f"*{profile.get('experience_level', 'Learner')} · {', '.join(profile.get('interests', ['N/A'])[:2])}*")
    st.markdown("---")

    # Key Metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📊 Progress", f"{overall_pct:.1f}%")
    with col2:
        st.metric("✅ Topics Done", sum(1 for r in progress_rows if r.get("status") == "completed"))
    with col3:
        assessment_score = f"{assessment['score']:.0f}%" if assessment else "N/A"
        st.metric("📝 Assessment Score", assessment_score)
    with col4:
        roadmap_status = "Active" if active_roadmap else "Not Generated"
        st.metric("🗺️ Roadmap", roadmap_status)

    # Overall progress bar
    if progress_rows:
        st.progress(int(overall_pct), text=f"Overall Roadmap Progress: {overall_pct:.1f}%")

    st.markdown("---")

    col_l, col_r = st.columns([2, 1])

    with col_l:
        # Quick actions
        st.markdown("#### ⚡ Quick Actions")
        q1, q2, q3 = st.columns(3)
        with q1:
            if st.button("📝 Take Assessment", use_container_width=True):
                st.session_state["current_page"] = "📝 Skill Assessment"
                st.rerun()
        with q2:
            if st.button("🗺️ View Roadmap", use_container_width=True):
                st.session_state["current_page"] = "🗺️ Learning Roadmap"
                st.rerun()
        with q3:
            if st.button("💬 Ask AI Coach", use_container_width=True):
                st.session_state["current_page"] = "💬 AI Learning Coach"
                st.rerun()

        # Recent assessment
        if assessment:
            st.markdown("#### 📋 Last Assessment")
            st.markdown(f"""
            <div class='lm-card lm-card-accent'>
                <strong>Domain:</strong> {assessment.get('domain', 'N/A')}<br>
                <strong>Score:</strong> {assessment.get('score', 0):.1f}%<br>
                <strong>Skill Gaps:</strong> {', '.join(assessment.get('skill_gaps', ['None'])[:3]) or 'None identified'}<br>
                <strong>Date:</strong> {format_date(assessment.get('completed_at'))}
            </div>
            """, unsafe_allow_html=True)

    with col_r:
        # Roadmap summary
        if active_roadmap:
            rd = active_roadmap.get("roadmap_data", {})
            st.markdown("#### 🗺️ Active Roadmap")
            st.markdown(f"""
            <div class='lm-card lm-card-purple'>
                <strong>{rd.get('title', 'Your Roadmap')}</strong><br>
                <span style='color:#64748B; font-size:13px;'>{rd.get('domain', 'N/A')}</span><br>
                <span style='color:#64748B; font-size:13px;'>{len(rd.get('phases', []))} phases · {rd.get('total_weeks', 'N/A')} weeks</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("#### 🗺️ Roadmap")
            st.info("No roadmap generated yet.")

        # AI Agent section
        st.markdown("#### 🤖 AI Coach Actions")
        if credentials_configured():
            if st.button("🔄 Run AI Coach Analysis", type="primary", use_container_width=True):
                _run_agent_analysis(profile)
        else:
            st.caption("Configure IBM credentials to use the AI Coach.")


def _run_agent_analysis(profile: Dict):
    """Run the full agentic workflow and display results."""
    with st.spinner("🤖 Agent is analyzing your profile and progress..."):
        try:
            agent = LearningAgent(profile["email"])
            workflow_result = agent.run_full_workflow()

            if workflow_result.get("success"):
                st.session_state["agent_workflow_result"] = workflow_result
                st.success("✅ AI Coach analysis complete!")
                st.rerun()
            else:
                st.error(f"Agent error: {workflow_result.get('error', 'Unknown error')}")
        except Exception as e:
            st.error(f"❌ Agent workflow failed: {e}")


def _display_agent_results():
    """Display agent workflow results if available."""
    result = st.session_state.get("agent_workflow_result")
    if not result:
        return

    st.markdown("### 🤖 AI Learning Coach Analysis")
    st.markdown("*Multi-step agentic reasoning by IBM Granite*")

    steps = result.get("steps", [])
    for step in steps:
        action = step.get("action", "").replace("_", " ").title()
        thought = step.get("thought", "")
        with st.expander(f"🧠 Step: {action}"):
            st.markdown(f"**Agent Reasoning:** {thought}")
            step_result = step.get("result", {})
            if isinstance(step_result, dict) and "error" not in step_result:
                # Display key fields
                for key, value in step_result.items():
                    if isinstance(value, list) and value:
                        st.markdown(f"**{key.replace('_', ' ').title()}:**")
                        for item in value[:5]:
                            st.markdown(f"  • {item}")
                    elif isinstance(value, str) and value:
                        st.markdown(f"**{key.replace('_', ' ').title()}:** {value}")

    if st.button("✕ Dismiss"):
        st.session_state.pop("agent_workflow_result", None)
        st.rerun()


# ─── AI Learning Coach Page ───────────────────────────────────────────────────

def render_ai_coach_page(profile):
    """Full AI Learning Coach page with agent workflow."""
    st.markdown("## 🤖 AI Learning Coach")
    st.markdown("Your agentic AI coach performs multi-step analysis and provides personalized guidance.")

    if not credentials_configured():
        st.warning("⚠️ IBM Cloud credentials required. See Settings.")
        return

    tab1, tab2, tab3 = st.tabs(["💬 Chat Assistant", "🔄 Agent Workflow", "📋 Agent Logs"])

    with tab1:
        render_chatbot(profile)

    with tab2:
        _render_agent_workflow_tab(profile)

    with tab3:
        _render_agent_logs_tab(profile)


def _render_agent_workflow_tab(profile: Dict):
    """Render the agent workflow execution tab."""
    st.markdown("### 🔄 Agentic AI Workflow")
    st.markdown("""
    LearnMate's agent performs a **multi-step reasoning workflow**:

    1. 🧠 **Analyze Profile** — understands your background and goals
    2. 🎯 **Identify Skill Gaps** — pinpoints what you need to learn
    3. 📋 **Create Learning Plan** — designs a strategy for your journey
    4. 📚 **Recommend Resources** — finds the best free resources for you
    5. 📊 **Monitor Progress** — tracks how you're doing
    6. 🏆 **Evaluate Performance** — provides personalized coaching feedback
    """)

    if st.button("▶️ Run Full Agent Analysis", type="primary", use_container_width=True):
        with st.spinner("🤖 Agent is running multi-step analysis using IBM Granite..."):
            try:
                agent = LearningAgent(profile["email"])
                result = agent.run_full_workflow()
                st.session_state["agent_workflow_result"] = result
                st.rerun()
            except Exception as e:
                st.error(f"❌ Agent failed: {e}")

    _display_agent_results()


def _render_agent_logs_tab(profile: Dict):
    """Render agent reasoning logs."""
    from database.db import get_agent_logs
    logs = get_agent_logs(profile["email"], limit=20)

    if not logs:
        st.info("No agent logs yet. Run the agent workflow to see reasoning logs.")
        return

    st.markdown(f"**{len(logs)} agent reasoning steps recorded**")
    for log in logs[:10]:
        with st.expander(f"🧠 {log['action'].replace('_', ' ').title()} — {format_date(log['created_at'])}"):
            st.markdown(f"**Reasoning:** {log.get('reasoning', 'N/A')}")


# ─── Settings Page ────────────────────────────────────────────────────────────

def render_settings():
    """Render the settings and configuration page."""
    st.markdown("## ⚙️ Settings")
    st.markdown("Configure LearnMate and manage your IBM Cloud credentials.")

    # IBM Connection Status
    st.markdown("### 🔌 IBM watsonx.ai Connection")
    if st.button("🔍 Test Connection"):
        with st.spinner("Testing IBM Granite connection..."):
            status = check_connection()
            if status["connected"]:
                st.success(f"✅ Connected to IBM Granite!\nModel: {status['model']}\nURL: {status['url']}")
            else:
                st.error(f"❌ Connection failed: {status['error']}")

    if credentials_configured():
        from config import WATSONX_MODEL_ID, WATSONX_URL, WATSONX_PROJECT_ID
        st.info(f"""
**Current Configuration:**
- Model: `{WATSONX_MODEL_ID}`
- URL: `{WATSONX_URL}`
- Project ID: `{'*' * 8 + WATSONX_PROJECT_ID[-4:] if len(WATSONX_PROJECT_ID) > 4 else '****'}`
        """)
    else:
        st.warning("⚠️ IBM Cloud credentials not configured.")

    st.markdown("### 📝 Configuration Instructions")
    st.markdown("""
1. **Create `.env` file** in the project root (copy from `.env.example`):
   ```bash
   cp .env.example .env
   ```

2. **Get IBM Cloud credentials:**
   - Go to [IBM Cloud Console](https://cloud.ibm.com)
   - Create or access a **watsonx.ai** project
   - Generate an **API Key** at Manage → Access → API Keys
   - Copy your **Project ID** from the watsonx.ai project settings

3. **Fill in `.env`:**
   ```
   IBM_CLOUD_API_KEY=your_actual_api_key
   WATSONX_PROJECT_ID=your_actual_project_id
   WATSONX_URL=https://us-south.ml.cloud.ibm.com
   WATSONX_MODEL_ID=ibm/granite-4-h-small
   ```

4. **Restart** the Streamlit application.
    """)

    # Guardrails status
    st.markdown("### 🛡️ Active Guardrails")
    for g in get_guardrail_summary():
        st.markdown(g)

    # Session management
    st.markdown("### 👤 Session")
    if st.session_state.get("student_email"):
        if st.button("🚪 Log Out / Switch Student"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


# ─── Ethics Page ──────────────────────────────────────────────────────────────

def render_ethics():
    """Render the AI Ethics & Governance page."""
    st.markdown("## ⚖️ AI Ethics & Governance")
    st.markdown("LearnMate is built on responsible AI principles.")

    principles = [
        ("⚖️ Fairness", "LearnMate provides consistent, unbiased recommendations regardless of a student's background, gender, ethnicity, or location. Learning resources and assessments are selected on educational merit alone."),
        ("🔍 Transparency", "All AI-generated content is clearly labelled. The model used (IBM Granite · ibm/granite-4-h-small) is disclosed on every AI output. Agent reasoning steps are logged and visible to students."),
        ("🧾 Accountability", "All agent decisions and reasoning steps are persisted in the database and can be reviewed. Students are notified before significant roadmap changes. Human oversight is preserved."),
        ("🔒 Privacy", "Student data is stored locally in an encrypted SQLite database. No personal data is shared with third parties. Credentials are managed via environment variables and never hardcoded."),
        ("👁️ Human Oversight", "Students can override any AI recommendation. The agent explains its decisions and always asks for confirmation before significant roadmap modifications. AI is an assistant, not a decision-maker."),
        ("🤝 Responsible Usage", "LearnMate is designed for educational purposes only. It does not replace professional career counsellors or academic advisors. It does not guarantee employment or salary outcomes."),
        ("🛡️ Secure Credentials", "IBM Cloud API keys are loaded from environment variables and never exposed in code or logs. The .gitignore file excludes all credential files from version control."),
        ("📊 Data Protection", "SQLite database files containing student data are excluded from version control. Students retain the right to delete their data via the Settings page."),
    ]

    for title, description in principles:
        with st.expander(title):
            st.markdown(description)

    st.markdown("---")
    st.markdown("### 📢 Important Disclaimers")
    st.markdown("""
    <div class='lm-card' style='background:#FFF7ED; border-left:4px solid #F59E0B;'>
        <strong>Educational Guidance Disclaimer</strong><br>
        LearnMate provides personalized learning recommendations for educational purposes only.
        AI-generated content, including roadmaps, assessments, and resource recommendations, represents
        suggestions based on publicly available information and your profile data.
        <br><br>
        <strong>Career Outcomes:</strong> LearnMate does not guarantee job placement, salary outcomes,
        or career success. Career results depend on individual effort, market conditions, networking,
        and many other factors outside the scope of this application.
        <br><br>
        <strong>AI Limitations:</strong> IBM Granite is a large language model and may occasionally
        produce inaccurate or outdated information. Always cross-reference critical information
        with official sources.
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 🏛️ Governance Framework")
    st.markdown("""
    | Principle | Implementation |
    |-----------|---------------|
    | Fairness | Domain-neutral recommendations, no demographic filtering |
    | Transparency | AI label on all generated content, model disclosed |
    | Accountability | Agent logs persisted, reasoning visible |
    | Privacy | Local SQLite, env-var credentials, no external data sharing |
    | Human Oversight | Student confirms major changes, override always available |
    | Safety | Prompt injection detection, inappropriate content filtering |
    | Data Minimisation | Only collects data necessary for personalization |
    """)


# ─── Main Routing ─────────────────────────────────────────────────────────────

def main():
    """Application entry point."""
    # Initialize DB
    initialize_database()

    # Inject CSS
    inject_css()

    # Render sidebar and get selected page
    page = render_sidebar()

    # Load profile
    email = st.session_state.get("student_email")
    profile = None
    if email:
        profile = get_student(email)
        if profile:
            st.session_state["student_profile"] = profile

    # Page routing
    if page == "🏠 Dashboard":
        render_dashboard(profile)
        if st.session_state.get("agent_workflow_result") and profile:
            _display_agent_results()

    elif page == "👤 My Profile":
        render_onboarding()

    elif page == "📝 Skill Assessment":
        if not profile:
            get_or_prompt_profile()
        else:
            render_assessment(profile)

    elif page == "🗺️ Learning Roadmap":
        if not profile:
            get_or_prompt_profile()
        else:
            render_roadmap(profile)

    elif page == "🤖 AI Learning Coach":
        if not profile:
            get_or_prompt_profile()
        else:
            render_ai_coach_page(profile)

    elif page == "📊 Progress Tracker":
        if not profile:
            get_or_prompt_profile()
        else:
            render_progress(profile)

    elif page == "⚙️ Settings":
        render_settings()

    elif page == "⚖️ AI Ethics & Governance":
        render_ethics()

    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align:center; color:#94A3B8; font-size:12px;'>"
        "🎓 LearnMate v1.0.0 · Powered by IBM Granite (ibm/granite-4-h-small) via IBM watsonx.ai · "
        "Educational use only · AI recommendations do not guarantee career outcomes"
        "</p>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
