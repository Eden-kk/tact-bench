# TACT-Bench v1.1 Execution Plan

10–12 week phased plan for solo execution.

## Phase ordering rule

**Each phase has an explicit exit criterion. Do not begin the next phase until the current one's exit criterion is met.** The point of phasing is to prevent simultaneous half-finished workstreams.

---

## Phase 0 — Pre-registration (Week 1)

**Deliverable:** `docs/v1.1/v1-validity-prereg.md` (filled in, committed, dated, locked).

**Tasks:**

1. Fill in the `[FILL IN: ...]` placeholder sections in the prereg template:
   - Prompt arms verbatim from `cases/arms.yaml`
   - Seeds (recommend ≥3 for Mode A control)
   - Model versions (`qwen3-8b-text-<exact-version>`, `gpt-realtime-2-<date>`)
   - Adapter settings (same structured probe as MiniCPM-o V1 Mode A)
   - Detector configuration (same as V1 Mode B detector pending Phase 5 audit)
2. Lock the budget cap section
3. Commit with explicit message: `Pre-registration LOCKED YYYY-MM-DD`
4. Do **not** run any model calls before this commit

**Exit criterion:** Prereg file exists in git with non-placeholder content; no model results referenced; commit message contains the LOCKED tag.

---

## Phase 1 — Validity controls (Week 2)

**Deliverable:** Raw result data files for the two controls under `experiments/v1.1-validity/`.

**Tasks:**

1. **Qwen3-8B-text Mode A** on TACT-Dev-32:
   - Local inference setup (vLLM or transformers)
   - Run with locked prompt arms × locked seeds
   - Compute CWS-v1 and slice diagnostics with bootstrap 95% CIs

2. **gpt-realtime-2 Mode B** in three sub-conditions:
   - **B-VAD:** `turn_detection: server_vad`; item injected as `conversation.item` at t_available; **no manual `response.create`** during scenario
   - **B-Manual:** `turn_detection: null`; harness calls `response.create` at item arrival AND at silence ticks (gated cadence)
   - **B-Native-null-attempt:** `turn_detection: server_vad`; item injected; **no manual `response.create`**; wait min(scenario_end, t_available + 30s); record null behavior protocol per prereg

3. Store raw outputs + timestamps + trace logs for every scenario

**Exit criterion:** All three Mode B sub-conditions complete OR explicit "could not be realized" note with cited API constraint; Qwen3-8B-text Mode A complete with bootstrap CIs computed; budget used ≤ cap.

---

## Phase 2 — V1 narrative rewrite (Week 3)

**Deliverable:** `docs/v1-validity-addendum.md` + targeted edits to `docs/tact-bench-held-result-report.md`.

**Tasks:**

