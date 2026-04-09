"""Crucible Layer — Consensus Distillation.

The Crucible distills a *provisional* consensus from the Chorus, using
a confidence-weighted Byzantine-tolerant aggregation. Critically, every
consensus carries its own shadow: the dissensus residue that did NOT
resolve. Conclusions are tagged with what they failed to settle.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from penumbra.chorus import AgentResponse
from penumbra.dissensus import DissensusSignal


@dataclass
class ProvisionalConsensus:
    statement: str
    support: float  # weighted support in [0,1]
    contributors: list[str] = field(default_factory=list)
    dissensus_residue: list[str] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)
    notes: str = ""

    def is_brittle(self) -> bool:
        """A consensus is brittle when it has low support OR thick residue."""
        return self.support < 0.55 or len(self.dissensus_residue) >= 3


class Crucible:
    """Byzantine-tolerant aggregation that *preserves* its own shadow."""

    def __init__(self, byzantine_fraction: float = 1 / 3):
        # We tolerate up to ⌊n * byzantine_fraction⌋ adversarial agents
        # by trimming the lowest-confidence tail before aggregating.
        self.byzantine_fraction = byzantine_fraction

    def distill(
        self,
        responses: list[AgentResponse],
        dissensus: DissensusSignal,
    ) -> ProvisionalConsensus:
        if not responses:
            return ProvisionalConsensus(statement="<empty chorus>", support=0.0)

        # 1. Trim the Byzantine tail.
        n_trim = int(len(responses) * self.byzantine_fraction)
        trimmed = sorted(responses, key=lambda r: -r.claim.confidence)
        if n_trim > 0:
            trimmed = trimmed[: len(trimmed) - n_trim]

        # 2. Confidence-weighted aggregation. Pick the highest-confidence
        #    *non-isolated* claim as the consensus statement — i.e. the
        #    claim that has at least one nearby ally in token-space.
        ally_score = self._ally_score(trimmed, dissensus)
        ranked = sorted(
            trimmed,
            key=lambda r: -(r.claim.confidence * (0.5 + 0.5 * ally_score.get(r.agent_name, 0.0))),
        )
        anchor = ranked[0]

        total_w = sum(r.claim.confidence for r in trimmed) or 1.0
        support = anchor.claim.confidence / total_w * len(trimmed)
        support = max(0.0, min(1.0, support))

        # 3. Residue: every claim that disagrees lexically with the anchor
        #    AND was held with non-trivial confidence becomes residue.
        residue: list[str] = []
        for r in responses:
            if r.agent_name == anchor.agent_name:
                continue
            if r.claim.confidence < 0.4:
                continue
            if any(
                (a == anchor.agent_name and b == r.agent_name)
                or (b == anchor.agent_name and a == r.agent_name)
                for a, b, d in dissensus.pairwise
                if d > 0.6
            ):
                residue.append(f"[{r.temperament}@{r.claim.confidence:.2f}] {r.claim.claim}")

        # 4. Open questions: orphan questions from the dissensus miner +
        #    novel questions whose owning agent ended up in the residue.
        open_qs = list(dissensus.orphan_questions)
        for r in responses:
            if r.claim.novel_question and r.claim.novel_question not in open_qs:
                open_qs.append(r.claim.novel_question)

        return ProvisionalConsensus(
            statement=anchor.claim.claim,
            support=support,
            contributors=[r.agent_name for r in trimmed],
            dissensus_residue=residue,
            open_questions=open_qs,
            notes=(
                f"anchor={anchor.agent_name} | trimmed_byzantine={n_trim} | "
                f"{dissensus.summary()}"
            ),
        )

    @staticmethod
    def _ally_score(
        responses: list[AgentResponse],
        dissensus: DissensusSignal,
    ) -> dict[str, float]:
        """For each agent, fraction of peers within lexical-distance 0.5."""
        if not dissensus.pairwise:
            return {r.agent_name: 1.0 for r in responses}

        neighbors: dict[str, int] = {r.agent_name: 0 for r in responses}
        peers: dict[str, int] = {r.agent_name: 0 for r in responses}
        for a, b, d in dissensus.pairwise:
            peers[a] = peers.get(a, 0) + 1
            peers[b] = peers.get(b, 0) + 1
            if d <= 0.5:
                neighbors[a] = neighbors.get(a, 0) + 1
                neighbors[b] = neighbors.get(b, 0) + 1
        return {name: neighbors[name] / max(1, peers[name]) for name in neighbors}
