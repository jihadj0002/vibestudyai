"""Provider adapters for the AI gateway: Mock, OpenRouter and Ollama."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import socket
from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any
from urllib import error as urlerror
from urllib import request as urlrequest

from django.conf import settings

from .models import Provider

KEY_ERROR_STATUSES = frozenset({401, 402, 429})
MOCK_EMBEDDING_DIM = 16


class ProviderError(Exception):
    """A provider call failed. Key-level statuses trigger cooldown + retry."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after


class ProviderTimeout(ProviderError):
    """A provider call exceeded its timeout."""


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached_tokens: int = 0
    image_count: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class CompletionResult:
    text: str
    usage: Usage
    model: str = ""
    finish_reason: str = ""


@dataclass
class CompletionChunk:
    delta: str = ""
    usage: Usage | None = None
    model: str = ""
    done: bool = False


@dataclass
class EmbeddingResponse:
    vectors: list[list[float]]
    usage: Usage
    model: str = ""


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def extract_content(content: Any) -> str:
    """Flatten string or OpenAI-style content parts to text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "".join(parts)
    if content is None:
        return ""
    return str(content)


def messages_text(messages: list[dict[str, Any]]) -> str:
    chunks: list[str] = []
    for message in messages or []:
        role = str(message.get("role", ""))
        text = extract_content(message.get("content", ""))
        chunks.append(f"{role}: {text}" if role else text)
    return "\n".join(chunks)


def estimate_chat_usage(messages: list[dict[str, Any]], completion_text: str) -> Usage:
    prompt = estimate_tokens(messages_text(messages)) if messages else 0
    completion = estimate_tokens(completion_text) if completion_text else 0
    return Usage(prompt_tokens=prompt, completion_tokens=completion)


def _as_int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def usage_from_payload(raw_usage: Any) -> Usage:
    if not isinstance(raw_usage, dict):
        return Usage()
    prompt = _as_int(raw_usage.get("prompt_tokens"))
    completion = _as_int(raw_usage.get("completion_tokens"))
    details = raw_usage.get("prompt_tokens_details") or raw_usage.get("input_tokens_details")
    cached = 0
    if isinstance(details, dict):
        cached = _as_int(details.get("cached_tokens"))
    if prompt:
        cached = min(cached, prompt)
    return Usage(prompt_tokens=prompt, completion_tokens=completion, cached_tokens=cached)


def parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        target = parsedate_to_datetime(value)
        if target.tzinfo is None:
            target = target.replace(tzinfo=dt.UTC)
        return max(0.0, (target - dt.datetime.now(dt.UTC)).total_seconds())
    except (TypeError, ValueError):
        return None


def _http_error(exc: urlerror.HTTPError) -> ProviderError:
    body = ""
    try:
        body = exc.read().decode("utf-8", errors="replace")[:1000]
    except Exception:
        body = ""
    detail = body
    try:
        parsed = json.loads(body)
        if isinstance(parsed, dict):
            err = parsed.get("error")
            if isinstance(err, dict) and err.get("message"):
                detail = str(err["message"])
            elif isinstance(err, str):
                detail = err
    except ValueError:
        pass
    retry_after = parse_retry_after(exc.headers.get("Retry-After") if exc.headers else None)
    return ProviderError(
        f"HTTP {exc.code}: {detail or exc.reason}",
        status_code=exc.code,
        retry_after=retry_after,
    )


def _open(url_request: urlrequest.Request, timeout: float):
    try:
        return urlrequest.urlopen(url_request, timeout=timeout)
    except urlerror.HTTPError as exc:
        raise _http_error(exc) from exc
    except TimeoutError as exc:
        raise ProviderTimeout(f"Timed out after {timeout}s") from exc
    except urlerror.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            raise ProviderTimeout(f"Timed out after {timeout}s") from exc
        raise ProviderError(f"Connection error: {exc.reason}") from exc
    except OSError as exc:
        raise ProviderError(f"Connection error: {exc}") from exc


def _close(resp: Any) -> None:
    try:
        resp.close()
    except Exception:
        pass


def _read_body(resp: Any, timeout: float) -> str:
    try:
        raw = resp.read()
    except TimeoutError as exc:
        raise ProviderTimeout(f"Timed out after {timeout}s while reading response") from exc
    except OSError as exc:
        raise ProviderError(f"Connection error while reading response: {exc}") from exc
    if isinstance(raw, bytes):
        return raw.decode("utf-8", errors="replace")
    return str(raw)


class ProviderAdapter(ABC):
    """Interface implemented by every AI provider adapter."""

    name: str = ""
    requires_key: bool = True

    @abstractmethod
    def complete(
        self,
        *,
        model_id: str,
        messages: list[dict[str, Any]],
        api_key: str,
        timeout: float,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> CompletionResult: ...

    @abstractmethod
    def stream(
        self,
        *,
        model_id: str,
        messages: list[dict[str, Any]],
        api_key: str,
        timeout: float,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Iterator[CompletionChunk]: ...

    @abstractmethod
    def embed(
        self,
        *,
        model_id: str,
        texts: list[str],
        api_key: str,
        timeout: float,
    ) -> EmbeddingResponse: ...


class OpenAICompatAdapter(ProviderAdapter):
    """Shared OpenAI-compatible HTTP implementation (chat + embeddings)."""

    def base_url(self) -> str:
        raise NotImplementedError

    def _headers(self, api_key: str, *, stream: bool = False) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if stream else "application/json",
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _payload(
        self,
        model_id: str,
        messages: list[dict[str, Any]],
        *,
        stream: bool,
        temperature: float | None,
        max_tokens: int | None,
        extra: dict[str, Any] | None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"model": model_id, "messages": messages}
        if temperature is not None:
            payload["temperature"] = float(temperature)
        if max_tokens is not None:
            payload["max_tokens"] = int(max_tokens)
        if stream:
            payload["stream"] = True
            payload["stream_options"] = {"include_usage": True}
        if extra:
            payload.update(extra)
        return payload

    def _post_json(
        self,
        path: str,
        payload: dict[str, Any],
        api_key: str,
        timeout: float,
    ) -> dict[str, Any]:
        url = f"{self.base_url()}/{path.lstrip('/')}"
        req = urlrequest.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=self._headers(api_key),
            method="POST",
        )
        resp = _open(req, timeout)
        try:
            body = _read_body(resp, timeout)
        finally:
            _close(resp)
        try:
            data = json.loads(body)
        except ValueError as exc:
            raise ProviderError("Invalid JSON response from provider") from exc
        if not isinstance(data, dict):
            raise ProviderError("Unexpected provider response shape")
        return data

    def complete(
        self,
        *,
        model_id: str,
        messages: list[dict[str, Any]],
        api_key: str,
        timeout: float,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> CompletionResult:
        payload = self._payload(
            model_id,
            messages,
            stream=False,
            temperature=temperature,
            max_tokens=max_tokens,
            extra=extra,
        )
        data = self._post_json("chat/completions", payload, api_key, timeout)
        choices = data.get("choices") or []
        text = ""
        finish_reason = ""
        if choices and isinstance(choices[0], dict):
            choice = choices[0]
            message = choice.get("message") or {}
            if isinstance(message, dict):
                text = extract_content(message.get("content"))
            finish_reason = str(choice.get("finish_reason") or "")
        usage = usage_from_payload(data.get("usage"))
        if usage.prompt_tokens == 0 and usage.completion_tokens == 0:
            usage = estimate_chat_usage(messages, text)
        return CompletionResult(
            text=text,
            usage=usage,
            model=str(data.get("model") or model_id),
            finish_reason=finish_reason,
        )

    def stream(
        self,
        *,
        model_id: str,
        messages: list[dict[str, Any]],
        api_key: str,
        timeout: float,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Iterator[CompletionChunk]:
        payload = self._payload(
            model_id,
            messages,
            stream=True,
            temperature=temperature,
            max_tokens=max_tokens,
            extra=extra,
        )
        url = f"{self.base_url()}/chat/completions"
        req = urlrequest.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=self._headers(api_key, stream=True),
            method="POST",
        )
        resp = _open(req, timeout)
        usage: Usage | None = None
        model_name = model_id
        try:
            while True:
                try:
                    raw_line = resp.readline()
                except TimeoutError as exc:
                    raise ProviderTimeout(f"Timed out after {timeout}s while streaming") from exc
                except OSError as exc:
                    raise ProviderError(f"Connection error while streaming: {exc}") from exc
                if not raw_line:
                    break
                if isinstance(raw_line, bytes):
                    line = raw_line.decode("utf-8", errors="replace").strip()
                else:
                    line = str(raw_line).strip()
                if not line or line.startswith(":"):
                    continue
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    event = json.loads(data)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("model"):
                    model_name = str(event["model"])
                if isinstance(event.get("usage"), dict):
                    parsed = usage_from_payload(event["usage"])
                    if parsed.prompt_tokens or parsed.completion_tokens:
                        usage = parsed
                choices = event.get("choices") or []
                if choices and isinstance(choices[0], dict):
                    choice = choices[0]
                    delta = choice.get("delta") or choice.get("message") or {}
                    text = (
                        extract_content(delta.get("content"))
                        if isinstance(delta, dict)
                        else extract_content(delta)
                    )
                    if text:
                        yield CompletionChunk(delta=text, model=model_name)
        finally:
            _close(resp)
        yield CompletionChunk(usage=usage, model=model_name, done=True)

    def embed(
        self,
        *,
        model_id: str,
        texts: list[str],
        api_key: str,
        timeout: float,
    ) -> EmbeddingResponse:
        payload = {"model": model_id, "input": texts}
        data = self._post_json("embeddings", payload, api_key, timeout)
        items = data.get("data") or []
        if not isinstance(items, list):
            raise ProviderError("Embedding response missing data list")
        ordered = sorted(
            items,
            key=lambda item: item.get("index", 0) if isinstance(item, dict) else 0,
        )
        vectors: list[list[float]] = []
        for item in ordered:
            embedding = item.get("embedding") if isinstance(item, dict) else None
            if not isinstance(embedding, list):
                raise ProviderError("Embedding response item missing vector")
            vectors.append([float(value) for value in embedding])
        if len(vectors) != len(texts):
            raise ProviderError(f"Expected {len(texts)} embeddings, received {len(vectors)}")
        usage = usage_from_payload(data.get("usage"))
        if usage.prompt_tokens == 0:
            usage = Usage(prompt_tokens=sum(estimate_tokens(text) for text in texts))
        return EmbeddingResponse(
            vectors=vectors,
            usage=usage,
            model=str(data.get("model") or model_id),
        )


class OpenRouterAdapter(OpenAICompatAdapter):
    name = Provider.OPENROUTER.value
    requires_key = True

    def base_url(self) -> str:
        base = str(getattr(settings, "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"))
        return base.rstrip("/")

    def _headers(self, api_key: str, *, stream: bool = False) -> dict[str, str]:
        headers = super()._headers(api_key, stream=stream)
        site_url = str(getattr(settings, "OPENROUTER_SITE_URL", "") or "").strip()
        if site_url:
            headers["HTTP-Referer"] = site_url
        app_name = str(getattr(settings, "OPENROUTER_APP_NAME", "VibeStudyAI") or "").strip()
        if app_name:
            headers["X-Title"] = app_name
        return headers


class OllamaAdapter(OpenAICompatAdapter):
    """Local Ollama via its OpenAI-compatible endpoint (no API key)."""

    name = Provider.OLLAMA.value
    requires_key = False

    def base_url(self) -> str:
        base = str(getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434"))
        return f"{base.rstrip('/')}/v1"


class MockAdapter(ProviderAdapter):
    """Deterministic local adapter; ``fail-429-*`` style keys inject errors."""

    name = Provider.MOCK.value
    requires_key = False

    def _check_key(self, api_key: str) -> None:
        if not api_key or not api_key.startswith("fail-"):
            return
        suffix = api_key[5:]
        if suffix.startswith("timeout"):
            raise ProviderTimeout("Mock timeout injected by key")
        token = suffix.split("-")[0]
        status_code = int(token) if token.isdigit() else 429
        retry_after = 30.0 if status_code == 429 else None
        raise ProviderError(
            f"Mock provider failure {status_code} for key",
            status_code=status_code,
            retry_after=retry_after,
        )

    def _reply_text(self, model_id: str, messages: list[dict[str, Any]]) -> str:
        prompt = ""
        for message in reversed(messages or []):
            if str(message.get("role", "")) == "user":
                prompt = extract_content(message.get("content", ""))
                break
        if not prompt and messages:
            prompt = extract_content(messages[-1].get("content", ""))
        preview = " ".join(prompt.split())[:80]
        return f"[{model_id}] Mock reply: {preview or 'Hello from the mock model.'}"

    def complete(
        self,
        *,
        model_id: str,
        messages: list[dict[str, Any]],
        api_key: str,
        timeout: float,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> CompletionResult:
        self._check_key(api_key)
        text = self._reply_text(model_id, messages)
        usage = estimate_chat_usage(messages, text)
        return CompletionResult(
            text=text,
            usage=usage,
            model=model_id,
            finish_reason="stop",
        )

    def stream(
        self,
        *,
        model_id: str,
        messages: list[dict[str, Any]],
        api_key: str,
        timeout: float,
        temperature: float | None = None,
        max_tokens: int | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Iterator[CompletionChunk]:
        self._check_key(api_key)
        text = self._reply_text(model_id, messages)
        for piece in re.findall(r"\S+\s*", text):
            yield CompletionChunk(delta=piece, model=model_id)
        usage = estimate_chat_usage(messages, text)
        yield CompletionChunk(usage=usage, model=model_id, done=True)

    def _vector(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        return [
            round((digest[i % len(digest)] - 127.5) / 127.5, 6) for i in range(MOCK_EMBEDDING_DIM)
        ]

    def embed(
        self,
        *,
        model_id: str,
        texts: list[str],
        api_key: str,
        timeout: float,
    ) -> EmbeddingResponse:
        self._check_key(api_key)
        vectors = [self._vector(text) for text in texts]
        usage = Usage(prompt_tokens=sum(estimate_tokens(text) for text in texts))
        return EmbeddingResponse(vectors=vectors, usage=usage, model=model_id)


def get_adapter(provider: str) -> ProviderAdapter:
    key = getattr(provider, "value", provider)
    if key == Provider.MOCK:
        return MockAdapter()
    if key == Provider.OPENROUTER:
        return OpenRouterAdapter()
    if key == Provider.OLLAMA:
        return OllamaAdapter()
    raise ProviderError(f"Unsupported provider: {provider}")
