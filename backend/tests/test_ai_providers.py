import io
import json
from email.message import Message
from unittest.mock import patch
from urllib import error as urlerror

import pytest

from ai_engine.providers import (
    MOCK_EMBEDDING_DIM,
    MockAdapter,
    OllamaAdapter,
    OpenRouterAdapter,
    ProviderError,
    ProviderTimeout,
)

pytestmark = pytest.mark.django_db


class FakeResponse:
    def __init__(self, *, body=None, lines=None):
        if body is not None:
            self._body = body if isinstance(body, bytes) else json.dumps(body).encode()
        else:
            self._body = b""
        self._lines = list(lines or [])
        self.closed = False

    def read(self):
        return self._body

    def readline(self):
        if not self._lines:
            return b""
        return self._lines.pop(0)

    def close(self):
        self.closed = True


def _http_error(url, code, *, body=b"", retry_after=None):
    headers = Message()
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return urlerror.HTTPError(url, code, "error", headers, io.BytesIO(body))


def _capture_fake(captured):
    def fake_urlopen(req, timeout):
        captured["url"] = req.full_url
        captured["timeout"] = timeout
        captured["headers"] = {k.lower(): v for k, v in req.header_items()}
        captured["payload"] = json.loads(req.data.decode())
        return captured["response"]

    return fake_urlopen


def test_openrouter_complete_parses_content_usage_headers_and_payload(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1/"
    settings.OPENROUTER_SITE_URL = "https://vibestudyai.test"
    settings.OPENROUTER_APP_NAME = "VibeStudyAI Test"
    captured = {
        "response": FakeResponse(
            body={
                "model": "openai/gpt-4o-mini",
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "Hello!"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 12,
                    "completion_tokens": 5,
                    "prompt_tokens_details": {"cached_tokens": 2},
                },
            }
        )
    }
    messages = [{"role": "user", "content": "Hi"}]
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        result = OpenRouterAdapter().complete(
            model_id="openai/gpt-4o-mini",
            messages=messages,
            api_key="sk-or-test",
            timeout=17.5,
            temperature=0.2,
            max_tokens=99,
        )
    assert captured["url"] == "https://openrouter.test/api/v1/chat/completions"
    assert captured["timeout"] == 17.5
    assert captured["headers"]["authorization"] == "Bearer sk-or-test"
    assert captured["headers"]["content-type"] == "application/json"
    assert captured["headers"]["accept"] == "application/json"
    assert captured["headers"]["http-referer"] == "https://vibestudyai.test"
    assert captured["headers"]["x-title"] == "VibeStudyAI Test"
    assert captured["payload"] == {
        "model": "openai/gpt-4o-mini",
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 99,
    }
    assert result.text == "Hello!"
    assert result.model == "openai/gpt-4o-mini"
    assert result.finish_reason == "stop"
    assert result.usage.prompt_tokens == 12
    assert result.usage.completion_tokens == 5
    assert result.usage.cached_tokens == 2
    assert result.usage.total_tokens == 17


