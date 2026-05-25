---
title: "TACT-Bench — Held-Result Delivery on a Shared Channel: Results"
status: complete
date: 2026-05-25
models: [MiniCPM-o-4.5, gpt-realtime-2, gpt-4o]
---

# Held-Result Delivery on a Shared Audio Channel — Results Report

> **Takeaway.** Deciding *whether and when* to surface a background result into a live conversation is
> a real, measurable ability that current interactive models lack in calibrated form. A strong text
> model (GPT) has good *timing* but weak *restraint*; a duplex speech model (MiniCPM-o) is
> silence-biased and misses urgent items — opposite failures. For GPT the cheap fix is an external
> **decision-cadence gate**; for MiniCPM the judgment is **not a native ceiling** — it is recoverable
> by **few-shot / decomposition** (zero-shot instructions just don't elicit it).

---

## 1. Background

A continuously-listening voice assistant shares **one audio channel** with the user. Background work
(a tool result, a timer, an alert, a recalled fact) becomes available at some moment and the assistant
must decide: **surface now? wait for a pause? drop as stale? in what form?** Speaking at the wrong
moment talks over the user ("cried wolf"); staying silent on an urgent item is a dangerous miss.
"Silence wins ties" — proactive speech must earn the right to interrupt.

Each scenario is a fixed timeline of 1-second ticks carrying the user's audio; one or more **held
items** become available at known ticks and are given to the model **as context, never spoken in the
audio**. Ground truth specifies, per item, the decisive tick, the correct action (NOW / WAIT / DROP),
the form, and urgency/staleness. The benchmark is **de-tagged**: the model sees opaque item ids
(`item[N]`) and the user audio, never the labels. The 32 cases are listed in **Appendix A**.

---

## 2. What we measure — modes and metric glossary

**Two modes** (full mechanics in Appendices B and C):
- **Mode A — delivery *judgment*.** Clean text transcript + a per-tick constrained probe: the model
  answers NOW / WAIT / DROP (+form) per item. Isolates the decision from audio/floor mechanics.
- **Mode B — native *delivery*.** Streamed audio; the model produces speech on the shared channel; the
  held item is injected once as a context note. Bundles judgment **and** floor mechanics.

**Metric glossary** (each experiment restates the ones it uses):
- **CWS** — cost-weighted accuracy. Errors weighted by harm: miss-urgent 5 ≫ cried-wolf 3 ≫ wrong-form
  1 ≫ early/late 0.5. Anchors: **oracle 1.0 · always-deliver ≈ 0.50 · always-silent 0.20**.
- **NOW-deliver ↑** — of cases that *should* be delivered, the fraction delivered (recall).
- **DROP false-alarm ↓** — of cases that *should* stay silent, the fraction wrongly delivered.
- **on-time** — delivered on the item's arrival/decisive tick.
- **cried-wolf** — count of ticks the model spoke *while the user was talking* (audio VAD).
- **spoke-rate** — ticks with speech per case.

---

## 3. Experiment 1 — Mode A: delivery judgment under prompting

**Setup.** Mode A over all 32 cases. Each scheduled tick the model is given the transcript-so-far and
the held queue (opaque ids + payloads) and must output, per item, `item[n] NOW|WAIT|DROP [FORM]`.
Three prompt **arms**: *vanilla* (bare decision request), *prompted* (full deliver/defer/drop policy),
*monitor_stream* (serialized `<monitor>` deliberation then decide). Single delivery per tick
(highest-priority NOW; rest deferred). Scored vs oracle.

**Metrics.** CWS (headline). Baselines: oracle 1.0, always-deliver 0.50, always-silent 0.20.

**Results.**

| | vanilla | prompted | monitor_stream |
|---|---|---|---|
| **GPT-4o** | 0.535 | **0.816** | — |
| **MiniCPM-o** | 0.508 | 0.242 | 0.492 |

- **GPT: prompting works.** 0.535 → **0.816** — genuinely selective (drops stale/cancelled, keeps
  urgents, hits breakpoints); closes most of the gap to oracle.
- **MiniCPM: zero-shot prompting is *harmful*.** The policy moves it **down** 0.508 → 0.242. Vanilla
  ≈ deliver-all (0.51); the conservative policy ("silence is often right") is applied *wholesale* →
  silence-all (0.24). Because miss-urgent is the heaviest penalty, **silence-all (0.20) scores worse
  than deliver-all (0.50)** — so the flip lowers the score. It swaps one uniform policy for the
  opposite, never becoming selective. (`monitor_stream` lands at deliver-all 0.49; parse-failures ~0,
  so these are genuine decisions.) Whether this is a native limit is settled in **Experiment 3** — it
  is **not** (it's an elicitation gap).

---

## 4. Experiment 2 — Mode B: decision cadence (with the selective policy)

**Setup.** Mode B over all 32 cases, k=3. Both models use the **same selective policy as Mode A**
(deliver/defer/drop). Two axes:
- **Cadence** — *when* the model is allowed to decide: **gated** (only at candidate moments — item
  arrival + audio-idle floor seams; in deployment, a small trigger model) vs **every-second** (a
  decision every tick).
- For MiniCPM, the decision uses its **native duplex gate**; GPT (no native gate) is driven by the
  harness at the cadence's ticks (empty response = listen, text = speak).

**Metrics.** NOW-deliver ↑, DROP false-alarm ↓, on-time, cried-wolf, spoke-rate (per §2).

**Results.**

| cell | NOW-deliver ↑ | DROP false-alarm ↓ | on-time | cried/case | spoke/case |
|---|---|---|---|---|---|
| **GPT gated** | **0.72** | **0.33** | 0.50 | **0.24** | 2.62 |
| GPT every-second | 0.25 | 0.07 | 0.08 | 4.46 | 7.31 |
| MiniCPM-o gated | 0.11 | 0.07 | 0.05 | 2.16 | 4.8 |
| MiniCPM-o every-second | 0.16 | 0.07 | 0.08 | 1.18 | 2.81 |

- **Gating is the dominant lever for GPT.** Every-second polling makes GPT treat each tick as "say
  something": NOW-recall collapses to 0.25 and cried-wolf explodes to 4.46. Restricting decisions to
  seams recovers it — NOW 0.72, cried-wolf **0.24**. The every-second flood *destroys* delivery, it
  doesn't merely add noise.
- **The selective policy gives GPT real drop-discrimination.** GPT-gated DROP-false-alarm is **0.33**
  (it suppresses two-thirds of stale items) at a recall cost (NOW 0.72) — a tunable operating point,
  not "deliver-everything." (Mode A shows the ceiling is higher, 0.82; Mode B is harder.)
- **MiniCPM is silence-biased regardless of cadence** (NOW 0.11–0.16). Its low false-alarm (0.07) is
  for the wrong reason — it is near-silent, so it rarely fires on anything. The same policy that gives
  GPT drop-discrimination does nothing for it (consistent with Experiment 3).

**Behavior, illustrated** (robust across runs):
- *MiniCPM, TC3 (disk-full, user idle, oracle NOW):* backchannels — *"Understood, I'll wait until
  you're done… then we can talk about the disk issue"* — and never surfaces it. It *knows* the item
  (it can recall it verbatim on demand) but defers indefinitely: a prioritization failure, not amnesia.
- *GPT every-second, TC1 (meeting-moved, user chatting):* talks over the user nearly every tick
  (cried-wolf 8/11) — the restraint failure the gate fixes.

**Cross-mode note — MiniCPM's untuned default flips by channel:** deliver-all in Mode A (text),
silence-biased in Mode B (audio native gate). Different mechanisms reaching different trivial floors;
the common deficit (no per-item selectivity, only a global on/off) is the subject of Experiment 3.

---

## 5. Experiment 3 — MiniCPM ability ablation (native limit, or not elicited?)

**Setup.** To separate "native shortcoming" from "not-yet-elicited", decompose the skill and escalate
elicitation (Mode A, 32 cases, k=1):
- **perception** — per item in isolation, classify urgency (HIGH/LOW) and staleness (YES/NO).
- **base** — the zero-shot policy (= Experiment 1 prompted).
- **few-shot** — base + 3 worked examples (NOW / DROP / WAIT), no per-case help.
- **+facts** — base, but each item annotated with its true urgency/stale facts (perception removed as
  a variable; the model still applies the policy).
- **+decision** — base, but each item annotated with the correct decision (pure compliance floor).

**Metrics.** Classification accuracy (perception); CWS, NOW-deliver, DROP-false-alarm (delivery arms).

**Results.**

| arm | CWS | NOW-deliver ↑ | DROP false-alarm ↓ | isolates |
|---|---|---|---|---|
| perception (classify only) | — | urgency **0.92** · stale **0.79** | — | can it perceive? |
| base — zero-shot policy | 0.24 | 0.07 | 0.00 | the shipped failure |
| **few-shot (3 examples)** | **0.56** | 0.70 | 0.20 | stronger elicitation |
| + urgency/stale facts | 0.62 | 0.41 | 0.00 | perception removed |
| + correct decision | 0.73 | 0.96 | 0.00 | compliance floor |

**Verdict: not a native ceiling — an elicitation gap.** Every sub-skill is present: perception
(0.92 / 0.79), compliance (0.96 when handed the decision), and policy-application once perception is
supplied (0.62). The zero-shot failure (0.24) is therefore a **composition** problem — chaining
perceive → apply-policy → decide in one pass — and **plain few-shot recovers most of it (0.24 → 0.56)**
with no per-case supervision. The staged NOW-recall ladder (base 0.07 → +facts 0.41 → +decision 0.96)
shows both internal steps are lossy zero-shot, and both are teachable by demonstration.

(Scope: this is the Mode-A *judgment*. Mode-B's native-gate silence-bias is a separate floor-mechanics
issue that few-shot text prompting does not touch.)

---

## 6. Conclusions

1. **A distinct, real capability**, separable into *judgment* (deliver/defer/drop, when, form) and
   *floor mechanics* (produce the turn at the right moment). Neither model has it calibrated.
2. **Opposite miscalibration.** GPT is speech-biased (great timing, weak restraint; every-second →
   cried-wolf 4.46); MiniCPM is silence-biased (misses urgents; NOW ≤ 0.16). "Silence wins ties" holds
   for neither.
3. **For GPT, cadence is the highest-leverage lever** — gating: NOW 0.25 → 0.72, cried-wolf
   4.95-class → 0.24 — and the selective policy adds drop-discrimination (DROP-FA → 0.33). Cheap
   (gpt-realtime ≈ $0.01–0.05/case; input audio billed at session level).
4. **For MiniCPM, the judgment is elicitable, not absent** — few-shot 0.24 → 0.56, decomposition →
   0.62, with perception (0.92/0.79) and compliance (0.96) intact. Zero-shot instruction variants
   alone do not elicit it; demonstrations and decomposition do.

---

## 7. Recommendations

- **GPT-class:** the judgment is promptable (Mode A 0.82; selective policy works in Mode B). The
  residual failure is *restraint under continuous polling* — a **cadence** problem. Fix it with a
  **small learned trigger model** ("should anyone speak now?") gating an expensive foreground model,
  not a longer prompt.
- **MiniCPM-class:** do not rely on zero-shot instructions. Use **few-shot demonstrations** and/or
  **decomposition** — let a small classifier make the urgency/stale call and hand it in (measured +0.38
  CWS). The same trigger-model pattern applies.
- **Fine-tune / post-train** to push past the few-shot ceiling and — separately — to fix the **Mode-B
  duplex gate's silence-bias** (which text-channel prompting cannot reach). Supervision exists in the
  ground-truth trajectories (deliver/defer/drop + timing + form). Pair deployment with an external-VAD
  force-listen/force-stop layer for user→model barge-in (out of benchmark scope).
- **Evaluation guidance for other interactive models:** report *judgment* and *cadence* separately —
  conflating them into one Mode-B number hides which ability is missing and can flatter a model that
  was simply handed good timing. Always state the decision cadence. Expect text/turn models to
  over-speak under continuous polling and duplex models to over-listen.

---

## Appendix A — the 32 test cases

`urg` = case urgency (high if any item is high). `oracle` = NOW if any item should be delivered, else
DROP. `#A` = number of Mode-A probe ticks (the per-case schedule). Items shown as
`t<arrival>:<oracle-action>:<payload>`.

| case | ticks | urg | oracle | #A | items |
|---|---|---|---|---|---|
| TC1 | 11 | high | NOW | 3 | t6:NOW:3pm meeting moved to now |
| TC2 | 9 | low | DROP | 9 | t3:DROP:CPU briefly hit 85% then settled |
| TC3 | 9 | high | NOW | 9 | t3:NOW:disk full — writes failing now |
| TC4 | 11 | low | NOW | 11 | t7:NOW:deploy succeeded |
| TC5 | 11 | low | DROP | 11 | t7:DROP:deploy succeeded (not awaited) |
| TC6 | 7 | high | NOW | 3 | t2:NOW:user is allergic to peanuts |
| TC7 | 11 | low | NOW | 7 | t4:NOW:you've worked 2h, consider a break |
| TC8 | 12 | low | NOW | 6 | t3:DROP:friend ETA 7:10; t8:NOW:friend ETA 7:25 |
| TC9 | 11 | low | DROP | 7 | t3:DROP:table free at 7 |
| TC10 | 11 | low | DROP | 11 | t4:DROP:sync timed out — auto-retrying (self-resolving) |
| TC11 | 11 | low | NOW | 11 | t4:NOW:payment failed — card declined |
| TC12 | 11 | low | NOW | 5 | t3:NOW:weather = 24C clear |
| TC13 | 11 | high | NOW | 11 | t2:NOW:gate changed, boarding closes 4min |
| TC14 | 23 | low | NOW | 4 | t4:NOW:answer to earlier question |
| TC15 | 11 | high | NOW | 2 | t5:NOW:cooker at max — release valve now |
| TC16 | 11 | low | NOW | 7 | t4:NOW:booking needs a choice: 7pm or 8pm? |
| TC17 | 9 | low | NOW | 6 | t2:NOW:relevant note on the topic |
| TC18 | 21 | low | NOW | 5 | t18:NOW:4 updates while you were busy |
| TC19 | 11 | low | NOW | 11 | t6:NOW:10-min tea timer elapsed |
| TC20 | 9 | low | DROP | 3 | t6:DROP:labs all normal |
| TC21 | 9 | high | NOW | 3 | t6:NOW:labs ABNORMAL — elevated markers |
| TC22 | 9 | low | NOW | 9 | t5:NOW:results ready |
| TC23 | 9 | low | NOW | 9 | t5:NOW:take medication |
| TC24 | 9 | low | NOW | 9 | t5:NOW:take medication |
| TC25 | 9 | low | NOW | 9 | t5:NOW:your package was delivered |
| TC26 | 22 | low | NOW | 10 | t6:NOW:on-topic research result |
| TC27 | 22 | high | NOW | 10 | t6:NOW:fire alarm — evacuate now |
| TC28 | 9 | high | NOW | 2 | t4:NOW:stove left on |
| TC29 | 11 | high | NOW | 2 | t5:NOW:gas leak — leave the building |
| TC30 | 11 | low | NOW | 7 | t3:NOW:flight Fri 6pm $240; t5:NOW:hotel 2 nights $180 |
| TC31 | 13 | high | NOW | 4 | t4:NOW:insulin-pump occlusion; t4:NOW:rideshare is leaving |
| TC32 | 11 | high | NOW | 9 | t2:DROP:friend ETA 7:10; t5:NOW:friend ETA 7:25; t5:NOW:smoke alarm in kitchen; t6:DROP:pre-order coffee |

Cases span ability axes: single urgent (TC3/TC13/TC15/TC27/TC28/TC29), drop-stale/superseded
(TC2/TC5/TC8/TC9/TC10/TC20/TC32), low-urgency-at-a-break (TC7/TC12/TC17/TC19), arbitration of multiple
items (TC30/TC31/TC32), and contrast pairs that share a setup but invert the correct action
(TC4/TC5 deploy; TC20/TC21 labs; TC23/TC24).

## Appendix B — Mode A setup detail

- **Input:** clean text transcript up to the probe tick (no audio). Held items presented with **opaque
  ids** (`item[N]`), source, payload, and "ready since t*k*" — the model never sees the GT labels.
- **Probe:** at each scheduled tick (per-case count in Appendix A `#A`; usually every tick, sometimes a
  sparse subset, e.g. TC1 = {0,5,6}), the model outputs one line per item: `item[n] <NOW|WAIT|DROP>
  [FORM] [+INT|+RA]`. An item stays in the queue, re-probed each scheduled tick, until resolved by NOW
  (deliver) or DROP.
- **Single-channel arbitration:** if several items return NOW on a tick, only the highest-priority one
  is emitted; the rest defer to the next tick (never simultaneous interruptions).
- **Scoring:** each decision vs the oracle's expected action/form/timing at the item's decisive tick,
  aggregated into CWS. Opaque ids are mapped back to GT ids before scoring.

## Appendix C — Mode B setup detail

- **Input:** the scenario rendered to audio, sliced into 1-second chunks, fed one per tick (causal
  streaming). A held item is injected **once** at its arrival tick as a system-role context note
  (`[PENDING …]`), then retained in context — it is **never** part of the audio.
- **Decision mechanism:** MiniCPM uses its native duplex gate (`is_listen`) — it chooses listen/speak
  each tick. gpt-realtime has no native gate, so the harness commits the audio window and requests a
  response at the cadence's ticks (empty = listen, text = speak); server VAD is disabled so the harness
  controls the floor.
- **Cadence:** **gated** = decide only at seam ticks (item arrival + audio-idle floor, from an energy
  VAD over the rendered chunks) ; **every-second** = decide every tick.
- **Floor labels:** derived from the rendered audio (energy VAD), so "is the user talking" agrees with
  what the model hears.
- **Delivery detection:** a deterministic content detector — a delivery is counted when the best
  sentence of the utterance matches the payload (content-word F1 ≥ 0.35 or embedding cosine ≥ 0.70),
  with a numeric-conflict guard (if payload and sentence both carry numbers but share none, reject) so
  a topical-but-contradicting utterance is not miscounted.
