"""Ouroboros Layer — Recursive Re-Intent.

The unresolved residue is re-encoded as a *new* SmartIntent and fed
back to the Oracle. The system iterates not toward an answer but
toward closure of the epistemic frontier. Termination is the
exhaustion of productive surprise — measured as a sustained drop in
either dissensus magnitude or frontier-novelty.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from penumbra.crucible import ProvisionalConsensus
from penumbra.dissensus import DissensusSignal
from penumbra.intent import SmartIntent


@dataclass
class FrontierState:
    """Tracks the epistemic frontier across Ouroboros cycles."""

    seen_blindspots: set[str] = field(default_factory=set)
    history_dissensus: list[float] = field(default_factory=list)
    history_novelty: list[float] = field(default_factory=list)

    def register(self, dissensus: DissensusSignal) -> float:
        """Return the *novelty fraction* of this round's frontier."""
        new_spots = [s for s in dissensus.blindspot_frontier if s not in self.seen_blindspots]
        novelty = len(new_spots) / max(1, len(dissensus.blindspot_frontier))
        self.seen_blindspots.update(dissensus.blindspot_frontier)
        self.history_dissensus.append(dissensus.productive_disagreement)
        self.history_novelty.append(novelty)
        return novelty

    def is_exhausted(self, *, patience: int = 2, novelty_floor: float = 0.15) -> bool:
        """The frontier is exhausted when novelty stays low for `patience` rounds."""
        if len(self.history_novelty) < patience:
            return False
        recent = self.history_novelty[-patience:]
        return all(n < novelty_floor for n in recent)


class Ouroboros:
    """Closes the loop. Re-encodes residue as the next SmartIntent."""

    def reencode(
        self,
        original: SmartIntent,
        consensus: ProvisionalConsensus,
        dissensus: DissensusSignal,
        depth: int,
    ) -> SmartIntent | None:
        """Generate the next intent, or None if the loop should terminate."""

        # If consensus is robust AND dissensus is low, we're done — not because
        # we have *the* answer, but because no productive surprise remains.
        if not consensus.is_brittle() and not dissensus.is_productive():
            return None

        # Otherwise, fold the residue + orphan questions into a new intent.
        # The new intent is deliberately terser than its parent — Ouroboros
        # *compresses* the open frontier, it does not append to it.
        seeds: list[str] = []
        if dissensus.orphan_questions:
            seeds.append(dissensus.orphan_questions[0])
        if consensus.dissensus_residue:
            # Strip the [temperament@conf] prefix
            residue_text = consensus.dissensus_residue[0].split("] ", 1)[-1]
            seeds.append(residue_text)
        if not seeds and dissensus.blindspot_frontier:
            seeds.append(f"the role of {dissensus.blindspot_frontier[0]}")

        if not seeds:
            return None

        new_text = (
            f"Reframe '{original.text}' to centrally address: " + " ; ".join(seeds[:2])
        )
        return SmartIntent(text=new_text, parent_id=original.id)
