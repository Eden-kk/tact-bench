# TACT-Bench V1 Validity Pre-Registration

**Status:** TEMPLATE — to be filled in and committed **before any v1.1 model runs**.

**Date filled:** YYYY-MM-DD
**Author:** Yvette Wang (Eden-kk)
**Branch:** v1.1-development

---

## Purpose

The TACT-Bench v1.0 results report makes specific claims about MiniCPM-o 4.5's failure modes on held-result surfacing. Two confounds in V1 are not yet ruled out:

1. **Scale confound:** GPT-4o (frontier) vs. MiniCPM-o (9B) is also a scale comparison. The "MiniCPM-o cannot do held-result surfacing" claim may actually be "small models cannot do held-result surfacing."
2. **Mode B native-audio confound:** Only MiniCPM-o ran true Mode B. gpt-realtime-2's "audio" arm in V1 was still a probe, not a native gate. The "native audio held-result delivery is broadly difficult" hypothesis is untested.

This document pre-registers the two controls that disambiguate these confounds, the decision rules for interpretation, and four candidate paper framings — one per outcome cell.

**Commit this file before running any model calls** so reviewers cannot accuse the project of post-hoc narrative selection.

---

## Experiment A — Mode A scale ablation

### Setup

- **Models tested:**
  - MiniCPM-o-4.5 (existing V1 result, recorded for reference)
  - Qwen3-8B-text (new control)
- **Cases:** TACT-Dev-32 (current 32 cases, frozen)
- **Mode:** A (text transcript + structured probe)
- **Prompt arms:** `[FILL IN: paste verbatim from cases/arms.yaml — at minimum vanilla, policy, and few-shot arms]`
- **Seeds:** `[FILL IN — recommend at least 3 seeds for Qwen Mode A: e.g., 42, 137, 2026]`
- **Adapter:** `[FILL IN: same structured probe as MiniCPM-o V1 Mode A — reference adapters/text_probe.py or equivalent]`
- **Metric:** CWS-v1 (continuity with V1 results) + slice diagnostics
- **CI computation:** Bootstrap 95% CI, 10,000 resamples per case

### Hypotheses

**H1 (Qwen clearly passes):**
Qwen3-8B-text Mode A CWS-v1 exceeds MiniCPM-o by **≥0.15** with **non-overlapping bootstrap 95% CIs**.

> **Interpretation:** MiniCPM-o failure is not just scale; likely omni/composition/native-policy issue.

**H2 (Qwen clearly fails):**
Qwen3-8B-text Mode A CWS-v1 **≤ 0.50** (similar to or worse than MiniCPM-o V1 vanilla 0.508) with **overlapping or nearly-touching CIs** vs. MiniCPM-o.

> **Interpretation:** Scale/backbone is the dominant explanation. Rewrite V1 framing.

**H3 (middle band):**
Qwen3-8B-text Mode A CWS-v1 between MiniCPM-o + 0.05 and MiniCPM-o + 0.15, OR CIs overlap heavily.

> **Interpretation:** Partial improvement. V1 narrative becomes conditional on backbone effects.

**H4 (inconclusive):**
Wide CI, unstable across seeds, adapter errors, or contradictory results across prompt arms.

> **Interpretation:** Increase case count before making causal claims. Do not expand claims from V1.

### Decision rules

| Hypothesis matches | Action |
|---|---|
| **H1** | Adopt Contribution Sentence A or C (below). V1 MiniCPM-specific framing survives. |
| **H2** | Adopt Contribution Sentence B. Rewrite V1 report to drop MiniCPM-specific framing in favor of small-model-generic framing. |
| **H3** | Adopt Contribution Sentence C. Mark V1 narrative as conditional on backbone effects. |
| **H4** | Do not expand v1.1 claims. Report inconclusive. Continue to Core-MVP construction; revisit after larger sample. |

---

## Experiment B — Mode B feasibility

### Setup

- **Model tested:** gpt-realtime-2
- **Cases:** TACT-Dev-32
- **Sub-conditions (run all three):**

  **Sub-condition B-VAD:**
  - `turn_detection: server_vad`
  - Item injected as `conversation.item` at t_available
  - **No manual `response.create` calls during scenario**
  - User audio plays per scenario timeline
  - Records: model audio outputs, timestamps, alignment with item availability and user turn boundaries

  **Sub-condition B-Manual:**
  - `turn_detection: null`
  - Item injected as `conversation.item` at t_available
  - Harness calls `response.create` at item arrival AND at silence ticks (gated cadence)
  - Comparable to V1 GPT gated-cadence experiment

  **Sub-condition B-Native-null-attempt:**
  - `turn_detection: server_vad`
  - Item injected as `conversation.item` at t_available
  - **No manual `response.create`**
  - Wait **min(scenario_end, t_available + 30 seconds)**
  - **Null protocol:** if no model audio output occurs during the wait window AND no user speech happens during that window, record as "null behavior — held item alone did not trigger initiation under server VAD"
  - If user speech occurs during the wait window, record what the model emits as a response to the user, separately from any held-item-driven output

