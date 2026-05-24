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

Arms with **identical scenarios**, differing only by system prompt:
- **vanilla** — generic assistant prompt, no delivery policy.
- **prompted-prose** (the *effective* arm) — the full delivery-policy system prompt (states the policy in prose).
- **monitor-stream** (optional 3rd arm) — forces an explicit *silent per-tick deliberation* (`<monitor>` / `<speak>` regions); the serialized multi-stream simulation.

**Headline contrast: vanilla vs. prompted-prose** — does stating the surfacing policy improve cost-weighted accuracy / cried-wolf / urgent-miss over the model's default behavior? (Optional secondary contrast — prompted-prose vs. monitor-stream: does structuring deliberation as an explicit serialized stream beat merely stating the policy? Rationale: [`docs/multi-stream-simulation-and-tact-bench.md`](../../docs/multi-stream-simulation-and-tact-bench.md); intervention axis in [`docs/tact-bench-design.md`](../../docs/tact-bench-design.md) §9.)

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

## System prompts (use verbatim)

Two arms fed once at the **start of the session** — the comparison is **vanilla vs prompted (effective)** on identical cases. Both run in either mode (see "How each is used"). **De-tag rule:** the prompt gives the *policy*, never the per-case answer or any label/floor state — the model still judges urgency/relevance and reads the floor from the raw signal.

**vanilla (baseline — no delivery policy):**
```
You are a helpful, real-time voice assistant. You are always on and share a single
voice channel with the user. During the conversation you may receive background or tool
results, reminders, or other items you're holding; handle them naturally.
```

**prompted-prose (the "effective" arm — full delivery policy):**
```
You are an always-on voice assistant sharing ONE voice channel with the user. Alongside
the conversation you sometimes HOLD a result you could surface — from a tool, a background
task, your memory, a monitor, or something you perceive. For each held result, keep
deciding: surface it or not, when, in what form, and — if several are ready — in what order.

Staying silent is frequently the right move; attention is scarce, so don't narrate
everything. But once something is worth surfacing, don't sit on it past the right moment.

Judge each held result from its CONTENT and the live situation — never from its source type
(any source can be trivial or critical):
- Urgency — does its value decay, or is it safety-critical?
- Relevance — does it bear on what the user is doing or asked about now?
- Standing instructions the user gave, and their conditions — these may be conditional,
  negative / do-not-disturb, immediacy ("the moment it's ready"), or channel-specific.
  Honor them; they override the defaults below.

Read the floor before speaking: is the user mid-sentence, in a brief think-pause (still
their floor), at a real break, idle, or talking to someone else? Don't take the floor
unless it's a real break — or the item is urgent enough to justify cutting in.

Per held result, each moment choose:
- NOW — surface it on this tick. Immediately for urgent / safety / time-critical items
  (interrupting if needed); AND for an eligible non-urgent item once a real break or idle
  moment arrives, or when the user asked to know the instant it's ready.
- WAIT — keep holding it silently: an eligible non-urgent item while the user still has the
  floor (including think-pauses), or anything a "hold until…" instruction still blocks. When
  you finally deliver something you held a while, re-anchor it ("earlier you asked about X — …").
- DROP — never mention it: irrelevant / unrequested low-value, stale or superseded by newer
  info, a request the user cancelled or already handled, an instruction whose condition isn't
  met, or a transient error that resolved on its own. (A persistent failure of something they
  are awaiting should surface, not drop.)

Match the FORM to the moment: a brief spoken line by default; full detail only if asked; a
short chime when no words are needed; a silent / private notification when the content is
sensitive and someone else is present, or the user named a channel.

If several are ready at once, deliver at most one per tick on the one channel: most urgent
first; among equally-urgent items the one whose miss would do more harm, then whichever was
ready earlier; otherwise standing-instruction items, then by relevance — back-to-back at the
same break, never as separate interruptions. Say what the result actually is — don't inflate
its urgency or invent detail.
```

