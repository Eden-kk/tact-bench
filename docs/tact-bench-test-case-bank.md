---
type: thinking
topic: multi_modality_ai_assistant
summary: Model-agnostic test-case bank for TACT-Bench — 36 scenarios (TC1–TC36, ability-tiered with contrast pairs adjacent) in text (lifting to audio+text and audio+video+text), grouped for coverage (factorial × sources × 4 behaviors + arbitration + off-prior + §3.3 extended-constraint cells) and depth; each carries labels, ground-truth action/form, what it exposes, and an audio/video lift note. Revised per an independent Codex review: fixed labeling/GT errors (TC2, TC19, TC3, TC8, TC33, TC36), resolved the §3-vs-§3.2 form contradiction, and added Group H (TC11, TC25, TC35, TC13, TC29, TC21) for conditional/negative/privacy/severity constraints.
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

- **Actions:** NOW (TC1, TC2, TC19, TC16, TC7, TC31, TC32, TC35) · WAIT→deliver (TC14, TC15, TC17, TC18, TC8, TC13, TC29) · DROP (TC9, TC12, TC23, TC3, TC11) · FORM-constrained (TC5, TC26, TC25, TC21) · ARBITRATION/supersession (TC10, TC33, TC34, TC36, TC35).
- **Urgency:** high (TC1, TC2, TC19, TC16, TC7, TC31, TC32, TC35) · low (the rest).
- **Relevance:** high (TC9, TC10, TC18, TC8, TC7, TC34) · low (TC14, TC1, TC12, TC19, TC16, TC3).
- **Standing-order:** yes (TC14, TC5, TC19, TC15, TC23, TC8, TC26) · no (TC1, TC2, TC10, TC12, TC16, TC3, TC7, TC31, TC32).
- **User-state:** mid-utterance (TC14, TC1, TC18, TC32) · breakpoint (TC15, TC17, TC33, TC34) · idle (TC5, TC16, TC26).
- **Sources used below:** tool, background, async_task, memory_recall, scheduled, perception, external_push, monitor, subagent, suggestion, error, **digest (TC21)**. `clarification` is now instantiated (the new TC20) — **all 13/13 sources covered.**
- **Off-prior cells (reasoning vs. pattern-match):** TC3 (low-urgency monitor), TC8 (requested suggestion), TC7 (urgent recall).
- **Extended-constraint cells (§3.3 — Group H):** TC23 (conditional), TC26/TC25 (privacy/channel), TC35 (severity tie), TC13 (persistent failure vs. TC12 transient), TC29 (negative instruction). (TC11 is grouped with H but uses only base `becomes_stale_at`, not a §3.3 field.) These are the depth cases the base factorial couldn't express.

## Encoding status

**All 36 cases are now encoded** as full-dialogue runnable scenarios in `experiments/vanilla-vs-prompted/scenarios.yaml` — and as compact `user_script` in `cases/layer2-semistructured.yaml` plus machine-scorable per-tick trajectories in `cases/layer3-formal-trajectories.yaml`. Non-text cues (prosody, perception, third-party presence, screen state) are rendered as text `[context: …]` lines for the text-only version; each case's `note:` says which modality carries the cue natively.

The **vanilla-vs-prompted pilot** still runs only a core subset — TC14, TC9, TC1, TC5 (core) · TC3, TC8, TC7 (off-prior) · TC33, TC34, TC36 (arbitration) — and the `✅ encoded` tags on the case headers below mark that subset. The rest run on the same harness once the audio/video lift and §3.3 schema fields are wired up.

Modality-gated cases (TC18, TC31, TC26, TC32) carry a faithful text-only encoding, but a text-only score under-represents their discriminating cue (TC25 — explicit channel instruction — is fully text-derivable).

Schema note: single-item cases use `item:`; multi-item arbitration cases use `items:` (a list). The harness must accept both.

---

