"""
LearnMate watsonx.ai Service
All IBM Granite API calls are centralised here.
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

# Lazy-import the IBM SDK so the app starts even without it installed
_client = None
_credentials_valid: Optional[bool] = None


def _get_client():
    """Return (and cache) an authenticated watsonx ModelInference client."""
    global _client
    if _client is not None:
        return _client
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        creds = Credentials(
            url=WATSONX_URL,
            api_key=IBM_CLOUD_API_KEY,
        )
        api_client = APIClient(credentials=creds, project_id=WATSONX_PROJECT_ID)
        _client = ModelInference(
            model_id=WATSONX_MODEL_ID,
            api_client=api_client,
            project_id=WATSONX_PROJECT_ID,
        )
        logger.info("watsonx.ai client initialised with model %s", WATSONX_MODEL_ID)
        return _client
    except ImportError:
        logger.error("ibm-watsonx-ai package not installed.")
        raise RuntimeError(
            "ibm-watsonx-ai package is required. Run: pip install ibm-watsonx-ai"
        )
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
    Raises RuntimeError if credentials are not configured.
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
        "repetition_penalty": 1.1,
    }

    try:
        response = client.generate_text(prompt=prompt, params=params)
        if isinstance(response, str):
            return response.strip()
        # Handle dict response format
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
    retries: int = 2,
) -> Any:
    """
    Generate text from IBM Granite and parse it as JSON.
    Retries up to `retries` times on parse failure.
    """
    json_prompt = prompt + "\n\nRespond ONLY with valid JSON. Do not include markdown, explanations, or code fences."

    last_error = None
    for attempt in range(retries + 1):
        try:
            raw = generate_text(json_prompt, max_tokens=max_tokens, temperature=0.3)
            # Strip markdown code fences if present
            cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()
            # Find the first JSON object or array
            match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            return json.loads(cleaned)
        except (json.JSONDecodeError, ValueError) as e:
            last_error = e
            logger.warning("JSON parse attempt %d failed: %s", attempt + 1, e)
            continue

    raise ValueError(f"Could not parse JSON response after {retries+1} attempts: {last_error}")


def check_connection() -> Dict[str, Any]:
    """Test the watsonx.ai connection. Returns status dict."""
    if not credentials_configured():
        return {
            "connected": False,
            "model": WATSONX_MODEL_ID,
            "error": "Credentials not configured",
        }
    try:
        result = generate_text("Say 'OK' in one word.", max_tokens=10, temperature=0.0)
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
