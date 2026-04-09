"""Smoke tests — exercise the full pipeline against the MockBackend."""

from penumbra import Penumbra
from penumbra.dissensus import DissensusMiner
from penumbra.chorus import AgentResponse
from penumbra.agents import AgentClaim
from penumbra.llm import MockBackend


def test_full_pipeline_runs():
    p = Penumbra(backend=MockBackend(seed=1), max_depth=2)
    result = p.run("Why do our scaling laws break in the long-tail regime?")
    assert result.cycles, "must produce at least one cycle"
    assert result.terminated_by in {
        "frontier_exhausted",
        "consensus_stable",
        "depth_budget",
    }
    final = result.final_consensus()
    assert final is not None
    assert 0.0 <= final.support <= 1.0


def test_dissensus_signal_bounds():
    miner = DissensusMiner()
    rs = [
        AgentResponse("A", "skeptic", AgentClaim("the data is biased", 0.8, ["sampling"])),
        AgentResponse("B", "generator", AgentClaim("the model is undertrained", 0.7, ["compute"])),
        AgentResponse("C", "devil", AgentClaim("the question is malformed", 0.9, ["framing"])),
    ]
    sig = miner.mine(rs)
    assert 0.0 <= sig.lexical_divergence <= 1.0
    assert 0.0 <= sig.productive_disagreement <= 1.0
    assert sig.confidence_variance >= 0.0


def test_dissensus_miner_handles_singleton():
    miner = DissensusMiner()
    sig = miner.mine([AgentResponse("solo", "skeptic", AgentClaim("alone", 0.5))])
    assert sig.productive_disagreement == 0.0
