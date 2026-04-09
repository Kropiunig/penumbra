"""PENUMBRA CLI — `penumbra "your smart intent"`."""

from __future__ import annotations

import argparse
import sys

from penumbra.core import Penumbra


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="penumbra",
        description="Multi-agent consensus substrate for unknown unknowns.",
    )
    parser.add_argument("intent", help="A terse, deliberately under-specified research intent.")
    parser.add_argument("--max-depth", type=int, default=3)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    p = Penumbra(max_depth=args.max_depth)
    result = p.run(args.intent)

    try:
        from rich.console import Console
        from rich.panel import Panel
        from rich.tree import Tree

        console = Console()
        console.rule("[bold magenta]PENUMBRA")
        console.print(f"[bold]Seed intent:[/bold] {result.seed_intent.text}")
        console.print(f"[dim]Backend:[/dim] {p.backend.name}  [dim]terminated:[/dim] {result.terminated_by}")

        for c in result.cycles:
            tree = Tree(f"[bold cyan]Depth {c.depth}[/] — {c.intent.text}")
            tree.add(f"[yellow]Manifold:[/] {len(c.manifold.interpretations)} interpretations")
            chorus_branch = tree.add("[green]Chorus[/]")
            for r in c.responses:
                chorus_branch.add(
                    f"[bold]{r.temperament}[/] ({r.claim.confidence:.2f}) — {r.claim.claim}"
                )
            tree.add(f"[red]Dissensus:[/] {c.dissensus.summary()}")
            tree.add(
                f"[magenta]Consensus[/] (support={c.consensus.support:.2f}): {c.consensus.statement}"
            )
            if c.consensus.dissensus_residue:
                res = tree.add("[dim]residue[/]")
                for r in c.consensus.dissensus_residue:
                    res.add(r)
            console.print(Panel(tree))

        questions = result.all_open_questions()
        if questions:
            q_panel = "\n".join(f"  • {q}" for q in questions)
            console.print(Panel(q_panel, title="Open Frontier", border_style="magenta"))

    except ImportError:
        # Fallback: plain stdout if rich isn't available.
        print(f"Seed: {result.seed_intent.text}")
        print(f"Terminated by: {result.terminated_by}")
        for c in result.cycles:
            print(f"\n--- Depth {c.depth} ---")
            print(f"Intent: {c.intent.text}")
            for r in c.responses:
                print(f"  [{r.temperament}] ({r.claim.confidence:.2f}) {r.claim.claim}")
            print(f"  Dissensus: {c.dissensus.summary()}")
            print(f"  Consensus: {c.consensus.statement} (support={c.consensus.support:.2f})")

    return 0


if __name__ == "__main__":
    sys.exit(main())
