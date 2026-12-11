"""Opt-in, transport-only Ollama/Gemma adapter for Adaptive Learning OS.

This module is NOT a tutor route or pedagogy/safety gate. The CourseKernel must
first approve the action, source context and learner support provenance before
any learner-visible generation is wired to this client.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

_MAX_BODY_BYTES = 64 * 1024
_ALLOWED_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", "ollama"})


class GemmaProviderError(RuntimeError):
    """A sanitized local-model error that must not expose prompt or learner data."""


@dataclass(frozen=True)
class GemmaConfig:
    base_url: str = "http://127.0.0.1:11434"
    model: str = "gemma4:12b"
    timeout_seconds: float = 45.0
    max_input_chars: int = 12_000
    max_output_tokens: int = 450

    def __post_init__(self) -> None:
        parts = urlsplit(self.base_url)
        if (parts.scheme != "http" or parts.hostname not in _ALLOWED_HOSTS
                or parts.username or parts.password or parts.path not in ("", "/")
                or parts.query or parts.fragment or parts.port is None):
            raise ValueError("Gemma endpoint must be local/internal HTTP with an explicit port")
        if not self.model or len(self.model) > 100 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-" for c in self.model):
            raise ValueError("invalid Gemma model tag")
        if not (1 <= self.timeout_seconds <= 120):
            raise ValueError("timeout out of bounds")
        if not (1 <= self.max_input_chars <= 50_000):
            raise ValueError("input cap out of bounds")
        if not (1 <= self.max_output_tokens <= 2048):
            raise ValueError("output token cap out of bounds")


@dataclass(frozen=True)
class GemmaResponse:
    text: str
    model: str
    prompt_tokens: int | None
    output_tokens: int | None


class OllamaGemmaProvider:
    """Local model transport only; never call from assessment/exam code directly."""

    def __init__(self, config: GemmaConfig | None = None):
        self.config = config or GemmaConfig()

    def generate(self, *, system: str, prompt: str) -> GemmaResponse:
        cfg = self.config
        if not isinstance(system, str) or not isinstance(prompt, str):
            raise ValueError("system and prompt must be text")
        if not prompt.strip() or len(system) + len(prompt) > cfg.max_input_chars:
            raise ValueError("empty prompt or input cap exceeded")
        body = json.dumps({
            "model": cfg.model, "stream": False,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "options": {"num_predict": cfg.max_output_tokens},
        }, ensure_ascii=False).encode("utf-8")
        url = cfg.base_url.rstrip("/") + "/api/chat"
        req = Request(url, data=body, headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
        try:
            with urlopen(req, timeout=cfg.timeout_seconds) as response:
                if response.status != 200:
                    raise GemmaProviderError("local_model_http_error")
                data = response.read(_MAX_BODY_BYTES + 1)
        except HTTPError as exc:
            raise GemmaProviderError(f"local_model_http_{exc.code}") from None
        except (URLError, TimeoutError, OSError):
            raise GemmaProviderError("local_model_unavailable") from None
        if len(data) > _MAX_BODY_BYTES:
            raise GemmaProviderError("local_model_response_too_large")
        try:
            parsed = json.loads(data)
            content = parsed["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("invalid content")
            reported_model = parsed.get("model", "")
            if not isinstance(reported_model, str) or not reported_model:
                raise ValueError("invalid model name")
            return GemmaResponse(
                text=content, model=reported_model,
                prompt_tokens=_optional_nonnegative_int(parsed.get("prompt_eval_count")),
                output_tokens=_optional_nonnegative_int(parsed.get("eval_count")),
            )
        except (ValueError, TypeError, KeyError, AttributeError):
            raise GemmaProviderError("local_model_invalid_response") from None


def _optional_nonnegative_int(value: object) -> int | None:
    return value if type(value) is int and value >= 0 else None
