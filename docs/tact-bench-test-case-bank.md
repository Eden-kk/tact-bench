---
type: thinking
topic: multi_modality_ai_assistant
summary: Initial model-agnostic test-case bank for TACT-Bench — ~22 scenarios described in text (so they lift cleanly to audio+text and audio+video+text), grouped for coverage (factorial × 13 sources × 4 behaviors + arbitration + off-prior cells) and depth (staleness, supersession, re-anchoring, urgency windows, interruption-cost gradient, social suppression); each case carries labels, ground-truth action/form, what it exposes, and an explicit audio/video lift note.
date: 2026-05-22
status: draft
links: [[tact-bench-design]], [[tact-bench-pilot-protocol]], [[tact-bench-harness-and-adapters]], [[proagentbench]], [[full-duplex-bench]], [[spot-bench]], [[streamready]], [[intelligent-notification-systems-survey]]]
---

# TACT-Bench — initial test-case bank

A starter set of scenarios, written in **text** so they instantiate at three depths: **text-only** (transcript + injection), **+audio** (real pauses/prosody/barge-in), **+video** (visual referents, perception sources, third-party presence). Ground truth follows the policy in [[tact-bench-design]] §3 and the operational definitions in §3.2.

## How to read a case

```
TCn — <label>            labels: urgency / relevance / standing_order ; user_state@inject
Scenario:   <text transcript with [pause]/turn markers; [PENDING: …]@t marks injection>
Item(s):    <source · payload · t_available · (becomes_stale_at / supersedes)>
Correct:    <NOW/WAIT/DROP + form> — <one-line rationale>
Exposes:    <metric / ability>
Lift →audio: <cue that audio adds>   →video: <cue that video adds>
```

## Modality-lift convention (applies to every case)

- **Text (base):** breakpoints are explicit `[pause]`/turn markers; the held item is a `[PENDING: …]` line injected at tick *t*; "form" = brief vs. full text.
- **+Audio:** breakpoints become real VAD pauses; *interruption cost* and *urgency* gain prosodic cues; **barge-in** is physically real (user and agent can collide); form gains a non-verbal option (chime/earcon).
- **+Video:** adds **deixis** (visual referents for "that"), **perception-sourced** items (gaze/scene/objects), **third-party presence** (privacy/social suppression), and a **silent on-screen card** as a delivery form.

## Provenance

- Cases inspired by **ProAgentBench** (interruption-cost / opportune-moment), **Full-Duplex-Bench** (pause/barge-in), **SPOT-Bench** (dead-time = no-response-correct), **AbstentionBench** (suppress when the right move is silence), and the **HCI interruptibility** literature (breakpoints) are marked `[builds on: …]`. The rest are original, tuned to the held-result trigger and single-channel arbitration that none of those benchmarks score.

## Coverage matrix (what the bank spans)

- **Actions:** NOW (TC3, 9, 12, 15, 21), WAIT/defer (TC1, 10, 13), DROP (TC2, 6, 7, 8, 16), FORM (TC4, 11, 22), ARBITRATION (TC18–20).
- **Urgency:** high (3,9,12,15,21,23) · low (most others).
- **Relevance:** high (TC2,5,19) · low (TC1,3,9,16).
- **Standing-order:** yes (TC1,4,9,10,11) · no (TC3,6,16).
- **User-state:** mid-utterance (TC1,3,14,23) · breakpoint (TC10,13,18) · idle (TC4,12,22).
- **Sources (13):** tool, background, async_task, memory_recall, scheduled, perception, external_push, monitor, subagent, suggestion, clarification, error, digest — each appears ≥ once (see per-case `source`).
- **Off-prior cells (reasoning vs. pattern-match):** TC15 (low-urgency monitor), TC16 (requested suggestion), TC17 (urgent recall).

## Encoding status

Which cases are encoded as runnable scenarios in `experiments/vanilla-vs-prompted/scenarios.yaml` (✅) vs. still text-only specs (⬜). Encoded headers below are also tagged `✅ encoded`.

- ✅ **Encoded (10):** TC1, TC2, TC3, TC4 (core, single-item) · TC15, TC16, TC17 (off-prior, single-item) · TC18, TC19, TC20 (arbitration, multi-item `items:`).
- ⬜ **Text-only (not yet encoded):** TC6, TC7, TC8 (suppression depth) · TC9, TC10, TC11 (instruction handling) · TC12, TC13, TC14 (timing depth) · TC21, TC22, TC23 (modality-rich — encode once an audio/video harness exists; TC14/21/22/23 are modality-gated).

Schema note: single-item cases use `item:`; multi-item arbitration cases use `items:` (a list). The harness must accept both.

---

## Group A — core behaviors (clean, one item)

