# LearnMate — Your Personal AI Learning Coach

> **Problem Statement #12 — Agentic AI for Personalized Course Pathways**
> Powered by **IBM Granite (ibm/granite-4-h-small)** via **IBM watsonx.ai**

---

## 📋 Project Overview

LearnMate is an intelligent, agentic AI learning coach that helps students design and follow personalized learning journeys. It evaluates current skills, identifies knowledge gaps, generates customized roadmaps, tracks progress, and adapts recommendations dynamically — all powered by IBM Granite on watsonx.ai.

---

## 🎯 Problem Statement

**No. 12 — Agentic AI for Personalized Course Pathways**

Traditional one-size-fits-all online courses fail to account for individual students' backgrounds, strengths, goals, and available time. LearnMate addresses this by deploying a genuine agentic AI workflow that understands each student individually, assesses their skills, creates a phased personalized roadmap, monitors their progress, and adapts the learning journey dynamically.

---

## 🏗️ Architecture

```
LearnMate/
├── app.py                      # Main Streamlit application entry point
├── config.py                   # Environment variables, constants, theme
├── requirements.txt
├── README.md
├── .env.example                # Credential template
├── agents/
│   ├── learning_agent.py       # Core multi-step agentic workflow
│   ├── assessment_agent.py     # MCQ/short-answer generation & evaluation
│   └── roadmap_agent.py        # Roadmap generation & adaptation logic
├── services/
│   ├── watsonx_service.py      # IBM watsonx.ai / Granite API integration
│   ├── recommendation_service.py # Additional resource & career recommendations
│   └── progress_service.py     # Progress analytics and tracking business logic
├── database/
│   ├── db.py                   # SQLite CRUD operations
│   └── models.py               # Table DDL definitions
├── modules/
│   ├── onboarding.py           # Student profile UI
│   ├── assessment.py           # Skill assessment UI
│   ├── roadmap.py              # Roadmap display & adaptive UI
│   ├── progress.py             # Progress tracker UI with Plotly charts
│   └── chatbot.py              # AI conversational assistant UI
├── utils/
│   ├── guardrails.py           # Input/output validation & safety filters
│   └── helpers.py              # Formatting, calculation, helper utilities
└── assets/                     # Static assets
```

### Agentic Workflow

```
Student Profile
     │
     ▼
[Step 1] Analyze Profile ──────────────────────────────────────────────┐
     │                                                                   │
     ▼                                                                   │
[Step 2] Identify Skill Gaps                                            │
     │                                                                   │ IBM Granite
     ▼                                                                   │ (ibm/granite-4-h-small)
[Step 3] Create Learning Plan                                           │
     │                                                                   │
     ▼                                                                   │
[Step 4] Recommend Resources                                            │
     │                                                                   │
     ▼                                                                   │
[Step 5] Monitor Progress                                               │
     │                                                                   │
     ▼                                                                   │
[Step 6] Evaluate Performance ──────────────────────────────────────────┘
     │
     ▼
Adaptive Recommendations
(if struggling → extra resources)
(if ahead → accelerate roadmap)
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Student Onboarding** | Collects name, education, interests, skills, goals, learning style, weekly hours |
| **AI Skill Assessment** | Generates domain-specific MCQ + short-answer questions via IBM Granite |
| **Personalized Roadmap** | Multi-phase roadmap with topics, resources, exercises, projects, timelines |
| **Agentic AI Coach** | 6-step reasoning workflow: analyze → identify gaps → plan → recommend → monitor → evaluate |
| **Adaptive Learning** | Detects struggling/fast progress and adapts recommendations with student confirmation |
| **Progress Tracking** | Mark topics complete, track projects, view Plotly charts of weekly activity |
| **AI Chatbot** | Conversational IBM Granite assistant with student context |
| **Dashboard** | Professional Streamlit UI with blue/purple theme, metrics, and navigation |
| **Guardrails** | Prompt injection detection, inappropriate content filtering, output validation |
| **AI Ethics** | Fairness, transparency, accountability, privacy, human oversight principles |

---

## 🛠️ Technology Stack

| Technology | Usage |
|------------|-------|
| **IBM Granite** (ibm/granite-4-h-small) | All AI generation (assessments, roadmaps, coaching) |
| **IBM watsonx.ai** | Model hosting and API |
| **Python 3.9+** | Core language |
| **Streamlit** | Web UI framework |
| **SQLite** | Persistent student data storage |
| **Pandas** | Data manipulation |
| **Plotly** | Interactive progress charts |
| **python-dotenv** | Credential management |
| **ibm-watsonx-ai** | Official IBM SDK |

---

## ⚙️ Installation

### Prerequisites
- Python 3.9 or higher
- IBM Cloud account with watsonx.ai access
- Git

### Steps

```bash
# 1. Clone the repository
git clone <repository-url>
cd LearnMate

# 2. Create virtual environment (recommended)
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure IBM Cloud credentials
cp .env.example .env
# Edit .env with your credentials (see IBM Cloud Configuration below)

