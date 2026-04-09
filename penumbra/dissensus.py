"""Penumbra Layer — Dissensus Mining.

Conventional ensembles collapse disagreement (mean, vote, majority).
PENUMBRA *mines* it. Where agents diverge, that divergence is the
system's coordinates of ignorance — the gradient along which the
unknown becomes known.

We measure dissensus three ways:

1. **Lexical divergence** — token-set Jaccard distance between claims.
   Cheap, no embeddings, no API calls. Captures surface disagreement.

2. **Confidence variance** — when agents are equally confident in
   incompatible claims, that is the strongest dissensus signal.

3. **Blindspot union** — every blindspot any agent admits is a known-
   unknown. Blindspots that *no* agent named are the unknown unknowns;
   we approximate them by clustering novel questions and looking for
   isolates that no claim addresses.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

from penumbra.chorus import AgentResponse


_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z\-']{2,}")
_STOP = frozenset(
    "the a an of to in on at for with by from as is are was were be been being "
    "this that these those it its their there here have has had do does did "
    "and or but if then than not no yes we you they i he she them us our your "
    "which what who whom whose how why when where".split()
)


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in _TOKEN_RE.findall(text) if t.lower() not in _STOP}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    return 1.0 - len(a & b) / max(1, len(a | b))


@dataclass
class DissensusSignal:
    """A coordinate of the system's ignorance."""

    lexical_divergence: float  # mean pairwise Jaccard distance, [0,1]
    confidence_variance: float  # variance of agent confidences, [0, 0.25]
    productive_disagreement: float  # weighted composite, [0,1]
    blindspot_frontier: list[str] = field(default_factory=list)
    orphan_questions: list[str] = field(default_factory=list)
    pairwise: list[tuple[str, str, float]] = field(default_factory=list)

    def is_productive(self, threshold: float = 0.35) -> bool:
        return self.productive_disagreement >= threshold

    def summary(self) -> str:
        return (
            f"productive_disagreement={self.productive_disagreement:.3f} "
            f"(lex={self.lexical_divergence:.2f}, conf_var={self.confidence_variance:.3f}) "
            f"| frontier={len(self.blindspot_frontier)} "
            f"| orphans={len(self.orphan_questions)}"
        )


class DissensusMiner:
    """Extracts the productive-disagreement signal from a Chorus round."""

    def mine(self, responses: list[AgentResponse]) -> DissensusSignal:
        if len(responses) < 2:
            return DissensusSignal(0.0, 0.0, 0.0)

        token_sets = [(r.agent_name, _tokens(r.claim.claim)) for r in responses]
        pairwise: list[tuple[str, str, float]] = []
        distances: list[float] = []
        for i in range(len(token_sets)):
            for j in range(i + 1, len(token_sets)):
                d = _jaccard(token_sets[i][1], token_sets[j][1])
                pairwise.append((token_sets[i][0], token_sets[j][0], d))
                distances.append(d)

        lex_div = sum(distances) / len(distances)

        confs = [r.claim.confidence for r in responses]
        mean_c = sum(confs) / len(confs)
        conf_var = sum((c - mean_c) ** 2 for c in confs) / len(confs)

        # Productive disagreement is highest when agents are *both* lexically
        # divergent AND individually confident. Two confused agents disagreeing
        # is just noise; two confident agents disagreeing is signal.
        confidence_floor = min(confs) if confs else 0.0
        productive = lex_div * (0.5 + 0.5 * confidence_floor) - 0.5 * conf_var
        productive = max(0.0, min(1.0, productive))

        # Blindspot frontier: union of all admitted blindspots, ranked by
        # how often distinct agents named the same one (rare = more novel).
        spot_counter: Counter[str] = Counter()
        for r in responses:
            for spot in r.claim.blindspots:
                spot_counter[spot.lower().strip()] += 1
        # Rank: rare blindspots first — they live on the frontier.
        frontier = [
            s for s, _ in sorted(spot_counter.items(), key=lambda kv: (kv[1], -len(kv[0])))
        ]

        # Orphan questions: questions whose tokens overlap nothing in the
        # claim union. These are unknown unknowns — the questions no claim
        # is even reaching toward.
        all_claim_tokens: set[str] = set()
        for _, ts in token_sets:
            all_claim_tokens |= ts

        orphans: list[str] = []
        for r in responses:
            q = r.claim.novel_question
            if not q:
                continue
            qt = _tokens(q)
            if not qt:
                continue
            overlap = len(qt & all_claim_tokens) / len(qt)
            if overlap < 0.25:
                orphans.append(q)

        return DissensusSignal(
            lexical_divergence=lex_div,
            confidence_variance=conf_var,
            productive_disagreement=productive,
            blindspot_frontier=frontier,
            orphan_questions=orphans,
            pairwise=pairwise,
        )

    @staticmethod
    def epistemic_entropy(responses: list[AgentResponse]) -> float:
        """Shannon entropy over the confidence-weighted claim distribution.

        Used as a secondary monitor of the chorus state. Higher entropy =
        the chorus is genuinely undecided rather than collapsing onto one
        answer.
        """
        weights = [max(1e-6, r.claim.confidence) for r in responses]
        z = sum(weights)
        ps = [w / z for w in weights]
        return -sum(p * math.log(p) for p in ps if p > 0)
