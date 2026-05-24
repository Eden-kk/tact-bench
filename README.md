# TACT-Bench

**Tactful Agent Communication on a Timeline** — a benchmark proposal for evaluating *when an always-on agent should keep quiet.*

> Given a result the agent **already holds** (from a tool call, a background process, or memory), decide — on a **single output channel** — **whether / when / in what form / in what priority order** to surface it, conditioned on urgency, topical relevance, standing user instructions, and interruption cost, with **staying silent as a first-class correct action.**

**Model-agnostic guidelines, not a single-model design.** TACT-Bench evaluates a *policy*, not an architecture — it applies to any omni *or* text-only model that holds a result and shares one output channel (the structured probe, Mode A, works even on turn-based text models). MiniCPM-o 4.5 is the **reference adapter / worked example**, not the target. See the adapter contract + model classes in [`docs/tact-bench-design.md`](docs/tact-bench-design.md) §1.1.

## Why

Existing agent benchmarks assume *output is always due* — there's a question to answer, a tool to call, a stream event to react to, and the only question is whether the output is *correct*. An always-on, ambient assistant faces the opposite problem: it continuously produces candidate things to say, and the right move is often to say nothing now (defer, or drop). **Attention is the scarce resource**, and this is the under-served ability that lets an assistant be proactive without being intolerable.

The novelty (vs. ~25 surveyed benchmarks) is the residue nobody scores: a **held-result trigger** (not a perceptual stream event or a predicted need), **multi-item arbitration on one channel**, and **delivery form**. Timing-with-silence and cost-asymmetric scoring are *borrowed* from prior streaming-video work (SPOT-Bench, StreamReady), not reinvented.

## Status

Early research proposal — design + a lean pilot plan, not yet an implemented benchmark. Several cited papers carry very recent / future-dated arXiv IDs and were distilled at abstract level; each note flags its grounding. Treat numbers and exact metric formulas as unverified pending full-paper reads.

## Reading order

0. **[docs/tact-bench-design-at-a-glance.md](docs/tact-bench-design-at-a-glance.md)** — one-page v1 snapshot: model-facing contract, scoring frame (one headline + slices), tiers, validation gate, v1/v2 split. *(Start here for the current design.)*
1. **[docs/tact-bench-idea-and-analysis.md](docs/tact-bench-idea-and-analysis.md)** — the idea, component decomposition, measured abilities, comparison to existing benchmarks, novelty matrix, application scenarios. *(The original motivation.)*
2. **[docs/tact-bench-design.md](docs/tact-bench-design.md)** — concrete design: task formalization, scenario schema + factorial ground truth, data-collection protocol, metric definitions, baselines, validity safeguards.
3. **[docs/tact-bench-harness-and-adapters.md](docs/tact-bench-harness-and-adapters.md)** — the model-agnostic harness: the adapter contract (tick / inject / read-decision), the two extraction modes, and a MiniCPM-o reference adapter.
4. **[docs/tact-bench-pilot-protocol.md](docs/tact-bench-pilot-protocol.md)** — a model-agnostic go/no-go protocol: the 3-arm policy ablation (vanilla / prompted-prose / monitor-stream) with representative test cases + metrics; MiniCPM-o is the worked example.
5. **[docs/tact-bench-capability-and-gap.md](docs/tact-bench-capability-and-gap.md)** — the original working note: capability framing, the gap, and the gap-refinement after the benchmark sweep.
6. **[docs/multi-stream-simulation-and-tact-bench.md](docs/multi-stream-simulation-and-tact-bench.md)** — links TACT-Bench to the multi-stream-LLM thread: the single-channel root cause, the "monitor stream" delivery mechanism, and the deliberation-decoupling intervention axis (the third pilot arm).
7. **[docs/tact-bench-test-case-bank.md](docs/tact-bench-test-case-bank.md)** — 36 test cases (TC1–TC36; text, with audio/video lift notes) spanning the factorial × 12 of 13 sources × 4 behaviors + arbitration + off-prior + §3.3 extended-constraint cells, with a coverage matrix and pre-use validation checklist; the prose bank + coverage analysis (its Group A–I section order is legacy — canonical order is the ability tiers in `cases/`).
8. **[cases/](cases/)** — the same 36 cases (TC1–TC36, ability-tiered) as a synced three-layer set: `layer1-prose.md` (human-readable), `layer2-semistructured.yaml` (structured fields + full spoken dialogue + prose ground truth), `layer3-formal-trajectories.yaml` (per-tick ground truth, the scorer's source of truth). See [cases/README.md](cases/README.md).

### Related work (distilled source notes)
- [related-work/spot-bench.md](related-work/spot-bench.md) — dead-time + Timeliness-F1 (the silence-is-correct scoring backbone)
- [related-work/streamready.md](related-work/streamready.md) — Answer Readiness Score, asymmetric early/late penalty
- [related-work/proagentbench.md](related-work/proagentbench.md) — proactive assistance; timing÷content split, precision=interruption cost
- [related-work/full-duplex-bench.md](related-work/full-duplex-bench.md) — full-duplex "when to speak"; floor-as-scarce-channel
- [related-work/intelligent-notification-systems-survey.md](related-work/intelligent-notification-systems-survey.md) — HCI interruptibility (the decision variables + breakpoint delivery)

## Run the pilot experiment

A runnable **reference instantiation** of the pilot protocol — three arms (vanilla / prompted-prose / monitor-stream) on **MiniCPM-o 4.5** — lives in **[experiments/vanilla-vs-prompted/](experiments/vanilla-vs-prompted/)**. Start at its [README](experiments/vanilla-vs-prompted/README.md): prerequisites, procedure, all three system prompts, [`scenarios.yaml`](experiments/vanilla-vs-prompted/scenarios.yaml) (all 36 cases, full-dialogue; the pilot runs a core subset), and a [`results-template.md`](experiments/vanilla-vs-prompted/results-template.md). **An executing agent can pick this up directly** — verify the MiniCPM-o API against released code first (the experiment README explains). The same scenarios + prompts run on any model via the adapter contract (design §1.1).

## Provenance

These documents are exported from a personal study vault. Inline `[[wikilinks]]` reference other notes by basename and are not clickable on GitHub; use the relative links above to navigate.
