# TACT-Bench

**Tactful Agent Communication on a Timeline** — a benchmark proposal for evaluating *when an always-on agent should keep quiet.*

> Given a result the agent **already holds** (from a tool call, a background process, or memory), decide — on a **single output channel** — **whether / when / in what form / in what priority order** to surface it, conditioned on urgency, topical relevance, standing user instructions, and interruption cost, with **staying silent as a first-class correct action.**

## Why

Existing agent benchmarks assume *output is always due* — there's a question to answer, a tool to call, a stream event to react to, and the only question is whether the output is *correct*. An always-on, ambient assistant faces the opposite problem: it continuously produces candidate things to say, and the right move is often to say nothing now (defer, or drop). **Attention is the scarce resource**, and this is the under-served ability that lets an assistant be proactive without being intolerable.

The novelty (vs. ~25 surveyed benchmarks) is the residue nobody scores: a **held-result trigger** (not a perceptual stream event or a predicted need), **multi-item arbitration on one channel**, and **delivery form**. Timing-with-silence and cost-asymmetric scoring are *borrowed* from prior streaming-video work (SPOT-Bench, StreamReady), not reinvented.

## Status

Early research proposal — design + a lean pilot plan, not yet an implemented benchmark. Several cited papers carry very recent / future-dated arXiv IDs and were distilled at abstract level; each note flags its grounding. Treat numbers and exact metric formulas as unverified pending full-paper reads.

## Reading order

1. **[docs/tact-bench-idea-and-analysis.md](docs/tact-bench-idea-and-analysis.md)** — the idea, component decomposition, measured abilities, comparison to existing benchmarks, novelty matrix, application scenarios. *(Start here.)*
2. **[docs/tact-bench-design.md](docs/tact-bench-design.md)** — concrete design: task formalization, scenario schema + factorial ground truth, data-collection protocol, metric definitions, baselines, validity safeguards.
3. **[docs/tact-bench-minicpm-instrument.md](docs/tact-bench-minicpm-instrument.md)** — the runnable instrument on MiniCPM-o 4.5 (rides the real `as_duplex()` loop; two extraction modes; no retraining).
4. **[docs/minicpm-vanilla-vs-prompted-pilot.md](docs/minicpm-vanilla-vs-prompted-pilot.md)** — a small go/no-go pilot comparing vanilla vs. prompted MiniCPM-o, with representative test cases + metrics.
5. **[docs/tact-bench-capability-and-gap.md](docs/tact-bench-capability-and-gap.md)** — the original working note: capability framing, the gap, and the gap-refinement after the benchmark sweep.
6. **[docs/multi-stream-simulation-and-tact-bench.md](docs/multi-stream-simulation-and-tact-bench.md)** — links TACT-Bench to the multi-stream-LLM thread: the single-channel root cause, the "monitor stream" delivery mechanism, and the deliberation-decoupling intervention axis (the third pilot arm).

### Related work (distilled source notes)
- [related-work/spot-bench.md](related-work/spot-bench.md) — dead-time + Timeliness-F1 (the silence-is-correct scoring backbone)
- [related-work/streamready.md](related-work/streamready.md) — Answer Readiness Score, asymmetric early/late penalty
- [related-work/proagentbench.md](related-work/proagentbench.md) — proactive assistance; timing÷content split, precision=interruption cost
- [related-work/full-duplex-bench.md](related-work/full-duplex-bench.md) — full-duplex "when to speak"; floor-as-scarce-channel
- [related-work/intelligent-notification-systems-survey.md](related-work/intelligent-notification-systems-survey.md) — HCI interruptibility (the decision variables + breakpoint delivery)

## Run the pilot experiment

A small, runnable go/no-go experiment — **vanilla vs. prompted MiniCPM-o 4.5** on held-result delivery — lives in **[experiments/vanilla-vs-prompted/](experiments/vanilla-vs-prompted/)**. Start at its [README](experiments/vanilla-vs-prompted/README.md); it has the prerequisites, the procedure, the two system prompts, [`scenarios.yaml`](experiments/vanilla-vs-prompted/scenarios.yaml) (4 sample cases), and a [`results-template.md`](experiments/vanilla-vs-prompted/results-template.md) to fill in. **An executing agent can pick this up directly** — but verify the MiniCPM-o duplex API against the released code first (the experiment README explains).

## Provenance

These documents are exported from a personal study vault. Inline `[[wikilinks]]` reference other notes by basename and are not clickable on GitHub; use the relative links above to navigate.