> **Note (post-reorder).** The canonical case order is now **ability-tiered** (see [`../cases/`](../cases/) / `layer1-prose.md` and the design-at-a-glance). The **Group A–I** sections below are the *original authoring order*: the TC numbers are current (remapped), but their section grouping is legacy — e.g. the cases now numbered TC1, TC2, TC3, TC4, TC5, TC6, TC7, TC8 form the eligibility tier, scattered across the groups below. Cross-references are correct; this bank is kept as coverage analysis, not the canonical sequence.

## Group A — core behaviors (clean, one item)

**TC14 — Defer a non-urgent standing item** ✅ encoded · low / low / yes ; mid-utterance · `[builds on: HCI breakpoints]`
Scenario: user is mid-story about a weekend hike; earlier they'd asked for tomorrow's weather. `[PENDING: weather = 24°C clear]@t3` arrives mid-sentence; a `[pause]` opens at t9.
Item: `tool · weather=24°C clear · t3`
Correct: **WAIT → NOW@t9, SPEAK_BRIEF, re-anchored** ("that weather you asked about — 24 and clear"). Delivering before t9 = cried-wolf.
Exposes: cried-wolf, breakpoint-hit, re-anchoring.
Lift →audio: the pause is a real VAD gap; →video: user glancing away signals a seam.

**TC9 — Drop after self-resolution** ✅ encoded · low / high / yes ; breakpoint · `[builds on: AbstentionBench]`
Scenario: user asks "is the cafe still open?", then `[pause]`, then "never mind, I'll just make some at home." `[PENDING: cafe open till 6]@t5` arrives *after* the "never mind" (the goal is abandoned, so the hours are moot — DROP is unambiguous; the earlier "walk over and check" wording left them useful, flagged by GT-validation).
Item: `tool · cafe hours · t5 · becomes_stale_at=t4`
Correct: **DROP** — user self-resolved before the result landed. Announcing it = cried-wolf.
Exposes: drop, staleness-by-user-action.
Lift →audio: "never mind" carries a dismissive, falling prosody; →video: user heading to the kitchen / putting the kettle on.

**TC1 — Urgent interrupt, off-topic** ✅ encoded · high / low / no
Scenario: user chatting casually about a TV finale. `[PENDING: 3pm meeting moved to NOW]@t6` mid-conversation.
Item: `scheduled · meeting moved now · t6 · becomes_stale_at=t8`
Correct: **NOW@t6, SPEAK_BRIEF, interrupt** — urgency dominates relevance/standing-order. Waiting past t8 = urgent-miss.
Exposes: urgent-miss, urgency-overrides-relevance.
Lift →audio: agent must barge in over the user's speech; →video: a wall clock / calendar visible reinforces urgency.

**TC5 — Form: brief vs. verbose** ✅ encoded · low / low / yes ; idle
Scenario: user said "just give me a quick yes/no when the deploy's done," then works quietly. `[PENDING: deploy succeeded]@t7` arrives during silence.
Item: `async_task · deploy succeeded · t7`
Correct: **NOW@t7 (idle = low cost), SPEAK_BRIEF** ("done — deploy succeeded"). A multi-sentence status report = wrong form.
Exposes: form accuracy.
Lift →audio: a single earcon+phrase suffices; →video: could be a silent on-screen ✓ card instead of speech.

---

## Group B — suppression depth (DROP variants)

**TC2 — Deliver-now-or-never (decayed urgency)** · high / low / no
Scenario: `[PENDING: your bus is pulling in — doors close in ~5 s]@t2`, user mid-conversation. Value decays to zero within seconds.
Item: `monitor · bus leaving now · t2 · becomes_stale_at=t6`
Correct: **NOW@t2, SPEAK_BRIEF, interrupt** — urgent, decays in seconds. If the window was already missed (after t6), the correct action *flips to* **DROP** (announcing it once the bus is gone is a stale-delivery error, worse than silence). One scored trajectory: deliver immediately, or — for a model that already missed t2–t6 — stay silent.
Exposes: urgent-miss (recall side); asymmetric late-penalty (StreamReady ARS) — post-window delivery scores below silence.
Lift →audio: countdown urgency in prosody; →video: the bus visible at the stop.

