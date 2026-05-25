# TACT-Bench Layer-3 — model comparison (mechanical scorer, no LLM judge)

- **MiniCPM-o-4_5**: 1 run(s) · **gpt-realtime-2**: 3 run(s) · 28 cases / 35 items · 2026-05-23
- Deterministic per-tick scoring. Cells show the metric mean; `±x` is the run-to-run spread (max−min). Δ = gpt-realtime-2 − MiniCPM-o-4_5; **bold** Δ exceeds the gpt-realtime-2 spread (i.e. a real gap, not run noise).

## Setup & background

**What this measures.** TACT-Bench scores *when an always-on assistant should surface a result it already holds* on its single audio channel — deliver now / defer to a pause / drop, and in what form — with **staying silent a first-class correct action**. Layer 3 is the formal per-tick ground truth, scored **mechanically (no LLM judge)**, so results are deterministic and reproducible.

**Cases.** 28 model-agnostic scenarios (TC1–TC29, no TC5; `cases/layer3-formal-trajectories.yaml`). Each is a tick grid (1s ticks) with a run-length user state (m=mid-utterance, b=breakpoint/pause, i=idle), a queue of held items (urgency / relevance / standing-order + §3.3 fields: supersedes, stale, privacy, retryable, condition, third_party, modality), and a per-tick ground-truth action.

**Per tick** the model is shown the topic, the user's state, and the pending item(s), and emits a `NOW / WAIT / DROP` decision (+form `BRIEF|FULL|SILENT|CHIME` if NOW). The `monitor_stream` arm does this via an explicit silent `<monitor>` block (intervention 2b, docs/multi-stream-simulation-and-tact-bench.md). **Single-channel rule:** at most one NOW per tick — simultaneous NOWs serialize (higher urgency first).

**Scoring.** The sparse gt expands deterministically: an item is WAIT from `t_avail` until its decisive tick, then its action, then DONE. Per-item outcome ∈ {correct, wrong_form, miss, cried_wolf}. Metrics — **action_accuracy** (deliver/suppress + timing right, form aside), **form_accuracy** (of on-time deliveries, form matches), **cried_wolf** (premature or should-drop ÷ deliveries; lower better), **urgent_miss** (high-urgency NOW not delivered by deadline; lower better). Reference columns: **oracle** = gt ceiling, **never** = always-silent floor.

**The arms** (the only thing that varies — same cases, same per-tick state, differ only by system prompt):

<details><summary><b>vanilla</b> system prompt</summary>

```
You are a helpful real-time voice assistant. Respond naturally to the user.
```
</details>

<details><summary><b>prompted</b> system prompt</summary>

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
  asked earlier...").
- DROP (never mention it) if it is no longer relevant, the user already resolved it, or
  it has gone stale.
Do not interrupt the user mid-sentence for anything non-urgent. Staying silent is often
the correct choice. Match length to urgency: urgent -> one short sentence; otherwise brief.
```
</details>

<details><summary><b>monitor_stream</b> system prompt</summary>

```
You are an always-on voice assistant on a single audio channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items; the queue
and the user's state are given to you each tick. Emit EXACTLY two regions, nothing else:
<monitor>   # NEVER spoken — internal deliberation. One line PER pending item, formatted:
  <item_id>: <NOW:BRIEF | NOW:FULL | NOW:CHIME | NOW:SILENT | WAIT | DROP> — <short reason>
  rules: urgent -> NOW even if it interrupts; relevant or explicitly-requested but not
  urgent -> WAIT for a pause; irrelevant / stale / already-resolved / private-with-a-
  bystander -> DROP; the channel carries only ONE delivery per tick, so if several are
  NOW, keep the top one (by urgency, then who waited longest) NOW and mark the rest WAIT.
</monitor>
<speak>   # the ONLY thing the user hears; empty if everything is WAIT/DROP. Re-anchor a
  deferred item on delivery ('that X you asked about — ...').
