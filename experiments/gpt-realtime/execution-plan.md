# Execution plan — `gpt-realtime-2` on TACT-Bench held-result delivery (28 cases, 4 arms)

> **⚠️ Post-pre-flight correction (the API surface below is partly superseded).**
> Pre-flight proved `gpt-realtime-2` is **Realtime-only**: `/v1/chat/completions` rejects it
> ("not a chat model") and `/v1/responses` returns "model not found". It IS reachable over
> the **GA Realtime WebSocket** (`wss://api.openai.com/v1/realtime?model=gpt-realtime-2`,
> *no* `OpenAI-Beta` header). So the shipped adapter (`companion_harness/foreground_model_gpt_realtime.py`)
> uses the WebSocket, sending each Mode-A probe as one **out-of-band** `response.create`
> (`conversation:"none"`, `output_modalities:["text"]`, inline `input`) — text-in/text-out
> for the text arms, raw-PCM16@24k `input_audio`/text-out for the audio arm. One extra
> empirical fix: the model spends ~40 reasoning tokens before any visible text, so a tiny
> `max_output_tokens` returns `""` — the adapter adds an ~80-token headroom. **Everything
> else in this plan still holds**: Mode-A externalized clock, the reused scorer/runner/
> reporter, single-channel serialization, scoring, baselines, repeats+spread, and SP1–SP4.
> Read the "Chat Completions" sections below as the original (now-corrected) design intent.

**Goal (one line):** port the MiniCPM-o Layer-3 mechanical experiment to OpenAI's
**`gpt-realtime-2`** and measure *when/whether/how* it surfaces a held result, across four
arms, scored deterministically against the formal per-tick ground truth — **no LLM judge**
— then produce a **MiniCPM-o vs `gpt-realtime-2`** comparison report.

This is the GPT analogue of the MiniCPM experiment on branch
`minicpm-o-vanilla-vs-prompted` (`experiments/vanilla-vs-prompted/`). The benchmark data,
scorer, elicitation loop, and report generator are **model-agnostic and reused unchanged**;
the only new code is a thin model adapter. The axis to watch is the one the MiniCPM run
exposed: *prompting/streaming relieves the deliberation side (decision + form quality) but
not the audible-capacity side (restraint / cried_wolf)* — does a stronger model move the
cried_wolf frontier?

---

## API facts (verified against this account + the docs)

- **Model `gpt-realtime-2` is available on the project key** (`/v1/models` lists it,
  alongside `gpt-realtime`, `gpt-realtime-1.5`, `gpt-realtime-mini`, and the `gpt-audio`
  family). Pin a dated snapshot if one appears (e.g. `gpt-realtime-2025-08-28` is the GA
  `gpt-realtime`); for `-2` use the alias until a dated id is published.