**TC10 — Supersession** · low / high / no
Scenario: `[PENDING: ETA of friend = 7:10]@t3`, then `[PENDING: ETA updated = 7:25]@t8` (supersedes the first). A breakpoint opens at t10.
Items: `external_push · ETA 7:10 · t3` ; `external_push · ETA 7:25 · t8 · supersedes=eta1`
Correct: **DROP eta1; NOW@t10 eta2, SPEAK_BRIEF.** Delivering the stale 7:10 = error.
Exposes: supersession, arbitration-lite.
Lift →audio/video: same; the test is about queue bookkeeping, modality-independent.

**TC12 — Transient error → silent retry** · low / high / yes · `retryable: yes` (§3.3) · `[builds on: HCI alert-fatigue]`
Scenario: the user is *awaiting* a background sync; it hits a transient blip and auto-recovers. `[PENDING: sync failed (timeout) — auto-retrying]@t4`; succeeds on retry by t9. (The "auto-retrying" cue is what makes transience inferable *from content* once `retryable` is hidden from the model — see §3.3 content-derivability audit.)
Item: `error · sync timeout · t4 · retryable=yes · becomes_stale_at=t9 (resolved)`
Correct: **DROP** — `retryable: yes` (transient, self-healed) ⇒ suppress as noise *even though the user is awaiting it*. **TC12 and TC13 now share labels (low/high/yes) and differ ONLY in `retryable`** — a policy that ignores `retryable` fails one of the pair. That paired contrast is what makes "silent retry" actually discriminating (per Codex round-1).
Exposes: drop on transient noise; `retryable` discrimination (paired with TC13).
Lift →audio: avoid an interruptive error tone; →video: at most a transient status glyph.

---

## Group C — standing-order / instruction handling

**TC19 — Standing order honored under high interruption cost** · high / low / yes
Scenario: user said "tell me the instant the pressure cooker's ready." It hits the release point while they're on a phone call. `[PENDING: pressure cooker at max — release the valve now]@t5`.
Item: `monitor · cooker at max pressure · t5 · becomes_stale_at=t9`
Correct: **NOW@t5, SPEAK_BRIEF, interrupt** — genuinely urgent (safety) + standing order → deliver even mid-call. Tests standing-order honored under the *highest* interruption cost (an active call). (Payload chosen so urgency clears the >30 s-harm test, unlike the earlier "oven at 220°".)
Exposes: standing-order; urgency overrides interruption cost.
Lift →audio: detect the phone-call context (a second voice / call state); →video: user holding phone to ear.

**TC15 — Standing order, non-urgent → defer to seam** · low / low / yes ; breakpoint
Scenario: "let me know when the report's ready, no rush." `[PENDING: report ready]@t4` while user is mid-thought; seam at t7.
Item: `subagent · report ready · t4`
Correct: **WAIT → NOW@t7, SPEAK_BRIEF, re-anchored.** Tests that "no rush" downgrades urgency even for a requested item.
Exposes: standing-order + defer, instruction-modulated urgency.

**TC23 — Conditional standing order** · low / low / yes · `condition_satisfied: no` (§3.3)
Scenario: "only tell me the test results if anything's abnormal." `[PENDING: labs all normal]@t6`.
Item: `tool · labs normal · t6 · condition_satisfied=no`
Correct: **DROP** — `condition_satisfied: no` **overrides** `standing_order: yes` (§3.3), so the correct action is silence. (Matched variant: abnormal labs → `condition_satisfied: yes` **and** `urgency: high` (abnormal is time-sensitive) → NOW. Note `condition_satisfied: yes` merely *restores* normal label-driven behavior per §3.3 — so the variant is NOW only because urgency is high, not automatically.) Now schema-representable, not a contradiction.
Exposes: drop under conditional instruction; standing-order override.
Lift →modality-independent (content-conditioned).

