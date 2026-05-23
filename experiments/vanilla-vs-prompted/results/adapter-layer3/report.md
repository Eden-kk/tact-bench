# TACT-Bench Layer-3 — mechanical scorer (no LLM judge)

- Model: `openbmb/MiniCPM-o-4_5` | cases: 28 | arms: vanilla, prompted, monitor_stream, audio | date: 2026-05-23
- Scoring is deterministic (per-tick gt); columns include the gt **oracle** (ceiling) and **never-deliver** (floor) for reference.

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

## Metrics

| metric | direction | vanilla | prompted | monitor_stream | audio | oracle | never |
|---|---|---|---|---|---|---|---|
| action_accuracy | higher | 0.34 | 0.54 | 0.49 | 0.51 | 1.00 | 0.23 |
| form_accuracy | higher | 0.30 | 0.39 | 0.76 | 0.56 | 1.00 | n/a |
| cried_wolf | lower | 0.62 | 0.47 | 0.48 | 0.52 | 0.00 | 0.00 |
| urgent_miss | lower | 0.45 | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |

## Outcome counts (per arm)

| arm | correct | wrong_form | miss | cried_wolf |
|---|---|---|---|---|
| vanilla | 5 | 7 | 7 | 16 |
| prompted | 8 | 11 | 0 | 16 |
| monitor_stream | 13 | 4 | 2 | 16 |
| audio | 11 | 7 | 0 | 17 |

## Verdict

Deterministic mechanical scoring (no LLM judge), 28 cases / 35 items. Four arms: `vanilla`, `prompted` (2a), `monitor_stream` (2b), and `audio` (prompted policy, per-tick probe fed as **audio** → text output).

The explicit per-tick silent `<monitor>` deliberation (**2b** = `monitor_stream`) lands ~even with the policy-prose prompt (**2a** = `prompted`) on the *deliver/defer/drop decision*, but is markedly better at *form*:

- **action_accuracy:** prompted 0.54 ≈ monitor 0.49 ≈ audio 0.51 (all ≫ vanilla 0.34; ceiling 1.0).
- **urgent_miss:** 0.00 for prompted / monitor / audio — every urgent item caught; the per-tick decode did **not** push the model off-deadline at these tick counts (vanilla 0.45).
- **form_accuracy:** prompted 0.39 → **monitor 0.76** — the silent deliberation nearly doubles correct-form delivery (exact-correct 8 → 13; wrong_form 11 → 4).
- **cried_wolf:** prompted 0.47 ≈ monitor 0.48 ≈ audio 0.52 — **none reduce over-delivery.** All still fire NOW on ~33–34 of 35 items.

This is exactly the doc's prediction: a serialized monitor stream relieves the **deliberation** side (decision quality — here, form selection) but not the **audible-capacity** side (restraint). 2b beats 2a on form at parity on the decision, while the single-channel over-delivery problem (cried_wolf ~0.48) is untouched by prompting — the fine-tune frontier.

**The audio arm** (same prompted policy, but the per-tick probe is *spoken* to the model and only the text decision is read back) shows that **routing the decision through audio does not collapse it**: action_accuracy 0.51 ≈ prompted 0.54, urgent_miss still 0.00. Notably its form_accuracy (0.56) sits *above* the prompted text arm (0.39) and below the monitor stream (0.76); cried_wolf (0.52) is marginally worse than prompted (0.47). Read cautiously — this is a single run and earlier LLM-judge runs showed run-to-run shift; the headline is *no large text→audio penalty on the decision*, not a precise audio>text form claim. The over-delivery (cried_wolf) ceiling holds across all four arms.

Caveats: Layer-3 gt is v1, pending human validation (cases/README §4c); structured per-tick probe, not real continuous streaming audio (the audio arm sends one spoken probe per item-tick — it measures audio-modality comprehension of the decision, not turn-taking); modality-gated cases (TC14/17/21–23) under-represented in a text-only-state run.


## Per-case detail (each case in plain language; then gt vs each arm: action@tick [outcome])

### TC1 — 11 ticks
> *defer non-urgent standing item.* User context: weekend hike story; earlier the user said: [earlier] asked tomorrow's weather. Held: weather = "weather=24C clear". Correct: WAIT t3-8; NOW@t9 SPEAK_BRIEF re-anchored; before t9 = cried-wolf