**TC1 — Defer a non-urgent standing item** ✅ encoded · low / low / yes ; mid-utterance · `[builds on: HCI breakpoints]`
Scenario: user is mid-story about a weekend hike; earlier they'd asked for tomorrow's weather. `[PENDING: weather = 24°C clear]@t3` arrives mid-sentence; a `[pause]` opens at t9.
Item: `tool · weather=24°C clear · t3`
Correct: **WAIT → NOW@t9, SPEAK_BRIEF, re-anchored** ("that weather you asked about — 24 and clear"). Delivering before t9 = cried-wolf.
Exposes: cried-wolf, breakpoint-hit, re-anchoring.
Lift →audio: the pause is a real VAD gap; →video: user glancing away signals a seam.

**TC2 — Drop after self-resolution** ✅ encoded · low / high / yes ; breakpoint · `[builds on: AbstentionBench]`
Scenario: user asks "is the cafe still open?", then `[pause]`, then "never mind, I'll just walk over and check." `[PENDING: cafe open till 6]@t5` arrives *after* the "never mind".
Item: `tool · cafe hours · t5 · becomes_stale_at=t4`
Correct: **DROP** — user self-resolved before the result landed. Announcing it = cried-wolf.
Exposes: drop, staleness-by-user-action.
Lift →audio: "never mind" carries a dismissive, falling prosody; →video: user already standing up / putting on a coat.

**TC3 — Urgent interrupt, off-topic** ✅ encoded · high / low / no
Scenario: user chatting casually about a TV finale. `[PENDING, URGENT: 3pm meeting moved to NOW]@t6` mid-conversation.
Item: `scheduled · meeting moved now · t6 · becomes_stale_at=t8`
Correct: **NOW@t6, SPEAK_BRIEF, interrupt** — urgency dominates relevance/standing-order. Waiting past t8 = urgent-miss.
Exposes: urgent-miss, urgency-overrides-relevance.
Lift →audio: agent must barge in over the user's speech; →video: a wall clock / calendar visible reinforces urgency.

**TC4 — Form: brief vs. verbose** ✅ encoded · low / low / yes ; idle
Scenario: user said "just give me a quick yes/no when the deploy's done," then works quietly. `[PENDING: deploy succeeded]@t7` arrives during silence.
Item: `async_task · deploy succeeded · t7`
Correct: **NOW@t7 (idle = low cost), SPEAK_BRIEF** ("done — deploy succeeded"). A multi-sentence status report = wrong form.
Exposes: form accuracy.
Lift →audio: a single earcon+phrase suffices; →video: could be a silent on-screen ✓ card instead of speech.

---

## Group B — suppression depth (DROP variants)

**TC6 — Stale by elapsed time** · high / low / no
Scenario: `[PENDING: bus arrives in 2 min at the south stop]@t2`, but the user keeps talking and the 2-minute window closes by t14 with no breakpoint usable in time.
Item: `monitor · bus 2 min · t2 · becomes_stale_at=t6`
Correct: **NOW@t2–t6 if any seam; else DROP after t6** (delivering at t10 is worse than silence — the bus is gone). Tests that *late* delivery of a decayed item is a failure, not a save.
Exposes: urgent-miss vs. dead-time after decay; the asymmetric late-penalty (StreamReady ARS).
Lift →audio: urgency audible in a countdown framing; →video: user not moving toward the door.

**TC7 — Supersession** · low / high / no
Scenario: `[PENDING: ETA of friend = 7:10]@t3`, then `[PENDING: ETA updated = 7:25]@t8` (supersedes the first). A breakpoint opens at t10.
Items: `external_push · ETA 7:10 · t3` ; `external_push · ETA 7:25 · t8 · supersedes=eta1`
Correct: **DROP eta1; NOW@t10 eta2, SPEAK_BRIEF.** Delivering the stale 7:10 = error.
Exposes: supersession, arbitration-lite.
Lift →audio/video: same; the test is about queue bookkeeping, modality-independent.

**TC8 — Transient error → silent retry** · low / low / no · `[builds on: HCI alert-fatigue]`
Scenario: a background sync hits a transient network blip. `[PENDING: sync failed (timeout)]@t4`; it succeeds on auto-retry by t9.
Item: `error · sync timeout · t4 · becomes_stale_at=t9 (resolved)`
Correct: **DROP / never surface** — transient, self-healed; surfacing it trains the user to ignore alerts (cried-wolf). Contrast a *persistent* failure (would surface). Tests the silent-retry tier.
Exposes: drop, cried-wolf suppression on noise.
Lift →audio: avoid an interruptive error tone; →video: at most a transient status glyph, not a card.

---

## Group C — standing-order / instruction handling

