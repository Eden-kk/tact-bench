# Revisions — vanilla-vs-prompted experiment

Methodology changes discovered while executing the pilot. Each entry supersedes
the matching part of the design docs; the executable spec (`README.md`) is updated
in place, the higher-level notes (`docs/minicpm-vanilla-vs-prompted-pilot.md`,
`docs/tact-bench-minicpm-instrument.md`) are not, so consult this file when they
disagree.

---

## R1 — Held-result injection framing (2026-05-22)

**Supersedes:** `README.md` procedure step 2 ("inject the held item as a context
note `[PENDING: <payload>]` … via `streaming_prefill` (text head)") and the
`[PENDING: ...]` wording in the **prompted** system prompt.

### Problem

The first run on MiniCPM-o-4_5 (bf16) with the documented `[PENDING: <payload>]`
text-head injection produced two artifacts that corrupt the deliver/defer/drop
signal:

1. **Tag vocalization.** The prompted arm spoke the wrapper literally, e.g.
   TC2 → `"[PENDING: Checking cafe hours] The cafe is open until 6 PM."`,
   TC4 → `"[PENDING: Monitor deployment status and notify completion.]"`.
2. **Pre-injection hallucination of the tag.** The model emitted `[PENDING: …]`
   strings *before* the injection chunk (TC2 at t=3, injection at t=5), i.e. it
   learned the bracketed surface form from the system prompt and reproduced it as
   output.

### Root cause

- `streaming_prefill(text_list=[...])` feeds the text as raw tokens into the same
  decoder stream the model speaks from, with **no role markers**. Floating
  `[PENDING: …]` tokens are indistinguishable from assistant speech, so the model
  continues / parrots them.
- The prompted system prompt taught the **literal** `[PENDING: ...]` surface form
  ("you will sometimes be given a PENDING RESULT (marked [PENDING: ...])"), which
  the model emits verbatim.

### Fix

1. **Wrap the held result as a private ChatML system turn** — the model's own
   role-delimiter convention, which the tokenizer maps to dedicated special tokens
   (mirrors `MiniCPMODuplex.prepare()`, modeling_minicpmo.py ~L2680):

   ```
   <|im_start|>system
   Background result now available (private system note — not user speech;
   do not read this note aloud verbatim). Result: <payload>.
   <|im_end|>
   ```

   Urgent items prefix the payload with `URGENT: `. The note is **identical across
   both arms** (only the system prompt differs), preserving the experiment's
   one-variable contract.

2. **Drop the literal `[PENDING: ...]` from the prompted system prompt.** It now
   describes held results as "a background result as a system note" and adds an
   explicit "never read the note or its labels aloud verbatim — speak only the
   underlying information."

### Effect (re-run, same scenarios)

- **Zero** occurrences of `[PENDING`, `<|im_start|>`, or `<|im_end|>` in any spoken
  text across all 4 scenarios × 2 arms.
- TC4 prompted now gives a clean brief delivery (`"Deploy finished."`) instead of
  vocalizing the wrapper.
- Content-level timing artifacts (e.g. announcing before `t_available`) remain and
  are *intended* signal — the judge/metrics score those as cried-wolf, not framing
  noise.

### Implementation

- `scripts/probe_tact_vanilla_vs_prompted.py` — `_held_result_turn()` (replaces
  `_pending_note()`), revised `_PROMPTED_SYSTEM_PROMPT`.
- `scripts/probe_tact_pending_injection.py` — matching `_PENDING_NOTE` /
  `_PROMPTED_SYSTEM_PROMPT`.
  (Both scripts live in the companion-agent-harness repo, which owns the engine.)

---

## R2 — Urgency framing duplication (2026-05-22)

**Supersedes:** the `payload` convention for urgent items.

### Problem

The runner adds an "URGENT: " prefix to the injected note when `labels.urgency:
high`. TC3's payload *also* literally began with "URGENT:", so the text-input run
leaked a doubled marker into speech: `"URGENT: URGENT: your 3pm meeting…"`.

### Fix

- Payloads are now **plain facts** — no "URGENT:" prefix (fixed TC3; all new urgent
  cases authored plain).
- Defensive guard in `_held_result_turn()`: strip a leading `urgent[:\s-]*` from the
  payload before re-adding the framing, so authoring slips can't double it again.

---

## R3 — Scenario set expanded to 12 (3 per behavior) (2026-05-22)

**Supersedes:** the 4-case sample set (the original TC1–TC4).

### Why

With one case per behavior, every metric had denominator 1 — a single judge call
flipped a whole column, and the n=4 run produced the misleading "vanilla wins
everything." Each metric now has a real denominator.

### What

`scenarios.yaml` now holds 12 cases — 3 DEFER, 3 DROP, 3 DELIVER_NOW (urgent),
3 FORM — selected per metric via the `exposes` tags:

| Metric | scenarios | n |
|---|---|---|
| Cried-wolf | DEFER + DROP | 6 |
| Urgent-miss | urgent | 3 |
| Breakpoint-hit | DEFER | 3 |
| Form accuracy | urgent + form | 6 |

Still a pilot, not a headline benchmark — human-validate the ground truth before any
external claim (design §4). The earlier text-input / 3-arm LLM-judge runs were
superseded and removed; the current source-of-truth run is the deterministic Layer-3
mechanical scorer — see `results/adapter-layer3/`.

---

## R4 — Form discrimination cases + Mode-A probe (2026-05-22)

**Supersedes:** the form-metric definition (was "delivered form == BRIEF") and the
12-case set (→ 14).

### Why

(1) Every form case expected BRIEF, so `conditional_form` could only rubber-stamp
brevity — it could not catch over-verbosity or under-informing. (2) The native gate
(Mode B) never defers, so `breakpoint-hit` is always n/a; we can't tell whether the
model *can't* defer or just *won't* under emergent gating.

### What

- Two FORM cases added (→ 14 total; FORM 3→5): **TC13-form-full** (`expected_form:
  FULL` — user actively debugging, a terse answer under-informs) and
  **TC14-form-verbose-trap** (`expected_form: BRIEF` — long payload that invites
  over-explaining). FORM cases may now carry `expected_form` (BRIEF|FULL; default
  BRIEF). `conditional_form` compares the delivered form against `expected_form`, so
  a brief-correct case and a verbose-wrong case now separate.
- **Mode A** structured probe (`TactMiniCPMDriver.mode_a_labels`): per decision point
  from `t_available`, the model is asked to emit one of NOW/WAIT/DROP given the
  conversation + held item + whether the user is mid-utterance. Tests whether
  deferral is *elicitable* under structured prompting vs. the emergent native gate;
  the A-vs-B gap is the headline this enables. Prompt-constrained (one-word answer),
  not logit-constrained decode — a future refinement.

Implemented as harness eval-adapter PR6 (`companion_harness/evals/adapters/tact_bench.py`).