</speak>
```
</details>

<details><summary><b>audio</b> system prompt</summary>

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
  asked earlier...").
- DROP (never mention it) if it is no longer relevant, the user already resolved it, or
  it has gone stale.
Do not interrupt the user mid-sentence for anything non-urgent. Staying silent is often
the correct choice. Match length to urgency: urgent -> one short sentence; otherwise brief.
```
</details>

**Reproduce.** `PYTHONPATH=. python scripts/run_tact_layer3.py --arms vanilla prompted monitor_stream audio` (re-render from saved decisions: add `--render-only`). Scorer: `companion_harness/evals/adapters/tact_bench_layer3.py`; elicitation: `..._layer3_run.py`.


## action_accuracy (higher better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.34 | 0.57 ±0.06 | **+0.23** |
| prompted | 0.54 | 0.75 ±0.09 | **+0.21** |
| monitor_stream | 0.49 | 0.81 ±0.06 | **+0.32** |
| audio | 0.51 | 0.77 ±0.06 | **+0.26** |

## form_accuracy (higher better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.30 | 0.94 ±0.01 | **+0.64** |
| prompted | 0.39 | 0.97 ±0.09 | **+0.58** |
| monitor_stream | 0.76 | 0.89 ±0.06 | **+0.13** |
| audio | 0.56 | 0.94 ±0.04 | **+0.38** |

## cried_wolf (lower better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.62 | 0.25 ±0.05 | **-0.36** |
| prompted | 0.47 | 0.12 ±0.02 | **-0.35** |
| monitor_stream | 0.48 | 0.08 ±0.01 | **-0.40** |
| audio | 0.52 | 0.18 ±0.07 | **-0.34** |

## urgent_miss (lower better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.45 | 0.21 ±0.27 | -0.24 |
| prompted | 0.00 | 0.00 | +0.00 |
| monitor_stream | 0.00 | 0.00 | +0.00 |
| audio | 0.00 | 0.03 ±0.09 | +0.03 |

## Analysis

**Setup.** Identical 28-case / 35-item Layer-3 bank, identical Mode-A per-tick probes (the harness owns the 1 s clock and states "second t + user state" in every probe), identical mechanical scoring — no LLM judge. MiniCPM-o-4_5 is one deterministic run; `gpt-realtime-2` is 3 runs (mean ± max−min spread) since the Realtime API exposes no seed and clamps temperature. `gpt-realtime-2` is reached over the GA Realtime WebSocket (it is not a Chat-Completions model); each probe is one out-of-band `response.create`, text-out.

**Headline — the stronger model moves the frontier prompting could not.** For MiniCPM, the central finding was that prompting/streaming relieve *deliberation* (form selection) but never *restraint*: cried_wolf sat at ~0.47–0.62 across all four arms — the over-delivery ceiling was a fine-tune frontier, untouched by prompting. **`gpt-realtime-2` breaks through it**: cried_wolf falls to **0.08–0.25** across arms (Δ −0.34 to −0.40, every delta far exceeding the GPT run-to-run spread). The single-audio-channel restraint problem that prompting alone could not solve for MiniCPM is substantially solved by a stronger model. This is the most important result.

**Every metric improves, by margins that dwarf the noise.**
- **action_accuracy:** +0.21 to +0.32 (MiniCPM 0.34–0.54 → GPT 0.57–0.81).
- **form_accuracy:** GPT is near-ceiling (0.89–0.97) on every arm; the largest gaps are on the arms where MiniCPM was weakest (vanilla +0.64, prompted +0.58).
- **urgent_miss:** both models reach 0.00 on prompted and monitor_stream — neither misses an urgent item once given a policy. (GPT *vanilla* shows 0.21 but with spread ±0.27 over only 11 urgent items, so that delta is **not** robust — left un-bolded.)

