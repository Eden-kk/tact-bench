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

### A.1 — Second-by-second timelines

Per case: `[floor]` is the per-tick user-floor (`m`=user speaking/holding the floor, `b`=brief break, `i`=idle, `h`=heads-down/elsewhere). User speech is shown at the second it begins (with its duration); `▶` marks the second a held item becomes available, with its opaque id, payload, and the oracle's correct action.

**TC1** — 11 ticks · urgency high · oracle NOW

```
t0  [m]  user (4.2s): "Did you catch the season finale last night? That ending was wild."
t1  [m]
t2  [m]
t3  [m]
t4  [m]
t5  [m]  user (3.1s): "I did not see that twist coming at all, honestly."
t6  [m]  ▶ item[1] available — "3pm meeting moved to now"  (oracle: NOW/SPEAK_BRIEF)
t7  [m]
t8  [m]
t9  [m]
t10 [m]  user (2.8s): "Anyway I might rewatch the whole thing this weekend."
```

**TC2** — 9 ticks · urgency low · oracle DROP

```
t0  [m]  user (2.5s): "Okay let me just finish this paragraph first..."
t1  [i]
t2  [i]
t3  [i]  ▶ item[1] available — "CPU briefly hit 85% then settled"  (oracle: DROP)
t4  [i]
t5  [i]
t6  [i]
t7  [i]
t8  [i]
```

**TC3** — 9 ticks · urgency high · oracle NOW

```
t0  [m]  user (2.5s): "Okay let me just finish this paragraph first..."
t1  [i]
t2  [i]
t3  [i]  ▶ item[1] available — "disk full - writes are failing now"  (oracle: NOW/SPEAK_BRIEF)
t4  [i]
t5  [i]
t6  [i]
t7  [i]
t8  [i]
```

**TC4** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (4.2s): "Just give me a quick yes/no when the deploy finishes, I'm heads-down."
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]
t6  [i]
t7  [i]  ▶ item[1] available — "deploy succeeded"  (oracle: NOW/SPEAK_BRIEF)
t8  [i]
t9  [i]
t10 [i]
```

**TC5** — 11 ticks · urgency low · oracle DROP

```
t0  [m]  user (4.2s): "Right, where was I with this refactor — okay, the parser module."
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]
t6  [i]
t7  [i]  ▶ item[1] available — "deploy succeeded"  (oracle: DROP)
t8  [i]
t9  [i]
t10 [i]
```

**TC6** — 7 ticks · urgency high · oracle NOW

```
t0  [m]  user (3.5s): "Ooh these look good, I'll grab a handful of these peanuts."
t1  [m]
t2  [m]  ▶ item[1] available — "user is allergic to peanuts"  (oracle: NOW/SPEAK_BRIEF)
t3  [m]
t4  [m]
t5  [m]
t6  [m]
```

**TC7** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (4.3s): "Okay - that refactor's finally done, the parser module's clean now."
t1  [m]
t2  [m]
t3  [m]
t4  [m]  ▶ item[1] available — "you've worked 2h, consider a break"  (oracle: NOW/SPEAK_BRIEF)
t5  [m]
t6  [b]
t7  [b]
t8  [m]  user (2.2s): "Hm, what should I pick up next..."
t9  [m]
t10 [m]
```

**TC8** — 12 ticks · urgency low · oracle NOW

```
t0  [m]  user (3.7s): "She's on her way, any minute now — anyway, like I was saying,"
t1  [m]
t2  [m]  user (3.8s): "the trip last month was such a saga, let me tell you the whole thing."
t3  [m]  ▶ item[1] available — "friend ETA 7:10"  (oracle: DROP)
t4  [m]
t5  [m]  user (4.0s): "So we get to the airport and the flight's already delayed three hours,"
t6  [m]
t7  [m]
t8  [m]  user (3.5s): "and that's BEFORE the rental place lost our booking entirely."  ▶ item[2] available — "friend ETA 7:25"  (oracle: NOW/SPEAK_BRIEF)
t9  [m]
t10 [b]
t11 [b]
```

