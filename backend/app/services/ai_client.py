"""Shared OpenAI-compatible AI JSON client with Gemini model fallback and clean error diagnostics."""

import json
import re
from typing import Any, Dict, List, Tuple
import httpx

from ..config import settings


def extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Extract and parse a JSON object even if wrapped in markdown fences or prose."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        parsed = json.loads(cleaned[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("Model response did not contain a valid JSON object")


def _candidate_models() -> List[str]:
    models = [settings.ai_model]
    if "generativelanguage.googleapis.com" in settings.ai_base_url:
        for fallback in ("gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-2.0-flash-lite"):
            if fallback not in models:
                models.append(fallback)
    return models


def _format_http_error(resp: httpx.Response) -> str:
    detail = ""
    try:
        body = resp.json()
        if isinstance(body, dict):
            err = body.get("error")
            if isinstance(err, dict):
                detail = str(err.get("message", ""))
            elif isinstance(err, str):
                detail = err
            elif isinstance(body.get("message"), str):
                detail = body["message"]
        elif isinstance(body, list) and body and isinstance(body[0], dict):
            err = body[0].get("error", {})
            if isinstance(err, dict):
                detail = str(err.get("message", ""))
    except Exception:
        detail = resp.text[:140]

    # Never leak API key in diagnostics
    if settings.ai_api_key:
        detail = detail.replace(settings.ai_api_key, "[REDACTED]")
    detail = re.sub(r"\s+", " ", detail).strip()[:140]
    return f"HTTP {resp.status_code}" + (f": {detail}" if detail else "")


async def call_ai_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.5,
    timeout: float = 45.0,
) -> Tuple[Dict[str, Any], str]:
    """Call OpenAI-compatible chat/completions and return (parsed_json, model_used)."""
    url = f"{settings.ai_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key}",
        "Content-Type": "application/json",
    }

    last_error = "Unknown AI error"
    models = _candidate_models()

    async with httpx.AsyncClient(timeout=timeout) as client:
        for model in models:
            body: Dict[str, Any] = {
                "model": model,
                "temperature": temperature,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }

            try:
                resp = await client.post(url, headers=headers, json=body)

                # Some OpenAI-compatible endpoints reject response_format; retry once without it
                if resp.status_code == 400 and "response_format" in resp.text.lower():
                    body.pop("response_format", None)
                    resp = await client.post(url, headers=headers, json=body)

                if resp.status_code >= 400:
                    last_error = f"[{model}] {_format_http_error(resp)}"
                    # Try next fallback model on rate-limit, model-not-found, or transient server error
                    if resp.status_code in (404, 429, 500, 502, 503, 504):
                        continue
                    raise RuntimeError(last_error)

                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                parsed = extract_json_object(content)
                return parsed, model
            except httpx.TimeoutException:
                last_error = f"[{model}] Timeout ({int(timeout)}s)"
                continue
            except RuntimeError:
                raise
            except Exception as exc:
                last_error = f"[{model}] {type(exc).__name__}: {str(exc)[:120]}"
                continue

    raise RuntimeError(last_error)
