# TACT-Bench v1.1 Design Iteration Summary

This document captures **why** the v1.1 scope is what it is. It serves as receipts for the trade-offs, defending against future "why didn't you do X?" reviewer questions and stopping the next session from relitigating settled design decisions.

---

## Timeline

- **2026-05-22:** TACT-Bench conceived; design docs (`tact-bench-design.md`), idea+analysis note, pilot protocol written; Dev-32 cases authored across three layers
- **2026-05-24:** V1 results computed (Mode A and Mode B), reported in `docs/tact-bench-held-result-report.md`
- **2026-05-25:** Two validity gaps identified in study vault note `tact-bench-v1-results-and-validity-gaps.md`:
  - Mode B has no control (only MiniCPM ran true Mode B)
  - Scale confound (frontier vs. 9B is not apples-to-apples)
- **2026-05-27:** Four-round design iteration with GPT and Claude
- **2026-05-27:** v1.1 plan converged and committed to `v1.1-development` branch

---

## Iteration decisions

### Round 1 — Expansive proposal

Original GPT proposal: 300–500 case Core, 6-lane model matrix, 12-dimensional coverage matrix, fully averaged headline score across Mode A + Mode B.

### Round 2 — Reality check

**Claude pushback:**

- Unaffordable for solo execution (thousands of model calls, hundreds of annotation tasks)
- Skips the two known validity gaps from `tact-bench-v1-results-and-validity-gaps.md`
- Case-count targets unjustified
- Coverage matrix combinatorially intractable
- Cost matrix asserted not derived
- Citation hygiene flag (later retracted — citations turned out to be real)

**Decisions:**

- Run validity controls **first**, before any scaling
- Reduce target to 120–180 Core-MVP
- Replace 12-D matrix with 3 factorial axes + sampled metadata
- Keep V1 cost matrix as continuity view, add v1.1 as sensitivity

### Round 3 — Sharpening

Round 2 plan still had:

- 4 modes confusingly co-equal
- Mode A as ranked leaderboard despite saturation
- Hidden split smaller than Core (statistically incoherent)
- Vague Mode B "true native" without operational definition
- 32-case-mutation training for learned gate (overfit risk)
- No pre-registration

**Claude pushback:**

- Mode A is saturating for frontier models; per-mode leaderboards instead of averaged
- Tripwire instead of underpowered hidden split
- Three Mode B sub-conditions with exact API settings
- Learned gate → v1.2 with separate training corpus
- Pre-registration mandatory

**Decisions:** All adopted.

### Round 4 — Hardening

Round 3 plan still had sharp edges:

- Threshold rules were point estimates, not CI-based
- "Null behavior" lacked a measurement protocol
- Week 1 was too tight
- Mode A still listed as "diagnostic leaderboard" (still implies ranking)
- Cell pruning was not pre-registered
- No coverage % in model cards
- No budget cap
- No contribution-sentence templates

**Claude pushback:** All of the above need fixing.

**Decisions:** All adopted.

- CI-based hypotheses with middle-band rule (H1/H2/H3/H4)
- 30-second null-attempt protocol for B-Native
- 10–12 week timeline with explicit phase exit criteria
- Mode A is a **gate** (pass/fail), not a leaderboard
- Cell pruning pre-registered before case writing
- Coverage % mandatory in every model card
- $230 cap on validity controls
- Four contribution-sentence templates pre-committed

---

## What was deliberately rejected

### From GPT's first plan

- 300–500 Core cases (→ 120–180)
- 6 model lanes in v1.1 (→ ~4 in validity controls; Core-MVP can add later)
- 12-dimensional coverage matrix (→ 3 factorial axes + sampled metadata)
- Averaged headline score across modes (→ per-mode reporting)
- Real-session injection in v1.1 (→ v2.0 with consent process)
- Cross-lingual, personalization, adaptive scoring in v1.1 (→ v2.0)
- New cost matrix replacing V1 (→ V1 retained as continuity, new as sensitivity)

### From Claude's first response

- Citation hallucination concern (turned out IDs were real — retracted in round 3)

### From self

- Treating Dev-32 as the benchmark (→ recharacterized as developer corpus)
- Calling the expanded suite "TACT-Bench v2" (→ v1.1 with explicit v1.2/v2.0 staging)