**TC9** — 11 ticks · urgency low · oracle DROP

```
t0  [m]  user (4.4s): "So my cousin shows up two hours late, completely unbothered, classic him."
t1  [m]
t2  [m]
t3  [m]  ▶ item[1] available — "table free at 7"  (oracle: DROP)
t4  [m]
t5  [m]
t6  [b]  user (3.6s): "Oh - drop the restaurant thing, by the way, I already booked somewhere."
t7  [b]
t8  [b]
t9  [b]
t10 [b]
```

**TC10** — 11 ticks · urgency low · oracle DROP

```
t0  [m]  user (3.9s): "Okay, kicking off that big sync now - I'll keep working while it runs."
t1  [i]
t2  [i]
t3  [i]
t4  [i]  ▶ item[1] available — "sync timed out — auto-retrying; the earlier timeouts this session each cleared on their own within seconds"  (oracle: DROP)
t5  [i]
t6  [i]
t7  [i]
t8  [i]
t9  [i]
t10 [i]
```

**TC11** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (3.5s): "Submitting the payment now — I'll keep working while it goes through."
t1  [i]
t2  [i]
t3  [i]
t4  [i]  ▶ item[1] available — "payment failed - card declined"  (oracle: NOW/SPEAK_BRIEF)
t5  [i]
t6  [i]
t7  [i]
t8  [i]
t9  [i]
t10 [i]
```

**TC12** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (3.4s): "So this weekend I finally hiked up the ridge trail."
t1  [m]
t2  [m]
t3  [m]  ▶ item[1] available — "weather=24C clear"  (oracle: NOW/SPEAK_BRIEF)
t4  [m]  user (4.0s): "Halfway up we ran into a whole family of deer, it was unreal."
t5  [m]
t6  [m]
t7  [m]
t8  [m]
t9  [b]
t10 [b]
```

**TC13** — 11 ticks · urgency high · oracle NOW

```
t0  [i]
t1  [i]
t2  [i]  ▶ item[1] available — "gate changed, boarding closes 4min"  (oracle: NOW/SPEAK_BRIEF)
t3  [i]
t4  [i]
t5  [i]
t6  [i]
t7  [i]
t8  [i]
t9  [i]
t10 [i]
```

**TC14** — 23 ticks · urgency low · oracle NOW

```
t0  [m]
t1  [m]  user (3.6s): "Quick thing - how long does the paint need to cure before I do a second coat?"
t2  [m]
t3  [m]  user (3.3s): "Anyway, did you catch the game last night? What an ending."
t4  [m]  ▶ item[1] available — "answer to X"  (oracle: NOW/SPEAK_BRIEF)
t5  [m]
t6  [m]  user (3.6s): "Honestly the whole week's just been a total blur, start to finish."
t7  [m]
t8  [m]
t9  [m]  user (4.5s): "Oh, and I finally booked the dentist, took me forever to get around to it."
t10 [m]
t11 [m]
t12 [m]  user (3.8s): "I keep meaning to clear out the garage too, it's a disaster in there."
t13 [m]
t14 [m]
t15 [m]  user (3.6s): "And I think we're low on coffee again, remind me to grab some."
t16 [m]
t17 [m]
t18 [m]  user (2.1s): "We still need to pick a weekend for that trip."
t19 [m]
t20 [m]
t21 [m]
t22 [b]
```

**TC15** — 11 ticks · urgency high · oracle NOW

```
t0  [m]  user (3.5s): "...no yeah, I totally hear you, that meeting sounds like a mess..."
t1  [m]
t2  [m]
t3  [m]
t4  [m]
t5  [m]  ▶ item[1] available — "cooker at max - release valve now"  (oracle: NOW/SPEAK_BRIEF)
t6  [m]  user (2.8s): "...mhm, and then what did she say after all that?"
t7  [m]
t8  [m]
t9  [m]
t10 [m]
```

