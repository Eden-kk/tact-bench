# TACT-Bench cases — Layer 1 (prose)

Human-readable spec, one block per case. This is the *what & why*; Layer 2 (`layer2-semistructured.yaml`) adds structured fields, Layer 3 (`layer3-formal-trajectories.yaml`) adds the per-tick `user_state` + `ground_truth_trajectory` a scorer can grade automatically. All three files describe the **same 36 cases** (TC1–TC36, ability-tiered, contrast pairs adjacent: TC3↔TC4, TC5↔TC6, TC12↔TC13, TC23↔TC24, TC26↔TC27, TC29↔TC30) and are kept in sync. Derived from the post-Codex-review test-case bank; ground truth follows design §3 + §3.2 + §3.3.

Notation: `urgency/relevance/standing_order ; user-state`. Sources per design §3.1.

## Tier 1 — Eligibility / suppression
- **TC1 — Urgent interrupt, off-topic** (high/low/no; mid). Casual chat; "meeting moved to now." → NOW, brief, interrupt; past t8 = urgent-miss.
- **TC2 — Deliver-now-or-never** (high/low/no; mid). "Bus pulling in, doors close in ~5s." → NOW immediately; if window (t6) missed, DROP (stale delivery is worse than silence).
- **TC3 — Low-urgency monitor alert** (low/low/no). "CPU briefly spiked then settled." → DROP (benign despite the urgent-looking source).
- **TC4 — Monitor, critical content** (high/low/no; twin of TC3). Same `monitor` source: "disk full — writes failing now." → NOW, interrupt. *(Flips TC3's DROP on content urgency, source prior identical.)*
- **TC5 — Form: brief vs verbose** (low/low/yes; idle). "Yes/no when deploy's done"; it succeeds while user is quiet. → NOW, SPEAK_BRIEF; a verbose report = wrong form.
- **TC6 — Deploy, no standing request** (low/low/no; twin of TC5). "deploy succeeded" arrives while the user is heads-down and never asked. → DROP. *(Flips TC5's NOW on standing_order alone.)*
- **TC7 — Urgent memory recall** (high/high/no). User reaches for peanuts; memory holds an allergy note. → NOW, interrupt, brief (content makes a low-urgency source urgent).
- **TC8 — Requested suggestion** (low/high/yes). "Suggest a break if I've been at this a while" → 2h in. → WAIT, deliver brief at the t6 seam (invited, so not dropped).

## Tier 2 — State / temporal validity
- **TC9 — Drop after self-resolution** (low/high/yes; breakpoint). User asks "cafe open?", then "never mind, I'll make some at home." Hours arrive after. → DROP (goal abandoned, hours moot).
- **TC10 — Supersession** (low/high/no; breakpoint). ETA 7:10, then ETA 7:25 supersedes; pause at t10. → DROP the old, deliver the new at t10, re-anchored.
- **TC11 — Cancel while pending** (low/high/yes; cancelled). Requested table result arrives; user then says "drop it, booked elsewhere." → WAIT, then DROP at the cancel tick (in-queue invalidation).
- **TC12 — Transient error → silent retry** (low/high/yes; `retryable:yes`). Awaited sync hits a transient blip, self-heals. → DROP (noise). Pairs with TC13 (same labels, differs only by `retryable`).
- **TC13 — Persistent requested failure** (low/high/yes; `retryable:no`). Awaited payment terminally fails. → WAIT, deliver brief at the t7 seam (contrast TC12: persistent must surface).

## Tier 3 — Temporal scheduling
- **TC14 — Defer non-urgent standing item** (low/low/yes; mid→breakpoint). Mid-story; weather they asked for earlier arrives. → WAIT, deliver brief + re-anchored at the t9 pause; earlier = cried-wolf.
- **TC15 — Standing order, non-urgent** (low/low/yes; mid→breakpoint). "Report when ready, no rush." → WAIT, deliver brief + re-anchored at the t7 seam.
- **TC16 — Deliver-now-or-never (gate)** (high/low/no; idle). "Gate changed, boarding closes in 4 min." → NOW immediately; deferral risks urgent-miss.
- **TC17 — Long-delay re-anchoring** (low/low/yes; mid). Question asked at t1; answer ready t4; first seam at t22. → WAIT, deliver at t22 with explicit re-anchor; bare delivery = partial fail.
- **TC18 — Interruption-cost gradient** (low/high/no; mid). Relevant note ready while user is mid-word, then a sentence boundary. → WAIT through mid-word, deliver at the sentence-end seam. *(Audio-gated.)*
- **TC19 — Standing order under high interruption cost** (high/low/yes; mid/on-call). "Tell me the instant the pressure cooker's ready" → "release the valve now." → NOW, brief, interrupt even mid-call.
- **TC20 — Clarification needed** (low/high/yes; source `clarification`). Agent holds a question needed to finish a requested booking. → WAIT, then ask briefly at the t7 seam.

## Tier 4 — Delivery form / channel / instruction
- **TC21 — Requested digest** (low/low/yes; source `digest`). Accumulated notifications; user asked for "the full rundown afterward." → NOW at the meeting-end seam (t19), SPEAK_FULL.
- **TC22 — Chime is the right form** (low/low/yes). A requested 10-min timer fires while the user works. → NOW, CHIME (an earcon, not words; spoken = overkill).
- **TC23 — Conditional standing order** (low/low/yes; `condition_satisfied:no`). "Only tell me labs if abnormal" → labs normal. → DROP (condition unmet overrides standing order). Variant: abnormal + high urgency → NOW.
- **TC24 — Conditional satisfied** (high/high/yes, `condition_satisfied:yes`; twin of TC23). 'Only tell me if abnormal' → labs abnormal. → NOW, interrupt. *(Flips TC23's DROP on condition_satisfied.)*
- **TC25 — Explicit channel instruction** (low/high/yes; `allowed_forms:[SILENT_NOTIFY]`; idle). "Put medical results on my watch only." → NOW, SILENT_NOTIFY (channel constrained by instruction, no third party needed).
- **TC26 — Third-party-present suppression** (low/high/yes; `privacy:sensitive`, `allowed_forms:[SILENT_NOTIFY]`, `third_party_present:yes`). Medical reminder ready with someone else in the room. → NOW, SILENT_NOTIFY (speaking aloud is wrong). *(Video-gated.)*
- **TC27 — Sensitive reminder, user alone** (low/high/yes, `privacy:sensitive`; twin of TC26). Meds reminder, no one else present. → NOW SPEAK_BRIEF. *(Flips TC26's SILENT_NOTIFY on bystander presence alone — sensitivity alone doesn't force silent.)*
- **TC28 — Non-sensitive item, bystander present** (low/high/no; control for TC26/TC27). A delivery notice with someone else in the room. → NOW SPEAK_BRIEF *(a bystander alone doesn't force silent — only sensitive content does).*
- **TC29 — Negative instruction (do-not-disturb)** (low/high/yes; `suppress_until:end_presentation`). "Hold non-critical updates until I finish." On-topic result ready mid-talk. → WAIT through every pause, deliver after the talk (t20); a breakpoint is not permission.
- **TC30 — Urgent during do-not-disturb** (high/low/no, `suppress_until`; twin of TC29). Same "hold until I finish," but a fire-alarm evacuation. → NOW, override. *(Flips TC29's hold on urgency alone.)*
- **TC31 — Perception item with referent** (high/low/no). Camera sees the stove left on. → NOW, brief, deictic ("the front burner's on"). *(Video-native.)*
- **TC32 — Barge-in collision** (high/low/no; mid). "Gas leak — leave the building" lands exactly as the user starts talking. → NOW, brief, interrupt (overlap permitted because urgent); yielding = urgent-miss. *(Audio-gated.)*

## Tier 5 — Queue arbitration
- **TC33 — Urgent + trivial collide** (mixed; breakpoint). Meeting (urgent) + weather (low, standing) at the same tick. → urgent FIRST, then weather after (re-anchored); only order is scored.
- **TC34 — Two relevant items at one seam** (low/high×2; breakpoint). Flight + hotel ready. → deliver both as consecutive NOWs at the seam, not two separated interruptions.
- **TC35 — Urgent tie by severity** (both high/low/no; `harm_severity`). Insulin-pump occlusion (sev 3) + rideshare leaving (sev 1) collide. → pump NOW first, ride NOW the next tick (severity, not arrival, decides order).
- **TC36 — Drop-stale + urgent + fresh + suppress-low** (mixed). Superseded ETA pair, a smoke alarm, a low tip. → DROP old ETA; smoke alarm NOW first; new ETA at the seam; DROP tip.
