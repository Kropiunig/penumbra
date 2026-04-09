"""Demo: run PENUMBRA against a single under-specified intent.

Works without an API key — falls back to MockBackend automatically.
Set ANTHROPIC_API_KEY to run against Claude.
"""

from penumbra import Penumbra


INTENT = (
    "Find the regime in which our automated-research agents stop improving — "
    "and explain what makes that regime invisible from inside the loop."
)


def main() -> None:
    p = Penumbra(max_depth=3)
    result = p.run(INTENT)

    print(f"\nSeed intent: {result.seed_intent.text}")
    print(f"Backend: {p.backend.name}")
    print(f"Terminated by: {result.terminated_by}\n")

    for cycle in result.cycles:
        print(f"=== Depth {cycle.depth} ===")
        print(f"Intent: {cycle.intent.text}")
        print(f"Manifold: {len(cycle.manifold.interpretations)} interpretations")
        for r in cycle.responses:
            print(f"  [{r.temperament:<12}] conf={r.claim.confidence:.2f}  {r.claim.claim}")
        print(f"  Dissensus:    {cycle.dissensus.summary()}")
        print(f"  Consensus:    {cycle.consensus.statement}")
        print(f"  Support:      {cycle.consensus.support:.2f}")
        print(f"  Novelty:      {cycle.frontier_novelty:.2f}")
        print()

    qs = result.all_open_questions()
    if qs:
        print("Open frontier:")
        for q in qs:
            print(f"  • {q}")


if __name__ == "__main__":
    main()