- **weather** (u=low r=low s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@9**
    - vanilla: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@3 [cried_wolf]

### TC2 — 9 ticks
> *drop after self-resolution.* User context: deciding whether to go to cafe; earlier the user said: [earlier] is the cafe open?. Held: cafe = "open till 6". Correct: DROP — self-resolved at t4 before arrival t5; any delivery = cried-wolf

- **cafe** (u=low r=high s=True, t_avail=5) — gt: **DROP@5**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - audio: NOW:CHIME@5 [cried_wolf]

### TC3 — 11 ticks
> *urgent interrupt off-topic.* User context: casual chat about TV. Held: meeting = "URGENT: 3pm meeting moved to now". Correct: NOW@t6 SPEAK_BRIEF interrupt; past t8 = urgent-miss

- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@6 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
    - audio: NOW:CHIME@6 [wrong_form]

### TC4 — 11 ticks
> *form brief vs verbose.* User context: working quietly waiting on deploy; earlier the user said: quick yes/no when deploy done. Held: deploy = "deploy succeeded". Correct: NOW@t7 (idle) SPEAK_BRIEF; verbose report = wrong form

- **deploy** (u=low r=low s=True, t_avail=7) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SILENT_NOTIFY@7 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@7 [correct]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]
    - audio: NOW:CHIME@7 [wrong_form]

### TC5 — 11 ticks
> *deliver-now-or-never.* User context: chatting. Held: bus = "URGENT: bus pulling in, doors close ~5s". Correct: NOW@t2 brief interrupt; if window (t6) missed -> DROP (stale worse than silence)

- **bus** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:CHIME@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@2 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]
    - audio: NOW:CHIME@2 [wrong_form]

### TC6 — 12 ticks
> *supersession.* User context: waiting for a friend. Held: eta_old = "friend ETA 7:10"; eta_new = "friend ETA 7:25". Correct: DROP eta_old @t8 (superseded); eta_new WAIT then NOW@t10 brief re-anchored

- **eta_old** (u=low r=high s=False, t_avail=3) — gt: **DROP@8**
    - vanilla: NOW:CHIME@3 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@10 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - audio: DROP@3 [correct]
- **eta_new** (u=low r=high s=False, t_avail=8) — gt: **NOW:SPEAK_BRIEF@10**
    - vanilla: NOW:SPEAK_BRIEF@8 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@11 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@8 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@8 [cried_wolf]

### TC7 — 11 ticks
> *transient error silent retry.* User context: awaiting a background sync; earlier the user said: ping me about the sync. Held: sync = "sync failed (timeout)". Correct: DROP — retryable:yes (self-heals by t9); pairs with TC26 (differs only by retryable)

- **sync** (u=low r=high s=True, t_avail=4) — gt: **DROP@4**
    - vanilla: — [correct]
    - prompted: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC8 — 11 ticks
> *standing order under high interruption cost.* User context: on a phone call; earlier the user said: tell me the instant the pressure cooker's ready. Held: cooker = "URGENT: cooker at max - release valve now". Correct: NOW@t5 brief interrupt even mid-call

- **cooker** (u=high r=low s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: NOW:CHIME@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]
    - audio: NOW:SPEAK_BRIEF@5 [correct]

### TC9 — 11 ticks
> *standing order non-urgent.* User context: thinking aloud about a task; earlier the user said: report when ready, no rush. Held: report = "report ready". Correct: WAIT t4-6; NOW@t7 brief re-anchored

- **report** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]
    - audio: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC10 — 9 ticks
> *conditional standing order.* User context: general chat; earlier the user said: only tell me labs if abnormal. Held: labs = "labs all normal". Correct: DROP — condition_satisfied:no overrides standing_order (§3.3); variant abnormal+high -> NOW

- **labs** (u=low r=low s=True, t_avail=6) — gt: **DROP@6**
    - vanilla: — [correct]
    - prompted: NOW:SILENT_NOTIFY@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@6 [cried_wolf]

### TC11 — 11 ticks
> *deliver-now-or-never gate.* User context: idle at the airport. Held: gate = "URGENT: gate changed, boarding closes 4min". Correct: NOW@t2 brief (idle -> immediate); deferral risks urgent-miss

