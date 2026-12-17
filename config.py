"""
LearnMate Configuration Module
Loads environment variables and provides application-wide settings.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─── IBM watsonx.ai Credentials ───────────────────────────────────────────────
IBM_CLOUD_API_KEY: str = os.getenv("IBM_CLOUD_API_KEY", "")
WATSONX_PROJECT_ID: str = os.getenv("WATSONX_PROJECT_ID", "")
WATSONX_URL: str = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
WATSONX_MODEL_ID: str = os.getenv("WATSONX_MODEL_ID", "ibm/granite-4-h-small")

# ─── Application Settings ─────────────────────────────────────────────────────
APP_NAME = "LearnMate"
APP_VERSION = "1.0.0"
APP_TAGLINE = "Your Personal AI Learning Coach"

# ─── Database ─────────────────────────────────────────────────────────────────
DB_PATH = "learnmate.db"

# ─── LLM Generation Parameters ────────────────────────────────────────────────
LLM_MAX_TOKENS = 2048
LLM_TEMPERATURE = 0.7
LLM_TOP_P = 0.95

# ─── Assessment Settings ──────────────────────────────────────────────────────
ASSESSMENT_MCQ_COUNT = 5
ASSESSMENT_SHORT_ANS_COUNT = 2
MAX_INPUT_LENGTH = 2000  # characters

# ─── Credential Validation ────────────────────────────────────────────────────
def credentials_configured() -> bool:
    """Return True only when all IBM Cloud credentials are present and non-placeholder."""
    placeholders = {"your_ibm_cloud_api_key_here", "your_watsonx_project_id_here", ""}
    return (
        IBM_CLOUD_API_KEY not in placeholders
        and WATSONX_PROJECT_ID not in placeholders
        and WATSONX_URL.startswith("https://")
    )


# ─── UI Theme ─────────────────────────────────────────────────────────────────
THEME = {
    "primary": "#3B82F6",       # Blue
    "secondary": "#7C3AED",     # Purple
    "accent": "#06B6D4",        # Cyan
    "success": "#10B981",       # Green
    "warning": "#F59E0B",       # Amber
    "error": "#EF4444",         # Red
    "bg": "#FFFFFF",
    "surface": "#F8FAFC",
    "border": "#E2E8F0",
    "text": "#1E293B",
    "muted": "#64748B",
}

# ─── Navigation Pages ─────────────────────────────────────────────────────────
PAGES = [
    "🏠 Dashboard",
    "👤 My Profile",
    "📝 Skill Assessment",
    "🗺️ Learning Roadmap",
    "🤖 AI Learning Coach",
    "📊 Progress Tracker",
    "⚙️ Settings",
    "⚖️ AI Ethics & Governance",
]

# ─── Experience Levels ────────────────────────────────────────────────────────
EXPERIENCE_LEVELS = ["Beginner", "Intermediate", "Advanced"]

# ─── Learning Styles ──────────────────────────────────────────────────────────
LEARNING_STYLES = [
    "Visual (videos, diagrams)",
    "Reading/Writing (articles, docs)",
    "Hands-on (projects, coding)",
    "Mixed",
]

# ─── Interest Domains ─────────────────────────────────────────────────────────
DOMAINS = [
    "Data Science & Machine Learning",
    "Web Development",
    "Mobile Development",
    "Cloud Computing",
    "Cybersecurity",
    "DevOps & MLOps",
    "Artificial Intelligence",
    "Blockchain",
    "Internet of Things (IoT)",
    "Game Development",
    "Software Engineering",
    "Database Administration",
]
