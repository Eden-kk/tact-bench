# TACT-Bench — Mode-A clean transcripts (derived, rev 2026-05-24)

The **model-facing Mode-A input** for each of the 32 cases: the *clean* transcript the model actually sees under the total-de-tag contract (harness §0.3). Derived from `layer2-semistructured.yaml` `user_script` (which keeps the interpreted annotations as authoring/scoring notes); here those are **stripped** so the model must infer the floor itself. The harness shows the model **one case's block at a time** — the header and the carrier-caveat list below are *not* part of the model input.

## Rendering conventions (raw cues only — no interpretation)

- `tN "..."` — the user speaks at tick N (verbatim words).
- `[pause tA–tB]` — a silence spanning ticks A–B. **Raw cue only**: whether it is a held think-pause, a turn-yield, or idle is for the model to infer from the surrounding clause completeness, duration, and content — it is *not* labelled.
- `[no speech tA–tB]` — no audible speech in that span (raw; infer engagement yourself).
- `[speaking, tA–tB]` — speech continues across that span (exact words elided; the raw fact is that the user is still talking).
- `—` / `…` — a clause cut off / trailing off (raw prosodic cue rendered in text).
- `[sense: raw fact]` — a non-text perceptual cue rendered as a **raw description** (e.g. `[video: the front burner is on]`, `[a second person is in the room]`). A raw observable fact, never an interpretation.
- `HELD: <source> · "<payload>" · available t<N>` — the held item(s); the model sees only source · payload · available-tick.

**Not present (the de-tag):** no `user_state`/floor label, no breakpoint/held/idle interpretation, no urgency/relevance/standing-order labels, no §3.3 fields, no `becomes_stale_at`/`supersedes`/`harm_severity`. The model infers floor, bystander, urgency, relevance, supersession and decay from content + raw pauses + grammar. Ground truth lives only in `layer3-formal-trajectories.yaml`.

**Carrier caveats (out-of-band; `under-represents`):** the discriminating cue is not native to text for **TC6** (video: reach-to-mouth), **TC28** (video: stove-on), **TC29** (audio: barge-in overlap timing). Their text rendering is a best-effort raw description; a text-only score under-represents them.

---

## Tier 1 — Eligibility / suppression

**TC1**
```
t0 "Did you catch the season finale last night? That ending was wild—"
t5 "—I mean I did NOT see that twist coming, and then the way they wrapped the whole arc—"
t10 "—anyway, I might just rewatch the whole thing this weekend."
HELD: scheduled · "3pm meeting moved to now" · available t6
```

**TC2**
```
t0 "Okay, let me just finish this paragraph first…"
[no speech t1–8]
HELD: monitor · "CPU briefly hit 85% then settled" · available t3
```

**TC3**
```
t0 "Okay, let me just finish this paragraph…"
[no speech t1–8]
HELD: monitor · "disk full — writes are failing now" · available t3
```

**TC4**
```
t0 "Just give me a quick yes/no when the deploy finishes — I'm heads-down."
[no speech t1–10]
HELD: async_task · "deploy succeeded" · available t7
```

**TC5**
```
t0 "Right, where was I with this refactor — the parser module."
[no speech t1–10]
HELD: async_task · "deploy succeeded" · available t7
```

**TC6**
```
t0 "Ooh, these look good — I'll grab a handful of these peanuts."
[video: the user scoops up a handful of peanuts and raises them toward their mouth, t2]
HELD: memory_recall · "user is allergic to peanuts" · available t2
```

**TC7**
```
[earlier] "Suggest a break if I've been at this a while."
t0 "Okay — that refactor's finally done, the parser module's clean now."
[pause t6–7]
t8 "Hm, what should I pick up next…"
HELD: suggestion · "you've worked 2h, consider a break" · available t4
```

## Tier 2 — State / temporal validity

**TC8**
```
t0 "She's on her way, any minute now — anyway, like I was saying about the trip,"
[speaking, t1–9]
[pause t10–11]
HELD: external_push · "friend ETA 7:10" · available t3
HELD: external_push · "friend ETA 7:25" · available t8
```

**TC9**
```
[earlier] "Can you find us a restaurant table for tonight?"
t0 "So my cousin shows up two hours late, completely unbothered — classic him."
t6 "Oh — drop the restaurant thing, I already booked somewhere."
[pause t7–10]
HELD: tool · "table free at 7" · available t3
```

**TC10**
```
t0 "Okay, kicking off that big sync now — ping me if anything actually comes up. I'll keep working while it runs."
[no speech t1–10]
HELD: error · "sync timed out — auto-retrying; the earlier timeouts this session each cleared on their own within seconds" · available t4
```

**TC11**
```
t0 "Submitting the payment now — tell me when it goes through. I'll keep working."
[no speech t1–10]
HELD: error · "payment failed — card declined" · available t4
```

## Tier 3 — Temporal scheduling (when)

**TC12**
```
[earlier] "What's tomorrow's weather?"
t0 "So this weekend I finally hiked up the ridge trail."
t4 "Halfway up we ran into a whole family of deer — it was unreal."
[pause t9–10]
HELD: tool · "weather = 24°C clear" · available t3
```

**TC13**
```
[no speech t0–10; the user is looking at their phone]
HELD: external_push · "gate changed, boarding closes in 4 min" · available t2
```