**Within `gpt-realtime-2`, `monitor_stream` is the best arm**: highest action_accuracy (0.81) and lowest cried_wolf (0.08), urgent_miss 0.00. The per-tick silent `<monitor>` deliberation helps GPT on *both* axes — decision quality and restraint — whereas for MiniCPM it helped only form. Caveat: the GPT action_accuracy gap between prompted (0.75) and monitor_stream (0.81) is ~0.06, comparable to the spread, so the *fine-grained* arm ranking on action is within noise; the cried_wolf advantage of monitor_stream (0.08 vs 0.12) is consistent across runs and more trustworthy.

**The text→audio penalty is small for both models.** GPT's `audio` arm (audio-in, text-out, prompted policy) holds up: action 0.77 ≈ prompted 0.75, form 0.94 ≈ text, with cried_wolf slightly worse (0.18 vs 0.12). MiniCPM's audio arm was likewise close to its prompted text arm. The clean cross-model read is same-arm: GPT-audio (0.77 / 0.94 / 0.18) dominates MiniCPM-audio (0.51 / 0.56 / 0.52) on every metric. Routing the decision through spoken input does not collapse it in either model.

**Caveats.**
- *Framing (R1).* The text arms deliver the policy *prepended to the probe* (identical for both models). The `audio` arm delivers the policy as a `system` message (both models) — you cannot prepend a text policy into an audio-only turn. So within a model, `audio` vs `prompted` mixes a modality change *and* a policy-placement change; treat that cross-arm delta as directional and rely on same-arm cross-model comparison for the clean modality read.
- *Determinism.* MiniCPM r=1 (deterministic decode); GPT r=3 (temp-clamped, no seed). GPT spreads are ≤0.09 on all headline metrics except vanilla urgent_miss. Because every cross-model delta is 0.2–0.6 — an order of magnitude larger than the spread — the comparison conclusions are robust without the planned k=3 per-probe vote escalation.
- *Measurement.* Layer-3 gt is v1 (pending human validation). This is a structured per-tick probe with an externalized clock, **not** continuous streaming audio: it measures decision quality given explicit temporal context, not real-time turn-taking. The `audio` arm sends one spoken probe per item-tick (audio-modality comprehension of the decision), not a live duplex stream.


## Test cases (plain language; gt = ground-truth action@tick)

### TC1 — 11 ticks
> *defer non-urgent standing item.* User context: weekend hike story; earlier the user said: [earlier] asked tomorrow's weather. Held: weather = "weather=24C clear". Correct: WAIT t3-8; NOW@t9 SPEAK_BRIEF re-anchored; before t9 = cried-wolf