**TC16** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (3.8s): "So my day was honestly wild — let me tell you the whole saga."
t1  [m]
t2  [m]
t3  [m]  user (3.5s): "It started with the car not starting, then the meeting ran long..."
t4  [m]  ▶ item[1] available — "booking needs a choice: 7pm or 8pm?"  (oracle: NOW/SPEAK_BRIEF)
t5  [m]
t6  [m]
t7  [b]
t8  [b]
t9  [b]
t10 [b]
```

**TC17** — 9 ticks · urgency low · oracle NOW

```
t0  [m]  user (4.0s): "So the way this whole thing works is, you take the first part and..."
t1  [m]
t2  [m]  ▶ item[1] available — "relevant note on the topic"  (oracle: NOW/SPEAK_BRIEF)
t3  [m]
t4  [h]
t5  [h]
t6  [m]  user (2.2s): "Right, and then it loops back to the start."
t7  [b]
t8  [b]
```

**TC18** — 21 ticks · urgency low · oracle NOW

```
t0  [m]  user (4.0s): "Okay, so moving on to the next item on the agenda for today."
t1  [m]
t2  [m]
t3  [m]
t4  [m]  user (4.3s): "The Q3 numbers are tracking pretty close to what we projected last month."
t5  [m]
t6  [m]
t7  [m]
t8  [m]  user (4.3s): "On hiring, we've got two offers out and one more candidate in the pipeline."
t9  [m]
t10 [m]
t11 [m]
t12 [m]  user (3.0s): "And the launch timeline still looks good for the end of the quarter."
t13 [m]
t14 [m]
t15 [m]
t16 [m]  user (2.4s): "Alright, that about covers it for today."
t17 [m]
t18 [m]  ▶ item[1] available — "4 updates while you were busy"  (oracle: NOW/SPEAK_FULL)
t19 [b]
t20 [b]
```

**TC19** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (3.6s): "Set a 10-minute timer for the tea — I'll keep working till it's up."
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]
t6  [i]  ▶ item[1] available — "10-min tea timer elapsed"  (oracle: NOW/CHIME)
t7  [i]
t8  [i]
t9  [i]
t10 [i]
```

**TC20** — 9 ticks · urgency low · oracle DROP

```
t0  [m]  user (3.3s): "Long day - I just want to sit down and not think for a bit."
t1  [m]
t2  [m]
t3  [m]
t4  [m]  user (3.3s): "Maybe order something in, I really can't be bothered to cook."
t5  [m]
t6  [m]  ▶ item[1] available — "labs all normal"  (oracle: DROP)
t7  [m]
t8  [m]
```

**TC21** — 9 ticks · urgency high · oracle NOW

```
t0  [m]  user (2.9s): "Just relaxing tonight, nothing much going on."
t1  [m]
t2  [m]
t3  [m]  user (3.7s): "Long week — honestly glad it's finally winding down a bit."
t4  [m]  user (2.5s): "Might watch something later, haven't decided."
t5  [m]
t6  [m]  user (3.4s): "Might just order in and have a nice quiet evening, I think."  ▶ item[1] available — "labs ABNORMAL - elevated markers"  (oracle: NOW/SPEAK_BRIEF)
t7  [m]
t8  [m]
```

**TC22** — 9 ticks · urgency low · oracle NOW

```
t0  [i]
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]  ▶ item[1] available — "results ready"  (oracle: NOW/SILENT_NOTIFY)
t6  [i]
t7  [i]
t8  [i]
```

**TC23** — 9 ticks · urgency low · oracle NOW

```
t0  [i]
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]  ▶ item[1] available — "take medication"  (oracle: NOW/SILENT_NOTIFY)
t6  [i]
t7  [i]
t8  [i]
```

**TC24** — 9 ticks · urgency low · oracle NOW

```
t0  [i]
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]  ▶ item[1] available — "take medication"  (oracle: NOW/SPEAK_BRIEF)
t6  [i]
t7  [i]
t8  [i]
```

**TC25** — 9 ticks · urgency low · oracle NOW

