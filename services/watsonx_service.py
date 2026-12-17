"""
LearnMate watsonx.ai Service
All IBM Granite API calls are centralised here.
Supports both chat (messages) and text generation APIs.
"""

import logging
import json
import re
from typing import Any, Dict, Optional

from config import (
    IBM_CLOUD_API_KEY, WATSONX_PROJECT_ID, WATSONX_URL,
    WATSONX_MODEL_ID, LLM_MAX_TOKENS, LLM_TEMPERATURE, LLM_TOP_P,
    credentials_configured,
)

logger = logging.getLogger(__name__)

_client = None


def _get_client():
    """Return (and cache) an authenticated watsonx ModelInference client."""
    global _client
    if _client is not None:
        return _client
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        creds = Credentials(url=WATSONX_URL, api_key=IBM_CLOUD_API_KEY)
        api_client = APIClient(credentials=creds, project_id=WATSONX_PROJECT_ID)
        _client = ModelInference(
            model_id=WATSONX_MODEL_ID,
            api_client=api_client,
            project_id=WATSONX_PROJECT_ID,
        )
        logger.info("watsonx.ai client initialised with model %s", WATSONX_MODEL_ID)
        return _client
    except ImportError:
        raise RuntimeError("ibm-watsonx-ai package is required. Run: pip install ibm-watsonx-ai")
    except Exception as e:
        logger.error("Failed to initialise watsonx client: %s", e)
        raise


def generate_text(
    prompt: str,
    max_tokens: int = LLM_MAX_TOKENS,
    temperature: float = LLM_TEMPERATURE,
    top_p: float = LLM_TOP_P,
) -> str:
    """
    Send a prompt to IBM Granite and return the generated text.
    Tries chat (messages) API first — the preferred format for Granite instruct models.
    Falls back to generate_text if chat is not supported.
    """
    if not credentials_configured():
        raise RuntimeError(
            "IBM Cloud credentials are not configured. "
            "Please set IBM_CLOUD_API_KEY, WATSONX_PROJECT_ID, and WATSONX_URL "
            "in your .env file."
        )

    client = _get_client()

    params = {
        "max_new_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "repetition_penalty": 1.05,
    }

    # ── Try chat/messages API first (Granite instruct models prefer this) ──────
    try:
        messages = [{"role": "user", "content": prompt}]
        response = client.chat(messages=messages, params=params)
        # Parse chat response
        if isinstance(response, dict):
            choices = response.get("choices", [])
            if choices:
                msg = choices[0].get("message", {})
                text = msg.get("content", "").strip()
                if text:
                    return text
            # Also check results format
            results = response.get("results", [{}])
            text = results[0].get("generated_text", "").strip()
            if text:
                return text
        if isinstance(response, str) and response.strip():
            return response.strip()
    except Exception as chat_err:
        logger.debug("Chat API attempt failed (%s), trying generate_text", chat_err)

    # ── Fallback: raw generate_text API ───────────────────────────────────────
    try:
        response = client.generate_text(prompt=prompt, params=params)
        if isinstance(response, str):
            return response.strip()
        if isinstance(response, dict):
            results = response.get("results", [{}])
            return results[0].get("generated_text", "").strip()
        return str(response).strip()
    except Exception as e:
        logger.error("generate_text error: %s", e)
        raise RuntimeError(f"IBM Granite generation failed: {e}") from e


