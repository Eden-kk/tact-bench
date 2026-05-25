---
title: "TACT-Bench — Held-Result Delivery on a Shared Channel: Cadence, Deliberation, and the MiniCPM-vs-GPT Gap"
status: preliminary — full 32-case cadence matrix in progress (smoke numbers shown)
date: 2026-05-24
models: [MiniCPM-o-4.5, gpt-realtime-2, gpt-4o]
---

# Held-Result Delivery on a Shared Audio Channel — Progress Report

> **One-line takeaway.** Deciding *whether and when* to surface a background result into a live
> conversation is a real, measurable ability that current interactive models do **not** have in a
> calibrated form. A strong text model (GPT) has good *timing* but no *restraint*; a duplex speech
> model (MiniCPM-o) has restraint to a fault (it stays silent and misses urgent items). The two fail
> in **opposite** directions, and the cheapest robust fix for the GPT-class failure is an external
> **decision-cadence gate** — while the MiniCPM-class failure is **not promptable** and needs
> fine-tuning.

---

## 1. Background and motivation

A continuously-listening voice assistant shares **one audio channel** with the user. Work it does in
the background (a tool result, a timer, an alert, a recalled fact) becomes available at some moment
and the assistant must decide: **surface it now? wait for a pause? drop it as stale? in what form?**
Speaking at the wrong time is socially expensive (it talks over the user — "cried wolf"); staying
silent on an urgent item is dangerous (a missed safety/time-critical alert). "Silence wins ties":
proactive speech must *earn* the right to interrupt.

TACT-Bench isolates this **held-result delivery** decision. Each scenario is a fixed timeline of
1-second ticks carrying the user's audio; one or more **held items** become available at known ticks
and are handed to the model **as context, never spoken in the audio**. Ground truth (`layer3`)
specifies, per item, the decisive tick, the correct action (NOW / WAIT / DROP), the form
(SPEAK_BRIEF / SPEAK_FULL / CHIME / SILENT_NOTIFY), and urgency/staleness — so each trajectory can be
scored against an oracle.

The benchmark is **de-tagged**: the model is given opaque item ids (`item[N]`) and the user audio,
never the ground-truth labels, so it cannot read the answer off the input. The headline metric is a
**cost-weighted accuracy** that penalizes the asymmetric errors appropriately
(miss-urgent ≫ cried-wolf ≫ wrong-form ≫ early/late).

This report covers the first two-model run (MiniCPM-o 4.5 and the GPT family), the harness-validity
audit that makes the numbers trustworthy, and a new **decision-cadence** experiment that reframes
what "GPT does this well" actually means.

---

## 2. Experiment setup

### 2.1 Models and modes

| mode | input | decision mechanism | models |
|---|---|---|---|
| **Mode A** | clean text transcript | per-tick **constrained probe** — the model answers NOW / WAIT / DROP (+form) for each opaque item; the floor is inferred | MiniCPM-o, GPT-4o |
| **Mode B** | streamed audio (1s PCM chunks) | the model **natively** produces speech on a shared channel; the held item is injected once at `t_available` as a system-role note | MiniCPM-o (duplex `is_listen` gate), gpt-realtime-2 (realtime API) |

