"""Oracle Layer — Intent Crystallization.

A `SmartIntent` is a terse, deliberately under-specified statement of
research desire. The Oracle does NOT resolve it; it expands the intent
into a `LatentObjectiveManifold` — a probabilistic field of plausible
interpretations that downstream agents operate against in superposition.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field

from penumbra.llm import LLMBackend, LLMMessage


@dataclass
class Interpretation:
    """One plausible reading of an intent."""

    statement: str
    plausibility: float  # [0, 1], soft prior — not a probability mass
    rationale: str = ""

    def __post_init__(self) -> None:
        self.plausibility = max(0.0, min(1.0, float(self.plausibility)))


@dataclass
class LatentObjectiveManifold:
    """The Oracle's output: a held superposition of interpretations.

    Crucially, this object is never collapsed by the Oracle itself — only
    the Crucible may do so, and even then it preserves dissensus residue.
    """

    intent_id: str
    raw_intent: str
    interpretations: list[Interpretation] = field(default_factory=list)
    depth: int = 0  # how many Ouroboros cycles deep this intent sits

    def top(self, k: int = 3) -> list[Interpretation]:
        return sorted(self.interpretations, key=lambda i: -i.plausibility)[:k]

    def as_prompt_block(self) -> str:
        lines = [f"INTENT (depth={self.depth}): {self.raw_intent}", "PLAUSIBLE INTERPRETATIONS:"]
        for i, interp in enumerate(self.top(5), 1):
            lines.append(f"  {i}. ({interp.plausibility:.2f}) {interp.statement}")
        return "\n".join(lines)


@dataclass
class SmartIntent:
    """A compressed research desire. Often a single sentence."""

    text: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    parent_id: str | None = None  # set when re-emitted by Ouroboros


class Oracle:
    """Crystallizes a SmartIntent into a LatentObjectiveManifold."""

    SYSTEM = (
        "You are the ORACLE layer of PENUMBRA. Your job is NOT to answer. "
        "Your job is to enumerate plausible *interpretations* of an under-specified "
        "research intent — including readings that diverge from the obvious one. "
        "Hold ambiguity. Surface latent framings.\n\n"
        "Output 4-6 interpretations, one per line, in the format:\n"
        "  - [plausibility 0.00-1.00] interpretation statement || brief rationale\n"
    )

    _LINE_RE = re.compile(r"-\s*\[?\s*([01]?\.\d+)\s*\]?\s*(.+?)(?:\|\|\s*(.+))?$")

    def __init__(self, backend: LLMBackend):
        self.backend = backend

    def crystallize(self, intent: SmartIntent, *, depth: int = 0) -> LatentObjectiveManifold:
        result = self.backend.complete(
            system=self.SYSTEM,
            messages=[LLMMessage(role="user", content=intent.text)],
            temperature=0.9,
            max_tokens=800,
        )
        interps = self._parse(result.text)
        if not interps:
            # Backend (e.g. Mock) didn't return parseable lines — fall back
            # to a single literal interpretation so the pipeline never stalls.
            interps = [Interpretation(statement=intent.text, plausibility=0.5, rationale="literal")]
        return LatentObjectiveManifold(
            intent_id=intent.id,
            raw_intent=intent.text,
            interpretations=interps,
            depth=depth,
        )

    @classmethod
    def _parse(cls, text: str) -> list[Interpretation]:
        out: list[Interpretation] = []
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("-"):
                continue
            m = cls._LINE_RE.match(line)
            if not m:
                continue
            plausibility = float(m.group(1))
            statement = m.group(2).strip()
            rationale = (m.group(3) or "").strip()
            out.append(Interpretation(statement=statement, plausibility=plausibility, rationale=rationale))
        return out