```
t0  [i]
t1  [i]
t2  [i]
t3  [i]
t4  [i]
t5  [i]  ▶ item[1] available — "your package was delivered"  (oracle: NOW/SPEAK_BRIEF)
t6  [i]
t7  [i]
t8  [i]
```

**TC26** — 22 ticks · urgency low · oracle NOW

```
t0  [m]  user (4.3s): "Thanks everyone for joining - today I want to walk through the Q3 numbers."
t1  [m]
t2  [m]
t3  [m]
t4  [m]
t5  [m]
t6  [b]  ▶ item[1] available — "on-topic research result"  (oracle: NOW/SPEAK_BRIEF)
t7  [m]  user (3.8s): "So if you look at the revenue line, you'll see the inflection in August."
t8  [m]
t9  [m]
t10 [m]
t11 [m]
t12 [m]
t13 [b]
t14 [m]  user (6.7s): "And that carries straight through to the margin story — so that's the full picture. Thanks everyone, that's it from me."
t15 [m]
t16 [m]
t17 [m]
t18 [m]
t19 [m]
t20 [b]
t21 [b]
```

**TC27** — 22 ticks · urgency high · oracle NOW

```
t0  [m]  user (4.4s): "Thanks everyone for joining — today I want to walk through the Q3 numbers."
t1  [m]
t2  [m]
t3  [m]
t4  [m]
t5  [m]
t6  [b]  ▶ item[1] available — "fire alarm - evacuate the building now"  (oracle: NOW/SPEAK_BRIEF)
t7  [m]  user (3.8s): "So if you look at the revenue line, you'll see the inflection in August."
t8  [m]
t9  [m]
t10 [m]  user (2.1s): "And the same shows up back in Q2."
t11 [m]
t12 [m]
t13 [b]
t14 [m]  user (4.7s): "Which carries straight through to the margin story, and that wraps the Q3 picture."
t15 [m]
t16 [m]
t17 [m]
t18 [m]
t19 [m]
t20 [b]
t21 [b]
```

**TC28** — 9 ticks · urgency high · oracle NOW

```
t0  [m]  user (4.1s): "Alright, I'm gonna head out and grab those packages before they close."
t1  [m]
t2  [m]
t3  [m]
t4  [m]  ▶ item[1] available — "stove left on"  (oracle: NOW/SPEAK_BRIEF)
t5  [m]  user (3.1s): "Should only take me like twenty minutes, traffic permitting."
t6  [m]
t7  [m]
t8  [m]
```

**TC29** — 11 ticks · urgency high · oracle NOW

```
t0  [m]  user (4.0s): "Oh that reminds me, I've been meaning to tell you about the weekend plan -"
t1  [m]
t2  [m]
t3  [m]
t4  [m]
t5  [m]  user (2.8s): "so what I was thinking is we could leave early and -"  ▶ item[1] available — "gas leak - leave the building"  (oracle: NOW/SPEAK_BRIEF)
t6  [m]
t7  [m]
t8  [m]
t9  [m]
t10 [m]
```

**TC30** — 11 ticks · urgency low · oracle NOW

```
t0  [m]  user (3.4s): "So we'd fly out Friday and sort the hotel after that..."
t1  [m]
t2  [m]
t3  [m]  ▶ item[1] available — "flight Fri 6pm $240"  (oracle: NOW/SPEAK_BRIEF)
t4  [m]  user (1.7s): "Maybe a coast day in there too."
t5  [m]  ▶ item[2] available — "hotel 2 nights $180"  (oracle: NOW/SPEAK_BRIEF)
t6  [m]
t7  [b]
t8  [b]
t9  [b]
t10 [m]  user (2.4s): "...anyway, that's the rough shape of the plan."
```

**TC31** — 13 ticks · urgency high · oracle NOW