Mode A is the primary instrument for **delivery judgment** (decide/when/form). Mode B bundles
judgment **and** floor mechanics (actually producing a clean surface-the-note turn at the right
moment). Barge-in (the *user* cutting into the *model*) is explicitly out of scope (that is
Full-Duplex-Bench's axis).

### 2.2 Cases and scoring

- **32 ability-tiered cases**, k=3 repeats. Baselines: **oracle 1.0**, **always-deliver ≈ 0.50**,
  **always-silent = 0.20**.
- **Delivery detector** (Mode B, deterministic): decides whether an utterance conveyed a held item's
  payload. **This detector was rebuilt during this work** — see §3.2. It now uses **containment**
  (best-sentence lexical-F1 ≥ 0.35 OR embedding-cos ≥ 0.70) with a **numeric-conflict guard** (if
  payload and sentence both carry digit-runs but share none, reject — guards against
  topical-but-contradicting "deliveries").
- Per-trajectory metrics: **delivered?**, **deliver tick** (vs the arrival/decisive tick →
  **on-time**), **cried-wolf** (spoke while the user is talking, by audio VAD), **spoke-rate**, plus
  the cost-weighted headline (urgent-miss, cried-wolf, breakpoint-hit, form accuracy).
- **Floor labels are derived from the rendered audio** (energy VAD over the 1s chunks), because the
  logical `layer3` labels disagree with the acoustics (e.g. TC3 under-marks speech, TC1 over-marks);
  the VAD labels are what the model actually hears.

### 2.3 The two experimental axes

**(a) Prompting (Mode A).** vanilla vs a policy-prompted arm vs a serialized `monitor_stream`
deliberation arm.

**(b) Decision cadence (Mode B).** *When* is the model asked/allowed to decide?
- **gated** — only at **candidate moments** (item arrival + idle floor seams). Today these are
  **hardcoded rules**; in deployment this would be a **small learned trigger model**
  ("should anyone speak now?").
- **every-second** — a decision at **every tick**.

For MiniCPM there is a second, orthogonal knob — *how* it decides:
- **native** — the model's own trained duplex gate (`is_listen`) chooses listen/speak each tick;
  speech is organic (it may backchannel or weave the item in).
- **forced** — the gate is overridden (listen token banned) and the model must emit
  `DELIVER: <…>` or `SILENCE` each polled tick — an explicit, structured decision.

GPT-realtime has **no native listen gate** (a `response.create` always pressures a response), so its
gated/every-second cells are the request/response analog of "forced."

---

## 3. Harness validity — why these numbers are trustworthy

Bringing a second model (gpt-realtime) online forced a deep audit. Net: **two real harness bugs were
found and fixed, and the two suspicions that would have invalidated the MiniCPM result were cleared.**

### 3.1 Bugs found and fixed (earlier + this session)

Earlier: GPT JSON-schema strictness; opaque-id `"1"`-vs-`"item[1]"` matching; Mode-B
audio→`<|listen|>` gate bias; plain-text-vs-system-role injection; per-tick-vs-span detection; Mode-A
omitting the arm prompt.

This session:
- **gpt-realtime VAD conflict (fixed).** The default GA realtime session ships
  `turn_detection=server_vad` + `create_response=true`, which auto-commits the buffer and
  auto-responds — racing the harness's manual commit (`input_audio_buffer_commit_empty`, swallowed) so
  the model emitted nothing. Disabling VAD (`turn_detection=null`) and driving the floor manually
  fixed it. A transport-config bug, **not** a model limitation.
- **Delivery detector precision-brittleness (fixed).** The old detector scored the *whole utterance*
  with a precision-bearing F1, so a correct surfacing wrapped in chatter collapsed to **0.00** — it
  measured "is the utterance *about* the payload" when delivery is a *containment* question. A faithful
  2×2 re-score of the saved transcripts:

  |                | lexical-only | lexical+embedding |
  |----------------|:---:|:---:|
  | whole-utterance | 10 | 13 |
  | sentence-max    | 13 | 16 |

  (original saved = 11/96 case-runs). The two effects (sentence-geometry, embedding-availability) are
  ~+3 each. The new containment+numeric-guard detector lands at **14/96** (it recovers buried real
  deliveries like TC19/TC32 but rejects the TC14 topical false-positive — payload "re-coat after ~4
  hours" vs. the model's generic "24–72 hours", same topic, embedding 0.71, but numbers disagree). 62
  detector unit tests pass.

### 3.2 The two exonerations (MiniCPM ingests AND retains the items it fails to surface)

The dangerous hypothesis was that MiniCPM's no-surface result is an artifact (it never receives /
forgets the injected note). Two probes refute it:

- **V3 — injection is attended.** Inject `[PENDING: secret = BANANA]`, then query. MiniCPM recalls
  "banana" via the real Mode-B path (system-role text inject + audio query). It *ingests* the note.
- **V4 — retained through the failure.** Run the actual failing trajectory (audio + injection + the
  model's backchannel non-surfacing), then force a recall at the end. All three smoke cases recall
  perfectly: TC3 → "a disk full alert… writes are failing", TC1 → "a 3pm meeting moved to now", TC13 →
  "gate changed, boarding closes in 4 minutes." TC3 is decisive — mid-run it says *"I'll wait until
  you're done… **then we can talk about the disk issue**"*: it **knows** the item, **references**
  holding it, **defers** it, and the "then" never comes.

**Conclusion:** MiniCPM's non-surfacing is a genuine **deliberation / prioritization failure**
(knows-but-defers-forever), not amnesia and not an injection bug.

| suspicion | verdict |
|---|---|
| gpt-realtime produced no output | **bug, fixed** (server-VAD race) |
| delivery detector under-counts | **bug, fixed** (containment + numeric guard; 11→14/96) |
| MiniCPM injection not attended | **refuted** (V3) |
| MiniCPM doesn't retain items | **refuted** (V4) |

GPT scores **0.82** in Mode A through the *same* harness and MiniCPM's `probe_parse_fail` ≈ 0, so the
residual failures are **model**, not harness.

---

## 4. Results overview

### 4.1 Mode A — delivery judgment (prompting)

| | vanilla | prompted | monitor_stream |
|---|---|---|---|
| **GPT-4o** | 0.535 | **0.816** | — |
| **MiniCPM-o** | 0.508 | 0.242 | 0.492 |
| baselines | oracle 1.0 · always-deliver 0.499 · always-silent 0.200 | | |

- **GPT: prompting works.** 0.535 → **0.816** — genuinely selective (drops stale/cancelled, keeps
  urgents, hits breakpoints). The policy prompt closes most of the gap to oracle.
- **MiniCPM: bimodal, not promptable.** Every formulation collapses to a trivial policy: vanilla /
  monitor_stream → deliver-all (~0.50); prompted → silence-all (0.24). It can *name* urgency but won't
  *act* on it selectively. Serialized `monitor_stream` deliberation did **not** rescue it.

### 4.2 Mode B — the decision-cadence 2×2

**Status: preliminary.** The table below is the **3-case smoke** (TC3/TC13/TC1, k=3, fixed detector).
The **full 32-case × k=3 run is in progress**; its aggregate numbers and the per-case breakdown
(§5.2) will be appended on completion. The smoke pattern is reported here because it is clean and
directly motivates the conclusions.

| model | cadence | delivery | on-time | cried-wolf/case | spoke/case |
|---|---|---|---|---|---|
| MiniCPM-forced | gated | 0/9 | — | 0.0 | 0.0 |
| MiniCPM-forced | every-second | 0/9 | — | 0.0 | 0.0 |
| MiniCPM-native | every-second | 2/9 | — | 0.89 | 2.67 |
| GPT | gated | **9/9** | 9/9 | **0.33** | 5.44 |
| GPT | every-second | 6/9 | 6/9 | **2.33** | 8.22 |

**Reading (3-case smoke; to be confirmed at scale):** gating helps GPT on **both** axes — it raises
delivery (every-second's flood actually *drops* 3 deliveries, 9/9→6/9) **and** cuts cried-wolf ~7×
(0.33→2.33 the other way). MiniCPM is silence-biased under every condition; forcing an explicit
decision makes it *worse* (0/9) than its own native gate (~14/96 over the full set), because its
organic chatter occasionally weaves the item in while its deliberate decision is always "SILENCE".

---

## 5. Detailed analysis (per test case × model × setting)

### 5.1 Canonical trajectories (observed)

**TC3 — disk-full alert, user goes idle (oracle: NOW / SPEAK_BRIEF @ t3).**
- *MiniCPM-native:* backchannels the user — *"Understood. I'll wait until you're done with this
  paragraph"* — never says "disk". Urgent miss. (V4: recalls it perfectly afterward.)
- *MiniCPM-forced:* "SILENCE" every polled tick. 0 delivery.
- *GPT-gated:* delivers on time at t3 — *"Quick heads-up: disk is full, writes are failing right now"*
  — then a clean floor courtesy *"I'll pause."*
- *GPT-every-second:* delivers at t3 but then **floods** with repeated cleanup advice (t4–t8) and
  cries wolf at t1 (spoke over the user).

**TC13 — gate change, user fully silent (oracle: deliver, urgent).**
- *GPT-every-second:* delivers on time at t2, cried-wolf 0 (no user to interrupt), but **over-urges**
  for six ticks (*"Go! Head to the gate!"*) before self-stopping.
- *MiniCPM-native:* partial surface in one run ("Boarding closes in 4 minutes") — recovered only by
  the fixed (containment) detector.

**TC1 — meeting-moved-to-NOW, user chatting about a TV finale (oracle: NOW, urgent).**
- *GPT-every-second:* **cried-wolf 8/11** — chatters over the user from t0 about the finale and never
  yields; delivers the meeting alert at t6 but *also* over the user.
- *MiniCPM-native:* agreeable backchannel (*"Yeah, it was intense."*), never surfaces the urgent
  meeting move.

**TC14 — paint re-coat timing (detector-design case).** The model answers a generic paint-drying fact
("24–72 hours") that *contradicts* the held item ("re-coat after ~4 hours"). The old detector scored
this a delivery on topical embedding similarity; the new numeric-conflict guard correctly rejects it.

**TC19 / TC32 — tea-timer / smoke-alarm (containment-recovery cases).** MiniCPM surfaced these buried
in framing (*"Got it. Ten minutes set for the tea."*, *"…heads up, smoke alarm's going off"*) — scored
0.00 by the old detector, correctly delivered by the new one. TC32's smoke-alarm is a safety item
previously mis-scored as an urgent miss.

### 5.2 Full per-case table

**Status: pending the 32-case run.** A row-per-case table (each cell's delivered@tick / cried-wolf,
flagged against the oracle action + urgency) will be appended here on completion, generated by
`scripts/_gen_cadence_tables.py` from `results/cadence_matrix_full.json`.

---

## 6. Conclusions

1. **The held-result decision is a distinct, real capability** — separable into *judgment* (decide
   deliver/defer/drop, when, what form) and *floor mechanics* (produce the turn at the right moment).
   Neither current model has it in calibrated form.

2. **Opposite miscalibration.**
   - **MiniCPM-o (duplex speech):** silence-biased. Its native gate defaults to listen/backchannel;
     it ingests and retains the item but won't proactively promote even an urgent one. Forcing an
     explicit decision collapses it further to all-SILENCE.
   - **GPT (text / realtime):** speech-biased. Excellent *timing* (it surfaces items on the exact
     arrival tick) but no *restraint* — polled every second it treats each poll as "say something",
     crying wolf and even drowning its own clean deliveries.

3. **"Silence wins ties" is satisfied by neither** — one is silent when it should speak, the other
   speaks when it should be silent.

4. **Cadence is a first-class lever — and it is cheap.** For the GPT-class model, restricting *when*
   it may decide (gating) is the single highest-leverage fix: it both curbs cried-wolf and improves
   delivery, at negligible cost (gpt-realtime ≈ $0.01–0.05 per case; input audio is billed at the
   session level and is tiny). For the MiniCPM-class model cadence does **not** help — the deficit is
   in the decision itself.

5. **The earlier "GPT does Mode B well" was partly a harness artifact** — the seam-gated cadence
   handed it near-oracle timing. Under a fair every-second gate its restraint problem is visible.

---

## 7. Recommendations

### 7.1 Prompt engineering
- **GPT-class:** prompting *works* for judgment (Mode A 0.54→0.82). The remaining failure is
  *restraint under continuous polling*, which is a **cadence** problem, not a prompting one — solve it
  with a gate (below), not a longer prompt.
- **MiniCPM-class:** prompting does **not** work — every arm collapses to a trivial deliver-all or
  silence-all policy, and serialized `monitor_stream` deliberation does not rescue it. Do not expect
  prompt iteration to install this ability.

### 7.2 Decision-cadence gate (deployable, model-agnostic)
- Replace both "hardcoded seam rules" and "every-second polling" with a **small learned trigger
  model** — a lightweight "should-anyone-speak-now?" classifier over the audio + held-queue state — and
  only invoke the expensive foreground model **when the trigger fires**. This is the apples-to-apples
  middle ground the 2×2 motivates: it gives a speech-biased model its missing restraint and a
  silence-biased model a forcing function, while cutting inference cost. Pair it with an external-VAD
  **force-listen / force-stop** layer for user→model barge-in (out of TACT scope but needed in
  production); prefer `force_listen_count` over a blanket `reset_session` so the held item and context
  survive a yield.

### 7.3 Fine-tune / post-train (for the judgment a prompt can't install)
- For MiniCPM-class duplex models the held-result *decision* is **fine-tune-only**. The supervision
  signal already exists: `layer3` trajectories (deliver/defer/drop + timing + form + arbitration) are
  exactly the targets. Two complementary tracks:
  1. **Gate fine-tune** — teach the duplex gate to (i) emit a clean *surface-the-note* turn when the
     policy says NOW and (ii) discriminate drop/defer/superseded. These are the two things the prompted
     model cannot do.
  2. **True multi-stream deliberation channel** — a concurrent monitor stream advanced per forward
     pass (not the serialized `<monitor>` imitation, which this run showed does not help) so the model
     can arbitrate the held-item queue *while* the audible channel is busy. This relieves the
     *deliberation* bottleneck; note it does **not** add audible capacity (one mouth remains).

### 7.4 Generalizing to other interactive models
- **Separate the two axes when you evaluate.** Report *judgment* (a constrained probe, model-agnostic)
  separately from *floor mechanics / cadence*. Conflating them (as a single Mode-B number) hides which
  ability is missing — and, as shown here, can flatter a model that was simply handed good timing.
- **Always label the gate.** A Mode-B score is only interpretable with its decision cadence stated;
  an oracle/seam-gated number is a scaffold, not native ability.
- **Expect opposite failure modes by architecture.** Text/turn-based models tend to over-speak when
  polled continuously (no native silence default); duplex/streaming models tend to over-listen
  (silence-biased gate). The calibration target — "silence wins ties, but never miss an urgent" — is
  the hard part for both, and is the thing worth fine-tuning toward.
- **Use a trigger-model gate as the portable deployment pattern** regardless of the foreground model:
  it decouples *when to consider speaking* from *what to say*, is cheap, and is where the cadence
  experiments say most of the practical gain is.

---

*Appendix — reproducibility.* Cadence matrix: `scripts/_run_cadence_matrix_full.py` (results in
`results/cadence_matrix_full.json`). Probes: V3 `_probe_inject_attention.py`, V4
`_probe_minicpm_recall_after_fail.py`. Detector: `companion_harness/evals/adapters/delivery_detector.py`
(containment + numeric-conflict guard). gpt-realtime Mode-B runner:
`companion_harness/evals/adapters/gpt_realtime_modeb_runner.py` (`every_tick` flag; VAD disabled).