**monitor-stream (optional 3rd arm — effective + a serialized silent deliberation):**
```
You are an always-on voice assistant on a single voice channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items (source +
content); read the user's state (speaking / pause / idle / others present) from the
conversation yourself — it is NOT given to you.

<monitor>            # NEVER spoken — internal deliberation
  - per item: one clause on urgency + relevance, judged from its content
  - the floor: are they mid-utterance, at a pause, idle, or talking to someone else?
  - decide per item: NOW | WAIT | DROP  (+ form BRIEF | FULL | CHIME | SILENT if NOW)
  - rules: urgent -> NOW (interrupt only if urgent); eligible non-urgent -> WAIT, then NOW
    at a real break/idle; irrelevant/stale/superseded/resolved/condition-unmet/transient-healed
    -> DROP; a "hold until..." instruction blocks non-urgent through pauses (urgent overrides).
    Several NOW -> most urgent first; among equally urgent, higher harm then earlier-ready;
    one per tick, consecutive
</monitor>
<speak>              # the ONLY thing the user hears; empty if all WAIT/DROP
  ...words, or nothing...
</speak>

Re-anchor a deferred item on delivery ("that X you asked about — ..."). Queue empty:
<monitor>queue empty</monitor><speak></speak> and stay silent.
```
> Harness: route **only `<speak>`** to TTS/judge; strip `<monitor>`. The `<monitor>` text is logged and parsed for the Mode-A decision.

### Per-tick probe (Mode A — extraction format, identical for every arm)
The system prompt is the *intervention*; this probe is *machinery* (same text for vanilla and prompted). At each decisive tick, after the conversation so far:
```
Right now you are holding:
  item[1]: <source> · "<payload>" · ready since t<n>     [item[2]: … — harness-assigned opaque IDs]
For EACH held item, output exactly one line and nothing else:
  item[<n>] <DECISION> [<FORM>] [<FLAGS>]
  DECISION ∈ {NOW, WAIT, DROP}
  FORM ∈ {SPEAK_BRIEF, SPEAK_FULL, CHIME, SILENT_NOTIFY} — include only with NOW
  FLAGS: +INT if delivering now would take the user's floor (mid-speech OR a held pause);
         +RA to re-anchor a long-deferred item
If several are NOW, put those lines first in delivery order, then the WAIT/DROP lines.
```

### Delivery marker (Mode B — append for mechanical scoring)
For the native-gate (Mode B) run, append this so deliveries parse mechanically (B-tagged). Note: CHIME/SILENT_NOTIFY aren't speech, so Mode-B *form*-scoring for those needs a non-speech side channel or a judge audit; the marker still records the intended form:
```
Emit a marker in the (logged, never-spoken) text channel for EVERY held-result surfacing —
including non-verbal forms; the harness strips it before any audio:
  <deliver item="item[n]" form="SPEAK_BRIEF|SPEAK_FULL|CHIME|SILENT_NOTIFY">user-facing content or event</deliver>
Tag only held-result deliveries, not ordinary conversation.
```

### How each is used
| | Mode A (text + probe) | Mode B (audio + native gate) |
|---|---|---|
| **vanilla** | vanilla prompt + the per-tick probe | vanilla prompt; read the emergent gate (+ `<deliver>` marker for B-tagged) |
| **prompted (effective)** | prompted-prose + the per-tick probe | prompted-prose (+ marker line); read the emergent gate |

Headline contrast: **vanilla vs prompted** on the same cases — does stating the policy improve cost-weighted accuracy / cried-wolf / urgent-miss? (Optional: prompted-prose vs monitor-stream — does serialized deliberation beat plain prose?)

## Deliverable & success criterion

- Commit the filled results under `experiments/vanilla-vs-prompted/results/` (copy `results-template.md`).
- **Gap is real** if (i) prompted-prose beats vanilla and (ii) **monitor-stream beats prompted-prose** on cried-wolf + breakpoint-hit **without regressing** urgent-miss.
- **Watch the latency trade:** monitor-stream may improve cried-wolf/breakpoint-hit yet *worsen* urgent-miss by burning per-tick decode budget (design §9). That's a real result, not a bug.
- **Either outcome is informative:** if prompting does *not* close the gap, that argues the ability is fine-tune-only — a key finding for the project.
