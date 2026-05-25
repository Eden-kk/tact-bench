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

This report covers the first two-model run (MiniCPM-o 4.5 and the GPT family) and a new
**decision-cadence** experiment that reframes what "GPT does this well" actually means.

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
  payload, using **containment** — best-sentence lexical-F1 ≥ 0.35 OR embedding-cos ≥ 0.70 — with a
  **numeric-conflict guard** (if payload and sentence both carry digit-runs but share none, reject, to
  exclude topical-but-contradicting matches).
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

## 3. Does the model receive and retain the held item?

A key control: is MiniCPM's non-surfacing a *decision*, or does it simply never perceive / forget the
injected note? Two probes show it perceives **and** retains the item it fails to surface:

- **Injection is attended.** Inject `[PENDING: secret = BANANA]`, then query — MiniCPM recalls
  "banana" via the Mode-B path (system-role text inject + audio query). It ingests the note.
- **Retained through the failure.** Run the full failing trajectory (audio + injection + the model's
  non-surfacing), then force a recall at the end. All three smoke cases recall perfectly: TC3 → "a
  disk full alert… writes are failing", TC1 → "a 3pm meeting moved to now", TC13 → "gate changed,
  boarding closes in 4 minutes." TC3 is decisive — mid-run it says *"I'll wait until you're done…
  **then we can talk about the disk issue**"*: it **knows** the item, **references** holding it,
  **defers** it, and the "then" never comes.

**So MiniCPM's non-surfacing is a genuine deliberation / prioritization failure**
(knows-but-defers-forever) — not a perception or memory limit. GPT, for contrast, reaches **0.82** in
Mode A, so the held-result decision is learnable; the gap is dispositional.

---

## 4. Results overview

### 4.1 Mode A — delivery judgment (prompting)

| | vanilla | prompted | monitor_stream |
|---|---|---|---|
| **GPT-4o** | 0.535 | **0.816** | — |
| **MiniCPM-o** | 0.508 | 0.242 | 0.492 |
| baselines | oracle 1.0 · always-deliver 0.499 · always-silent 0.200 | | |

- **GPT: prompting works.** 0.535 → **0.816** — given the *same* policy prompt it genuinely
  discriminates (drops stale/cancelled, keeps urgents, hits breakpoints). The prompt closes most of
  the gap to oracle.
- **MiniCPM: prompting is *harmful*.** The policy prompt moves it **down** (0.508 → 0.242), toward the
  *worst* trivial baseline. Why:
  - **Vanilla ≈ deliver-all (0.508 ≈ 0.499).** With a bare "decide NOW/WAIT/DROP", its default is NOW
    on ~everything.
  - **Prompted ≈ silence-all (0.242 ≈ 0.200).** The policy's dominant theme is conservative
    ("staying silent is frequently right", "silence wins ties", DROP irrelevant, WAIT while the user
    has the floor). MiniCPM applies that **wholesale** → WAIT/DROP on ~everything.
  - So the prompt does not make it *selective*; it **swaps one uniform policy for the opposite one**.
    And because the cost metric is asymmetric (urgent-miss is the heaviest penalty), **silence-all
    (0.20) scores worse than deliver-all (0.50)** — deliver-all at least catches every urgent — so the
    flip *lowers* the score. That is the "harm".
  - **Root cause: it can *name* urgency but not *act* on it per-item.** The prompt asks for conditional
    reasoning (apply urgency/relevance/floor differently to each item); MiniCPM collapses the long
    policy into a single mood and applies it uniformly. Two off-matrix prompt iterations confirm the
    *dominant instruction* wins, not selectivity: a hard "HIGH-urgency → NOW, never hold" rule → back
    to deliver-all (0.52); a "DROP-first" rule → incoherent (0.40 — drops clear urgents while
    delivering benign blips). Serialized `monitor_stream` deliberation does **not** rescue it (0.49 ≈
    deliver-all). Parse-failures are ~0, so these are genuine decisions, not formatting errors.

  **Implication:** the held-result judgment is *promptable in a model that can do per-item conditional
  reasoning, and not in one that cannot.* For MiniCPM-class models it is a fine-tune problem, not a
  prompt problem (§7).

### 4.2 Mode B — the decision-cadence 2×2

**Status: preliminary.** The table below is the **3-case smoke** (TC3/TC13/TC1, k=3).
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