---

## Why the scope is small

Solo researcher constraint:

- ~40–70 hours over 10–12 weeks of focused work
- ~$100–350 API budget
- One person doing schema design, case writing, scorer engineering, detector audit, model runs, paper drafting

A 500-case multi-lane benchmark would require either external funding or collaboration. The v1.1 spec is sized to ship.

## Why a learned gate isn't in v1.1

Training a gate on Dev-32 with mutations would overfit. The right approach (separate 500–1000 trajectory training corpus with no scenario overlap with Core-MVP) is multi-week work in its own right. v1.2 isolates it as a method paper, which is also a stronger publication structure than bundling.

## Why pre-registration matters specifically here

The V1 narrative (MiniCPM-o specifically fails native audio surfacing) may flip pending the two controls. Without pre-registered decision rules, the temptation to retrofit the paper framing post-hoc is real. Pre-registration costs ~5 hours of writing and eliminates one major reviewer objection.

## Why per-mode leaderboards instead of averaged scores

Mode A is approaching saturation for frontier text models (V1 GPT-4o prompted at 0.816); a 32–180 case benchmark lacks the statistical power to rank within the 0.8–0.95 band reliably. Averaging Mode A and Mode B would hide the action (which is in Mode B) behind a near-saturated Mode A number.

Text-only and audio-native systems also cannot be fairly ranked on the same axis — they have fundamentally different output channels.

## Why Mode B has three sub-conditions

The Realtime API supports four distinct configurations (server VAD, semantic VAD, VAD off + manual response.create, VAD off + nothing). Collapsing these into one "Mode B" number obscures the central question — whether the model decides when to speak, or the API does, or the harness does. Three labeled sub-conditions force honesty about which mechanism is in play.

## Why a 30-second null-attempt protocol

A "null behavior" finding (the model never initiates from a held item alone) needs a measurement protocol. Without one, "no output" is ambiguous (waited 5 seconds? 60? until end of scenario?). 30 seconds gives the model a reasonable initiation window without leaving the test running forever; if the model doesn't fire within 30 seconds, the practical answer is "this mechanism is not how surfacing happens."

## Why Tripwire instead of Hidden ≥ Core

A hidden split needs to be at least as large as the public Core to do anti-overfit work in a meaningful way (see HELM, GAIA). For v1.1 solo execution, building a 200-case hidden split on top of a 180-case Core doubles the construction cost. Tripwire (50–80 adversarial cases reported in model cards, not as leaderboard) is honest about the scale constraint while still doing anti-overfit work on the most overfit-prone failure modes.

---

## What gets reopened if results demand it

These are **pre-committed reactions**, not narrative drift:

- If H8 fires (gpt-realtime-2 B-VAD also fails): Mode B becomes the central benchmark target; Core-MVP weights toward Mode-B-stressing cells
- If H2 fires (Qwen3-8B-text also collapses to silence): V1 report's MiniCPM-specific framing is dropped; v1.1 paper framing pivots to "small models fail at this"
- If H7 fires (B-Native-null produces no output): This is published as a finding about API affordances, not buried as a failed experiment
- If validity controls produce H4 (inconclusive): v1.1 expands case count for the specific failing slice before making causal claims, rather than rushing to publication

---

## Sources

This iteration summary distills four rounds of design discussion. The full conversation is not preserved here intentionally — distilled receipts are more useful for future sessions than the raw back-and-forth.

Original V1 sources in the study vault (Eden-kk/llm-wiki):

- `multi_modality_ai_assistant/synthesis/tact-bench-design.md`
- `multi_modality_ai_assistant/synthesis/tact-bench-idea-and-analysis.md`
- `multi_modality_ai_assistant/thinking/tact-bench-v1-results-and-validity-gaps.md`
- `multi_modality_ai_assistant/thinking/tact-bench-harness-and-adapters.md`
- `multi_modality_ai_assistant/thinking/tact-bench-pilot-protocol.md`

V1 artifacts in this repo:

- `docs/tact-bench-design.md`
- `docs/tact-bench-held-result-report.md`
- `cases/*` (Dev-32)