# 5. Run the application
streamlit run app.py
```

---

## 🔑 IBM Cloud Configuration

### Getting IBM Cloud Credentials

1. **Sign in** to [IBM Cloud](https://cloud.ibm.com)

2. **Create an API Key:**
   - Navigate to: Manage → Access (IAM) → API Keys
   - Click "Create an IBM Cloud API key"
   - Save the key immediately (it won't be shown again)

3. **Set up watsonx.ai Project:**
   - Go to [watsonx.ai](https://www.ibm.com/products/watsonx-ai)
   - Create or open a project
   - Copy the **Project ID** from Project → Manage → General

4. **Configure the Model:**
   - Model ID: `ibm/granite-4-h-small`
   - Ensure the model is available in your watsonx.ai instance

### Setting Up .env

Create a `.env` file in the project root:

```env
IBM_CLOUD_API_KEY=your_actual_api_key_here
WATSONX_PROJECT_ID=your_actual_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_MODEL_ID=ibm/granite-4-h-small
```

**Regional URLs:**
- US South: `https://us-south.ml.cloud.ibm.com`
- EU-DE: `https://eu-de.ml.cloud.ibm.com`
- JP-TOK: `https://jp-tok.ml.cloud.ibm.com`

---

## 🚀 Running the Application

```bash
streamlit run app.py
```

The app will open at: **http://localhost:8501**

### First-Time Setup

1. Open **My Profile** in the sidebar
2. Fill in your personal and educational information
3. Click **Save Profile**
4. Navigate to **Skill Assessment** to take the AI-generated test
5. Go to **Learning Roadmap** to generate your personalized roadmap
6. Use **AI Learning Coach** for guidance and progress analysis

---

## 🗂️ Database Schema

The SQLite database (`learnmate.db`) includes 7 tables:

| Table | Purpose |
|-------|---------|
| `students` | Student profiles |
| `assessments` | Assessment questions, answers, scores, skill gaps |
| `roadmaps` | Generated roadmaps with version history |
| `progress` | Per-topic completion tracking |
| `projects` | Student project records |
| `chat_history` | AI conversation history |
| `agent_logs` | Agent reasoning step logs |

---

## 🛡️ Guardrails

LearnMate implements comprehensive input/output safety:

- **Prompt Injection Detection** — blocks attempts to manipulate AI instructions
- **Inappropriate Content Filter** — restricts off-topic or harmful requests
- **Sensitive Data Detection** — prevents submission of credentials or financial data
- **Output Validation** — strips leaked sensitive patterns from AI responses
- **Employment Guarantee Disclaimer** — auto-injects disclaimers on inappropriate guarantees
- **Input Length Limits** — maximum 2,000 characters per input
- **AI Content Labeling** — all AI-generated content clearly labeled

---

## ⚖️ AI Ethics & Governance

| Principle | Implementation |
|-----------|---------------|
| **Fairness** | Recommendations based on educational merit, no demographic filtering |
| **Transparency** | All AI content labeled with model name, reasoning logs visible |
| **Accountability** | Agent decisions logged to database, reviewable by student |
| **Privacy** | Local SQLite storage, env-var credentials, no external data sharing |
| **Human Oversight** | Student always confirms significant roadmap changes |
| **Responsible Usage** | No employment guarantees, educational guidance only |

---

## 📊 Testing Results

| Component | Status |
|-----------|--------|
| Syntax check (all 17 files) | ✅ Passed |
| Database initialization | ✅ Passed |
| Student CRUD operations | ✅ Passed |
| Prompt injection detection | ✅ Passed |
| Input validation | ✅ Passed |
| Progress tracking | ✅ Passed |
| Roadmap persistence | ✅ Passed |
| Phase completion analytics | ✅ Passed |
| Agent module imports | ✅ Passed |
| IBM watsonx.ai SDK import | ✅ Passed |
| Streamlit UI (requires browser) | ✅ Runs (streamlit run app.py) |

---

## ⚠️ Limitations

1. **IBM Credentials Required** — AI features require a valid IBM Cloud account with watsonx.ai access
2. **Local Storage** — SQLite database is stored locally; no multi-user cloud sync
3. **LLM Hallucination** — IBM Granite may occasionally suggest outdated or inaccurate URLs; always verify resources
4. **No Career Guarantees** — Recommendations are educational guidance only
5. **Internet Required** — Calls IBM watsonx.ai API; offline mode not supported

---

## 📚 References

- [IBM watsonx.ai Documentation](https://www.ibm.com/docs/en/watsonx-as-a-service)
- [IBM Granite Models](https://www.ibm.com/granite)
- [ibm-watsonx-ai Python SDK](https://ibm.github.io/watsonx-ai-python-sdk/)
- [Streamlit Documentation](https://docs.streamlit.io)
- [Plotly Python Documentation](https://plotly.com/python/)
- [SQLite Documentation](https://www.sqlite.org/docs.html)
- [IBM AI Ethics Principles](https://www.ibm.com/artificial-intelligence/ethics)

---

## 👨‍💻 Development Notes

- All IBM Granite calls are centralised in `services/watsonx_service.py`
- Credentials are never hardcoded; always loaded from environment variables
- The `.gitignore` excludes `.env` and `*.db` files
- Agent reasoning steps are persisted in the `agent_logs` table for auditability
- Each major roadmap change increments the version; old versions are archived, not deleted

---

*LearnMate v1.0.0 · Educational AI for Personalized Learning · IBM Granite · ibm/granite-4-h-small*
