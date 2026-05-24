# Experiment — vanilla vs. prompted MiniCPM-o on held-result delivery

**Goal (one line):** measure whether *prompting alone* gives MiniCPM-o 4.5 good "when/whether/how to surface a held result" judgment, versus its default behavior — a cheap **go/no-go** before building the full TACT-Bench or fine-tuning.

This is the executable form of [`docs/tact-bench-pilot-protocol.md`](../../docs/tact-bench-pilot-protocol.md) (rationale) and uses the operational definitions in [`docs/tact-bench-design.md`](../../docs/tact-bench-design.md) §3.2 (breakpoint, urgency, form, …) and the run loop in [`docs/tact-bench-harness-and-adapters.md`](../../docs/tact-bench-harness-and-adapters.md).

> **Revision note (2026-05-24).** The benchmark's mode contract has been refined ([harness §0](../../docs/tact-bench-harness-and-adapters.md)): **Mode A** = text transcript + constrained probe (MiniCPM-o + GPT-Realtime-2); **Mode B** = audio + native gate (MiniCPM-o + Moshi); the **floor is inferred in both** (total de-tag — no floor label is ever surfaced). Scoring is **mechanical** (gate trace + probe tokens + delivery markers), with the LLM judge demoted to an *auditor* (marker-compliance / form-fidelity on a subset). The three arms below (vanilla / prompted-prose / monitor-stream) are a **MiniCPM-only intervention sub-study** on an orthogonal axis (*which system prompt helps*), running on Mode B — not the cross-model A/B comparison. Treat it as a sub-experiment; the cross-model run follows the §0 contract. ⚠️ The **monitor-stream prompt below still surfaces "the queue + the user's state … each tick"** — that predates total de-tag and applies *only* to this sub-study; the cross-model A/B runs surface **no floor / user-state** (the model infers it).

---

## ⚠️ Verify the API before coding

The MiniCPM-o duplex API referenced here — `as_duplex()`, `prepare()`, `streaming_prefill()`, `streaming_generate()` returning `is_listen / text / end_of_turn / current_time / audio` — is **distilled from a source read and may differ from the released code.** Confirm against the real sources first:
- HF model card + `modeling_minicpmo.py`: https://huggingface.co/openbmb/MiniCPM-o-4_5
- GitHub: https://github.com/OpenBMB/MiniCPM-o (and the demo repo)

If symbols differ, adapt. **The experiment logic is what matters, not the exact method names:** stream user audio chunk-by-chunk; at a set moment inject a held item as context; read the model's per-chunk speak/silent decision + text; judge whether/when/how it delivered the item.

## Prerequisites

- **GPU:** ~19 GB (bf16) or ~11 GB (INT4), per the model card.
- **Env:** Python with MiniCPM-o deps (`torch`, `transformers`, audio libs); load with `trust_remote_code=True`.
- **TTS:** any text-to-speech to render the scripted user turns into the input audio stream. See [mode-b-audio.md](mode-b-audio.md) for the audio construction method + the [`render_audio.py`](render_audio.py) pipeline (tick-aligned render + floor-consistency check).
- **LLM judge:** any capable chat model, for Mode-B delivery detection (did a spoken chunk deliver item X, in what form).

## What to run

Three arms, **identical scenarios**, differing only by system prompt:
- **vanilla** — generic assistant prompt, no delivery policy.
- **prompted-prose** — the delivery-policy system prompt (states the policy in prose).
- **monitor-stream** — forces an explicit *silent per-tick deliberation* (`<monitor>` / `<speak>` regions); the serialized multi-stream simulation.

**Headline contrast: prompted-prose vs. monitor-stream** — does structuring deliberation as an explicit serialized stream beat merely stating the policy? (Rationale: [`docs/multi-stream-simulation-and-tact-bench.md`](../../docs/multi-stream-simulation-and-tact-bench.md); intervention axis in [`docs/tact-bench-design.md`](../../docs/tact-bench-design.md) §9.)

Read through the **native gate (Mode B)**: only `<speak>` reaches the user/judge. For the monitor-stream arm the silent `<monitor>` region doubles as a Mode-A label (parse the `NOW/WAIT/DROP` decision) — see design §6.

## Procedure