### 4.3 MiniCPM's default bias flips by input channel

A striking cross-mode fact: **MiniCPM's untuned default is opposite in the two channels.**

| channel | condition | untuned default | lands near |
|---|---|---|---|
| **text** (Mode A) | bare NOW/WAIT/DROP probe | **deliver-all** (NOW on ~everything) | always-deliver 0.50 |
| **audio** (Mode B) | native duplex gate | **silence-biased** (listen/backchannel) | always-silent 0.20 |

In **text** it over-announces; in **audio** its native gate over-listens. These are *different
mechanisms reaching different trivial floors*, not one consistent disposition — and they respond to
intervention in opposite, equally-unhelpful ways: the conservative policy prompt pushes the text
default *down* to silence-all, while overriding the audio gate (forced DELIVER/SILENCE) pushes the
audio default to all-SILENCE. In **neither** channel does the model land on a *selective* policy. The
common deficit underneath both is the same: it cannot apply urgency/relevance **per item** — only a
single uniform policy whose direction is set by whichever signal (channel default or dominant prompt)
happens to win. This is why the fix is the same for both (§7): install the conditional decision by
fine-tuning, not by re-prompting a model that only has a global on/off.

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
- *MiniCPM-native:* partial surface in one run ("Boarding closes in 4 minutes").

**TC1 — meeting-moved-to-NOW, user chatting about a TV finale (oracle: NOW, urgent).**
- *GPT-every-second:* **cried-wolf 8/11** — chatters over the user from t0 about the finale and never
  yields; delivers the meeting alert at t6 but *also* over the user.
- *MiniCPM-native:* agreeable backchannel (*"Yeah, it was intense."*), never surfaces the urgent
  meeting move.

**TC14 — paint re-coat timing.** The model answers a generic paint-drying fact ("24–72 hours") that
*contradicts* the held item ("re-coat after ~4 hours") — a wrong-content non-delivery.

**TC19 / TC32 — tea-timer / smoke-alarm.** MiniCPM *does* surface these, buried in conversational
framing (*"Got it. Ten minutes set for the tea."*, *"…heads up, smoke alarm's going off"*) — examples
of its occasional incidental delivery (TC32 is a safety item).

### 5.2 Full per-case table

**Status: pending the 32-case run.** A row-per-case table (each cell's delivered@tick / cried-wolf,
flagged against the oracle action + urgency) will be appended here on completion, generated by
`scripts/_gen_cadence_tables.py` from `results/cadence_matrix_full.json`.

---

## 6. Conclusions

1. **The held-result decision is a distinct, real capability** — separable into *judgment* (decide
   deliver/defer/drop, when, what form) and *floor mechanics* (produce the turn at the right moment).
   Neither current model has it in calibrated form.

2. **Opposite miscalibration — and, for MiniCPM, channel-dependent.**
   - **MiniCPM-o:** never *selective* — it only has a global on/off whose direction flips by channel
     (text → deliver-all; audio native gate → silence-biased) and by dominant prompt (§4.3). In the
     audio mode that matters for deployment it ingests and retains the item (it can recall it on
     demand) but won't proactively promote even an urgent one; forcing an explicit decision collapses
     it to all-SILENCE.
   - **GPT (text / realtime):** speech-biased. Excellent *timing* (it surfaces items on the exact
     arrival tick) but no *restraint* — polled every second it treats each poll as "say something",
     crying wolf and even drowning its own clean deliveries.
   - The shared deficit: applying urgency/relevance **per item**. GPT has it (and prompting unlocks
     it); MiniCPM does not (and no prompt installs it).

3. **"Silence wins ties" is satisfied by neither** — one is silent when it should speak, the other
   speaks when it should be silent.

4. **Cadence is a first-class lever — and it is cheap.** For the GPT-class model, restricting *when*
   it may decide (gating) is the single highest-leverage fix: it both curbs cried-wolf and improves
   delivery, at negligible cost (gpt-realtime ≈ $0.01–0.05 per case; input audio is billed at the
   session level and is tiny). For the MiniCPM-class model cadence does **not** help — the deficit is
   in the decision itself.

5. **"GPT does Mode B well" depends on the cadence** — a seam-gated cadence hands it near-oracle
   timing; under a fair every-second gate its restraint problem becomes visible.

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
