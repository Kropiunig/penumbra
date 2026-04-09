# PENUMBRA

*A Multi-Agent Consensus Substrate for Iterative Discovery of Unknown Unknowns*

**From a single intent, an expanding lattice of inquiry.**

Submission to the [Optimization Arena Automated Research Hackathon](https://www.optimizationarena.com/hackathon) — Projects Track — hosted by Paradigm.

---

## Abstract

Automated research today optimizes against the *known*. The frontier — and the failure mode — is the **unknown unknown**: the hypothesis no one thought to test, the regime no benchmark covers, the assumption silently load-bearing the entire result. PENUMBRA is an abstract framework for a multi-agent consensus system that ingests a *smart intent* — a compressed, under-specified statement of research desire — and iteratively unfolds it into a self-revising frontier of investigation. Rather than converging on an answer, PENUMBRA converges on the **shape of its own ignorance**, surfacing latent variables, adversarial framings, and orthogonal hypotheses that no individual agent could have proposed alone.

---

## The Framework — Five Layers

### 1. Intent Crystallization — `Oracle Layer`
A smart intent — terse, ambiguous, often a single sentence — is parsed into a *latent objective manifold*: a probabilistic field of possible interpretations, each weighted by epistemic plausibility. The intent is never "resolved." It is held in superposition.

### 2. Heterogeneous Agent Ensemble — `Chorus Layer`
A diverse council of agents — each instantiated with deliberately divergent priors, toolchains, and epistemic temperaments (skeptic, generator, falsifier, analogist, cartographer, devil) — operate in parallel against the manifold. Diversity is not decorative; it is the **sole mechanism** by which unknown unknowns become locally visible.

### 3. Dissensus Mining — `Penumbra Layer`
Conventional ensembles collapse disagreement. PENUMBRA *mines* it. Where agents diverge, a **dissensus signal** is recorded — these are the system's coordinates of ignorance. Agreement is cheap; productive disagreement is the gradient along which the unknown becomes known.

### 4. Consensus Distillation — `Crucible Layer`
A weighted Byzantine-fault-tolerant aggregation, modulated by calibrated confidence and adversarial cross-examination, distills provisional consensus — explicitly tagged with the dissensus residue that *did not* resolve. Every conclusion carries its own shadow.

### 5. Recursive Re-Intent — `Ouroboros Layer`
The unresolved residue is re-encoded as a *new* smart intent and fed back to the Oracle. The system iterates — not toward an answer, but toward **closure of the epistemic frontier**. Termination is not convergence; it is the exhaustion of productive surprise.

---

## Why PENUMBRA

- **Aligned with the hackathon thesis:** automated research is bottlenecked by hypothesis generation, not execution. PENUMBRA attacks the bottleneck directly.
- **Track-agnostic substrate:** the framework can wrap the Negotiation, Prediction Market, and Attention Kernel tracks as downstream optimizers — agents propose strategies, dissensus mining surfaces unexplored regions of strategy space.
- **Demonstrable:** an MVP harness with 5 agents, a dissensus logger, and a recursive intent loop fits inside hackathon scope.

---

## Planned Deliverables

- `penumbra-core/` — Oracle, Chorus, Crucible, Ouroboros as composable Python modules
- `harness/` — pluggable adapter for arbitrary research domains
- `demo/` — live unfolding of a single smart intent into a frontier of unknown unknowns, visualized as an expanding penumbra graph
- Benchmark: *coverage of latent hypothesis space* vs. monolithic baselines

---

*PENUMBRA does not answer questions. It teaches the question to ask itself.*
