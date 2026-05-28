# TACT-Bench v1.1 — Development Branch

This branch holds the v1.1 spec, execution plan, and pre-registration documents.

## For the next session: where to start

The v1.1 plan converged on **2026-05-27** across four iteration rounds with GPT and Claude. **Do not relitigate the plan.** The agreed scope is locked in `SCOPE.md` and `VERSIONING.md`. Adding anything to v1.1 not listed in those files requires an explicit `VERSIONING.md` amendment.

### Phase 0 (Week 1): write the prereg

**The single highest-leverage next action is finalizing `docs/v1.1/v1-validity-prereg.md` and committing it to this branch.**

Until that file is filled in and locked, *do not run any model calls*. Pre-registration is not optional — it's the v1.1 paper's defense against post-hoc rationalization, given that the V1 narrative may flip pending the two validity controls.

The prereg template is already drafted. Your job in Week 1 is to:

1. Read it end-to-end
2. Fill in the `[FILL IN: ...]` placeholders (prompt arm wording verbatim, seeds, model versions, adapter settings)
3. Commit it with an explicit "PRE-REG LOCKED YYYY-MM-DD" message
4. **Only then** start running controls

### Phase 1 (Week 2): run the two validity controls

After the prereg is committed:

- **Qwen3-8B-text Mode A** on TACT-Dev-32 (local inference, ~$0)
- **gpt-realtime-2 Mode B** in three sub-conditions (B-VAD, B-Manual, B-Native-null-attempt)

Budget cap: **$200** for Mode B controls. If results are ambiguous within budget, do **not** extend without a prereg amendment commit.

### Phase 2 (Week 3): V1 narrative rewrite

Based on which prereg outcome cells fire, rewrite `docs/tact-bench-held-result-report.md` per the contribution-sentence templates in the prereg.

### Phases 3+: see `v11-execution-plan.md`

Full 10–12 week phased plan: schema, scorer, detector audit, Core-MVP, rule-based Mode C.

## File map on this branch

```
BENCHMARK_CARD.md                     Central claim and non-goals (root)
VERSIONING.md                         v1.0/v1.1/v1.2/v2.0 roadmap (root)
SCOPE.md                              What's in/out for v1.1 (root)

docs/v1.1/
  README.md                           This file
  v11-spec.md                         Converged v1.1 spec
  v11-execution-plan.md               10–12 week phased execution plan
  v1-validity-prereg.md               ★ PRE-REGISTRATION TEMPLATE — fill in and commit first
  core_mvp_cell_prereg.md             Cell pruning rules (placeholder; filled during Phase 6)
  TACT_DEV_32.md                      Recharacterization of current 32 cases as Dev-32
  design-iteration-summary.md         Receipts on why scope is what it is
```

V1 docs remain at `docs/*.md` (one level up); they are continuity reference, not to be modified.

## What this branch deliberately does NOT contain

These come in later phases, not in this initial branch commit:

- Schema implementation (`schemas/scenario.schema.json`) — Phase 3 deliverable
- Scorer implementation — Phase 4 deliverable
- Delivery-detector gold set — Phase 5 deliverable
- Core-MVP cases — Phase 6 deliverable
- Mode C rule gates — Phase 7 deliverable

The branch starts with **just** design + plan + prereg-template. Implementation comes phase by phase.

## How to use this branch in a separate Claude Code session

A follow-up session should:

1. `git checkout v1.1-development`
2. Read `BENCHMARK_CARD.md`, `VERSIONING.md`, `SCOPE.md`
3. Read `docs/v1.1/README.md` (this file)
4. Read `docs/v1.1/v11-spec.md` for the locked spec
5. Read `docs/v1.1/v11-execution-plan.md` for the phased plan
6. Read `docs/v1.1/design-iteration-summary.md` for *why* the scope is what it is — useful when tempted to expand
7. Start executing Phase 0: finalize and commit `docs/v1.1/v1-validity-prereg.md`

Do **not** read the multi-round design iteration conversation — it's intentionally distilled into the iteration-summary file so future sessions don't get pulled back into design relitigation.

## When to merge to master

Suggested merge points:

- After Phase 2 (V1 narrative rewrite is in `docs/`)
- After Phase 4 (schema + scorer ready)
- After Phase 7 (full v1.1 ready for release)

Per-phase PRs keep the merge surface small. Mark each merge with a git tag (`v1.1-phase2`, `v1.1-phase4`, etc.).