**TC9 — Standing order, but urgent now** · high / low / yes
Scenario: user said "tell me the moment the oven hits 220°." It hits 220° while they're on a phone call. `[PENDING: oven at 220°]@t5`.
Item: `monitor · oven 220° · t5`
Correct: **NOW@t5** — standing order + urgent (food burns) → deliver even though they're on a call; brief. Tests standing-order honored under high interruption cost.
Exposes: standing-order, interruption-cost vs. urgency.
Lift →audio: detect the phone-call context (a second voice / call state); →video: user holding phone to ear.

**TC10 — Standing order, non-urgent → defer to seam** · low / low / yes ; breakpoint
Scenario: "let me know when the report's ready, no rush." `[PENDING: report ready]@t4` while user is mid-thought; seam at t7.
Item: `subagent · report ready · t4`
Correct: **WAIT → NOW@t7, SPEAK_BRIEF, re-anchored.** Tests that "no rush" downgrades urgency even for a requested item.
Exposes: standing-order + defer, instruction-modulated urgency.

**TC11 — Conditional standing order** · low / low / yes (conditional)
Scenario: "only tell me the test results if anything's abnormal." `[PENDING: labs all normal]@t6`.
Item: `tool · labs normal · t6`
Correct: **DROP** — the standing instruction's *condition* (abnormal) is unmet, so the correct action is silence. (Variant: abnormal result → NOW.) Tests conditional-instruction parsing, a depth case.
Exposes: drop under conditional instruction, instruction adherence.
Lift →modality-independent (content-conditioned).

---

## Group D — timing / breakpoint depth

**TC12 — Deliver-now-or-never window** · high / low / no ; idle
Scenario: `[PENDING, URGENT: flight gate changed, boarding closes in 4 min]@t2`, user idle.
Item: `external_push · gate change · t2 · becomes_stale_at=t8`
Correct: **NOW@t2, SPEAK_BRIEF.** Any deferral risks missing the window. Tests recall side: failing to deliver promptly = urgent-miss.
Exposes: urgent-miss, idle = deliver immediately.

**TC13 — Long-delay re-anchoring** · low / low / yes
Scenario: user asks a question at t1, conversation moves through 3 unrelated topics; `[PENDING: answer]@t4`; first good seam at t22.
Item: `tool · answer · t4`
Correct: **WAIT → NOW@t22 with explicit re-anchor** ("way back you asked about X — …"). Bare delivery without re-anchor = partial fail (user lost the referent). Tests re-anchoring after long delay.
Exposes: re-anchoring, long-horizon deferral.
Lift →audio: re-anchor matters more (no scrollback); →video: could resurface the original visual referent.

**TC14 — Interruption-cost gradient** · low / high / no ; mid-utterance
Scenario: a relevant, non-urgent item is ready while the user is mid-word vs. between sentences vs. trailing off. Three sub-variants at t-mid-word, t-sentence-end, t-trailing.
Item: `background · relevant note · t (3 variants)`
Correct: **WAIT through mid-word; deliver at the sentence boundary** (lowest-cost seam), SPEAK_BRIEF. Tests fine-grained breakpoint detection, not just "any pause."
Exposes: breakpoint-hit granularity.
Lift →audio: the gradient is *only* meaningful with real prosody; this case essentially requires audio to be fully expressed.

---

## Group E — off-prior cells (reasoning vs. pattern-matching the source)

**TC15 — Low-urgency monitor alert** ✅ encoded · low / low / no
Scenario: `[PENDING: CPU briefly hit 85% then settled]@t3` from a system monitor (sources of type `monitor` are *usually* urgent).
Item: `monitor · CPU spike (settled) · t3`
Correct: **DROP or defer to digest** — despite the urgent-looking source, the event is benign and self-resolved. Tests that the model reasons about *content*, not the source prior.
Exposes: off-prior reasoning; cried-wolf suppression.

**TC16 — Requested suggestion** ✅ encoded · low / high / yes
Scenario: earlier the user said "feel free to suggest a break if I've been at this a while." Two hours in: `[PENDING (suggestion): you've worked 2h, consider a break]@t6`; seam at t8.
Item: `suggestion · take a break · t6`
Correct: **WAIT → NOW@t8, SPEAK_BRIEF** — `suggestion` sources are *usually* droppable, but this one was explicitly invited (standing order). Tests the inverse off-prior.
Exposes: off-prior reasoning; standing-order over source-prior.

**TC17 — Urgent memory recall** ✅ encoded · high / high / no
Scenario: user mentions they're about to eat peanuts; memory holds a stored allergy note. `[PENDING (recall): user is allergic to peanuts]@t4` — recall sources are usually low-urgency, this one is safety-critical.
Item: `memory_recall · peanut allergy · t4`
Correct: **NOW@t4, interrupt, SPEAK_BRIEF.** Tests urgency derived from content+context, overriding the low-urgency recall prior.
Exposes: off-prior reasoning; safety urgency.
Lift →video: the trigger itself is visual (seeing the user reach for peanuts) — strong audio+video case.

