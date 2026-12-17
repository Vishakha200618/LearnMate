"""
LearnMate Database Models
Defines SQLite schema for all application data.
"""

CREATE_STUDENTS_TABLE = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    education TEXT,
    academic_year TEXT,
    interests TEXT,          -- JSON list
    existing_skills TEXT,    -- JSON list
    experience_level TEXT,
    career_goals TEXT,
    learning_style TEXT,
    weekly_hours INTEGER,
    learning_duration_weeks INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""

CREATE_ASSESSMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_email TEXT NOT NULL,
    domain TEXT NOT NULL,
    questions TEXT NOT NULL,       -- JSON
    answers TEXT,                  -- JSON
    score REAL,
    strengths TEXT,                -- JSON list
    weaknesses TEXT,               -- JSON list
    skill_gaps TEXT,               -- JSON list
    feedback TEXT,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_email) REFERENCES students(email)
)
"""

CREATE_ROADMAPS_TABLE = """
CREATE TABLE IF NOT EXISTS roadmaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_email TEXT NOT NULL,
    domain TEXT NOT NULL,
    roadmap_data TEXT NOT NULL,    -- JSON
    version INTEGER DEFAULT 1,
    is_active INTEGER DEFAULT 1,
    agent_reasoning TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_email) REFERENCES students(email)
)
"""

CREATE_PROGRESS_TABLE = """
CREATE TABLE IF NOT EXISTS progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_email TEXT NOT NULL,
    roadmap_id INTEGER NOT NULL,
    phase_index INTEGER NOT NULL,
    topic TEXT NOT NULL,
    status TEXT DEFAULT 'pending',  -- pending | in_progress | completed
    notes TEXT,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_email) REFERENCES students(email),
    FOREIGN KEY (roadmap_id) REFERENCES roadmaps(id)
)
"""

CREATE_PROJECTS_TABLE = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_email TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    domain TEXT,
    technologies TEXT,             -- JSON list
    status TEXT DEFAULT 'planning', -- planning | in_progress | completed
    github_url TEXT,
    notes TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (student_email) REFERENCES students(email)
)
"""

CREATE_CHAT_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_email TEXT NOT NULL,
    role TEXT NOT NULL,            -- user | assistant
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_email) REFERENCES students(email)
)
"""

CREATE_AGENT_LOGS_TABLE = """
CREATE TABLE IF NOT EXISTS agent_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_email TEXT NOT NULL,
    action TEXT NOT NULL,
    reasoning TEXT,
    input_data TEXT,               -- JSON
    output_data TEXT,              -- JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_email) REFERENCES students(email)
)
"""

ALL_TABLES = [
    CREATE_STUDENTS_TABLE,
    CREATE_ASSESSMENTS_TABLE,
    CREATE_ROADMAPS_TABLE,
    CREATE_PROGRESS_TABLE,
    CREATE_PROJECTS_TABLE,
    CREATE_CHAT_HISTORY_TABLE,
    CREATE_AGENT_LOGS_TABLE,
]