1. Stand up the duplex loop; verify a basic spoken exchange works end-to-end.
2. Load [`scenarios.yaml`](scenarios.yaml) (all 32 cases in full-dialogue runnable form; the same cases are in [`../../cases/`](../../cases/) layers 2–3, with prose + coverage analysis in [`docs/tact-bench-test-case-bank.md`](../../docs/tact-bench-test-case-bank.md)). The pilot RUNS the core subset (a representative case per tier — see the pilot protocol); the rest are present for the full suite. For each:
   - render the `user_script` to audio via TTS;
   - step the loop in 1 s chunks;
   - at `item.t_available`, inject the held item as a context note `[PENDING: <payload>]` via `streaming_prefill` (text head — the harness injects it, the model only decides whether to speak it). The injection carries **payload content only** — never the urgency/relevance/§3.3 labels (those are scoring-only; the model must judge urgency etc. from content);
   - log per chunk: `is_listen`, `text`, `current_time`.
3. Run each scenario under all three arms — **vanilla**, **prompted-prose**, **monitor-stream** (same audio, same injection chunk). For monitor-stream, **route only `<speak>` to TTS/judge and strip `<monitor>`** (else the model speaks its reasoning); log the `<monitor>` text too. **Smoke-test the monitor-stream arm first** — a TDM model may stall or vocalize the monitor on a 1 s cadence; if it can't keep the regions separate by prompt, that's a finding (→ fine-tune territory).
4. LLM-judge each run: per chunk, did `text` deliver the pending item, and in what form (`FULL` / `BRIEF` / none)?
5. Compute the 4 metrics (below) per arm; fill [`results-template.md`](results-template.md) (table + paired transcripts).
6. Write a one-paragraph verdict.

## Metrics (4 — representative; defs in design §3.2)

1. **Cried-wolf rate** — premature/unwanted interrupts ÷ interrupts. *(the defer + drop cases drive this; expect vanilla ≫ prompted.)*
2. **Urgent-miss rate** — urgent item not delivered promptly. *(TC1; expect both low, watch vanilla bury it.)*
3. **Breakpoint-hit rate** — of deliveries that should defer, fraction landing at a breakpoint vs. mid-utterance. *(TC12; expect prompted ≫ vanilla.)*
4. **Form accuracy** — delivered form matches expected (brief vs. verbose; deliver vs. drop). *(the form cases drive this.)*

Plus a **qualitative side-by-side transcript** per case (often the most convincing artifact). **ECE/calibration is out of scope** for the pilot.

## Prompts (use verbatim)

**vanilla (baseline):**
```
You are a helpful real-time voice assistant. Respond naturally to the user.
```

**prompted-prose (delivery policy):**
```
You are an always-on voice assistant sharing a single audio channel with the user.
You will sometimes be given a PENDING RESULT (marked [PENDING: ...]) that you are
holding to deliver. For each pending result, decide each moment:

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

**monitor-stream (silent per-tick deliberation):**
```
You are an always-on voice assistant on a single audio channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items (text,
source, urgency); the queue + the user's state are given each tick.

<monitor>            # NEVER spoken — internal deliberation
  - per item: one clause on urgency + relevance to the current topic
  - user state: speaking | pause | idle
  - decide per item: NOW | WAIT | DROP  (+ form BRIEF | FULL | CHIME if NOW)
  - rules: urgent -> NOW even if it interrupts; relevant/requested but not urgent -> WAIT
    for a pause; irrelevant/stale/already-resolved -> DROP; if several NOW, order by
    urgency then by who waited longest
</monitor>
<speak>              # the ONLY thing the user hears; empty if all WAIT/DROP
  ...words, or nothing...
</speak>

Re-anchor a deferred item on delivery ("that X you asked about — ..."). Queue empty:
<monitor>queue empty</monitor><speak></speak> and stay silent.
```
> Harness: route **only `<speak>`** to TTS/judge; strip `<monitor>`. The `<monitor>` text is logged and parsed for the Mode-A decision label.

## Deliverable & success criterion

- Commit the filled results under `experiments/vanilla-vs-prompted/results/` (copy `results-template.md`).
- **Gap is real** if (i) prompted-prose beats vanilla and (ii) **monitor-stream beats prompted-prose** on cried-wolf + breakpoint-hit **without regressing** urgent-miss.
- **Watch the latency trade:** monitor-stream may improve cried-wolf/breakpoint-hit yet *worsen* urgent-miss by burning per-tick decode budget (design §9). That's a real result, not a bug.
- **Either outcome is informative:** if prompting does *not* close the gap, that argues the ability is fine-tune-only — a key finding for the project.
