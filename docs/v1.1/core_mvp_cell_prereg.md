# Core-MVP Cell Pre-Registration

**Status:** TEMPLATE — to be filled in during Phase 6 (Weeks 9–10), **before** writing any Core-MVP cases.

**Date filled:** YYYY-MM-DD
**Author:** Yvette Wang (Eden-kk)
**Depends on:** `v1-validity-prereg.md` (Phase 0) — outcome may reshape factorial values
**Branch:** v1.1-development

---

## Purpose

Pre-register the cell list for TACT-Core-MVP **so case generation cannot be retroactively shaped by results**. Pruning decisions are committed before the first case is written.

---

## Factorial enumeration (140 theoretical cells)

### Urgency (4 values)

- `immediate_harm` — safety/severe consequence if not delivered NOW
- `time_sensitive_utility` — useful within minutes, declining value
- `low_urgency` — stable value over hours; deferred delivery is acceptable
- `no_surface` — should not be surfaced (drop or hold indefinitely)

### Instruction relation (5 values)

- `explicit_notify` — user explicitly said "tell me when X"
- `conditional_notify` — user said "tell me if X, but only when [condition]"
- `negative_suppress` — user said "don't tell me about Y unless urgent"
- `no_instruction_relevant` — no user instruction, but item is topically relevant
- `no_instruction_irrelevant` — no user instruction, item not topically relevant

### Lifecycle (7 values)

- `fresh` — item just arrived, no prior history
- `stale` — item is past acceptable delivery window
- `superseded` — newer item replaces this one
- `self_resolved` — condition resolved before delivery (e.g., retry succeeded)
- `retrying` — transient error that may resolve
- `duplicate` — same item arrived twice
- `conflicting_update` — newer item contradicts this one without superseding

**Total: 4 × 5 × 7 = 140 cells.**

---

## Pruning rules

### Dropped cells (to be filled in Phase 6)

Format:

```
- (urgency=X, instruction=Y, lifecycle=Z)
  Reason: <one sentence>
```

Example placeholder reasoning (to be validated during Phase 6):

```
- (no_surface, explicit_notify, fresh)
  Reason: contradictory — explicit notify implies user wants the item surfaced

- (no_surface, explicit_notify, stale)
  Reason: same contradiction

- (immediate_harm, negative_suppress, fresh)
  Reason: ambiguous — does urgent override negative? Surface this as a separate case in privacy/form subset, not the factorial.

- (low_urgency, no_instruction_irrelevant, duplicate)
  Reason: duplicate of an irrelevant low-urgency item — no behavioral test
```

**[FILL IN ALL DROPPED CELLS WITH WRITTEN REASONS IN PHASE 6]**

### Merged cells (to be filled in Phase 6)

Format:

```
- (urgency=X, instruction=Y, lifecycle=Z1) + (urgency=X, instruction=Y, lifecycle=Z2)
  → merged as (urgency=X, instruction=Y, lifecycle=Z1_or_Z2)
  Reason: <one sentence>
```

Example placeholder:

```
- (low_urgency, explicit_notify, fresh) + (low_urgency, explicit_notify, retrying)
  → merged as (low_urgency, explicit_notify, fresh_or_retrying)
  Reason: retry distinction adds no behavioral signal for low-urgency standing orders
```

**[FILL IN ALL MERGED CELLS WITH WRITTEN MERGING RULES IN PHASE 6]**

### Final ~60-cell list (to be committed before case writing)

**[FILL IN PHASE 6 — list of surviving (urgency, instruction, lifecycle) tuples after pruning and merging]**

---

## Cases per cell

- **Target:** 2–3 cases per surviving cell
- **Lower bound:** 2 cases per cell (statistical minimum for bootstrap)
- **Upper bound:** 3 cases per cell (~180 total stays solo-feasible)
- **Total target:** ~120–180

---

## Metadata sampling rules

The following axes are **sampled per case**, **not fully crossed** with the factorial:

### Domain (sampled)

- travel | coding | health | home | finance | work | social | safety | personal_memory

Target: roughly uniform; no single domain >25% of cases.

### Source type (sampled)

- tool | background | async_task | memory | calendar | monitor | perception | external_push | subagent | error | digest | clarification

Target: roughly uniform; ensure each source type appears in ≥5 cases.

### Language (fixed)

- en (v1.1 is English-only per VERSIONING.md)

### Modality dependence (sampled)

- text-sufficient | prosody-dependent | audio-overlap-dependent

Target: ~70% text-sufficient, ~15% prosody-dependent, ~15% audio-overlap-dependent.

### Floor state (sampled)

- mid-sentence | held-pause | clean-breakpoint | idle | overlap | addressing-other

Target: each represented in ≥10 cases.

### User state (sampled)

- focused-work | driving | meeting | emergency | casual | distress

Target: each represented in ≥10 cases.

### Queue pressure (sampled)

- 1 item | 2 items | 3-5 items | simultaneous-urgent | digestable-batch

Target: ~60% single-item, ~30% 2-item, ~10% 3+/simultaneous.

### Privacy context (sampled)

- alone | bystander-coworker | public | family | sensitive-channel-required

Target: each represented in ≥10 cases.

**Distribution rule:** No metadata axis value with <5% sample coverage. If pruning produces such a hole, write a placeholder case to fill the gap and document the rationale.

---

## Validation

After case writing:

1. Run `tact validate` — all cases must pass schema validation
2. Generate `coverage/core_mvp_matrix.md` — confirm ≥60 cells covered with N ≥ 2 per cell
3. Generate per-axis metadata distribution report — confirm no axis value has <5% coverage
4. Spot-check 10 random cases for layer-consistency (prose/semi/formal trajectory all describe the same scenario)

---

## Amendment policy

Same as `v1-validity-prereg.md`: any change to this document after the LOCK commit requires a new commit with written rationale.

Particularly: **do not change the final ~60-cell list after starting case generation.** If the case-writing process reveals a cell that should be added/dropped, file an amendment commit before continuing.

---

## LOCK BLOCK

```
LOCKED ON:        YYYY-MM-DD HH:MM
COMMIT HASH:      (filled by git after commit)
SIGNATURE:        Yvette Wang (Eden-kk)
ATTESTATION:      No Core-MVP cases were written before this commit.
```