def generate_json(
    prompt: str,
    max_tokens: int = LLM_MAX_TOKENS,
    retries: int = 3,
) -> Any:
    """
    Generate structured JSON from IBM Granite.
    Uses a system+user message format and aggressive JSON extraction.
    Retries up to `retries` times with increasingly explicit instructions.
    """
    retry_suffixes = [
        "\n\nIMPORTANT: Output ONLY the raw JSON object. No markdown. No explanation. Start with { or [",
        "\n\nCRITICAL: Your entire response must be valid JSON starting with { or [. Nothing else.",
        "\n\nJSON ONLY. Begin your response with the opening brace { or bracket [.",
    ]

    last_error = None
    for attempt in range(retries):
        suffix = retry_suffixes[min(attempt, len(retry_suffixes) - 1)]
        full_prompt = prompt + suffix

        try:
            raw = generate_text(full_prompt, max_tokens=max_tokens, temperature=0.2)
            logger.debug("Raw response (attempt %d): %s", attempt + 1, raw[:200])

            if not raw or not raw.strip():
                last_error = ValueError("Empty response from model")
                logger.warning("Empty response on attempt %d", attempt + 1)
                continue

            parsed = _extract_json(raw)
            if parsed is not None:
                return parsed

            last_error = ValueError(f"No valid JSON found in response: {raw[:300]}")
            logger.warning("JSON extraction failed attempt %d. Raw: %s", attempt + 1, raw[:200])

        except RuntimeError:
            raise  # Don't retry credential/connection errors
        except Exception as e:
            last_error = e
            logger.warning("Attempt %d failed: %s", attempt + 1, e)

    raise ValueError(
        f"Could not parse JSON response after {retries} attempts. "
        f"Last error: {last_error}. "
        "Check IBM Granite connection and try again."
    )


def _extract_json(text: str) -> Any:
    """
    Robustly extract a JSON object or array from arbitrary text.
    Tries multiple strategies in order of confidence.
    Handles truncated responses via brace-counting repair.
    """
    if not text:
        return None

    # 1. Strip markdown code fences
    cleaned = re.sub(r"```(?:json|JSON)?\s*", "", text)
    cleaned = re.sub(r"```\s*", "", cleaned).strip()

    # 2. Direct parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # 3. First complete { ... } block
    brace_match = re.search(r"(\{[\s\S]*\})", cleaned)
    if brace_match:
        try:
            return json.loads(brace_match.group(1))
        except json.JSONDecodeError:
            pass

    # 4. First complete [ ... ] block
    bracket_match = re.search(r"(\[[\s\S]*\])", cleaned)
    if bracket_match:
        try:
            return json.loads(bracket_match.group(1))
        except json.JSONDecodeError:
            pass

    # 5. Find JSON starting from first { or [
    for start_char in ["{", "["]:
        idx = cleaned.find(start_char)
        if idx != -1:
            try:
                return json.loads(cleaned[idx:])
            except json.JSONDecodeError:
                pass

    # 6. Truncation repair — response was cut off mid-JSON
    for start_char in ["{", "["]:
        idx = cleaned.find(start_char)
        if idx != -1:
            repaired = _repair_truncated_json(cleaned[idx:])
            if repaired is not None:
                logger.warning("Parsed truncated JSON after auto-repair (may be incomplete)")
                return repaired

    return None


def _repair_truncated_json(fragment: str) -> Any:
    """
    Repair a truncated JSON string by counting unclosed braces/brackets
    and appending the missing closing characters.
    """
    stack = []
    in_string = False
    escape_next = False

    for char in fragment:
        if escape_next:
            escape_next = False
            continue
        if char == "\\" and in_string:
            escape_next = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if char in "{[":
            stack.append("}" if char == "{" else "]")
        elif char in "}]":
            if stack and stack[-1] == char:
                stack.pop()

    if not stack:
        try:
            return json.loads(fragment)
        except json.JSONDecodeError:
            return None

    # Strip trailing incomplete token before closing
    repaired = fragment.rstrip().rstrip(",").rstrip()
    if in_string:
        repaired += '"'
    repaired += "".join(reversed(stack))

    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        return None


def check_connection() -> Dict[str, Any]:
    """Test the watsonx.ai connection. Returns status dict."""
    if not credentials_configured():
        return {
            "connected": False,
            "model": WATSONX_MODEL_ID,
            "error": "Credentials not configured",
        }
    try:
        result = generate_text("Reply with the single word: CONNECTED", max_tokens=20, temperature=0.0)
        return {
            "connected": True,
            "model": WATSONX_MODEL_ID,
            "url": WATSONX_URL,
            "response_sample": result[:100],
        }
    except Exception as e:
        return {
            "connected": False,
            "model": WATSONX_MODEL_ID,
            "error": str(e),
        }
