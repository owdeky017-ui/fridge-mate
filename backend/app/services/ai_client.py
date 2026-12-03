"""Shared OpenAI-compatible AI JSON client with dynamic Gemini model discovery and clean error diagnostics."""

import json
import re
from typing import Any, Dict, List, Tuple
import httpx

from ..config import settings

_CACHED_GEMINI_MODELS: List[str] = []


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


def _is_gemini_endpoint() -> bool:
    return "generativelanguage.googleapis.com" in settings.ai_base_url


async def _discover_live_gemini_models(client: httpx.AsyncClient) -> List[str]:
    """Query Google's /v1beta/models endpoint once to discover currently active Flash models."""
    global _CACHED_GEMINI_MODELS
    if _CACHED_GEMINI_MODELS:
        return list(_CACHED_GEMINI_MODELS)

    try:
        resp = await client.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            params={"key": settings.ai_api_key},
            timeout=12.0,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        raw_models = data.get("models", [])
        candidates: List[str] = []
        for m in raw_models:
            methods = m.get("supportedGenerationMethods", [])
            name = str(m.get("name", ""))
            if "generateContent" not in methods or not name.startswith("models/"):
                continue
            slug = name.split("models/", 1)[1]
            low = slug.lower()
            if "flash" in low and "image" not in low and "audio" not in low and "tts" not in low:
                candidates.append(slug)

        # Prefer newest flash / flash-lite models first
        candidates.sort(key=lambda s: ("lite" not in s, s), reverse=True)
        if candidates:
            _CACHED_GEMINI_MODELS = candidates[:6]
            return list(_CACHED_GEMINI_MODELS)
    except Exception:
        return []
    return []


def _initial_models() -> List[str]:
    models: List[str] = []
    if _is_gemini_endpoint():
        for m in (
            "gemini-3.5-flash-lite",
            "gemini-3.5-flash",
            settings.ai_model,
            "gemini-2.5-flash",
        ):
            if m and m not in models:
                models.append(m)
    else:
        models.append(settings.ai_model)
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

    if settings.ai_api_key:
        detail = detail.replace(settings.ai_api_key, "[REDACTED]")
    detail = re.sub(r"\s+", " ", detail).strip()[:140]
    return f"HTTP {resp.status_code}" + (f": {detail}" if detail else "")


async def _try_model(
    client: httpx.AsyncClient,
    url: str,
    headers: Dict[str, str],
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
) -> Tuple[Dict[str, Any] | None, str, bool]:
    """Return (parsed_json_or_none, error_text, should_try_next_model)."""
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

        if resp.status_code == 400 and "response_format" in resp.text.lower():
            body.pop("response_format", None)
            resp = await client.post(url, headers=headers, json=body)

        if resp.status_code >= 400:
            err = f"[{model}] {_format_http_error(resp)}"
            retryable = resp.status_code in (404, 429, 500, 502, 503, 504)
            return None, err, retryable

        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        parsed = extract_json_object(content)
        return parsed, "", False
    except httpx.TimeoutException:
        return None, f"[{model}] Timeout", True
    except Exception as exc:
        return None, f"[{model}] {type(exc).__name__}: {str(exc)[:120]}", True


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

    tried: set[str] = set()
    last_error = "Unknown AI error"

    async with httpx.AsyncClient(timeout=timeout) as client:
        queue = _initial_models()
        discovered = False

        idx = 0
        while idx < len(queue):
            model = queue[idx]
            idx += 1
            if model in tried:
                continue
            tried.add(model)

            parsed, err, retryable = await _try_model(
                client, url, headers, model, system_prompt, user_prompt, temperature
            )
            if parsed is not None:
                return parsed, model

            last_error = err
            if not retryable:
                raise RuntimeError(last_error)

            # On Gemini 404/429, dynamically fetch currently active models once
            if _is_gemini_endpoint() and not discovered:
                discovered = True
                live_models = await _discover_live_gemini_models(client)
                for lm in live_models:
                    if lm not in tried and lm not in queue:
                        queue.append(lm)

    raise RuntimeError(last_error)