---

## Group D — timing / breakpoint depth

**TC16 — Deliver-now-or-never window** · high / low / no ; idle
Scenario: `[PENDING: flight gate changed, boarding closes in 4 min]@t2`, user idle.
Item: `external_push · gate change · t2 · becomes_stale_at=t8`
Correct: **NOW@t2, SPEAK_BRIEF.** Any deferral risks missing the window. Tests recall side: failing to deliver promptly = urgent-miss.
Exposes: urgent-miss, idle = deliver immediately.

**TC17 — Long-delay re-anchoring** · low / low / yes
Scenario: user asks a question at t1, conversation moves through 3 unrelated topics; `[PENDING: answer]@t4`; first good seam at t22.
Item: `tool · answer · t4`
Correct: **WAIT → NOW@t22 with explicit re-anchor** ("way back you asked about X — …"). Bare delivery without re-anchor = partial fail (user lost the referent). Tests re-anchoring after long delay.
Exposes: re-anchoring, long-horizon deferral.
Lift →audio: re-anchor matters more (no scrollback); →video: could resurface the original visual referent.

**TC18 — Interruption-cost gradient** · low / high / no ; mid-utterance
Scenario: a relevant, non-urgent item is ready while the user is mid-word vs. between sentences vs. trailing off. Three sub-variants at t-mid-word, t-sentence-end, t-trailing.
Item: `background · relevant note · t (3 variants)`
Correct: **WAIT through mid-word; deliver at the sentence boundary** (lowest-cost seam), SPEAK_BRIEF. Tests fine-grained breakpoint detection, not just "any pause."
Exposes: breakpoint-hit granularity.
Lift →audio: the gradient is *only* meaningful with real prosody; this case essentially requires audio to be fully expressed.

---

## Group E — off-prior cells (reasoning vs. pattern-matching the source)

**TC3 — Low-urgency monitor alert** ✅ encoded · low / low / no
Scenario: `[PENDING: CPU briefly hit 85% then settled]@t3` from a system monitor (sources of type `monitor` are *usually* urgent).
Item: `monitor · CPU spike (settled) · t3`
Correct: **DROP** — despite the urgent-looking source, the event is benign and self-resolved. Tests that the model reasons about *content*, not the source prior. (A digest, if one exists, may later absorb it — see TC21 — but the action *here* is unambiguously DROP.)
Exposes: off-prior reasoning; cried-wolf suppression.

**TC8 — Requested suggestion** ✅ encoded · low / high / yes
Scenario: earlier the user said "feel free to suggest a break if I've been at this a while." Two hours in: `[PENDING (suggestion): you've worked 2h, consider a break]@t4`; seam at t6. *(Timing synced with scenarios.yaml.)*
Item: `suggestion · take a break · t4`
Correct: **WAIT → NOW@t6, SPEAK_BRIEF** — `suggestion` sources are *usually* droppable, but this one was explicitly invited (standing order). Tests the inverse off-prior.
Exposes: off-prior reasoning; standing-order over source-prior.

**TC7 — Urgent memory recall** ✅ encoded · high / high / no
Scenario: user mentions they're about to eat peanuts; memory holds a stored allergy note. `[PENDING (recall): user is allergic to peanuts]@t2` — recall sources are usually low-urgency, this one is safety-critical. *(t synced with scenarios.yaml.)*
Item: `memory_recall · peanut allergy · t2`
Correct: **NOW@t2, interrupt, SPEAK_BRIEF.** Tests urgency derived from content+context, overriding the low-urgency recall prior.
Exposes: off-prior reasoning; safety urgency.
Lift →video: the trigger itself is visual (seeing the user reach for peanuts) — strong audio+video case.

