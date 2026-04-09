"""PENUMBRA core orchestrator.

Wires the five layers — Oracle, Chorus, Penumbra (dissensus), Crucible,
Ouroboros — into a single iterative loop. The loop terminates when the
epistemic frontier is exhausted, the depth budget is spent, or no
brittle consensus remains.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from penumbra.agents import DEFAULT_CHORUS, Agent
from penumbra.chorus import AgentResponse, Chorus
from penumbra.crucible import Crucible, ProvisionalConsensus
from penumbra.dissensus import DissensusMiner, DissensusSignal
from penumbra.intent import LatentObjectiveManifold, Oracle, SmartIntent
from penumbra.llm import LLMBackend, default_backend
from penumbra.ouroboros import FrontierState, Ouroboros


@dataclass
class CycleRecord:
    depth: int
    intent: SmartIntent
    manifold: LatentObjectiveManifold
    responses: list[AgentResponse]
    dissensus: DissensusSignal
    consensus: ProvisionalConsensus
    frontier_novelty: float


@dataclass
class RunResult:
    seed_intent: SmartIntent
    cycles: list[CycleRecord] = field(default_factory=list)
    frontier: FrontierState = field(default_factory=FrontierState)
    terminated_by: str = ""

    def final_consensus(self) -> ProvisionalConsensus | None:
        return self.cycles[-1].consensus if self.cycles else None

    def all_open_questions(self) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for c in self.cycles:
            for q in c.consensus.open_questions:
                if q and q not in seen:
                    seen.add(q)
                    out.append(q)
        return out


class Penumbra:
    """The full PENUMBRA substrate."""

    def __init__(
        self,
        backend: LLMBackend | None = None,
        agent_classes: tuple[type[Agent], ...] = DEFAULT_CHORUS,
        max_depth: int = 4,
    ):
        self.backend = backend or default_backend()
        self.oracle = Oracle(self.backend)
        self.chorus = Chorus(self.backend, agent_classes=agent_classes)
        self.miner = DissensusMiner()
        self.crucible = Crucible()
        self.ouroboros = Ouroboros()
        self.max_depth = max_depth

    def run(self, intent_text: str) -> RunResult:
        """Run the full Oracle → Chorus → Penumbra → Crucible → Ouroboros loop."""
        seed = SmartIntent(text=intent_text)
        result = RunResult(seed_intent=seed)
        current: SmartIntent | None = seed
        depth = 0

        while current is not None and depth < self.max_depth:
            manifold = self.oracle.crystallize(current, depth=depth)
            responses = self.chorus.sing(manifold)
            dissensus = self.miner.mine(responses)
            consensus = self.crucible.distill(responses, dissensus)
            novelty = result.frontier.register(dissensus)

            result.cycles.append(
                CycleRecord(
                    depth=depth,
                    intent=current,
                    manifold=manifold,
                    responses=responses,
                    dissensus=dissensus,
                    consensus=consensus,
                    frontier_novelty=novelty,
                )
            )

            if result.frontier.is_exhausted():
                result.terminated_by = "frontier_exhausted"
                break

            next_intent = self.ouroboros.reencode(current, consensus, dissensus, depth)
            if next_intent is None:
                result.terminated_by = "consensus_stable"
                break

            current = next_intent
            depth += 1
        else:
            result.terminated_by = result.terminated_by or "depth_budget"

        return result
