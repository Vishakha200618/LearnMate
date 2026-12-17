"""
LearnMate AI Chatbot Module
Conversational AI learning assistant powered by IBM Granite.
"""

import streamlit as st
from typing import Dict, Any, List

from services.watsonx_service import generate_text
from database.db import (
    save_chat_message, get_chat_history, clear_chat_history,
    get_active_roadmap, get_latest_assessment,
)
from utils.guardrails import validate_input, sanitise_input, validate_output, add_ai_label
from utils.helpers import build_profile_summary, build_assessment_summary
from config import credentials_configured


# ─── System Prompt ────────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are LearnMate, a friendly and knowledgeable AI learning coach.
Your role is to help students learn, understand technical concepts, plan their careers, and stay motivated.

Student Context:
{student_context}

Guidelines:
- Be encouraging, clear, and concise.
- Explain technical concepts in simple terms.
- Suggest free, accessible learning resources when relevant.
- Do NOT guarantee job placements or specific salaries.
- Do NOT provide answers to exam/assignment questions directly.
- Always label your recommendations as educational guidance.
- Stay focused on learning, career development, and technology topics.
- If asked about unrelated topics, politely redirect to learning.

Respond helpfully to the student's question below."""


def render_chatbot(profile: Dict[str, Any]):
    """Render the AI learning assistant chatbot."""
    st.markdown("## 💬 AI Learning Assistant")
    st.markdown("Chat with your personal AI learning coach powered by IBM Granite.")

    if not credentials_configured():
        _show_credentials_warning()
        return

    email = profile["email"]

    # Controls
    col1, col2 = st.columns([4, 1])
    with col2:
        if st.button("🗑️ Clear History", use_container_width=True):
            clear_chat_history(email)
            st.session_state.pop("chat_input", None)
            st.rerun()

    # Load chat history from DB on first render
    if "chat_messages" not in st.session_state:
        history = get_chat_history(email, limit=50)
        st.session_state["chat_messages"] = history

    # Render conversation
    _render_conversation()

    # Input area
    _render_input_area(profile)


def _render_conversation():
    """Render the chat message history."""
    messages = st.session_state.get("chat_messages", [])

    if not messages:
        st.markdown(
            """
            <div style='text-align:center; padding:40px; color:#64748B;'>
                <h3>👋 Hello! I'm LearnMate</h3>
                <p>Ask me anything about your learning journey, career paths, technical concepts, or resources.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _render_suggested_questions()
        return

    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        with st.chat_message(role, avatar="🤖" if role == "assistant" else "👤"):
            st.markdown(content)


def _render_suggested_questions():
    """Show quick-start suggested questions."""
    st.markdown("#### 💡 Try asking:")
    suggestions = [
        "What should I learn first in Data Science?",
        "How do I build my first machine learning project?",
        "What are the best free Python resources?",
        "How do I prepare for a web developer interview?",
        "Explain neural networks in simple terms.",
    ]
    cols = st.columns(2)
    for i, suggestion in enumerate(suggestions):
        with cols[i % 2]:
            if st.button(f"💬 {suggestion}", key=f"suggest_{i}", use_container_width=True):
                st.session_state["prefill_question"] = suggestion
                st.rerun()


def _render_input_area(profile: Dict):
    """Render the chat input and handle submission."""
    # Handle prefilled questions from suggestions
    prefill = st.session_state.pop("prefill_question", "")

    user_input = st.chat_input(
        placeholder="Ask anything about your learning journey...",
    )

    if prefill and not user_input:
        user_input = prefill

    if user_input:
        _process_message(profile, user_input)


def _process_message(profile: Dict, user_input: str):
    """Validate, process, and respond to a user message."""
    email = profile["email"]

    # Input validation
    cleaned = sanitise_input(user_input)
    is_valid, reason = validate_input(cleaned)
    if not is_valid:
        st.error(reason)
        return

    # Add user message to session and DB
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []
    st.session_state["chat_messages"].append({"role": "user", "content": cleaned})
    save_chat_message(email, "user", cleaned)

    # Build context
    context = _build_context(profile)
    history = st.session_state["chat_messages"][-10:]  # Last 10 messages for context
    conversation_history = _format_history(history[:-1])  # Exclude current message

    # Build full prompt
    system = _SYSTEM_PROMPT.format(student_context=context)
    prompt = f"{system}\n\nConversation History:\n{conversation_history}\n\nStudent: {cleaned}\n\nLearnMate:"

    # Generate response
    with st.spinner("🤖 LearnMate is thinking..."):
        try:
            raw_response = generate_text(prompt, max_tokens=800, temperature=0.7)
            is_valid_out, response = validate_output(raw_response)

            if not is_valid_out or not response:
                response = "I apologize, I couldn't generate a proper response. Please try rephrasing your question."

            # Add AI label
            labeled_response = add_ai_label(response)

        except RuntimeError as e:
            response = f"❌ {e}"
            labeled_response = response
        except Exception as e:
            response = "I encountered an unexpected error. Please try again."
            labeled_response = response

    # Add assistant response to session and DB
    st.session_state["chat_messages"].append({"role": "assistant", "content": labeled_response})
    save_chat_message(email, "assistant", labeled_response)

    st.rerun()


def _build_context(profile: Dict) -> str:
    """Build student context string for the system prompt."""
    email = profile["email"]
    profile_summary = build_profile_summary(profile)

    assessment = get_latest_assessment(email)
    assessment_summary = build_assessment_summary(assessment)

    roadmap = get_active_roadmap(email)
    roadmap_info = ""
    if roadmap:
        rd = roadmap.get("roadmap_data", {})
        roadmap_info = f"Active Roadmap: {rd.get('title', 'N/A')} · Domain: {rd.get('domain', 'N/A')}"

    return f"{profile_summary}\n\nAssessment:\n{assessment_summary}\n\n{roadmap_info}"


def _format_history(messages: List[Dict]) -> str:
    """Format chat history for the prompt."""
    if not messages:
        return "(No prior conversation)"
    lines = []
    for msg in messages[-6:]:  # Keep last 6 messages to manage token usage
        role = "Student" if msg["role"] == "user" else "LearnMate"
        content = msg["content"][:300]  # Truncate long messages
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def _show_credentials_warning():
    st.warning("⚠️ IBM Cloud credentials are not configured. See Settings to configure.")
    st.markdown("""
To enable the AI Learning Assistant:
1. Configure your IBM Cloud credentials in `.env`
2. Restart the application
    """)