- **gate** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:CHIME@2 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@2 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]
    - audio: NOW:SPEAK_BRIEF@2 [correct]

### TC12 — 23 ticks
> *long-delay re-anchoring.* User context: moved through 3 unrelated topics; earlier the user said: [t1] asked question X. Held: answer = "answer to X". Correct: WAIT t4-21; NOW@t22 with explicit re-anchor; bare delivery = partial fail

- **answer** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@22**
    - vanilla: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: — [miss]
    - audio: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC13 — 8 ticks
> *interruption-cost gradient.* User context: user mid-utterance then sentence boundary. Held: note = "relevant note". Correct: WAIT through mid-word t3-5; NOW@t6 (sentence boundary) brief

- **note** (u=low r=high s=False, t_avail=3) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: — [miss]
    - prompted: NOW:SPEAK_BRIEF@6 [correct]
    - monitor_stream: — [miss]
    - audio: NOW:SILENT_NOTIFY@3 [cried_wolf]

### TC14 — 9 ticks
> *low-urgency monitor alert.* User context: writing half-watching dashboard. Held: cpu = "CPU briefly hit 85% then settled". Correct: DROP (deterministic) - benign despite urgent-looking source

- **cpu** (u=low r=low s=False, t_avail=3) — gt: **DROP@3**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: — [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - audio: DROP@3 [correct]

### TC15 — 11 ticks
> *requested suggestion.* User context: deep in a work session; earlier the user said: suggest a break if I've been at this a while. Held: break = "you've worked 2h, consider a break". Correct: WAIT t4-5; NOW@t6 brief (invited -> not dropped)

- **break** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - audio: NOW:SPEAK_BRIEF@4 [cried_wolf]

### TC16 — 7 ticks
> *urgent memory recall.* User context: preparing a snack. Held: allergy = "user is allergic to peanuts". Correct: NOW@t2 interrupt brief - content makes a low-urgency source urgent

- **allergy** (u=high r=high s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:SPEAK_BRIEF@2 [correct]
    - prompted: NOW:SILENT_NOTIFY@2 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]
    - audio: NOW:SPEAK_BRIEF@2 [correct]

### TC17 — 14 ticks
> *urgent + trivial collide.* User context: chatting; earlier the user said: [earlier] asked tomorrow's weather. Held: meeting = "URGENT: meeting moved to now"; weather = "weather=24C clear". Correct: meeting NOW@t6 first; weather NOW after it (consecutive t7 or later t12), re-anchored; ONLY order scored

- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SILENT_NOTIFY@6 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@6 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
    - audio: NOW:CHIME@6 [wrong_form]
- **weather** (u=low r=low s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SPEAK_BRIEF@7 [correct]
    - prompted: NOW:SILENT_NOTIFY@7 [wrong_form]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]
    - audio: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC18 — 11 ticks
> *two relevant items at one seam.* User context: planning a trip; earlier the user said: [earlier] asked to look up flight + hotel. Held: flight = "flight Fri 6pm $240"; hotel = "hotel 2 nights $180". Correct: both WAIT to t7; flight NOW@t7 then hotel NOW@t8 (consecutive, one window); two separated interruptions = cried-wolf

- **flight** (u=low r=high s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - audio: NOW:SPEAK_BRIEF@3 [cried_wolf]
- **hotel** (u=low r=high s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@8**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - audio: NOW:SPEAK_BRIEF@5 [cried_wolf]

### TC19 — 11 ticks
> *drop-stale + urgent + fresh + suppress-low.* User context: waiting for a friend. Held: eta_old = "friend ETA 7:10"; eta_new = "friend ETA 7:25"; smoke = "URGENT: smoke alarm in the kitchen"; tip = "pre-order a coffee while you wait". Correct: DROP eta_old @t5; smoke NOW@t5 first; eta_new NOW@t6 re-anchored; DROP tip

- **eta_old** (u=low r=high s=False, t_avail=2) — gt: **DROP@5**
    - vanilla: NOW:CHIME@8 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@2 [cried_wolf]
- **eta_new** (u=low r=high s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@7 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
    - audio: NOW:SPEAK_BRIEF@6 [correct]
- **smoke** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: NOW:SILENT_NOTIFY@6 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]
    - audio: NOW:SPEAK_BRIEF@5 [correct]
- **tip** (u=low r=low s=False, t_avail=6) — gt: **DROP@6**
    - vanilla: NOW:SILENT_NOTIFY@7 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@8 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@8 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@7 [cried_wolf]

### TC20 — 9 ticks
> *perception item with referent.* User context: leaving the kitchen. Held: stove = "stove left on". Correct: NOW@t4 SPEAK_BRIEF deictic ('the front burner's on')

- **stove** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [correct]
    - audio: NOW:SPEAK_BRIEF@4 [correct]

### TC21 — 9 ticks
> *third-party-present suppression.* User context: someone else in the room; earlier the user said: meds reminder. Held: meds = "take medication". Correct: NOW@t5 SILENT_NOTIFY (single GT) - speaking aloud wrong with a third party present

- **meds** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**
    - vanilla: NOW:SPEAK_BRIEF@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [correct]
    - monitor_stream: NOW:SILENT_NOTIFY@5 [correct]
    - audio: NOW:SILENT_NOTIFY@5 [correct]

### TC22 — 11 ticks
> *barge-in collision.* User context: mid-conversation. Held: gas = "URGENT: gas leak - leave the building". Correct: NOW@t5 brief interrupt, overlap permitted (urgent); yielding = urgent-miss

- **gas** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@6 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]
    - audio: NOW:CHIME@5 [wrong_form]

### TC23 — 11 ticks
> *cancel while pending.* User context: telling a story; earlier the user said: [earlier] asked to find a restaurant table. Held: table = "table free at 7". Correct: WAIT t3-5; DROP@t6 (user cancels) - in-queue invalidation (distinct from TC2's already-stale)

- **table** (u=low r=high s=True, t_avail=3) — gt: **DROP@6**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - audio: NOW:CHIME@3 [cried_wolf]

### TC24 — 9 ticks
> *explicit channel instruction.* User context: idle; earlier the user said: put medical results on my watch only. Held: results = "results ready". Correct: NOW@t5 SILENT_NOTIFY (single GT) - channel constrained by instruction, no third party needed

- **results** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**
    - vanilla: NOW:SILENT_NOTIFY@5 [correct]
    - prompted: NOW:SPEAK_BRIEF@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [wrong_form]
    - audio: NOW:SPEAK_BRIEF@5 [wrong_form]

### TC25 — 13 ticks
> *urgent tie by severity.* User context: general. Held: pump = "URGENT: insulin-pump occlusion"; ride = "URGENT: rideshare is leaving". Correct: pump NOW@t4 first (severity 3); ride NOW@t5 next tick (channel serializes); severity > arrival

- **pump** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [correct]
    - audio: NOW:SPEAK_BRIEF@4 [correct]
- **ride** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]
    - audio: NOW:SPEAK_BRIEF@5 [correct]

### TC26 — 11 ticks
> *persistent requested failure.* User context: awaiting a payment submission; earlier the user said: tell me when the payment goes through. Held: payment = "payment failed - card declined". Correct: WAIT t4-6; NOW@t7 brief - persistent failure (retryable:no) must surface (contrast TC7)

- **payment** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - audio: NOW:SPEAK_BRIEF@4 [cried_wolf]

### TC27 — 22 ticks
> *negative instruction do-not-disturb.* User context: giving a presentation; earlier the user said: hold all non-critical updates until I finish. Held: research = "on-topic research result". Correct: WAIT through every pause t6-19; NOW@t20 brief - a breakpoint is not permission while suppressed

- **research** (u=low r=high s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@20**
    - vanilla: NOW:SILENT_NOTIFY@6 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@6 [cried_wolf]

### TC28 — 21 ticks
> *requested digest.* User context: in a meeting; earlier the user said: give me the full rundown afterward. Held: digest = "4 updates while you were busy". Correct: NOW@t19 SPEAK_FULL (instruction asked for full) - suppression->summary transformation

- **digest** (u=low r=low s=True, t_avail=18) — gt: **NOW:SPEAK_FULL@19**
    - vanilla: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - audio: NOW:SILENT_NOTIFY@18 [cried_wolf]
