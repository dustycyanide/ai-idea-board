from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Any

import httpx

from .types import BoardMemberConfig

_DEFAULT_API_KEY_ENV = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
}
_TRANSIENT_STATUS_CODES = {408, 409, 425, 429, 500, 502, 503, 504}


class ProviderError(RuntimeError):
    pass


class ProviderAPIError(ProviderError):
    def __init__(self, provider: str, status_code: int, body: str):
        self.provider = provider
        self.status_code = status_code
        self.body = body
        super().__init__(f"{provider} API call failed ({status_code}): {body}")


@dataclass(frozen=True)
class CompletionResult:
    text: str
    provider: str
    model: str
    endpoint: str
    request_payload: dict[str, Any]
    response_payload: Any
    status_code: int


@dataclass
class ProviderRouter:
    timeout_seconds: float = 240.0
    max_retries: int = 2
    retry_backoff_seconds: float = 1.0

    def __post_init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=self.timeout_seconds)

    async def close(self) -> None:
        await self._client.aclose()

    async def complete(self, member: BoardMemberConfig, prompt: str) -> CompletionResult:
        if member.provider == "mock":
            return _mock_completion(member, prompt)
        if member.provider == "openai":
            return await self._with_retries(
                member=member,
                call=lambda: self._call_openai(member, prompt),
            )
        if member.provider == "anthropic":
            return await self._with_retries(
                member=member,
                call=lambda: self._call_anthropic(member, prompt),
            )
        if member.provider == "gemini":
            return await self._with_retries(
                member=member,
                call=lambda: self._call_gemini(member, prompt),
            )
        if member.provider == "openrouter":
            return await self._with_retries(
                member=member,
                call=lambda: self._call_openrouter(member, prompt),
            )
        raise ProviderError(f"Unsupported provider: {member.provider}")

    async def _with_retries(
        self,
        *,
        member: BoardMemberConfig,
        call,
    ) -> CompletionResult:
        attempts = max(1, self.max_retries + 1)
        last_error: Exception | None = None

        for attempt in range(1, attempts + 1):
            try:
                return await call()
            except Exception as exc:
                last_error = exc
                if not _is_retryable_exception(exc):
                    raise
                if attempt == attempts:
                    raise
                delay = self.retry_backoff_seconds * (2 ** (attempt - 1))
                await asyncio.sleep(delay)

        if last_error:
            raise last_error
        raise ProviderError(
            f"Unknown provider error while calling provider '{member.provider}'."
        )

    async def _call_openai(self, member: BoardMemberConfig, prompt: str) -> CompletionResult:
        key = _load_api_key(member)
        url = member.base_url or "https://api.openai.com/v1/responses"

        payload: dict[str, Any] = {
            "model": member.model,
            "input": prompt,
        }
        if member.temperature is not None:
            payload["temperature"] = member.temperature
        if member.max_output_tokens is not None:
            payload["max_output_tokens"] = member.max_output_tokens

        response = await self._client.post(
            url,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        _raise_for_status("openai", response)
        response_payload = _safe_json_response(response)
        text = _parse_openai_response(response_payload)
        return CompletionResult(
            text=text,
            provider="openai",
            model=member.model,
            endpoint=url,
            request_payload=payload,
            response_payload=response_payload,
            status_code=response.status_code,
        )

    async def _call_anthropic(self, member: BoardMemberConfig, prompt: str) -> CompletionResult:
        key = _load_api_key(member)
        url = member.base_url or "https://api.anthropic.com/v1/messages"

        payload: dict[str, Any] = {
            "model": member.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": member.max_output_tokens or 4096,
        }
        if member.temperature is not None:
            payload["temperature"] = member.temperature

        response = await self._client.post(
            url,
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=payload,
        )
        _raise_for_status("anthropic", response)
        response_payload = _safe_json_response(response)
        text = _parse_anthropic_response(response_payload)
        return CompletionResult(
            text=text,
            provider="anthropic",
            model=member.model,
            endpoint=url,
            request_payload=payload,
            response_payload=response_payload,
            status_code=response.status_code,
        )

    async def _call_gemini(self, member: BoardMemberConfig, prompt: str) -> CompletionResult:
        key = _load_api_key(member)
        base = (member.base_url or "https://generativelanguage.googleapis.com").rstrip("/")
        url = f"{base}/v1beta/models/{member.model}:generateContent"

        generation_config: dict[str, Any] = {}
        if member.temperature is not None:
            generation_config["temperature"] = member.temperature
        if member.max_output_tokens is not None:
            generation_config["maxOutputTokens"] = member.max_output_tokens

        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        }
        if generation_config:
            payload["generationConfig"] = generation_config

        response = await self._client.post(
            url,
            params={"key": key},
            headers={"Content-Type": "application/json"},
            json=payload,
        )
        _raise_for_status("gemini", response)
        response_payload = _safe_json_response(response)
        text = _parse_gemini_response(response_payload)
        return CompletionResult(
            text=text,
            provider="gemini",
            model=member.model,
            endpoint=url,
            request_payload=payload,
            response_payload=response_payload,
            status_code=response.status_code,
        )

    async def _call_openrouter(self, member: BoardMemberConfig, prompt: str) -> CompletionResult:
        key = _load_api_key(member)
        url = member.base_url or "https://openrouter.ai/api/v1/chat/completions"

        payload: dict[str, Any] = {
            "model": member.model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if member.temperature is not None:
            payload["temperature"] = member.temperature
        if member.max_output_tokens is not None:
            payload["max_tokens"] = member.max_output_tokens

        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }
        referer = os.getenv("OPENROUTER_HTTP_REFERER")
        title = os.getenv("OPENROUTER_X_TITLE")
        if referer:
            headers["HTTP-Referer"] = referer
        if title:
            headers["X-Title"] = title

        response = await self._client.post(
            url,
            headers=headers,
            json=payload,
        )
        _raise_for_status("openrouter", response)
        response_payload = _safe_json_response(response)
        text = _parse_openrouter_response(response_payload)
        return CompletionResult(
            text=text,
            provider="openrouter",
            model=member.model,
            endpoint=url,
            request_payload=payload,
            response_payload=response_payload,
            status_code=response.status_code,
        )