def test_openrouter_complete_estimates_usage_and_extracts_content_parts(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    captured = {
        "response": FakeResponse(
            body={
                "choices": [
                    {
                        "message": {
                            "content": [
                                {"type": "text", "text": "Part one. "},
                                {"type": "text", "text": "Part two."},
                            ]
                        }
                    }
                ]
            }
        )
    }
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        result = OpenRouterAdapter().complete(
            model_id="m",
            messages=[{"role": "user", "content": "Hello there student"}],
            api_key="key",
            timeout=5,
        )
    assert result.text == "Part one. Part two."
    assert result.model == "m"
    assert result.usage.prompt_tokens > 0
    assert result.usage.completion_tokens > 0


def test_openrouter_http_errors_map_to_provider_error(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    adapter = OpenRouterAdapter()

    def raise_429(req, timeout):
        raise _http_error(
            req.full_url,
            429,
            body=b'{"error":{"message":"Rate limit exceeded"}}',
            retry_after=120,
        )

    with patch("ai_engine.providers.urlrequest.urlopen", raise_429):
        with pytest.raises(ProviderError) as excinfo:
            adapter.complete(model_id="m", messages=[], api_key="k", timeout=5)
    err = excinfo.value
    assert err.status_code == 429
    assert err.retry_after == 120.0
    assert "Rate limit exceeded" in str(err)

    def raise_401(req, timeout):
        raise _http_error(req.full_url, 401, body=b"unauthorized")

    with patch("ai_engine.providers.urlrequest.urlopen", raise_401):
        with pytest.raises(ProviderError) as excinfo:
            adapter.complete(model_id="m", messages=[], api_key="k", timeout=5)
    assert excinfo.value.status_code == 401
    assert excinfo.value.retry_after is None


def test_openrouter_timeouts_and_connection_errors(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    adapter = OpenRouterAdapter()

    def raise_timeout(req, timeout):
        raise TimeoutError("slow")

    with patch("ai_engine.providers.urlrequest.urlopen", raise_timeout):
        with pytest.raises(ProviderTimeout):
            adapter.complete(model_id="m", messages=[], api_key="k", timeout=5)

    def raise_socket_timeout(req, timeout):
        raise urlerror.URLError(TimeoutError("timed out"))

    with patch("ai_engine.providers.urlrequest.urlopen", raise_socket_timeout):
        with pytest.raises(ProviderTimeout):
            adapter.complete(model_id="m", messages=[], api_key="k", timeout=5)

    def raise_connection(req, timeout):
        raise urlerror.URLError("Connection refused")

    with patch("ai_engine.providers.urlrequest.urlopen", raise_connection):
        with pytest.raises(ProviderError) as excinfo:
            adapter.complete(model_id="m", messages=[], api_key="k", timeout=5)
    assert excinfo.value.status_code is None
    assert "Connection refused" in str(excinfo.value)


def test_openrouter_invalid_json_response_raises_provider_error(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    captured = {"response": FakeResponse(body=b"not-json")}
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        with pytest.raises(ProviderError, match="Invalid JSON"):
            OpenRouterAdapter().complete(model_id="m", messages=[], api_key="k", timeout=5)


def test_openrouter_stream_parses_sse_deltas_usage_and_done(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    captured = {
        "response": FakeResponse(
            lines=[
                b": keepalive\n",
                b'data: {"model":"m","choices":[{"delta":{"content":"Hel"}}]}\n',
                b'data: {"choices":[{"delta":{"content":"lo"}}]}\n',
                b"event: ping\n",
                b'data: {"choices":[],"usage":{"prompt_tokens":10,"completion_tokens":2}}\n',
                b"data: [DONE]\n",
            ]
        )
    }
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        chunks = list(
            OpenRouterAdapter().stream(
                model_id="m",
                messages=[{"role": "user", "content": "hi"}],
                api_key="sk-or-test",
                timeout=9,
                max_tokens=50,
            )
        )
    assert captured["url"] == "https://openrouter.test/api/v1/chat/completions"
    assert captured["timeout"] == 9
    assert captured["headers"]["accept"] == "text/event-stream"
    assert captured["payload"]["stream"] is True
    assert captured["payload"]["stream_options"] == {"include_usage": True}
    assert captured["payload"]["max_tokens"] == 50
    assert [c.delta for c in chunks if c.delta] == ["Hel", "lo"]
    final = chunks[-1]
    assert final.done is True
    assert final.model == "m"
    assert final.usage is not None
    assert final.usage.prompt_tokens == 10
    assert final.usage.completion_tokens == 2
    assert captured["response"].closed is True


def test_openrouter_stream_http_error_raises_provider_error(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"

    def raise_401(req, timeout):
        raise _http_error(req.full_url, 401, body=b"bad key")

    with patch("ai_engine.providers.urlrequest.urlopen", raise_401):
        with pytest.raises(ProviderError) as excinfo:
            list(
                OpenRouterAdapter().stream(
                    model_id="m",
                    messages=[],
                    api_key="bad",
                    timeout=5,
                )
            )
    assert excinfo.value.status_code == 401


def test_openrouter_embed_parses_reordered_vectors_and_usage(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    captured = {
        "response": FakeResponse(
            body={
                "model": "openai/text-embedding-3-small",
                "data": [
                    {"index": 1, "embedding": [0.2, 0.3]},
                    {"index": 0, "embedding": [0.1]},
                ],
                "usage": {"prompt_tokens": 7},
            }
        )
    }
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        result = OpenRouterAdapter().embed(
            model_id="openai/text-embedding-3-small",
            texts=["first", "second"],
            api_key="sk-or-test",
            timeout=11,
        )
    assert captured["url"] == "https://openrouter.test/api/v1/embeddings"
    assert captured["payload"] == {
        "model": "openai/text-embedding-3-small",
        "input": ["first", "second"],
    }
    assert result.vectors == [[0.1], [0.2, 0.3]]
    assert result.usage.prompt_tokens == 7
    assert result.model == "openai/text-embedding-3-small"


def test_openrouter_embed_count_mismatch_raises_provider_error(settings):
    settings.OPENROUTER_BASE_URL = "https://openrouter.test/api/v1"
    captured = {
        "response": FakeResponse(
            body={"data": [{"index": 0, "embedding": [0.1]}], "usage": {"prompt_tokens": 1}}
        )
    }
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        with pytest.raises(ProviderError, match="Expected 2 embeddings"):
            OpenRouterAdapter().embed(
                model_id="emb",
                texts=["one", "two"],
                api_key="k",
                timeout=5,
            )


def test_ollama_embed_uses_local_openai_compatible_endpoint_without_auth(settings):
    settings.OLLAMA_BASE_URL = "http://ollama.test:11434/"
    captured = {
        "response": FakeResponse(
            body={
                "data": [{"index": 0, "embedding": [0.5, -0.5]}],
                "usage": {"prompt_tokens": 4},
            }
        )
    }
    with patch("ai_engine.providers.urlrequest.urlopen", _capture_fake(captured)):
        result = OllamaAdapter().embed(
            model_id="nomic-embed-text",
            texts=["hello"],
            api_key="",
            timeout=6,
        )
    assert captured["url"] == "http://ollama.test:11434/v1/embeddings"
    assert "authorization" not in captured["headers"]
    assert result.vectors == [[0.5, -0.5]]
    assert result.usage.prompt_tokens == 4


def test_mock_adapter_complete_stream_and_deterministic_embeddings():
    adapter = MockAdapter()
    messages = [{"role": "user", "content": "Explain Newton-Raphson"}]
    result = adapter.complete(
        model_id="mock/low",
        messages=messages,
        api_key="mock-key-1",
        timeout=5,
    )
    assert result.text.startswith("[mock/low] Mock reply:")
    assert "Explain Newton-Raphson" in result.text
    assert result.usage.prompt_tokens > 0
    assert result.usage.completion_tokens > 0

    chunks = list(
        adapter.stream(
            model_id="mock/low",
            messages=messages,
            api_key="mock-key-1",
            timeout=5,
        )
    )
    streamed = "".join(chunk.delta for chunk in chunks)
    assert streamed == result.text
    assert chunks[-1].done is True
    assert chunks[-1].usage is not None

    first = adapter.embed(
        model_id="mock/embedding",
        texts=["alpha", "beta"],
        api_key="k",
        timeout=5,
    )
    second = adapter.embed(
        model_id="mock/embedding",
        texts=["alpha"],
        api_key="k",
        timeout=5,
    )
    assert len(first.vectors) == 2
    assert len(first.vectors[0]) == MOCK_EMBEDDING_DIM
    assert first.vectors[0] == second.vectors[0]
    assert first.vectors[0] != first.vectors[1]
    assert first.usage.prompt_tokens > 0


def test_mock_adapter_key_failure_injection():
    adapter = MockAdapter()
    cases = {
        "fail-401-demo": ProviderError,
        "fail-402-demo": ProviderError,
        "fail-429-demo": ProviderError,
        "fail-500-demo": ProviderError,
        "fail-timeout-demo": ProviderTimeout,
    }
    for key, expected in cases.items():
        with pytest.raises(expected) as excinfo:
            adapter.complete(
                model_id="mock/low",
                messages=[{"role": "user", "content": "hi"}],
                api_key=key,
                timeout=5,
            )
        if expected is ProviderError:
            expected_code = int(key.split("-")[1])
            assert excinfo.value.status_code == expected_code
    with pytest.raises(ProviderError) as excinfo:
        adapter.complete(
            model_id="mock/low",
            messages=[],
            api_key="fail-429-demo",
            timeout=5,
        )
    assert excinfo.value.retry_after == 30.0
