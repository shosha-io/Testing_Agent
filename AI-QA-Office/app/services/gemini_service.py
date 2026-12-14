import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, load_dotenv
from google import genai
from google.genai import errors
from google.genai import types


ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"
load_dotenv(dotenv_path=ENV_FILE)
DEFAULT_MODEL = "gemini-3.5-flash-lite"


class GeminiIntegrationError(RuntimeError):
    def __init__(
        self,
        category: str,
        message: str,
        provider_code: int | None = None,
        provider_status: str | None = None,
        internal_exception_type: str | None = None,
    ) -> None:
        super().__init__(message)
        self.category = category
        self.safe_message = message
        self.provider_code = provider_code
        self.provider_status = provider_status
        self.internal_exception_type = internal_exception_type


@dataclass(frozen=True)
class GeminiAgentResponse:
    content: dict[str, Any]
    usage: dict[str, int | str | None]


def get_model_name() -> str:
    return _configured_value("GEMINI_MODEL", DEFAULT_MODEL)


def _configured_value(name: str, default: str = "") -> str:
    process_value = os.getenv(name, "").strip()
    if process_value:
        return process_value
    file_value = dotenv_values(dotenv_path=ENV_FILE).get(name)
    if isinstance(file_value, str) and file_value.strip():
        return file_value.strip()
    return default


def is_gemini_configured() -> bool:
    return bool(_configured_value("GEMINI_API_KEY"))


def _client() -> genai.Client:
    api_key = _configured_value("GEMINI_API_KEY")
    if not api_key:
        raise GeminiIntegrationError(
            "not_configured",
            "Gemini is not configured. Add GEMINI_API_KEY to the root .env file.",
        )
    return genai.Client(api_key=api_key)


def _classify_api_error(error: errors.APIError) -> tuple[str, str]:
    error_status = (error.status or "").upper()
    safe_to_inspect_message = (error.message or "").lower()
    if error.code == 429 or error_status == "RESOURCE_EXHAUSTED":
        return "quota_exceeded", "Gemini quota or rate limit reached. Check the Google AI project quota and try again later."
    invalid_key_message = "api key" in safe_to_inspect_message and any(
        marker in safe_to_inspect_message for marker in ("invalid", "not valid", "not found")
    )
    if error.code in (401, 403) or error_status in ("UNAUTHENTICATED", "PERMISSION_DENIED", "API_KEY_INVALID") or invalid_key_message:
        return "invalid_key", "Gemini rejected the configured API key or access. Verify the key and project permissions."
    if error.code == 404:
        return "model_unavailable", "The configured Gemini model was not found or is unavailable to this API key."
    if error.code in (500, 502, 503, 504) or error_status in (
        "INTERNAL",
        "UNAVAILABLE",
        "DEADLINE_EXCEEDED",
    ):
        return "unavailable", "Gemini is temporarily unavailable. Retry this request using the same request ID."
    return "api_failure", "Gemini could not complete the request. Check the API configuration and try again."


def check_gemini_connection() -> dict[str, Any]:
    model_name = get_model_name()
    if not is_gemini_configured():
        return {
            "status": "Not Configured",
            "configured": False,
            "model": model_name,
            "message": "Add GEMINI_API_KEY to the root .env file to connect Gemini.",
            "error_type": None,
        }

    for attempt in range(2):
        try:
            client = _client()
            model = client.models.get(model=model_name)
            supported_actions = {str(action).lower() for action in (model.supported_actions or [])}
            if "generatecontent" not in supported_actions:
                return {
                    "status": "Connection Error",
                    "configured": True,
                    "model": model_name,
                    "message": "The configured model is available but does not support content generation.",
                    "error_type": "model_unsupported",
                }
            return {
                "status": "Connected",
                "configured": True,
                "model": model_name,
                "message": "Gemini is connected and the selected model supports content generation.",
                "error_type": None,
            }
        except errors.APIError as error:
            category, message = _classify_api_error(error)
            return {
                "status": "Connection Error",
                "configured": True,
                "model": model_name,
                "message": message,
                "error_type": category,
            }
        except Exception:
            if attempt == 0:
                continue
            return {
                "status": "Connection Error",
                "configured": True,
                "model": model_name,
                "message": "Could not reach Gemini. Check network access and try again.",
                "error_type": "network_error",
            }


def generate_agent_output(agent_name: str, task: str, context: dict) -> GeminiAgentResponse:
    client = _client()
    prompt = (
        "You are one specialist in a software QA team. Return only valid JSON "
        "matching the requested output keys. Be specific to the supplied story; "
        "do not invent product behavior. If information is missing, call it out.\n\n"
        f"Agent: {agent_name}\nTask: {task}\n\n"
        f"Current workflow context:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
    )
    for attempt in range(2):
        try:
            response = client.models.generate_content(
                model=get_model_name(),
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            break
        except errors.APIError as error:
            provider_status = (error.status or "").upper()
            is_rate_limited = error.code == 429 or provider_status == "RESOURCE_EXHAUSTED"
            transient_status = not is_rate_limited and (
                error.code in (500, 502, 503, 504) or provider_status in {
                "INTERNAL",
                "UNAVAILABLE",
                "DEADLINE_EXCEEDED",
                }
            )
            if transient_status and attempt == 0:
                continue
            category, message = _classify_api_error(error)
            raise GeminiIntegrationError(
                category,
                message,
                provider_code=error.code,
                provider_status=error.status,
            ) from None
        except Exception as error:
            raise GeminiIntegrationError(
                "network_error",
                "Could not reach Gemini. Check network access and try again.",
                internal_exception_type=type(error).__name__,
            ) from None
    if not response.text:
        raise GeminiIntegrationError("invalid_response", "Gemini returned an empty response. Please retry.")
    try:
        result = json.loads(response.text)
    except json.JSONDecodeError:
        raise GeminiIntegrationError("invalid_response", "Gemini returned an unreadable response. Please retry.") from None
    if not isinstance(result, dict):
        raise GeminiIntegrationError("invalid_response", "Gemini returned an unexpected response. Please retry.")
    metadata = response.usage_metadata
    usage: dict[str, int | str | None] = {
        "agent": agent_name,
        "model": get_model_name(),
        "prompt_tokens": metadata.prompt_token_count if metadata else None,
        "output_tokens": metadata.candidates_token_count if metadata else None,
        "thought_tokens": metadata.thoughts_token_count if metadata else None,
        "total_tokens": metadata.total_token_count if metadata else None,
    }
    return GeminiAgentResponse(content=result, usage=usage)
