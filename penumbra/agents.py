"""Chorus Layer — Heterogeneous Agent Ensemble.

Each agent has a deliberately divergent *temperament*: a prior over
which moves are interesting. Diversity is the sole mechanism by which
unknown unknowns become locally visible — so the temperaments are
chosen to span the space of epistemic moves, not to maximize average
quality.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from penumbra.intent import LatentObjectiveManifold
from penumbra.llm import LLMBackend, LLMMessage, LLMResult


@dataclass
class AgentClaim:
    claim: str
    confidence: float  # [0,1]
    blindspots: list[str] = field(default_factory=list)
    novel_question: str = ""
    raw: str = ""

    def __post_init__(self) -> None:
        self.confidence = max(0.0, min(1.0, float(self.confidence)))


class Agent:
    """Base agent. Subclasses set `temperament` and `directive`."""

    temperament: str = "neutral"
    directive: str = "Reason carefully about the intent."
    temperature: float = 0.7

    def __init__(self, backend: LLMBackend, name: str | None = None):
        self.backend = backend
        self.name = name or self.__class__.__name__

    @property
    def system_prompt(self) -> str:
        return (
            f"You are a {self.name} agent in PENUMBRA's Chorus layer.\n"
            f"TEMPERAMENT: {self.temperament}\n"
            f"DIRECTIVE: {self.directive}\n\n"
            "Respond in this exact structured form so the Penumbra layer can parse you:\n"
            "CLAIM: <one-sentence claim or move>\n"
            "CONFIDENCE: <0.00-1.00>\n"
            "BLINDSPOTS: <comma-separated latent variables, regimes, or assumptions YOU might be wrong about>\n"
            "NOVEL_QUESTION: <one question whose answer would most reduce your own ignorance>\n"
        )

    def respond(self, manifold: LatentObjectiveManifold) -> AgentClaim:
        result: LLMResult = self.backend.complete(
            system=self.system_prompt,
            messages=[LLMMessage(role="user", content=manifold.as_prompt_block())],
            temperature=self.temperature,
            max_tokens=600,
        )
        return self._parse(result.text)

    @staticmethod
    def _parse(text: str) -> AgentClaim:
        def grab(key: str) -> str:
            m = re.search(rf"{key}:\s*(.+)", text)
            return m.group(1).strip() if m else ""

        confidence_str = grab("CONFIDENCE") or "0.5"
        try:
            confidence = float(re.findall(r"[01]?\.\d+|\d+", confidence_str)[0])
            if confidence > 1:
                confidence /= 100.0
        except (IndexError, ValueError):
            confidence = 0.5

        blindspots_raw = grab("BLINDSPOTS")
        blindspots = [b.strip() for b in re.split(r"[,;]", blindspots_raw) if b.strip()]

        return AgentClaim(
            claim=grab("CLAIM") or text.strip()[:200],
            confidence=confidence,
            blindspots=blindspots,
            novel_question=grab("NOVEL_QUESTION"),
            raw=text,
        )


# ---------------------------------------------------------------------------
# Temperaments
# ---------------------------------------------------------------------------


class Skeptic(Agent):
    temperament = "skeptic"
    directive = (
        "Treat the dominant interpretation as suspect. Identify the load-bearing "
        "assumption that, if false, would invalidate everything. Prefer high-confidence "
        "negative claims over hedged positive ones."
    )
    temperature = 0.4


class Generator(Agent):
    temperament = "generator"
    directive = (
        "Propose the boldest plausible hypothesis consistent with the manifold. "
        "Optimize for hypothesis novelty, not safety. Hedging is failure."
    )
    temperature = 1.0


class Falsifier(Agent):
    temperament = "falsifier"
    directive = (
        "For the most likely interpretation, design the experiment whose negative "
        "result would be most informative. State the predicted observation."
    )
    temperature = 0.5


class Analogist(Agent):
    temperament = "analogist"
    directive = (
        "Map the intent into a structurally analogous domain (biology, physics, markets, "
        "linguistics) and import a mechanism from that domain. Be specific about the mapping."
    )
    temperature = 0.85


class Cartographer(Agent):
    temperament = "cartographer"
    directive = (
        "Do not propose answers. Map the *space* of possible answers: dimensions, "
        "axes, regimes, boundary conditions. Surface regions no other agent will visit."
    )
    temperature = 0.6


class Devil(Agent):
    temperament = "devil"
    directive = (
        "Adopt the position that the entire framing of the intent is wrong. "
        "What is the question we *should* be asking instead, and why is the current "
        "framing seductive but misleading?"
    )
    temperature = 0.95


DEFAULT_CHORUS: tuple[type[Agent], ...] = (
    Skeptic,
    Generator,
    Falsifier,
    Analogist,
    Cartographer,
    Devil,
)
