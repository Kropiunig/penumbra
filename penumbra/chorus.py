"""Chorus orchestration — runs the heterogeneous ensemble in parallel."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from penumbra.agents import Agent, AgentClaim, DEFAULT_CHORUS
from penumbra.intent import LatentObjectiveManifold
from penumbra.llm import LLMBackend


@dataclass
class AgentResponse:
    agent_name: str
    temperament: str
    claim: AgentClaim


class Chorus:
    """A council of heterogeneous agents that operate in parallel.

    Parallelism is genuine — the Chorus must not allow agents to read
    each other's outputs during a single round. Cross-pollination only
    happens across Ouroboros cycles, mediated by the Crucible.
    """

    def __init__(
        self,
        backend: LLMBackend,
        agent_classes: tuple[type[Agent], ...] = DEFAULT_CHORUS,
        max_workers: int = 6,
    ):
        self.backend = backend
        self.agents: list[Agent] = [cls(backend) for cls in agent_classes]
        self.max_workers = max_workers

    def sing(self, manifold: LatentObjectiveManifold) -> list[AgentResponse]:
        responses: list[AgentResponse] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {pool.submit(agent.respond, manifold): agent for agent in self.agents}
            for fut in as_completed(futures):
                agent = futures[fut]
                try:
                    claim = fut.result()
                except Exception as e:
                    claim = AgentClaim(
                        claim=f"<error: {e}>",
                        confidence=0.0,
                        blindspots=["agent_failure"],
                        raw=str(e),
                    )
                responses.append(
                    AgentResponse(
                        agent_name=agent.name,
                        temperament=agent.temperament,
                        claim=claim,
                    )
                )
        # Stable order by temperament for reproducible downstream parsing.
        responses.sort(key=lambda r: r.temperament)
        return responses