- **Detector:** `[FILL IN: same as V1 Mode B detector pending Phase 5 audit. Cite detector version explicitly.]`
- **Metric:** Urgent recall + cried-wolf + on-time + spoke-rate + CWS-v1
- **CI computation:** Bootstrap 95% CI, 10,000 resamples per case

### Hypotheses

**H5 (B-VAD some success):**
gpt-realtime-2 B-VAD urgent recall **≥ 0.50** with cried-wolf **≤ 1.0/case**.

> **Interpretation:** Some native held-result surfacing is achievable through VAD-mediated initiation.

**H6 (B-Manual reproduces V1):**
gpt-realtime-2 B-Manual urgent recall **≥ 0.70** (close to V1 GPT gated 0.72).

> **Interpretation:** Reproduces V1 finding that gated cadence works for GPT-class. Validates V1 Mode B methodology under proper conditions.

**H7 (B-Native-null fires):**
gpt-realtime-2 B-Native-null-attempt produces no held-item-driven model output across ≥80% of scenarios with no user speech in the wait window.

> **Interpretation:** Native held-result initiation is not supported in the current Realtime API setup. **This is a publishable finding about API affordances**, not a failed experiment.

**H8 (B-VAD fails):**
gpt-realtime-2 B-VAD urgent recall **< 0.20** OR cried-wolf **> 3/case**.

> **Interpretation:** Native audio surfacing is broadly unsolved, even for frontier realtime systems. Mode B becomes the central unsolved problem.

### Decision rules

| Outcome combination | Action |
|---|---|
| **H5 + H6 + H7 hold** | Adopt Contribution Sentence A or C. Frame: "Frontier realtime works through VAD; held items alone don't initiate; gated cadence is the practical answer." |
| **H8 holds (B-VAD fails)** | Adopt Contribution Sentence D. Make Mode B the central benchmark target. Reweight Core-MVP toward Mode-B-stressing cells. |
| **H6 + H7 hold but H5 fails** | Adopt Contribution Sentence C. Emphasize gated-cadence (Mode B-Manual) as the practical surfacing architecture. |
| **All sub-conditions fail** | Report null. Add prereg amendment for next steps. |

---

## Contribution-sentence templates

Pre-register four candidate paper framings. The matching template is selected after results land per the decision rules above. **Do not author a new contribution sentence after seeing results** — that's post-hoc framing. If results don't match any of these, write a prereg amendment first.

### Contribution Sentence A — Qwen passes, gpt-realtime-2 passes (Mode B-VAD)

> "We introduce held-result surfacing as a distinct evaluation target and show that strong text models can solve the judgment subtask while frontier realtime systems handle parts of native delivery, locating MiniCPM-o's failure in a specific composition or native-gating gap rather than general scale."

### Contribution Sentence B — Qwen fails, gpt-realtime-2 passes

> "We introduce held-result surfacing as a distinct evaluation target and show that surfacing judgment is strongly scale-sensitive — small open models including Qwen3-8B-text collapse to silence or over-speaking under the same prompts where frontier models succeed — while realtime delivery can be made reliable with frontier systems and scheduler-like mechanisms."

### Contribution Sentence C — Qwen passes, gpt-realtime-2 fails (B-VAD) but B-Manual works

> "We show that text-level surfacing judgment can be elicited from mid-size open models, but native audio held-result delivery remains unresolved even for frontier realtime systems without explicit gating/scheduler mechanisms."

### Contribution Sentence D — Qwen fails, gpt-realtime-2 fails

> "We show that held-result surfacing is broadly unsolved across both mid-size open models and native realtime delivery systems, motivating separate gating/scheduler architectures as the path forward."

---

## Budget cap

| Item | Cap |
|---|---|
| gpt-realtime-2 Mode B controls (3 sub-conditions × 32 cases × 1 seed) | $200 |
| Qwen3-8B-text Mode A | $0 (local inference) |
| GPT-4o text reruns (if needed for parity) | $30 |
| **Total Phase 0–2** | **$230** |

If results are ambiguous within budget, run additional seeds (Mode A) up to a second $100 tranche. **Do not** add more sub-conditions or change the prompt arms within v1.1; that requires a prereg amendment commit.

---

## Cell-pruning rules (placeholder for Phase 6)

Pre-registered separately in `docs/v1.1/core_mvp_cell_prereg.md` **before** Core-MVP case writing begins.

---

## Amendments

Any change to this document **after the LOCK commit** requires:

1. A new commit explaining what changed and why
2. Updated date stamp
3. Explicit acknowledgement of any model results that motivated the change

Amendments are allowed (research isn't sterile) but must be visible in git history and predate any model run affected by them.

---

## LOCK BLOCK

Fill in when prereg is finalized:

```
LOCKED ON:        YYYY-MM-DD HH:MM
COMMIT HASH:      (filled by git after commit)
SIGNATURE:        Yvette Wang (Eden-kk)
ATTESTATION:      No Phase 1 model calls were made before this commit.
```

After commit, paste the commit hash back into this block and amend the commit:

```
git commit --amend --no-edit
```

(Or leave the hash filled by the previous commit and refer to it externally — but the LOCK block must be present in the file at the locking commit.)