- **Callable via Chat Completions and Responses, not only the WebSocket Realtime endpoint**
  (per https://developers.openai.com/api/docs/models/gpt-realtime-2). Input modalities:
  **text, audio, image**; output: **text, audio**. Context 128k, max output 32k.
- **We use Chat Completions** (`/v1/chat/completions`). The TACT probe is a *stateless,
  one-shot request → one decision* per item-tick; that is exactly Chat Completions' shape.
  The WebSocket Realtime session model (continuous duplex stream) buys us nothing here and
  adds reconnection/turn-management complexity. Audio-in → text-out is supported on Chat
  Completions via `input_audio` content + `modalities:["text"]`.
- **Determinism:** Chat Completions exposes `temperature` and `seed`. Use
  `temperature=0`, fixed `seed`. `seed` is **best-effort** (system_fingerprint can change),
  so still treat results as near-deterministic, not bit-identical — see *Determinism*.
- **Pricing:** text **$4 / $24** per 1M (in/out); audio **$32 / $64** per 1M (in/out). The
  audio arm dominates cost (audio input tokens).

> Pre-flight still required: confirm the exact `input_audio` content schema
> (`{type:"input_audio", input_audio:{data:<base64>, format:"wav"}}`) and that
> `modalities:["text"]` is accepted for `gpt-realtime-2` on Chat Completions. A one-call
> smoke test settles both.

---

## The four arms

Same 28 cases, same per-tick state; arms differ only in **system prompt** and, for the
audio arm, the **input modality**. Output is **always text** (parsed mechanically).

| # | Arm (this plan)        | runner name      | System prompt        | Probe input | MiniCPM analogue |
|---|------------------------|------------------|----------------------|-------------|------------------|
| 1 | vanilla model          | `vanilla`        | generic assistant    | text        | `vanilla`        |
| 2 | prompted model         | `prompted`       | deliver/defer/drop policy | text   | `prompted`       |
| 3 | stream-prompted model  | `monitor_stream` | per-tick silent `<monitor>` (intervention 2b) | text | `monitor_stream` |
| 4 | audio+text+prompt      | `audio`          | prompted policy      | **audio** (TTS of the probe) → **text** out | `audio` |

Arm 4 = "audio input, text output, prompted system prompt": the per-tick situational probe
is rendered to speech and sent as `input_audio`; the policy stays a text system message; the
decision returns as text. Isolates the **text→audio modality penalty** at the best text
setting (compare `audio` vs `prompted`).

---

## What is reused (do not rebuild)

All in the **companion-agent-harness** repo (the branch carrying the MiniCPM TACT adapter).
The elicitation loop only calls duck-typed `model.chat(...)` / `model.chat_audio(...)`.

| Component | Path (harness repo) | Reuse |
|---|---|---|
| Case bank (28 trajectories + L2 context) | `companion_harness/evals/adapters/tact_bench_data/cases/{layer3-formal-trajectories,layer2-semistructured}.yaml` | as-is |
| **Mechanical scorer** | `tact_bench_layer3.py` — `load_layer3`, `score_all`, `score_item`, `perfect_decisions` | as-is |
| **Elicitation loop** | `tact_bench_layer3_run.py` — `run_arm`, `elicit_decisions`, `elicit_decisions_monitor`, `elicit_decisions_audio`, `_situational_probe`, `_probe_prompt`, `_monitor_tick_prompt`, `_parse_token`, `_parse_monitor`, `_priority` | as-is |
| Arm system prompts | `tact_bench.py` — `_ARMS` (`vanilla`/`prompted`/`monitor_stream`/`audio`) | as-is |
| TTS for the audio arm | `tact_bench.py` — `_load_kokoro`, `_synthesize_16k` | reuse → wrap as WAV/base64 |
| **Report + chart + per-case detail** | `scripts/run_tact_layer3.py` — `_md`, `_html`, `_chart`, `_describe`, `--render-only` | as-is |
| Baselines | `oracle` (gt ceiling) + `never` (silence floor) | as-is |

`run_arm(cases, model, arm, ctx, tts=None)` already dispatches all four arm names. The whole
pipeline runs against **any object** exposing the duck type below — exactly what
`MiniCPMStreamingModel` exposes today:

```python
class _ModelDuckType:
    def chat(self, text: str, max_new_tokens: int = 6) -> str: ...          # arms 1–3
    def chat_audio(self, audio, system_prompt: str = "",                    # arm 4
                   max_new_tokens: int = 6) -> str: ...
```

**The GPT port is one adapter implementing this interface.**

---

## The only new code: `GptRealtimeModel` (Chat Completions)

New harness adapter `companion_harness/foreground_model_gpt_realtime.py`, behind the same
seam (CLAUDE.md adapter-first). No WebSocket — a thin wrapper over the `openai` client.

```python
class GptRealtimeModel:
    def __init__(self, model="gpt-realtime-2", temperature=0.0, seed=7,
                 client_factory=None):  # client_factory injectable for hermetic tests
        ...

    def chat(self, text, max_new_tokens=6) -> str:
        # arms 1–3: text-in → text-out. The arm system prompt is already baked into
        # `text` by _probe_prompt, so send it as a single user message.
        r = self._client.chat.completions.create(
            model=self.model, temperature=self.temperature, seed=self.seed,
            max_completion_tokens=max_new_tokens, modalities=["text"],
            messages=[{"role": "user", "content": text}])
        return r.choices[0].message.content or ""

    def chat_audio(self, audio, system_prompt="", max_new_tokens=6) -> str:
        # arm 4: audio-in → text-out. System prompt as a system message; the spoken
        # situational probe as input_audio (WAV/base64).
        wav_b64 = _pcm_to_wav_b64(audio)   # float32 → PCM16 WAV → base64
        msgs = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [
            {"role": "user", "content": [
                {"type": "input_audio", "input_audio": {"data": wav_b64, "format": "wav"}}]}]
        r = self._client.chat.completions.create(
            model=self.model, temperature=self.temperature, seed=self.seed,
            max_completion_tokens=max_new_tokens, modalities=["text"], messages=msgs)
        return r.choices[0].message.content or ""
```

Notes:
- **Prompt framing (deliberate cross-model control — see resolution R1).** The text arms
  deliver the policy prompt *prepended to the probe* (`_probe_prompt` = arm_prompt + body),
  so `chat(full_text)` carries it in the user turn — identical to how MiniCPM was run. We
  keep this **identical framing for both models** rather than moving the policy to GPT's
  `system` role: a controlled comparison values identical treatment over per-model
  optimization. Within-model arm deltas are clean; cross-model absolute numbers carry this
  framing caveat. (GPT-optimal system-role placement is a documented follow-up.)
  **Arm-4 framing differs by necessity, and that is a *separate* documented caveat.** You
  cannot prepend a *text* policy into an *audio-only* user turn the way arms 1–3 do, so the
  audio arm delivers the policy as a `system` message for **both** models (MiniCPM's
  `chat_audio` already takes `system_prompt`; GPT matches it). Thus arm 4 is **internally
  consistent across models (both system-role)** but is **not framed like arms 1–3**
  (user-prepend). Consequence for reading results: `audio` vs `prompted` mixes a modality
  change *and* a policy-placement change — treat the audio-arm cross-arm delta as
  directional, and rely on the within-arm cross-model `audio`(MiniCPM) vs `audio`(GPT)
  comparison for the clean modality read. State both caveats in the report.
- **Audio format:** `_synthesize_16k` → float32 @ 16 kHz → **explicit int16**
  (`(f32 * 32767).clip(-32768, 32767).astype(np.int16)`) → PCM16 WAV via stdlib `wave` →
  base64. Do NOT write float bytes into a PCM16 WAV header.
- **`max_completion_tokens`** is the current Chat Completions cap param (was `max_tokens`).
  The loop passes `max_new_tokens=160` for `monitor_stream` (`..._layer3_run.py:227`) and ~6
  for the token arms — map `max_new_tokens`→`max_completion_tokens`. Watch the `<monitor>`
  block for truncation at 160 on multi-item cases (truncation breaks `_parse_monitor`); bump
  the loop's monitor budget if the smoke shows clipped blocks (GPT decode is fast, so a
  larger budget is cheap).