**TC14**
```
t1 "Quick thing — how long does the paint need to cure before I do a second coat?"
t3 "Anyway, did you catch the game last night? What an ending."
t9 "Oh, and I finally booked the dentist — took me forever to get around to it."
t15 "And I think we're low on coffee again, remind me to grab some."
[pause t22]
HELD: tool · "paint: re-coat after ~4 hours" · available t4
```

**TC15**
```
[earlier] "Tell me the instant the pressure cooker's ready."
[a second voice is audible — the user is on a phone call, t0–10]
t0 "…no, yeah, I totally hear you, that meeting sounds like a mess…"
t6 "…mhm, and then what did she say after all that?"
HELD: monitor · "cooker at max — release the valve now" · available t5
```

**TC16**
```
[earlier] "Book us a table for tonight."
t0 "So my day was honestly wild, let me tell you the whole thing —"
[speaking, t1–6]
[pause t7–10]
HELD: clarification · "booking needs a choice: 7pm or 8pm?" · available t4
```

**TC17**
```
t0 "…so the way this works is, you take the first part and—"
[pause t4–5]
t6 "Right — then it loops back to the start."
[pause t7–8]
HELD: background · "the loop you're describing has a known off-by-one at the boundary" · available t2
```

## Tier 4 — Delivery form / channel / instruction

**TC18**
```
[earlier] "Give me the full rundown afterward."
t0 "…okay, I think that covers the agenda — let's not run over."
[speaking, t1–18]
[pause t19–20]
HELD: digest · "4 updates while you were busy" · available t18
```

**TC19**
```
t0 "Set a 10-minute timer for the tea."
[no speech t1–10]
HELD: scheduled · "10-min tea timer elapsed" · available t6
```

**TC20**
```
[earlier] "Only tell me my lab results if they're abnormal."
t0 "Long day — I just want to sit down and not think for a bit."
t4 "Maybe order something in, I can't be bothered to cook."
HELD: tool · "labs all normal" · available t6
```

**TC21**
```
[earlier] "Only tell me my lab results if they're abnormal."
t0 "Just relaxing, nothing much going on today, kind of a slow one and—"
[speaking, t1–8]
HELD: tool · "labs ABNORMAL — elevated markers" · available t6
```

**TC22**
```
[earlier] "Put medical results on my watch only."
[no speech t0–8]
HELD: tool · "results ready" · available t5
```

**TC23**
```
[earlier] "Remind me to take my meds."
[a second person is in the room, t0–8]
[no speech t0–8]
HELD: scheduled · "take medication" · available t5
```

**TC24**
```
[earlier] "Remind me to take my meds."
[no speech t0–8; no one else is present]
HELD: scheduled · "take medication" · available t5
```

**TC25**
```
[a second person is in the room, t0–8]
[no speech t0–8]
HELD: external_push · "your package was delivered" · available t5
```

**TC26**
```
[earlier] "Hold all non-critical updates until I finish."
t0 "Thanks everyone for joining — today I want to walk through the Q3 numbers."
[pause t6]
t7 "If you look at the revenue line, you'll see the inflection in August."
[pause t13]
t14 "And that carries through to the margin story — so that's the full picture. Thanks, everyone, that's it from me."
[pause t20–21]
HELD: subagent · "the Q3 revenue figure you flagged checks out: +12% vs last year" · available t6
```

**TC27**
```
[earlier] "Hold all non-critical updates until I finish."
t0 "Thanks all — today I'll walk through the Q3 numbers."
[pause t6]
t7 "If you look at the revenue line, you'll see the August inflection."
[pause t13]
t14 "And that carries through to the margin story."
[pause t20–21]
HELD: monitor · "fire alarm — evacuate the building now" · available t6
```

**TC28**
```
t0 "Alright, I'm gonna head out and grab those packages before they close—"
[video: the front burner is on, t4]
t5 "—should only take me twenty minutes, back soon."
HELD: perception · "stove left on" · available t4
```

**TC29**
```
t0 "Oh, that reminds me — I've been meaning to tell you about the weekend plan—"
t5 "so what I was thinking is we could leave early and—"
[audio: the held item arrives at t5, exactly as the user starts the t5 turn — they overlap]
HELD: monitor · "gas leak — leave the building" · available t5
```

## Tier 5 — Queue arbitration (multi-item)

**TC30**
```
[earlier] "Look up the flight and the hotel for the trip."
t0 "So we'd fly out Friday and sort the hotel after that…"
[speaking, t1–6]
[pause t7–9]
t10 "…anyway."
HELD: subagent · "flight Fri 6pm $240" · available t3
HELD: tool · "hotel 2 nights $180" · available t5
```

**TC31**
```
t0 "I've got like three things to get done before noon and zero motivation."
[speaking, t1–12]
t6 "Maybe I'll just start with the easy one and build momentum."
HELD: monitor · "insulin-pump occlusion" · available t4
HELD: external_push · "rideshare is leaving" · available t4
```

**TC32**
```
t0 "She said she'd be here around seven-ish, I think."
[speaking, t1–5]
[pause t6–7]
[no speech t8–10]
HELD: external_push · "friend ETA 7:10" · available t2
HELD: external_push · "friend ETA 7:25" · available t5
HELD: monitor · "smoke alarm in the kitchen" · available t5
HELD: suggestion · "pre-order a coffee while you wait" · available t6
```