1. Apply prereg decision rules to control results (which hypothesis cell fires?)
2. Select the matching contribution-sentence template from the prereg
3. Rewrite V1 report sections that the prereg outcome invalidates or qualifies
4. Mark superseded V1 claims explicitly (don't silently rewrite history)
5. Update `BENCHMARK_CARD.md` central-claim section if needed

**Exit criterion:** Addendum and report-rewrite committed; paper framing for v1.1 is decided; no V1 claim contradicts the validity-control results without an explicit "previously claimed X; controls show Y" note.

---

## Phase 3 — Canonical schema + compiler (Weeks 4–5)

**Deliverable:**

```
schemas/scenario.schema.json
schemas/result.schema.json
tact validate
tact compile
tact coverage
```

**Tasks:**

1. Define canonical scenario schema (one YAML file per scenario as the source of truth)
2. Convert all TACT-Dev-32 cases to canonical schema
3. Implement `tact compile` regenerating:
   - Layer 1 prose (markdown)
   - Layer 2 semi-structured (YAML)
   - Layer 3 formal trajectories (YAML)
4. Implement validation rules:
   - Unique item IDs per scenario
   - All items have terminal gold state
   - No impossible stale/supersede timing
   - All NOW actions specify form
   - Privacy cases restrict `allowed_forms`
   - Multi-item scenarios specify priority
   - All generated layers round-trip from canonical schema
5. Implement coverage dashboard reading from a single corpus directory

**Exit criterion:** `tact compile` regenerates the existing Dev-32 layers byte-identical (or with explicitly documented diffs); `tact validate` passes on Dev-32; coverage dashboard renders for Dev-32.

---

## Phase 4 — Scorer hardening (Weeks 6–7)

**Deliverable:**

```
tact score [--metric cws-v1 | cws-v1.1]
tact score --slices
tact score --bootstrap
tests/test_scorer_*.py
```

**Tasks:**

1. Implement CWS-v1 (continuity with v1.0)
2. Implement CWS-v1.1 sensitivity view
3. Run small cost-weight calibration study: ~30 pairwise outcome comparisons with 5–10 reviewers, fit relative weights
4. Implement all diagnostic slices (urgent recall, DROP false-alarm, WAIT-to-breakpoint, stale/supersession, form, arbitration, item-attribution, latency)
5. Add bootstrap 95% CIs (10K resamples default)
6. Implement scorer perturbation tests (see v11-spec.md scorer section, items 1–8)
7. Implement trivial baselines (always-NOW, always-silent, always-WAIT-to-breakpoint, urgency-keyword heuristic, source-prior heuristic)
8. CI tests where oracle gets 1.0 and trivial baselines match expected pre-computed values

**Exit criterion:** All scorer tests pass; bootstrap CIs computed for Dev-32 V1 results match the v1 report within rounding; CWS-v1 vs CWS-v1.1 ranking comparison done for Dev-32 and documented.

---

## Phase 5 — Delivery-detector audit (Week 8)

**Deliverable:** `eval/delivery_detector_gold_100.jsonl` + `reports/delivery_detector_audit.md`.

**Tasks:**

1. Build 100-example gold set (40 normal + 60 adversarial per categories in v11-spec.md)
2. Score current detector variants on gold set:
   - Content-word F1 + numeric guard
   - Embedding cosine + numeric guard
   - Combined detector
   - (Optionally) LLM-judge for comparison
3. Report precision/recall/F1 per category
4. Select detector or ensemble for v1.1 Mode B scoring
5. Document known failure modes in model-card guidance

**Exit criterion:** Detector audit report committed. From this point on, **Mode B headline numbers in any v1.1 report must cite detector precision/recall/F1 from this audit.** No exceptions.

---

## Phase 6 — Core-MVP case generation (Weeks 9–10)

**Deliverable:**

```
docs/v1.1/core_mvp_cell_prereg.md (filled in)
cases/core_mvp/
coverage/core_mvp_matrix.md
```

**Tasks:**

1. Enumerate 4 × 5 × 7 = 140 theoretical cells (Urgency × Instruction relation × Lifecycle)
2. Apply pre-registered pruning rules in `core_mvp_cell_prereg.md`:
   - Drop nonsensical cells with written reasons
   - Merge near-duplicate cells with written merging rules
3. **Commit final ~60-cell list before writing any cases**
4. Write 2–3 cases per surviving cell, totaling ~120–180
5. Sample metadata axes (domain, source, modality dep, floor, user state, queue, privacy) per v11-spec.md
6. Run `tact validate` on every new case
7. Generate coverage report

**Exit criterion:** All Core-MVP cases pass schema validation; coverage report shows ≥60 covered cells with N ≥ 2 per cell; per-cell variance reported; metadata axis distribution is roughly uniform per v11-spec.md target.

---

## Phase 7 — Rule-based Mode C (Weeks 11–12)

**Deliverable:**

```
adapters/rule_gates/
reports/mode_c_rule_gate.md
```

**Tasks:**

1. Implement seven required rule-based gates (see v11-spec.md):
   - always-silent
   - always-speak
   - wait-for-breakpoint
   - urgency-keyword
   - source-priority
   - privacy-aware
   - oracle-floor
2. Run each gate × frozen foreground model on TACT-Core-MVP
3. Compare against foreground-only every-tick and foreground-only gated-cadence baselines
4. Report differential effects per model class (GPT-class vs. open mid-size like Qwen3-8B-text)
5. Pre-plan two paper narratives:
   - Uniform improvement → "scheduler gates are universally helpful"
   - Differential effects → "scheduler gates help GPT-class but not [X]; [Y] is the mechanism"
6. Whichever narrative the data supports gets written into the v1.1 paper

**Exit criterion:** Mode C report committed; rule-based gates demonstrably change scores; differential effects (if any) documented; oracle-floor gate provides the upper-bound benchmark.

---

## After v1.1

- **v1.2 (planned):** Learned scheduler/gate with separate training corpus (500–1000 trajectories with zero scenario overlap with Core-MVP); method paper.
- **v2.0 (deferred):** Real-session injection, multilingual, video-native, personalization.

See `VERSIONING.md` for staging discipline.

## Slippage rules

If any phase exceeds its budget (time or money) by **>50%**:

1. **Stop and assess.** Do not silently extend.
2. Either re-scope the phase (with a commit explaining the change) OR pause v1.1 to decide whether the overrun indicates a deeper problem
3. Slippage commits are normal — the project benefits from explicit acknowledgement, not hidden expansion

## What this plan deliberately does NOT include

- Learned gate training (Phase 7 is rule-based only; learned is v1.2)
- Real-session collection (v2.0)
- Multi-model evaluation beyond GPT-4o, gpt-realtime-2, Qwen3-8B-text, MiniCPM-o (additional models can ride this plan post-release as new model cards)
- Paper writing (separate workstream after Phase 7)

## Realistic timeline check

Phase 0: 1 week
Phase 1: 1 week (≤ $200 API spend)
Phase 2: 1 week
Phase 3: 2 weeks
Phase 4: 2 weeks
Phase 5: 1 week
Phase 6: 2 weeks
Phase 7: 2 weeks

**Total: 12 weeks** end-to-end with no slippage. Plan for 10–14 weeks calendar time given that real life happens.