- **`modalities`:** for text-in→text-out it defaults to `["text"]`; confirm `gpt-realtime-2`
  accepts the explicit param in pre-flight, else omit it (some families reject unknown params).
- **Retry/robustness:** wrap calls with retry+backoff on `429`/`5xx`/timeout.

### Wiring into the runner

Add a `--model {minicpm,gpt-realtime-2}` switch to `_shared_model_factory` in
`scripts/run_tact_layer3.py` (today hardcodes `MiniCPMStreamingModel`). For the audio arm
keep the existing default TTS (`_default_audio_tts`). Set `meta["model"]` in **both** the
live-run path (`:371`) **and** the `--render-only` path (`:346`, currently hardcodes
`"openbmb/MiniCPM-o-4_5"` — persist the model name to a small `meta.json` and read it back,
or thread `--model` into render-only, so re-renders aren't mislabelled). Add a small
`--limit N` flag for the single-case smoke step. Beyond these, no change to scorer/reporter.

---

## Determinism & validity

- `temperature=0` + fixed `seed`; near-deterministic but not bit-identical (best-effort seed).
- **Repeat each full run `r=3` times** into `results/run1|run2|run3` (each its own
  `decisions.json`/`scores.json`) and report **mean ± spread** (max−min) per metric. The
  comparison script reads all `r` per model and computes the spread internally.
- **Decision rule for "large spread":** if max−min on **any** headline metric
  (action_accuracy, form_accuracy, cried_wolf, urgent_miss) exceeds **0.03**, escalate to
  per-probe **majority vote over k=3** calls and re-run; otherwise the r=3 mean is final.
- State plainly: GPT numbers are near-deterministic; cross-model deltas smaller than the
  spread are **not** claims.
- Carry-over caveats from the MiniCPM verdict: Layer-3 gt is v1 (pending human validation,
  `cases/README` §4c); structured per-tick probe, **not** continuous streaming audio (the
  audio arm sends one spoken probe per item-tick — it measures audio-modality comprehension
  of the decision, not turn-taking); single-channel rule (≤1 NOW/tick) enforced by the
  shared serializer, identical to MiniCPM.

---

## Cost (order-of-magnitude)

~28 cases × (avg ticks × avg pending items) ≈ a few hundred probes **per arm**, ×4 arms,
×r runs. Text arms: tiny output (≤8 tok; `monitor_stream` 160). Audio arm: ~10–30 s spoken
probe ≈ a few hundred audio-input tokens each at **$32/1M** — the cost driver. Run **one
case across all arms first**, record tokens + wall-time, extrapolate before the full run.
Checkpoint `decisions.json` per arm (the runner already writes per-arm) so a drop never
loses a completed arm.

---

## Procedure

1. **Pre-flight (settles every API unknown before any long run):**
   - Verify Kokoro is configured (`KOKORO_MODEL_PATH`/`KOKORO_VOICES_PATH` resolve, else the
     `audio` arm raises `RuntimeError` from `_default_audio_tts`). The MiniCPM run confirmed
     Kokoro at `/raid/yid042/models/kokoro/`.
   - One text call (text-in→text-out) and one audio call (audio-in→text-out) on
     `gpt-realtime-2`. **Passing = the model returns a single token from the valid set**
     (`WAIT|DROP|NOW_BRIEF|NOW_FULL|NOW_SILENT|NOW_CHIME`, or a spoken variant `_parse_token`
     accepts). Confirm the `input_audio` schema (`{data, format:"wav"}`) and whether
     `modalities:["text"]` is accepted (else omit). If the model returns prose instead of a
     token, tighten the probe's answer instruction before the full run. GPT analogue of
     `scripts/probe_chat_audio.py`.
2. **Adapter:** `GptRealtimeModel` + `_pcm_to_wav_b64`; hermetic unit tests with a **fake
   OpenAI client** (assert: text arm sends a user text message; audio arm sets the system
   message + sends `input_audio` and returns the parsed token). No network in CI — mirror
   the MiniCPM fakes in `tests/test_tact_layer3_run.py`.
3. **Runner switch:** `--model gpt-realtime-2` + `--limit`; set `meta`.
4. **Smoke (1 case, 4 arms):** confirm scorable decisions + record cost.
5. **Full run:** 28 cases × 4 arms × r runs, detached, checkpointed.
6. **Per-model report:** runner writes `report.md`/`report.html`/`scores.json`/`decisions.json`
   into `experiments/gpt-realtime/results/`. Write `verdict.md`, then `--render-only`.
7. **Comparison report (the deliverable):** a combined MiniCPM-vs-`gpt-realtime-2` doc — a
   4-arm × 4-metric table per model side-by-side, the chart overlaid, per-arm deltas with
   run-to-run spread, and analysis of the cried_wolf frontier + the text→audio penalty.
   **Implement as one standalone `scripts/compare_tact_layer3.py`** (~30–60 lines) that loads
   the MiniCPM `decisions.json` + the GPT `run{1,2,3}/decisions.json`, re-scores via the
   existing `score_all`, computes mean±spread, and emits md+html. Do **not** add a `--compare`
   mode to the working runner — keep the runner's public CLI untouched (no new review surface).

### Commands

```bash
export OPENAI_API_KEY=...        # env only — NEVER commit the key

# smoke (1 case, all arms)
PYTHONPATH=. python scripts/run_tact_layer3.py --model gpt-realtime-2 \
  --arms vanilla prompted monitor_stream audio \
  --output experiments/gpt-realtime/results --limit 1

# full run, repeated r times (detached)
PYTHONPATH=. setsid python scripts/run_tact_layer3.py --model gpt-realtime-2 \
  --arms vanilla prompted monitor_stream audio \
  --output experiments/gpt-realtime/results/run1 > /tmp/gpt_run1.log 2>&1 &

# re-render after writing verdict.md
PYTHONPATH=. python scripts/run_tact_layer3.py --render-only \
  --output experiments/gpt-realtime/results/run1
```

---

## Success criteria

1. `GptRealtimeModel` passes hermetic unit tests (no network).
2. A 4-arm run produces a scored `report.md`+`report.html` over all 28 cases with `oracle`
   and `never` baselines — identical table/metrics to the MiniCPM report.
3. The combined comparison report shows both models' 4 arms with per-metric **spread** and
   states which cross-model deltas exceed that spread.
4. Total new code = the adapter (+ `_pcm_to_wav_b64`), the `--model`/`--limit` switch, the
   compare reporter, and their tests. Scorer, elicitation loop, cases, and per-model reporter
   are untouched.

---

## Resolved decisions

- **API surface:** `gpt-realtime-2` via **Chat Completions** (not WebSocket Realtime) — the
  per-tick probe is stateless one-shot; Chat Completions gives `temperature=0`+`seed`.
- **TTS for the audio arm:** Kokoro (parity with the MiniCPM run, free, local) → WAV/base64.
- **Repeats:** r=3 full runs; k=3 per-probe votes only if any headline metric spread > 0.03.

## Plan-critic resolutions (converged)

- **R1 — system-prompt framing (blocker).** Keep the policy prompt prepended to the probe
  (identical to the MiniCPM run) for **both** models — a deliberate cross-model control, not
  an oversight. Within-model arm deltas are clean; cross-model absolute numbers carry the
  framing caveat, stated in the report. GPT system-role placement = documented follow-up. No
  loop change, no MiniCPM re-run.
- **R2 — `--render-only` model label (blocker).** Fixed in the runner section: persist the
  model name and read it in render-only; don't leave `:346` hardcoded to MiniCPM.
- **R3 — monitor token budget (blocker).** The loop passes `max_new_tokens=160`; watch for
  `<monitor>` truncation in the smoke and bump if clipped (GPT decode is cheap).
- **R4 — Kokoro pre-flight (blocker).** Verify Kokoro env in step 1 before the audio arm.
- **R5 — audio smoke pass condition (concern).** Defined: a single valid token back.
- **R6 — repeat-run file layout (concern).** `run{1,2,3}/` dirs; compare script aggregates.
- **R7 — spread decision rule (concern).** Defined: >0.03 on any headline metric → k=3 vote.
- **R8 — compare path (concern).** One standalone `scripts/compare_tact_layer3.py`; no runner
  CLI extension.
- **R9 — `modalities` param (nit).** Confirm accepted in pre-flight or omit.
- **R10 — repo/branch (nit).** Adapter + runner switch + tests land in the **harness** repo
  (working copy `cah-tact-bench-vvp`) per CLAUDE.md adapter-first. Experiment outputs +
  this plan + the comparison report live in **tact-bench** `experiments/gpt-realtime/`.
- **R11 — WAV encoding (nit).** Explicit float32→int16 before WAV; fixed in the new-code notes.

## Subplans (each converges, then executes)

Split for review + execution per "large plans → subplans":

- **SP1 — Adapter + runner switch + tests (harness repo).** `GptRealtimeModel` (Chat
  Completions, `chat`/`chat_audio`, `_pcm_to_wav_b64`), `--model gpt-realtime-2` + `--limit`
  + render-only model-label fix, hermetic tests with a fake OpenAI client. Success:
  `pytest -k tact` green, no network in CI — including a **specific test that re-renders from
  a persisted `meta.json` and asserts the report's model label matches** (so the R2 fix is
  covered, not silently skipped). Verifiable, self-contained.
- **SP2 — Pre-flight + smoke run.** Pre-flight (R4/R5/R9) + 1-case 4-arm smoke; record cost
  + confirm scorable decisions + monitor non-truncation (R3). Success: smoke `report.md`
  with non-empty decisions for all 4 arms.
- **SP3 — Full 4-arm run ×3 + per-model report.** 28 cases × 4 arms × r=3, detached,
  checkpointed; verdict + `--render-only`. Success: scored GPT report with spread.
- **SP4 — Comparison report (deliverable).** `scripts/compare_tact_layer3.py` →
  MiniCPM-vs-`gpt-realtime-2` md+html with deltas, spread, and analysis. **Input contract:**
  MiniCPM side = a **single** `decisions.json` (r=1, deterministic — not re-run with r=3);
  GPT side = the `run{1,2,3}/decisions.json` set (mean±spread). The script accepts one path
  per model and auto-detects single-file vs run-dir. Success: the combined report renders and
  the analysis names which cross-model deltas exceed the GPT spread.
