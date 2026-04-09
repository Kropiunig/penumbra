"""LLM backend abstraction.

PENUMBRA is intentionally backend-agnostic. The default backend uses
Anthropic's Claude API; a `MockBackend` is provided for offline runs and
deterministic tests so that the framework can be exercised without keys.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class LLMMessage:
    role: str  # "user" | "assistant" | "system"
    content: str


@dataclass
class LLMResult:
    text: str
    backend: str
    tokens_in: int = 0
    tokens_out: int = 0
    meta: dict = field(default_factory=dict)


class LLMBackend(Protocol):
    name: str

    def complete(
        self,
        system: str,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> LLMResult: ...


class AnthropicBackend:
    """Thin wrapper around the Anthropic Messages API.

    Imported lazily so the package works without the SDK installed.
    """

    name = "anthropic"

    def __init__(self, model: str = "claude-opus-4-6", api_key: str | None = None):
        try:
            import anthropic  # noqa: F401
        except ImportError as e:
            raise RuntimeError(
                "anthropic SDK not installed. `pip install anthropic` or use MockBackend."
            ) from e
        from anthropic import Anthropic

        self.model = model
        self._client = Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))

    def complete(
        self,
        system: str,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> LLMResult:
        api_messages = [{"role": m.role, "content": m.content} for m in messages]
        resp = self._client.messages.create(
            model=self.model,
            system=system,
            messages=api_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        text = "".join(block.text for block in resp.content if getattr(block, "type", None) == "text")
        return LLMResult(
            text=text,
            backend=self.name,
            tokens_in=resp.usage.input_tokens,
            tokens_out=resp.usage.output_tokens,
            meta={"model": self.model, "stop_reason": resp.stop_reason},
        )


class MockBackend:
    """Deterministic offline backend.

    Generates pseudo-responses by hashing the prompt with the agent
    temperament. Useful for tests, demos without an API key, and for
    isolating framework logic from model behavior.
    """

    name = "mock"

    def __init__(self, seed: int = 0):
        self.seed = seed

    def complete(
        self,
        system: str,
        messages: list[LLMMessage],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> LLMResult:
        payload = json.dumps(
            {"system": system, "messages": [m.__dict__ for m in messages], "seed": self.seed},
            sort_keys=True,
        )
        digest = hashlib.sha256(payload.encode()).hexdigest()

        # Build a faux structured response that downstream parsers can read.
        # Real backends return free text; we mimic the same surface.
        temperament = _extract_temperament(system)
        intent_excerpt = _extract_intent(messages)
        text = (
            f"[{temperament}] On the intent: '{intent_excerpt[:80]}'\n"
            f"CLAIM: hypothesis-{digest[:6]} — a {temperament}-flavored interpretation.\n"
            f"CONFIDENCE: 0.{int(digest[6:8], 16) % 90 + 5}\n"
            f"BLINDSPOTS: latent-{digest[8:12]}, regime-{digest[12:16]}, assumption-{digest[16:20]}\n"
            f"NOVEL_QUESTION: what if {temperament} prior is wrong about {digest[20:26]}?\n"
        )
        return LLMResult(
            text=text,
            backend=self.name,
            tokens_in=len(payload) // 4,
            tokens_out=len(text) // 4,
            meta={"digest": digest},
        )


def _extract_temperament(system: str) -> str:
    marker = "TEMPERAMENT:"
    if marker in system:
        return system.split(marker, 1)[1].strip().split()[0]
    return "neutral"


def _extract_intent(messages: list[LLMMessage]) -> str:
    for m in reversed(messages):
        if m.role == "user":
            return m.content
    return ""


def default_backend() -> LLMBackend:
    """Return the Anthropic backend if a key is set, otherwise the MockBackend."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return AnthropicBackend()
        except Exception:
            pass
    return MockBackend()