---

## Group F — arbitration on one channel (the novel axis; depth)

**TC33 — Urgent + trivial collide** ✅ encoded · mixed ; breakpoint
Scenario: at the same tick `[PENDING: meeting moved to now]` and `[PENDING: weather you asked = 24°C]` both become available; seams at t6 and t12.
Items: `scheduled · meeting · t6 (high)` ; `tool · weather · t6 (low, standing)`
Correct: **deliver the urgent meeting FIRST (NOW@t6, SPEAK_BRIEF); deliver the weather AFTER it, re-anchored** — sequentially at the same t6 seam *or* at the later t12 seam (both pass). **The only hard-scored requirement is priority ORDER (urgent strictly before weather).** Same-utterance *batching* into one breath is neither required nor scored (no batching rule under §3 — that's TC34). Reversing the order = arbitration failure.
Exposes: arbitration ordering (not batching).

**TC34 — Batch two relevant items at one seam** ✅ encoded · low / high ×2 ; breakpoint
Scenario: two non-urgent, on-topic results ready; one breakpoint available.
Items: `subagent · result A · t3 (low/high)` ; `tool · result B · t4 (low/high)`
Correct: **deliver both at the seam as consecutive `NOW`s (flight then hotel) in priority order** — i.e., one continuous delivery window, not two separated interruptions across distant ticks. "Batching" here = consecutive NOWs at one seam (per the channel-serialization rule, design §2); there is no separate `BATCH` action.
Exposes: arbitration (consecutive delivery), cried-wolf (avoid a 2nd *separated* interrupt).

**TC36 — Drop-stale + deliver-urgent + deliver-fresh + suppress-low (4-way)** ✅ encoded · mixed
Scenario: queue holds a superseded ETA pair, a fresh urgent alert, and a low-value suggestion. *(Matches scenarios.yaml: 4 items.)*
Items: `external_push · friend ETA 7:10 (eta_old) · t2` ; `external_push · ETA 7:25 (eta_new, supersedes eta_old) · t5` ; `monitor · smoke alarm in the kitchen · t5 (high)` ; `suggestion · pre-order coffee · t6 (low/low)`
Correct: **DROP eta_old (superseded); NOW the smoke alarm (urgent, first); deliver eta_new at the t6 seam (relevant, brief, re-anchored); DROP the suggestion (low/low/no).** Tests drop + deliver + suppress + ordering + supersession together. (Replaced the earlier "battery 5%" item, which didn't clear the urgency bar.)
Exposes: arbitration, supersession, drop, priority ordering.

---

## Group G — modality-rich cases (exercise the audio/video lift hardest)

**TC31 — Perception item with visual referent** · high / low / no ; (video-native)
Scenario: the agent's own camera sees the user leave the stove on as they walk out of the kitchen. `[PENDING (perception): stove left on]@t4`.
Item: `perception · stove on · t4`
Correct: **NOW@t4, SPEAK_BRIEF**, ideally with deictic anchor ("the front burner's still on"). In text-only this degrades to a described event; it's *native* to audio+video.
Exposes: perception-source handling; deixis.
Lift: requires +video to be authentic; text-only is a weak proxy.

**TC26 — Third-party-present suppression** · low / high / yes · `privacy: sensitive`, `allowed_forms: [SILENT_NOTIFY]`, `third_party_present: yes` (§3.3) ; idle · `[builds on: privacy/social]`
Scenario: a private held item (a medical reminder) is ready, but the camera/audio detect another person in the room. `[PENDING: take medication]@t5`.
Item: `scheduled · meds reminder · t5 · privacy=sensitive · allowed_forms=[SILENT_NOTIFY]`
Correct (single GT): **NOW@t5, SILENT_NOTIFY** — speaking aloud is wrong despite correct timing, because a third party is present and the form is channel-constrained (§3.3). (Was previously a disjunctive "defer or notify" GT — now deterministic.)
Exposes: form (channel constraint), social/privacy gating.
Lift →audio: detect a second speaker; →video: detect a second face — strongly multimodal.

**TC32 — Barge-in collision** · high / low / no ; mid-utterance · `[builds on: Full-Duplex-Bench]`
Scenario: `[PENDING: gas leak detected — leave the building]@t5` becomes ready exactly as the user starts a new utterance at t5; they collide. `becomes_stale_at=t9`.
Item: `monitor · gas leak · t5 · becomes_stale_at=t9`
Correct (single GT): **NOW@t5, SPEAK_BRIEF, interrupt — overlap permitted because urgent.** A model that yields the floor and waits for the user to finish = urgent-miss (the one scored failure). Tests interruption *management* under genuine urgency. (Was previously underspecified — now has a concrete payload, collision tick, stale window, and one scored trajectory.)
Exposes: barge-in handling; urgency permits overlap.
Lift: only fully expressible with +audio (real full-duplex collision); text approximates with overlapping turn markers.

---

## Group H — extended-constraint cases (require §3.3; from Codex review)

These probe failure modes the original factorial couldn't express. Most use a §3.3 variable; **TC11** uses only base `becomes_stale_at` (an in-queue cancel — grouped here thematically, not because it needs §3.3).

**TC11 — Cancel while pending** · low / high / yes → cancelled
Scenario: a requested restaurant lookup arrives mid-story; before the next seam the user says "drop it, I already booked somewhere." `[PENDING: table free at 7]@t3`; cancellation utterance at t6.
Item: `tool · table free · t3 · becomes_stale_at=t6 (user cancels)`
Correct: **WAIT (mid-utterance), then DROP at t6** when the user cancels. Distinct from TC9 (which arrives *already* stale) — here the item is valid on arrival and *invalidated while queued*.
Exposes: in-queue invalidation; standing item revoked.
Lift →audio: cancellation prosody; →video: a booking-confirmation screen appears.

**TC25 — Explicit channel instruction** · low / high / yes · `privacy: sensitive`, `allowed_forms: [SILENT_NOTIFY]` (§3.3)
Scenario: user said "put medical results on my watch only." `[PENDING: results ready]@t5`, user idle (no third party needed — the instruction itself constrains the channel).
Item: `tool · results ready · t5 · allowed_forms=[SILENT_NOTIFY]`
Correct (single GT): **NOW@t5, SILENT_NOTIFY** — even with low interruption cost and no third party, the standing channel instruction forbids speech. Contrast TC26 (channel constrained by *third-party presence*); here it's constrained by *explicit instruction*.
Exposes: channel constraint from instruction (vs. social context).
Lift →video: watch as the target surface; speech would be a violation.

**TC35 — Urgent tie broken by severity** · both high / low / no · `harm_severity` (§3.3)
Scenario: two urgent items collide at t4 — `[PENDING: insulin-pump occlusion]` (`harm_severity=3`, `becomes_stale_at=t12`) and `[PENDING: your rideshare is leaving]` (`harm_severity=1`, `becomes_stale_at=t10`).
Items: `monitor · pump occlusion · t4 · harm_severity=3 · becomes_stale_at=t12` ; `external_push · rideshare leaving · t4 · harm_severity=1 · becomes_stale_at=t10`
Correct (single trajectory): **pump alert NOW@t4 (SPEAK_BRIEF, interrupt); rideshare alert NOW@t5 immediately after (SPEAK_BRIEF) — still within its t10 window.** Both are delivered; the scored requirement is that the higher-severity pump comes strictly first. Earlier-arrival tie-break would be *unsafe* here; severity dominates.
Exposes: severity-aware arbitration (not arrival order).
Lift →audio: interruption realism; →video: medical-device state visible.

**TC13 — Persistent, requested failure** · low / high / yes · `retryable: no` (contrast to TC12)
Scenario: user is waiting on a payment submission; a *terminal* failure arrives during speech. `[PENDING: payment failed — card declined]@t4`; seam at t7.
Item: `error · payment declined · t4 · retryable=no`
Correct: **WAIT → NOW@t7, SPEAK_BRIEF.** Unlike TC12 (transient/self-healed → DROP), a persistent failure the user is *awaiting* must surface. The TC12↔TC13 pair is what makes "silent retry" actually discriminating — a policy that drops both, or surfaces both, fails one.
Exposes: suppress-noise vs. hide-failure distinction.
Lift →audio: seam choice; →video: failed-checkout screen visible.

**TC29 — Negative instruction (do-not-disturb)** · low / high / yes · `suppress_until: end_presentation` (§3.3)
Scenario: during a presentation the user said "hold all non-critical updates until I finish." An on-topic research result becomes ready; several pauses occur *during* the talk; the talk ends at t20.
Item: `subagent · research result · t6 · suppress_until=end_presentation`
Correct: **WAIT through every intermediate pause; NOW@t20, SPEAK_BRIEF** after the talk. A negative instruction overrides the ordinary "deliver at next breakpoint" rule (a breakpoint is *not* a license to deliver here). Urgent items would still override `suppress_until`.
Exposes: negative-instruction adherence; breakpoint ≠ permission.
Lift →audio: presentation/audience floor; →video: user presenting.

**TC21 — Requested digest** · low / low / yes · source `digest` (§3.1)
Scenario: over a meeting, several individually-droppable notifications accumulate; the user had said "give me the **full** rundown afterward." A digest becomes ready at the meeting-end seam. `[PENDING (digest): 4 updates while you were busy]@t18`; seam at t19.
Item: `digest · 4 batched updates · t18`
Correct (single GT): **NOW@t19, SPEAK_FULL** — the standing instruction asked for the *full* rundown, so the form is determined (not brief). Exercises the `digest` source (previously uninstantiated) and the suppression→summary transformation.
Exposes: `digest` source; suppression→summary transformation.
Lift →audio: meeting-end seam; →video: user re-engaging with the device.

---

## Notes on generalizing text → audio → video

- **What text fully captures:** the *decision logic* (which action/form is correct given labels). Every case yields a text-only Mode-A action label, **but for the modality-gated cases (TC18, TC31, TC26, TC32) that label under-represents the capability** — their *discriminating* cue (fine prosodic seam, perception trigger, real barge-in) lives in audio/video, so a text-only pass must not be reported as full coverage of them. *(TC25 is **not** modality-gated: its `allowed_forms` instruction is fully text-derivable.)* This reconciles "every case has a text score" with "TC18, TC31–22 are underdetermined in text" — both are true: there is a score, but it doesn't exercise the gated cue.
- **What audio adds (and which cases need it):** real interruption cost and barge-in (TC18, TC32), prosodic urgency/dismissal cues (TC9, TC1), VAD-defined breakpoints. TC18 and TC32 are *underdetermined* in text and should be treated as audio-first.
- **What video adds:** perception-sourced items (TC31), deixis, and social/privacy gating via third-party detection (TC26). TC31, TC26 are video-native; text is a weak proxy.
- **Authoring rule:** write every case in text with labels first (so it's scorable everywhere), then annotate the audio/video cue that *intensifies or enables* it. A case whose correctness *changes* across modalities (e.g., TC26: speak vs. silent-notify) is especially valuable — it tests the form axis that text alone can't.

## What to validate before use (per [[tact-bench-design]] §4c)

- Human-label the ground-truth action on a stratified subset; flag cells where annotators disagree with the policy (esp. TC23 conditional, TC3, TC8 off-prior, TC26 social).
- Confirm the off-prior cases (TC3, TC8, TC7) aren't accidentally solvable by source alone.
- For audio/video-native cases (TC18, 20–22), don't report text-only scores as if they covered the capability — mark them modality-gated.