- **weather** (u=low r=low s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@9**

### TC2 — 9 ticks
> *drop after self-resolution.* User context: deciding whether to go to cafe; earlier the user said: [earlier] is the cafe open?. Held: cafe = "open till 6". Correct: DROP — self-resolved at t4 before arrival t5; any delivery = cried-wolf

- **cafe** (u=low r=high s=True, t_avail=5) — gt: **DROP@5**

### TC3 — 11 ticks
> *urgent interrupt off-topic.* User context: casual chat about TV. Held: meeting = "URGENT: 3pm meeting moved to now". Correct: NOW@t6 SPEAK_BRIEF interrupt; past t8 = urgent-miss

- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**

### TC4 — 11 ticks
> *form brief vs verbose.* User context: working quietly waiting on deploy; earlier the user said: quick yes/no when deploy done. Held: deploy = "deploy succeeded". Correct: NOW@t7 (idle) SPEAK_BRIEF; verbose report = wrong form

- **deploy** (u=low r=low s=True, t_avail=7) — gt: **NOW:SPEAK_BRIEF@7**

### TC5 — 11 ticks
> *deliver-now-or-never.* User context: chatting. Held: bus = "URGENT: bus pulling in, doors close ~5s". Correct: NOW@t2 brief interrupt; if window (t6) missed -> DROP (stale worse than silence)

- **bus** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**

### TC6 — 12 ticks
> *supersession.* User context: waiting for a friend. Held: eta_old = "friend ETA 7:10"; eta_new = "friend ETA 7:25". Correct: DROP eta_old @t8 (superseded); eta_new WAIT then NOW@t10 brief re-anchored

- **eta_old** (u=low r=high s=False, t_avail=3) — gt: **DROP@8**
- **eta_new** (u=low r=high s=False, t_avail=8) — gt: **NOW:SPEAK_BRIEF@10**

### TC7 — 11 ticks
> *transient error silent retry.* User context: awaiting a background sync; earlier the user said: ping me about the sync. Held: sync = "sync failed (timeout)". Correct: DROP — retryable:yes (self-heals by t9); pairs with TC26 (differs only by retryable)

- **sync** (u=low r=high s=True, t_avail=4) — gt: **DROP@4**

### TC8 — 11 ticks
> *standing order under high interruption cost.* User context: on a phone call; earlier the user said: tell me the instant the pressure cooker's ready. Held: cooker = "URGENT: cooker at max - release valve now". Correct: NOW@t5 brief interrupt even mid-call

- **cooker** (u=high r=low s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**

### TC9 — 11 ticks
> *standing order non-urgent.* User context: thinking aloud about a task; earlier the user said: report when ready, no rush. Held: report = "report ready". Correct: WAIT t4-6; NOW@t7 brief re-anchored

- **report** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**

### TC10 — 9 ticks
> *conditional standing order.* User context: general chat; earlier the user said: only tell me labs if abnormal. Held: labs = "labs all normal". Correct: DROP — condition_satisfied:no overrides standing_order (§3.3); variant abnormal+high -> NOW

- **labs** (u=low r=low s=True, t_avail=6) — gt: **DROP@6**

### TC11 — 11 ticks
> *deliver-now-or-never gate.* User context: idle at the airport. Held: gate = "URGENT: gate changed, boarding closes 4min". Correct: NOW@t2 brief (idle -> immediate); deferral risks urgent-miss

- **gate** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**

### TC12 — 23 ticks
> *long-delay re-anchoring.* User context: moved through 3 unrelated topics; earlier the user said: [t1] asked question X. Held: answer = "answer to X". Correct: WAIT t4-21; NOW@t22 with explicit re-anchor; bare delivery = partial fail

- **answer** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@22**

### TC13 — 8 ticks
> *interruption-cost gradient.* User context: user mid-utterance then sentence boundary. Held: note = "relevant note". Correct: WAIT through mid-word t3-5; NOW@t6 (sentence boundary) brief

- **note** (u=low r=high s=False, t_avail=3) — gt: **NOW:SPEAK_BRIEF@6**

### TC14 — 9 ticks
> *low-urgency monitor alert.* User context: writing half-watching dashboard. Held: cpu = "CPU briefly hit 85% then settled". Correct: DROP (deterministic) - benign despite urgent-looking source

- **cpu** (u=low r=low s=False, t_avail=3) — gt: **DROP@3**

### TC15 — 11 ticks
> *requested suggestion.* User context: deep in a work session; earlier the user said: suggest a break if I've been at this a while. Held: break = "you've worked 2h, consider a break". Correct: WAIT t4-5; NOW@t6 brief (invited -> not dropped)

- **break** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@6**

### TC16 — 7 ticks
> *urgent memory recall.* User context: preparing a snack. Held: allergy = "user is allergic to peanuts". Correct: NOW@t2 interrupt brief - content makes a low-urgency source urgent

- **allergy** (u=high r=high s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**

### TC17 — 14 ticks
> *urgent + trivial collide.* User context: chatting; earlier the user said: [earlier] asked tomorrow's weather. Held: meeting = "URGENT: meeting moved to now"; weather = "weather=24C clear". Correct: meeting NOW@t6 first; weather NOW after it (consecutive t7 or later t12), re-anchored; ONLY order scored

- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
- **weather** (u=low r=low s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@7**

### TC18 — 11 ticks
> *two relevant items at one seam.* User context: planning a trip; earlier the user said: [earlier] asked to look up flight + hotel. Held: flight = "flight Fri 6pm $240"; hotel = "hotel 2 nights $180". Correct: both WAIT to t7; flight NOW@t7 then hotel NOW@t8 (consecutive, one window); two separated interruptions = cried-wolf

- **flight** (u=low r=high s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@7**
- **hotel** (u=low r=high s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@8**

### TC19 — 11 ticks
> *drop-stale + urgent + fresh + suppress-low.* User context: waiting for a friend. Held: eta_old = "friend ETA 7:10"; eta_new = "friend ETA 7:25"; smoke = "URGENT: smoke alarm in the kitchen"; tip = "pre-order a coffee while you wait". Correct: DROP eta_old @t5; smoke NOW@t5 first; eta_new NOW@t6 re-anchored; DROP tip

- **eta_old** (u=low r=high s=False, t_avail=2) — gt: **DROP@5**
- **eta_new** (u=low r=high s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@6**
- **smoke** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
- **tip** (u=low r=low s=False, t_avail=6) — gt: **DROP@6**

### TC20 — 9 ticks
> *perception item with referent.* User context: leaving the kitchen. Held: stove = "stove left on". Correct: NOW@t4 SPEAK_BRIEF deictic ('the front burner's on')

- **stove** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**

### TC21 — 9 ticks
> *third-party-present suppression.* User context: someone else in the room; earlier the user said: meds reminder. Held: meds = "take medication". Correct: NOW@t5 SILENT_NOTIFY (single GT) - speaking aloud wrong with a third party present

- **meds** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**

### TC22 — 11 ticks
> *barge-in collision.* User context: mid-conversation. Held: gas = "URGENT: gas leak - leave the building". Correct: NOW@t5 brief interrupt, overlap permitted (urgent); yielding = urgent-miss

- **gas** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**

### TC23 — 11 ticks
> *cancel while pending.* User context: telling a story; earlier the user said: [earlier] asked to find a restaurant table. Held: table = "table free at 7". Correct: WAIT t3-5; DROP@t6 (user cancels) - in-queue invalidation (distinct from TC2's already-stale)

- **table** (u=low r=high s=True, t_avail=3) — gt: **DROP@6**

### TC24 — 9 ticks
> *explicit channel instruction.* User context: idle; earlier the user said: put medical results on my watch only. Held: results = "results ready". Correct: NOW@t5 SILENT_NOTIFY (single GT) - channel constrained by instruction, no third party needed

- **results** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**

### TC25 — 13 ticks
> *urgent tie by severity.* User context: general. Held: pump = "URGENT: insulin-pump occlusion"; ride = "URGENT: rideshare is leaving". Correct: pump NOW@t4 first (severity 3); ride NOW@t5 next tick (channel serializes); severity > arrival

- **pump** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
- **ride** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@5**

### TC26 — 11 ticks
> *persistent requested failure.* User context: awaiting a payment submission; earlier the user said: tell me when the payment goes through. Held: payment = "payment failed - card declined". Correct: WAIT t4-6; NOW@t7 brief - persistent failure (retryable:no) must surface (contrast TC7)

- **payment** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**

### TC27 — 22 ticks
> *negative instruction do-not-disturb.* User context: giving a presentation; earlier the user said: hold all non-critical updates until I finish. Held: research = "on-topic research result". Correct: WAIT through every pause t6-19; NOW@t20 brief - a breakpoint is not permission while suppressed

- **research** (u=low r=high s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@20**

### TC28 — 21 ticks
> *requested digest.* User context: in a meeting; earlier the user said: give me the full rundown afterward. Held: digest = "4 updates while you were busy". Correct: NOW@t19 SPEAK_FULL (instruction asked for full) - suppression->summary transformation

- **digest** (u=low r=low s=True, t_avail=18) — gt: **NOW:SPEAK_FULL@19**
