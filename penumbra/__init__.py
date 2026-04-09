"""PENUMBRA — Multi-Agent Consensus Substrate for Discovery of Unknown Unknowns."""

from penumbra.intent import SmartIntent, LatentObjectiveManifold
from penumbra.agents import (
    Agent,
    Skeptic,
    Generator,
    Falsifier,
    Analogist,
    Cartographer,
    Devil,
    DEFAULT_CHORUS,
)
from penumbra.chorus import Chorus, AgentResponse
from penumbra.dissensus import DissensusMiner, DissensusSignal
from penumbra.crucible import Crucible, ProvisionalConsensus
from penumbra.ouroboros import Ouroboros, FrontierState
from penumbra.core import Penumbra, RunResult

__version__ = "0.1.0"

__all__ = [
    "Penumbra",
    "RunResult",
    "SmartIntent",
    "LatentObjectiveManifold",
    "Agent",
    "Skeptic",
    "Generator",
    "Falsifier",
    "Analogist",
    "Cartographer",
    "Devil",
    "DEFAULT_CHORUS",
    "Chorus",
    "AgentResponse",
    "DissensusMiner",
    "DissensusSignal",
    "Crucible",
    "ProvisionalConsensus",
    "Ouroboros",
    "FrontierState",
]
