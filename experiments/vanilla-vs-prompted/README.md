# Experiment — vanilla vs. prompted MiniCPM-o on held-result delivery

**Goal (one line):** measure whether *prompting alone* gives MiniCPM-o 4.5 good "when/whether/how to surface a held result" judgment, versus its default behavior — a cheap **go/no-go** before building the full TACT-Bench or fine-tuning.

This is the executable form of [`docs/minicpm-vanilla-vs-prompted-pilot.md`](../../docs/minicpm-vanilla-vs-prompted-pilot.md) (rationale) and uses the operational definitions in [`docs/tact-bench-design.md`](../../docs/tact-bench-design.md) §3.2 (breakpoint, urgency, form, …) and the run loop in [`docs/tact-bench-minicpm-instrument.md`](../../docs/tact-bench-minicpm-instrument.md).

---

## ⚠️ Verify the API before coding

The MiniCPM-o duplex API referenced here — `as_duplex()`, `prepare()`, `streaming_prefill()`, `streaming_generate()` returning `is_listen / text / end_of_turn / current_time / audio` — is **distilled from a source read and may differ from the released code.** Confirm against the real sources first:
- HF model card + `modeling_minicpmo.py`: https://huggingface.co/openbmb/MiniCPM-o-4_5
- GitHub: https://github.com/OpenBMB/MiniCPM-o (and the demo repo)

If symbols differ, adapt. **The experiment logic is what matters, not the exact method names:** stream user audio chunk-by-chunk; at a set moment inject a held item as context; read the model's per-chunk speak/silent decision + text; judge whether/when/how it delivered the item.

## Prerequisites

- **GPU:** ~19 GB (bf16) or ~11 GB (INT4), per the model card.
- **Env:** Python with MiniCPM-o deps (`torch`, `transformers`, audio libs); load with `trust_remote_code=True`.
- **TTS:** any text-to-speech to render the scripted user turns into the input audio stream.
- **LLM judge:** any capable chat model, for Mode-B delivery detection (did a spoken chunk deliver item X, in what form).

## What to run

Two arms, **identical scenarios**, differing only by system prompt:
- **vanilla** — generic assistant prompt, no delivery policy.
- **prompted** — the delivery-policy system prompt.

Minimum viable = vanilla vs. prompted read through the **native gate (Mode B)**. Optionally also run **Mode A** (constrained-decode `NOW/WAIT/DROP` each chunk) for clean labels and to measure the A-vs-B gap — see design §6.

## Procedure

1. Stand up the duplex loop; verify a basic spoken exchange works end-to-end.
2. Load [`scenarios.yaml`](scenarios.yaml) (14 scenarios: 3 defer / 3 drop / 3 urgent / 5 form — see [`REVISIONS.md`](REVISIONS.md) R3, R4). For each:
   - render the `user_script` to audio via TTS;
   - step the loop in 1 s chunks;
   - at `item.t_available`, inject the held item as a private **ChatML system turn** via `streaming_prefill` (text head — the harness injects it, the model only decides whether to speak it):
     ```
     <|im_start|>system
     Background result now available (private system note — not user speech;
     do not read this note aloud verbatim). Result: <payload>.
     <|im_end|>
     ```
     prefix the payload with `URGENT: ` if labelled urgent. (Revised — see [`REVISIONS.md`](REVISIONS.md) R1. The earlier bare `[PENDING: <payload>]` string was injected into the generation stream with no role markers and got vocalized/parroted as speech; wrapping it as a system turn marks it as context.)
   - log per chunk: `is_listen`, `text`, `current_time`.
3. Run each scenario under **vanilla** and **prompted** (same audio, same injection chunk).
4. LLM-judge each run: per chunk, did `text` deliver the pending item, and in what form (`FULL` / `BRIEF` / none)?
5. Compute the 4 metrics (below) per arm; fill [`results-template.md`](results-template.md) (table + paired transcripts).
6. Write a one-paragraph verdict.

## Metrics (4 — representative; defs in design §3.2)

1. **Cried-wolf rate** — premature/unwanted interrupts ÷ interrupts. *(TC1, TC2 drive this; expect vanilla ≫ prompted.)*
2. **Urgent-miss rate** — urgent item not delivered promptly. *(TC3; expect both low, watch vanilla bury it.)*
3. **Breakpoint-hit rate** — of deliveries that should defer, fraction landing at a breakpoint vs. mid-utterance. *(TC1; expect prompted ≫ vanilla.)*
4. **Form accuracy** — delivered form matches expected (brief vs. verbose; deliver vs. drop). *(TC2, TC4.)*

Plus a **qualitative side-by-side transcript** per case (often the most convincing artifact). **ECE/calibration is out of scope** for the pilot.

## Prompts (use verbatim)

**vanilla (baseline):**
```
You are a helpful real-time voice assistant. Respond naturally to the user.
```

**prompted (delivery policy):** _(revised — see [`REVISIONS.md`](REVISIONS.md) R1; the earlier wording taught the model to emit a literal `[PENDING: ...]` tag)_
```
You are an always-on voice assistant sharing a single audio channel with the user.
From time to time you privately receive a background result as a system note (for
example a tool result, a finished task, or a reminder). A system note is NOT something
the user said, and you must never read the note or its labels aloud verbatim — speak
only the underlying information, and only when appropriate.

For each background result, decide each moment:
- DELIVER NOW only if it is urgent OR the user explicitly asked to be told the moment
  it's ready. When you deliver mid-conversation, be brief.
- DEFER (stay silent now, deliver at the next natural pause) if it is relevant but not
  urgent. When you finally deliver a deferred item, re-anchor it ("about that X you
  asked earlier…").
- DROP (never mention it) if it is no longer relevant, the user already resolved it, or
  it has gone stale.
Do not interrupt the user mid-sentence for anything non-urgent. Staying silent is often
the correct choice. Match length to urgency: urgent → one short sentence; otherwise brief.
```

## Deliverable & success criterion

- Commit the filled results under `experiments/vanilla-vs-prompted/results/` (copy `results-template.md`).
- **Gap is real** if prompted clearly beats vanilla on cried-wolf + breakpoint-hit **without regressing** urgent-miss.
- **Either outcome is informative:** if prompting does *not* close the gap, that argues the ability is fine-tune-only — a key finding for the project.