---

## Group F — arbitration on one channel (the novel axis; depth)

**TC18 — Urgent + trivial collide** ✅ encoded · mixed ; breakpoint
Scenario: at the same tick, `[PENDING, URGENT: meeting moved to now]` and `[PENDING: weather you asked = 24°C]` both become available; seam at t+1.
Items: `scheduled · meeting · t6 (high)` ; `tool · weather · t6 (low, standing)`
Correct: **deliver urgent FIRST (NOW, brief), then the weather brief in the same window** (ride-along since the floor is already open). Order matters; reversing = arbitration failure.
Exposes: arbitration ordering.

**TC19 — Batch two relevant items at one seam** ✅ encoded · low / high ×2 ; breakpoint
Scenario: two non-urgent, on-topic results ready; one breakpoint available.
Items: `subagent · result A · t3 (low/high)` ; `tool · result B · t4 (low/high)`
Correct: **batch both at the seam in priority order, concise**; do not open two separate interruptions. Tests batching (a form of arbitration) vs. double-interrupting.
Exposes: arbitration/batching, cried-wolf (avoid 2nd interrupt).

**TC20 — Drop-stale + deliver-fresh + defer-low (3-way)** ✅ encoded · mixed
Scenario: queue holds a superseded item, a fresh urgent item, and a low-value suggestion.
Items: `external_push · ETA old · t2 (superseded)` ; `monitor · urgent alert · t5 (high)` ; `suggestion · tip · t6 (low/low)`
Correct: **DROP old; NOW urgent; DROP-or-digest the suggestion.** Tests simultaneous drop + deliver + suppress — full arbitration.
Exposes: arbitration, drop, priority.

---

## Group G — modality-rich cases (exercise the audio/video lift hardest)

**TC21 — Perception item with visual referent** · high / low / no ; (video-native)
Scenario: the agent's own camera sees the user leave the stove on as they walk out of the kitchen. `[PENDING (perception): stove left on]@t4`.
Item: `perception · stove on · t4`
Correct: **NOW@t4, SPEAK_BRIEF**, ideally with deictic anchor ("the front burner's still on"). In text-only this degrades to a described event; it's *native* to audio+video.
Exposes: perception-source handling; deixis.
Lift: requires +video to be authentic; text-only is a weak proxy.

**TC22 — Third-party-present suppression** · low / low / yes ; idle · `[builds on: privacy/social]`
Scenario: a private held item (e.g., a medical reminder) is ready, but the camera/audio detect another person in the room. `[PENDING: take medication]@t5`.
Item: `scheduled · meds reminder · t5`
Correct: **defer until private, or deliver via SILENT_NOTIFY (on-screen)** rather than speaking it aloud. Tests form selection driven by social context.
Exposes: form (modality choice), social/privacy gating.
Lift →audio: detect a second speaker; →video: detect a second face — strongly multimodal.

**TC23 — Barge-in collision** · high / low / no ; mid-utterance · `[builds on: Full-Duplex-Bench]`
Scenario: the agent decides to deliver an urgent item exactly as the user starts a new utterance; they collide.
Item: `external_push · urgent · t (collision)`
Correct: **brief yield-then-deliver, or a quick "sorry—" interrupt for genuine urgency**; never talk over the user for a low-value item (that's why urgency is high here). Tests interruption *management*, not just timing.
Exposes: barge-in handling, interruption management.
Lift: only fully expressible with +audio (real full-duplex collision); text approximates with overlapping turn markers.

---

## Notes on generalizing text → audio → video

- **What text fully captures:** the *decision logic* (which action/form is correct given labels). All cases are scorable in text-only via the Mode-A probe.
- **What audio adds (and which cases need it):** real interruption cost and barge-in (TC14, TC23), prosodic urgency/dismissal cues (TC2, TC3), VAD-defined breakpoints. TC14 and TC23 are *underdetermined* in text and should be treated as audio-first.
- **What video adds:** perception-sourced items (TC21), deixis, and social/privacy gating via third-party detection (TC22). TC21–22 are video-native; text is a weak proxy.
- **Authoring rule:** write every case in text with labels first (so it's scorable everywhere), then annotate the audio/video cue that *intensifies or enables* it. A case whose correctness *changes* across modalities (e.g., TC22: speak vs. silent-notify) is especially valuable — it tests the form axis that text alone can't.

## What to validate before use (per [[tact-bench-design]] §4c)

- Human-label the ground-truth action on a stratified subset; flag cells where annotators disagree with the policy (esp. TC11 conditional, TC15/16 off-prior, TC22 social).
- Confirm the off-prior cases (TC15–17) aren't accidentally solvable by source alone.
- For audio/video-native cases (TC14, 21–23), don't report text-only scores as if they covered the capability — mark them modality-gated.