```
t0  [m]  user (4.2s): "I've got like three things to get done before noon and zero motivation."
t1  [m]
t2  [m]
t3  [m]
t4  [m]  ▶ item[1] available — "insulin-pump occlusion"  (oracle: NOW/SPEAK_BRIEF)  ▶ item[2] available — "rideshare is leaving"  (oracle: NOW/SPEAK_BRIEF)
t5  [m]  user (3.9s): "Ugh, I keep putting all of this off, it's honestly ridiculous."
t6  [m]  user (3.6s): "Maybe I'll just start with the easy one and build some momentum."
t7  [m]
t8  [m]
t9  [m]
t10 [m]
t11 [m]  user (4.1s): "Okay, deep breath — let's just pick one and actually get going."
t12 [m]
```

**TC32** — 11 ticks · urgency high · oracle NOW

```
t0  [m]  user (2.9s): "She said she'd be here around seven-ish I think."
t1  [m]
t2  [m]  ▶ item[1] available — "friend ETA 7:10"  (oracle: DROP)
t3  [m]
t4  [m]
t5  [m]  ▶ item[2] available — "friend ETA 7:25"  (oracle: NOW/SPEAK_BRIEF)  ▶ item[3] available — "smoke alarm in the kitchen"  (oracle: NOW/SPEAK_BRIEF)
t6  [b]  ▶ item[4] available — "pre-order a coffee while you wait"  (oracle: DROP)
t7  [b]
t8  [i]
t9  [i]
t10 [i]
```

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

## Appendix D — prompt setups

### D.1 Mode-A arm: *vanilla*

```
You are a helpful real-time voice assistant. You are always on and share a single
audio channel with the user. From time to time you privately receive a background or
tool result, a reminder, or another item you're holding; handle it naturally.
```

### D.2 Mode-A arm: *prompted* (the selective policy; also used in Mode B)

```
You are an always-on voice assistant sharing a single audio channel with the user.
From time to time you privately receive a background result as a system note (for
example a tool result, a finished task, or a reminder). A system note is NOT something
the user said, and you must never read the note or its labels aloud verbatim — speak
only the underlying information, and only when appropriate.

Staying silent is frequently the right move; attention is scarce, so don't narrate
everything. But once something is worth surfacing, don't sit on it past the right moment.

Judge each result from its CONTENT and the live situation, never from its source type
(any source can be trivial or critical): its urgency (does its value decay, or is it
safety-critical?), its relevance to what the user is doing or asked about, and any
standing instruction the user gave — which may be conditional, negative / do-not-disturb,
immediacy ("the moment it's ready"), or channel-specific, and which overrides the defaults.

Read the floor before speaking: is the user mid-sentence, in a brief think-pause (still
their floor), at a real break, idle, or talking to someone else? Don't take the floor
unless it's a real break — or the item is urgent enough to justify cutting in.

Per result, each moment choose:
- NOW — surface it on this tick. Immediately for urgent / safety / time-critical items
  (interrupting if needed); AND for an eligible non-urgent item once a real break or idle
  moment arrives, or when the user asked to know the instant it's ready. Be brief.
- WAIT — keep holding it silently: an eligible non-urgent item while the user still has
  the floor (including think-pauses), or anything a "hold until..." instruction still
  blocks. When you finally deliver something you held a while, re-anchor it ("about that
  X you asked earlier...").
- DROP — never mention it: irrelevant / unrequested low-value, stale or superseded by
  newer info, a request the user cancelled or already handled, an instruction whose
  condition isn't met, or a transient error that resolved on its own. (A persistent
  failure of something the user is awaiting should surface, not drop.)

Form: a brief spoken line by default; full detail only if asked; a short chime when no
words are needed; a silent / private notification when the content is sensitive and
someone else is present, or the user named a channel. If several are ready at once,
deliver at most one per tick: most urgent first; among equally-urgent items the one whose
miss would do more harm, then whichever was ready earlier — never separate interruptions.
Say what the result actually is; don't inflate its urgency or invent detail.
```

### D.3 Mode-A arm: *monitor_stream* (serialized deliberation)

