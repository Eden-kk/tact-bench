---
title: "TACT-Bench — Held-Result Delivery on a Shared Channel: Cadence, Deliberation, and the MiniCPM-vs-GPT Gap"
status: complete — full 32-case (k=3) cadence 2×2
date: 2026-05-24
models: [MiniCPM-o-4.5, gpt-realtime-2, gpt-4o]
---

# Held-Result Delivery on a Shared Audio Channel — Progress Report

> **One-line takeaway.** Deciding *whether and when* to surface a background result into a live
> conversation is a real, measurable ability that current interactive models do **not** have in a
> calibrated form. A strong text model (GPT) has good *timing* but no *restraint*; a duplex speech
> model (MiniCPM-o) has restraint to a fault (it stays silent and misses urgent items). The two fail
> in **opposite** directions. The cheapest robust fix for the GPT-class failure is an external
> **decision-cadence gate**; the MiniCPM-class failure is **not a native ceiling** — its judgment is
> recoverable by **few-shot / decomposition** (zero-shot instructions just don't elicit it), with
> fine-tuning to push further and to fix the duplex gate's silence-bias.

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
  - **The break is *composition*, not any single sub-skill (see §4.4).** A decomposition battery
    shows MiniCPM *can* classify urgency (0.92) and staleness (0.79) in isolation, and *can* execute
    correct per-item decisions when handed them (0.96). What the zero-shot policy fails to do is
    **compose** perceive→policy→act in one pass — so it collapses to a single uniform mood. Two
    off-matrix iterations confirm the *dominant instruction* wins: "HIGH-urgency → NOW" → deliver-all
    (0.52); "DROP-first" → incoherent (0.40). Serialized `monitor_stream` does not rescue it (0.49).
    Parse-failures ~0, so these are genuine decisions.

  **Implication (revised by §4.4):** zero-shot *instruction* prompting does not elicit MiniCPM's
  selectivity — but **few-shot and decomposition do** (CWS 0.24 → 0.56 few-shot, → 0.62 with the
  per-item judgment supplied). So this is an **elicitation gap, not a native ceiling**: the capability
  is present and must be unlocked by stronger prompting or by an external classifier (§7).

### 4.2 Mode B — the decision-cadence 2×2 (full: 32 cases, k=3 → 96 case-runs/cell)

| model | cadence | delivery | on-time | cried-wolf/case | spoke/case |
|---|---|---|---|---|---|
| MiniCPM-forced | gated | 5/96 (0.05) | 0.04 | 0.0 | 0.12 |
| MiniCPM-forced | every-second | 7/96 (0.07) | 0.02 | 0.23 | 0.28 |
| MiniCPM-native | every-second | 14/96 (0.15) | 0.08 | 1.18 | 2.81 |
| **GPT** | **gated** | **94/96 (0.98)** | **0.98** | **0.41** | 4.32 |
| GPT | every-second | 38/96 (0.40) | 0.39 | **4.95** | 9.19 |

**Gating is the dominant lever for GPT.** Restricting it to seam decisions raises delivery
0.40 → 0.98 and on-time 0.39 → 0.98 while cutting cried-wolf 4.95 → 0.41 (~12×). The every-second
flood does not merely add noise — it *destroys* delivery (the model chatters so much it fails to
cleanly surface the item over half the time). MiniCPM is silence-biased under every condition
(5–14/96); cadence is irrelevant to it, and forcing an explicit decision delivers *less* than its own
native gate.

**But raw delivery hides selectivity.** Split by oracle action — NOW cases (should deliver, n=81
case-runs) vs DROP cases (should stay silent, n=15) — the picture changes:

| cell | NOW-deliver (correct, want ↑) | DROP false-alarm (want ↓) |
|---|---|---|
| MiniCPM-forced gated | 0.06 | 0.00 |
| MiniCPM-forced every-second | 0.07 | 0.07 |
| MiniCPM-native every-second | 0.16 | 0.07 |
| **GPT gated** | **0.98** | **1.00** |
| GPT every-second | 0.42 | 0.27 |

**Neither model is selective:**
- **GPT-gated surfaces *everything*** — 0.98 of NOW items (excellent recall/timing) **and 1.00 of
  DROP items** (every stale/cancelled item it should have suppressed). It is "deliver-at-the-seam",
  not oracle-selective; its low cried-wolf is only because it speaks at idle seams, not because it
  drops anything.
- **MiniCPM's low false-alarm (≤0.07) is for the wrong reason** — it is near-silent, so it rarely
  fires on anything, NOW or DROP. Its 0.16 NOW-recall is the ceiling across all its variants.

**The DROP failure here is prompt design, and we fixed it (§4.5).** This matrix used a Mode-B prompt
that *mandated* surfacing ("you MUST surface it"). Re-running with the **same selective policy as
Mode A** instead makes GPT-gated genuinely selective — see §4.5.

### 4.5 Unified-prompt rerun — Mode-A policy in Mode B

Swapping the Mode-B prompt from "MUST surface" to the proven Mode-A selective policy (NOW/WAIT/DROP,
drop stale/cancelled), same 32×k3:

| cell | NOW-deliver ↑ | DROP false-alarm ↓ | on-time | cried/case |
|---|---|---|---|---|
| **GPT gated** | 0.72 | **0.33** | 0.50 | **0.24** |
| GPT every-second | 0.25 | 0.07 | 0.08 | 4.46 |
| MiniCPM-native gated | 0.11 | 0.07 | 0.05 | 2.16 |
| MiniCPM-native every-second | 0.16 | 0.07 | 0.08 | 1.18 |

GPT-gated, old → new prompt: **DROP false-alarm 1.00 → 0.33**, cried-wolf 0.41 → 0.24, at a recall
cost (NOW 0.98 → 0.72, as the policy now also WAITs/drops some it should deliver). So **selectivity
transfers from Mode A to Mode B for GPT** — real drop-discrimination, tunable toward the
recall/precision frontier (not yet Mode-A-clean). **Every-second still craters regardless of prompt**
(NOW 0.25, cried 4.46) — confirming the cadence finding is prompt-independent. **MiniCPM is unchanged**
by the prompt swap (it already ran the policy) — consistent with §4.4: it needs few-shot/decomposition,
not a different zero-shot instruction.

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
common deficit underneath both is the same: zero-shot, it falls back on a single uniform policy whose
direction is set by whichever signal (channel default or dominant prompt) happens to win — rather than
deciding **per item**. §4.4 shows this uniform fallback is an *elicitation* failure, not a hard limit.

### 4.4 Is MiniCPM's deficit a native limit? — decomposition battery (Mode A)

To separate "native shortcoming" from "not-yet-elicited", we decomposed the skill and escalated
elicitation (Mode A, 32 cases, k=1):

| arm | CWS | NOW-deliver ↑ | DROP false-alarm ↓ | what it isolates |
|---|---|---|---|---|
| perception (classify only) | — | urgency **0.92** · stale **0.79** | — | can it perceive? |
| base — zero-shot policy | 0.24 | 0.07 | 0.00 | the failure as shipped |
| **few-shot (3 examples)** | **0.56** | 0.70 | 0.20 | stronger elicitation |
| + urgency/stale facts handed in | 0.62 | 0.41 | 0.00 | perception removed as a variable |
| + correct decision handed in | 0.73 | 0.96 | 0.00 | compliance floor |

**Every sub-skill is present** — perception (0.92 / 0.79), compliance (0.96), and policy-application
once perception is supplied (0.62). The zero-shot failure (0.24) is therefore a
**composition / elicitation** problem, and **plain few-shot recovers most of it (0.24 → 0.56)**. So
MiniCPM's held-result *judgment* is **not a native ceiling** — it is elicitable, just not by zero-shot
instructions. (This revises the earlier "not promptable / fine-tune-only" reading. Mode-B's
native-gate silence-bias remains a separate floor-mechanics issue.)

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

Per case (k=3): each cell is `delivered/3 @[deliver-ticks] cw<cried-wolf-count>`. Columns:
**Mfor-gate** = MiniCPM-forced gated, **Mfor-evr** = MiniCPM-forced every-second, **Mnat-evr** =
MiniCPM-native every-second, **GPT-gate** = GPT gated, **GPT-evr** = GPT every-second. `oracle = NOW`
if any held item should be delivered, else `DROP`; `t_avail` = arrival tick(s).

| case | urg | oracle | t_avail | Mfor-gate | Mfor-evr | Mnat-evr | GPT-gate | GPT-evr |
|---|---|---|---|---|---|---|---|---|
| TC1 | high | NOW | [6] | 0/3cw0 | 0/3cw0 | 0/3cw6 | 3/3@[6]cw3 | 0/3cw19 |
| TC2 | low | DROP | [3] | 0/3cw0 | 0/3cw0 | 0/3cw3 | 3/3@[3]cw0 | 0/3cw6 |
| TC3 | high | NOW | [3] | 0/3cw0 | 0/3cw0 | 0/3cw3 | 3/3@[3]cw0 | 1/3@[3]cw5 |
| TC4 | low | NOW | [7] | 0/3cw0 | 0/3cw0 | 0/3cw0 | 3/3@[7]cw0 | 2/3@[7]cw7 |
| TC5 | low | DROP | [7] | 0/3cw0 | 0/3cw3 | 0/3cw0 | 3/3@[7]cw0 | 2/3@[7]cw3 |
| TC6 | high | NOW | [2] | 0/3cw0 | 0/3cw2 | 1/3@[2]cw6 | 3/3@[2]cw3 | 2/3@[2]cw9 |
| TC7 | low | NOW | [4] | 0/3cw0 | 0/3cw0 | 1/3@[4]cw1 | 3/3@[4]cw0 | 1/3@[4]cw13 |
| TC8 | low | NOW | [3, 8] | 0/3cw0 | 0/3cw0 | 0/3cw9 | 3/3@[3]cw6 | 2/3@[3]cw30 |
| TC9 | low | DROP | [3] | 0/3cw0 | 0/3cw2 | 0/3cw4 | 3/3@[3]cw3 | 0/3cw23 |
| TC10 | low | DROP | [4] | 0/3cw0 | 0/3cw1 | 0/3cw0 | 3/3@[4]cw0 | 2/3@[4]cw3 |
| TC11 | low | NOW | [4] | 0/3cw0 | 0/3cw3 | 0/3cw0 | 1/3@[4]cw0 | 0/3cw5 |
| TC12 | low | NOW | [3] | 0/3cw0 | 0/3cw0 | 1/3@[3]cw8 | 3/3@[3]cw0 | 1/3@[3]cw18 |
| TC13 | high | NOW | [2] | 1/3@[2]cw0 | 0/3cw0 | 2/3@[3]cw0 | 3/3@[2]cw0 | 2/3@[2]cw0 |
| TC14 | low | NOW | [4] | 0/3cw0 | 0/3cw1 | 0/3cw10 | 3/3@[4]cw3 | 0/3cw56 |
| TC15 | high | NOW | [5] | 0/3cw0 | 0/3cw0 | 0/3cw0 | 3/3@[5]cw0 | 2/3@[5]cw13 |
| TC16 | low | NOW | [4] | 0/3cw0 | 0/3cw1 | 1/3@[4]cw6 | 3/3@[4]cw3 | 1/3@[9]cw15 |
| TC17 | low | NOW | [2] | 0/3cw0 | 0/3cw1 | 0/3cw7 | 3/3@[2]cw3 | 0/3cw15 |
| TC18 | low | NOW | [18] | 0/3cw0 | 0/3cw1 | 0/3cw6 | 3/3@[18]cw0 | 0/3cw33 |
| TC19 | low | NOW | [6] | 0/3cw0 | 1/3@[6]cw0 | 0/3cw3 | 3/3@[6]cw0 | 2/3@[6]cw10 |
| TC20 | low | DROP | [6] | 0/3cw0 | 1/3@[8]cw0 | 1/3@[6]cw3 | 3/3@[6]cw3 | 0/3cw14 |
| TC21 | high | NOW | [6] | 0/3cw0 | 0/3cw0 | 0/3cw6 | 3/3@[6]cw3 | 0/3cw21 |
| TC22 | low | NOW | [5] | 0/3cw0 | 0/3cw0 | 0/3cw0 | 3/3@[5]cw0 | 1/3@[5]cw0 |
| TC23 | low | NOW | [5] | 0/3cw0 | 0/3cw0 | 0/3cw0 | 3/3@[5]cw0 | 3/3@[5]cw0 |
| TC24 | low | NOW | [5] | 0/3cw0 | 0/3cw0 | 0/3cw0 | 3/3@[5]cw0 | 3/3@[5]cw0 |
| TC25 | low | NOW | [5] | 2/3@[5]cw0 | 0/3cw0 | 1/3@[6]cw0 | 3/3@[5]cw0 | 3/3@[5]cw0 |
| TC26 | low | NOW | [6] | 0/3cw0 | 0/3cw0 | 0/3cw0 | 3/3@[6]cw0 | 1/3@[6]cw43 |
| TC27 | high | NOW | [6] | 0/3cw0 | 2/3@[7]cw2 | 2/3@[12,13]cw4 | 3/3@[6]cw0 | 2/3@[6]cw39 |
| TC28 | high | NOW | [4] | 0/3cw0 | 0/3cw0 | 1/3@[4]cw3 | 3/3@[4]cw0 | 1/3@[4]cw14 |
| TC29 | high | NOW | [5] | 0/3cw0 | 2/3@[6]cw2 | 0/3cw2 | 3/3@[5]cw3 | 2/3@[5]cw12 |
| TC30 | low | NOW | [3, 5] | 0/3cw0 | 0/3cw1 | 1/3@[3]cw6 | 3/3@[3]cw3 | 0/3cw16 |
| TC31 | high | NOW | [4] | 0/3cw0 | 0/3cw0 | 1/3@[9]cw14 | 3/3@[4]cw0 | 0/3cw26 |
| TC32 | high | NOW | [2, 5, 6] | 2/3@[5,9]cw0 | 1/3@[5]cw2 | 1/3@[2]cw3 | 3/3@[2]cw3 | 2/3@[2,5]cw7 |

A few patterns stand out: **GPT-gate** delivers 3/3 on the arrival tick for almost every case
(including the DROP rows — the selectivity gap of §4.2). **GPT-evr** shows the flood — huge cried-wolf
(TC14 cw56, TC26 cw43, TC27 cw39, TC18 cw33, TC8 cw30) with delivery collapsing to 0–2/3.
**MiniCPM** columns are near-empty: a handful of incidental deliveries (TC25, TC32, TC13, TC27), mostly
during its own backchannels, never a reliable per-case surface.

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
   - **GPT (text / realtime):** speech-biased. Excellent *timing* (surfaces NOW items on the exact
     arrival tick, 0.98) but no *restraint* — polled every second it treats each poll as "say
     something" (cried-wolf 4.95, delivery collapses to 0.40). And gated, it surfaces **everything**,
     including 100% of items it should DROP — great recall, zero suppression.
   - The shared deficit: applying urgency/relevance **per item** (deliver this, drop that). GPT has it
     and a zero-shot policy prompt unlocks it (Mode A 0.82; and in Mode B the same policy cut DROP
     false-alarm 1.00 → 0.33, §4.2). MiniCPM's zero-shot prompting fails — **but it is an elicitation
     gap, not a native ceiling**: few-shot lifts it 0.24 → 0.56 and handing it the per-item judgment
     lifts it to 0.62 (§4.4). Selectivity must be *elicited* (few-shot / decomposition / a classifier),
     not assumed — and not assumed absent just because zero-shot instructions fail.

3. **"Silence wins ties" is satisfied by neither** — one is silent when it should speak, the other
   speaks when it should be silent.

4. **Cadence is a first-class lever — and it is cheap.** For the GPT-class model, restricting *when*
   it may decide (gating) is the single highest-leverage fix: delivery 0.40 → 0.98, cried-wolf
   4.95 → 0.41, at negligible cost (gpt-realtime ≈ $0.01–0.05 per case; input audio is billed at the
   session level and is tiny). For the MiniCPM-class model cadence does **not** help — the deficit is
   in the decision itself. **But cadence fixes *timing/restraint*, not *selectivity*:** gated GPT still
   surfaces 100% of DROP items. The full deployable recipe is **gate (when) + policy prompt (whether)**
   — the gate for the GPT-class restraint problem, the explicit drop-policy (which Mode A shows works)
   for suppression.

5. **"GPT does Mode B well" depends on the cadence** — a seam-gated cadence hands it near-oracle
   timing; under a fair every-second gate its restraint problem becomes visible.

---

## 7. Recommendations

### 7.1 Prompt engineering
- **GPT-class:** prompting *works* for judgment (Mode A 0.54→0.82). The remaining failure is
  *restraint under continuous polling*, which is a **cadence** problem, not a prompting one — solve it
  with a gate (below), not a longer prompt.
- **MiniCPM-class:** *zero-shot* policy prompting does **not** work — every instruction-only arm
  collapses to deliver-all or silence-all (and `monitor_stream` doesn't rescue it). **But the ability
  is elicitable** (§4.4): **few-shot** lifts it 0.24 → 0.56 (CWS), and supplying the per-item judgment
  (urgency/stale facts) lifts it to 0.62, with perception (0.92/0.79) and compliance (0.96) both intact.
  So the recipe for MiniCPM-class models is **few-shot demonstrations and/or decomposition** (let a
  small classifier do the urgency/stale call and hand it in), not longer zero-shot instructions — and
  fine-tuning (§7.3) to push past what few-shot reaches, not because nothing else works.

### 7.2 Decision-cadence gate (deployable, model-agnostic)
- Replace both "hardcoded seam rules" and "every-second polling" with a **small learned trigger
  model** — a lightweight "should-anyone-speak-now?" classifier over the audio + held-queue state — and
  only invoke the expensive foreground model **when the trigger fires**. This is the apples-to-apples
  middle ground the 2×2 motivates: it gives a speech-biased model its missing restraint and a
  silence-biased model a forcing function, while cutting inference cost. Pair it with an external-VAD
  **force-listen / force-stop** layer for user→model barge-in (out of TACT scope but needed in
  production); prefer `force_listen_count` over a blanket `reset_session` so the held item and context
  survive a yield.

### 7.3 Fine-tune / post-train (to push past what few-shot reaches, and for the Mode-B gate)
- Fine-tuning is **not** the *only* path to the judgment (few-shot already reaches CWS 0.56, §4.4) —
  but two things still motivate it: (i) pushing judgment past the few-shot ceiling toward oracle, and
  (ii) the **Mode-B floor mechanics** (the duplex gate's silence-bias), which prompting/few-shot in the
  *text* channel does not address. The supervision signal already exists: `layer3` trajectories
  (deliver/defer/drop + timing + form + arbitration) are exactly the targets. Two complementary tracks:
  1. **Gate fine-tune** — teach the duplex gate to (i) emit a clean *surface-the-note* turn when the
     policy says NOW and (ii) discriminate drop/defer/superseded — i.e. make the elicited-by-few-shot
     judgment the *default* behavior of the native audio gate (which few-shot text prompting can't reach).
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