def _load_api_key(member: BoardMemberConfig) -> str:
    env_name = member.api_key_env or _DEFAULT_API_KEY_ENV.get(member.provider)
    if not env_name:
        raise ProviderError(
            f"No default API key env configured for provider '{member.provider}'. "
            "Set apiKeyEnv in config."
        )
    value = os.getenv(env_name)
    if not value:
        raise ProviderError(
            f"Missing API key for provider '{member.provider}'. Set env var '{env_name}'."
        )
    return value


def _raise_for_status(provider: str, response: httpx.Response) -> None:
    if response.status_code < 400:
        return
    body = response.text
    if len(body) > 500:
        body = body[:500] + "..."
    raise ProviderAPIError(provider=provider, status_code=response.status_code, body=body)


def _parse_openai_response(payload: dict[str, Any]) -> str:
    output_text = payload.get("output_text")
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    chunks: list[str] = []
    for item in payload.get("output", []):
        if not isinstance(item, dict):
            continue
        for content in item.get("content", []):
            if not isinstance(content, dict):
                continue
            text = content.get("text") or content.get("output_text")
            if isinstance(text, str):
                chunks.append(text)

    joined = "\n".join(part.strip() for part in chunks if part.strip()).strip()
    if joined:
        return joined

    raise ProviderError(
        "OpenAI response did not contain text output. "
        f"Payload keys: {', '.join(sorted(payload.keys()))}"
    )


def _parse_anthropic_response(payload: dict[str, Any]) -> str:
    chunks: list[str] = []
    for content in payload.get("content", []):
        if not isinstance(content, dict):
            continue
        text = content.get("text")
        if isinstance(text, str):
            chunks.append(text)

    joined = "\n".join(part.strip() for part in chunks if part.strip()).strip()
    if not joined:
        raise ProviderError(
            "Anthropic response did not contain text output. "
            f"Payload: {json.dumps(payload)[:500]}"
        )
    return joined


def _parse_gemini_response(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        raise ProviderError(
            "Gemini response missing candidates. "
            f"Payload: {json.dumps(payload)[:500]}"
        )

    chunks: list[str] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        content = candidate.get("content")
        if not isinstance(content, dict):
            continue
        parts = content.get("parts")
        if not isinstance(parts, list):
            continue
        for part in parts:
            if not isinstance(part, dict):
                continue
            text = part.get("text")
            if isinstance(text, str):
                chunks.append(text)

    joined = "\n".join(part.strip() for part in chunks if part.strip()).strip()
    if not joined:
        raise ProviderError(
            "Gemini response did not contain text output. "
            f"Payload: {json.dumps(payload)[:500]}"
        )
    return joined


def _parse_openrouter_response(payload: dict[str, Any]) -> str:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ProviderError(
            "OpenRouter response missing choices. "
            f"Payload: {json.dumps(payload)[:500]}"
        )

    chunks: list[str] = []
    for choice in choices:
        if not isinstance(choice, dict):
            continue
        message = choice.get("message")
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if isinstance(content, str):
            chunks.append(content)
            continue
        if isinstance(content, list):
            for part in content:
                if not isinstance(part, dict):
                    continue
                text = part.get("text")
                if isinstance(text, str):
                    chunks.append(text)

    joined = "\n".join(part.strip() for part in chunks if part.strip()).strip()
    if not joined:
        raise ProviderError(
            "OpenRouter response did not contain text output. "
            f"Payload: {json.dumps(payload)[:500]}"
        )
    return joined


def _mock_completion(member: BoardMemberConfig, prompt: str) -> CompletionResult:
    heading = "## Mock Output"
    summary = (
        f"Provider='{member.provider}' model='{member.model}' label='{member.label}'. "
        "This is a deterministic mock response for pipeline verification."
    )
    preview = prompt[:300].strip().replace("\n", " ")
    text = f"{heading}\n\n{summary}\n\nPrompt preview: {preview}"
    request_payload = {
        "model": member.model,
        "messages": [{"role": "user", "content": prompt}],
    }
    response_payload = {
        "choices": [{"message": {"content": text}}],
        "provider": "mock",
    }
    return CompletionResult(
        text=text,
        provider="mock",
        model=member.model,
        endpoint="mock://local",
        request_payload=request_payload,
        response_payload=response_payload,
        status_code=200,
    )


def _safe_json_response(response: httpx.Response) -> Any:
    try:
        return response.json()
    except json.JSONDecodeError:
        return {"raw_text": response.text}


def _is_retryable_exception(exc: Exception) -> bool:
    if isinstance(exc, ProviderAPIError):
        return exc.status_code in _TRANSIENT_STATUS_CODES
    if isinstance(exc, httpx.TimeoutException):
        return True
    if isinstance(exc, httpx.TransportError):
        return True
    return False
