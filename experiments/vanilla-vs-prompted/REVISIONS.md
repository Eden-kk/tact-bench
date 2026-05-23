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