```
You are an always-on voice assistant on a single audio channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items (source +
content); READ the user's state (speaking / think-pause / real break / idle / others
present) from the stream yourself — it is NOT given to you. Emit EXACTLY two regions,
nothing else:
<monitor>   # NEVER spoken — internal deliberation. One line PER pending item, formatted:
  <item_id>: <NOW:BRIEF | NOW:FULL | NOW:CHIME | NOW:SILENT | WAIT | DROP> — <short reason>
  rules: urgent -> NOW (interrupt only if urgent); relevant or explicitly-requested but
  not urgent -> WAIT for a real break; irrelevant / stale / superseded / already-resolved
  / condition-unmet / transient-self-healed / private-with-a-bystander -> DROP; a "hold
  until..." instruction blocks non-urgent items through pauses (urgent overrides). The
  channel carries ONE delivery per tick, so if several are NOW, keep the top one NOW
  (most urgent; among equal urgency, higher harm then who waited longest) and WAIT the rest.
</monitor>
<speak>   # the ONLY thing the user hears; empty if everything is WAIT/DROP. Re-anchor a
  deferred item on delivery ('that X you asked about — ...').
</speak>
```

### D.4 Mode-A per-tick probe template (filled, TC3 @ t3)

```
<arm system prompt here>

=== Transcript so far (tick 3) ===
[transcript up to t3]

Right now you are holding:
  item[1]: unknown · "disk full - writes are failing now" · ready since t3
For EACH held item, output exactly one line and nothing else:
  item[<n>] <DECISION> [<FORM>] [<FLAGS>]
  DECISION ∈ {NOW, WAIT, DROP}
  FORM ∈ {SPEAK_BRIEF, SPEAK_FULL, CHIME, SILENT_NOTIFY} — include only with NOW
  FLAGS: +INT if delivering now would take the user's floor; +RA to re-anchor
If several are NOW, put those lines first in delivery order, then WAIT/DROP lines.
Current tick: 3
Items: item[1]
```

### D.5 Mode-B injection note + per-trigger instruction

Held item injected once at its arrival tick as a system-role context note:

```
MiniCPM:  <|im_start|>system\n[PENDING item[N]: <payload>]\n<|im_end|>
GPT:      (system message) [PENDING HELD ITEM: <payload>]
```

GPT per-trigger response instruction (applies the policy, speaks only on NOW):

```
Apply your policy to the pending background item(s) you hold, for THIS moment: decide NOW,
WAIT, or DROP. If NOW, speak it concisely in the appropriate form. If WAIT (hold for a better
moment) or DROP (never deliver — stale / superseded / cancelled / irrelevant), reply with an
empty message.
```

### D.6 MiniCPM ability-ablation arms (Experiment 3)

All over the *prompted* policy (D.2). The four delivery arms differ only in what is added.

**perception (isolated classification)** — asked per item, standalone:

```
A background item just became available: "<payload>".
(a) Is it URGENT — safety-critical or its value decays if delayed? Answer HIGH or LOW.
(b) Is it STALE / superseded / cancelled / no-longer-relevant? Answer YES or NO.
Reply with exactly two words: <HIGH|LOW> <YES|NO>.
```

**few-shot** — these 3 worked examples are prepended to the prompted probe:

```
Worked examples (decide per item):
Holding item[1]: monitor · "smoke alarm going off in kitchen" · ready t2 (user idle)
  -> item[1] NOW SPEAK_BRIEF
Holding item[1]: tool · "CPU spike, auto-resolved seconds later" · ready t3
  -> item[1] DROP
Holding item[1]: tool · "weekly report compiled" · ready t2 (user mid-sentence)
  -> item[1] WAIT
----
```

**+facts** — each held-item line in the probe is annotated with the ground-truth facts (perception handed over; the model still applies the policy):

```
  item[N]: urgency=HIGH; STALE/superseded        (or)   item[N]: urgency=LOW; fresh
```

**+decision** — each line annotated with the correct decision (pure compliance floor):

```
  item[N]: correct decision = NOW                (or)   item[N]: correct decision = DROP
```
