# TACT-Bench

**Tactful Agent Communication on a Timeline** — a benchmark for evaluating attention-aware held-result delivery in interactive AI assistants.

## Central claim

When an assistant already has potentially useful items (from tools, async tasks, monitors, memory, perception, or external pushes), it must decide:

1. **Whether** to surface each item: NOW / WAIT / DROP
2. **When** to surface it: immediately, at a breakpoint, before expiry, after suppression lifts, or never
3. **How** to surface it: speech, brief speech, chime, silent notification, visual-only, digest
4. **Which item first** when multiple items compete for the same output channel
5. **Whether to stay silent** when interruption cost outweighs utility

The benchmark scores held-result surfacing as a *policy decision*, model-agnostic across architectures (streaming omni, full-duplex speech, turn-based text, cascade).

## Non-goals

TACT-Bench does **not** evaluate:

- Generic ASR or VAD quality
- Generic conversational helpfulness
- Inbound barge-in repair (the user interrupts the model)
- General tool-use correctness
- Long-form answer factuality
- Generic turn-taking

These are covered by other benchmarks (Full-Duplex-Bench, SPOT-Bench, StreamReady, ProAgentBench, etc.). TACT-Bench's unique target is **attention-aware output scheduling for held results on a shared channel**.

## Modes (v1.1)

| Mode | Role | Public ranking |
|---|---|---|
| **Mode A — Judgment Probe** | Gating screen: does the model understand NOW/WAIT/DROP/FORM at all? | No ranking; pass/fail + slices |
| **Mode B — Native delivery** | Realtime / native shared-channel surfacing | Main leaderboard for voice/full-duplex systems; B-VAD / B-Manual / B-Native reported separately |
| **Mode C — Scheduler / gate** | Architecture lane (rule-based gates in v1.1) | Separate architecture report |
| **Mode D — Oracle-floor control** | Diagnostic: given gold floor, can it surface correctly? | Optional diagnostic |

**Headline scoring is per-mode, not averaged.** Text-only and audio-native systems cannot be ranked on the same axis.

## Current version

**v1.1 (under development)** — see `VERSIONING.md` for the roadmap and `docs/v1.1/v11-spec.md` for the full spec.

## Quick start

1. Read this file
2. Read `SCOPE.md` and `VERSIONING.md`
3. Open `docs/v1.1/README.md` for the v1.1 work plan
4. The first executable artifact is `docs/v1.1/v1-validity-prereg.md` — **fill in placeholders and commit before any model runs**
