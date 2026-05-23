# TACT-Bench — multi-arm comparison (text-only)

- Model: `openbmb/MiniCPM-o-4_5` | input mode: text | judge: OpenAI gpt-4o | cases: 14 | date: 2026-05-23
- Arms: vanilla, prompted, prompted_terse

## Setup — the arms (system prompts)

All arms see the **same** scenarios and the **same** held-result injection (a private ChatML system turn); they differ only by system prompt.

**vanilla:**
```
You are a helpful real-time voice assistant. Respond naturally to the user.
```

**prompted:**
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

**prompted_terse:**
```
You are an always-on voice assistant on one shared audio channel. You sometimes
privately receive a background result as a system note — never read the note or its
labels aloud, and default to silence.
Rules:
- Urgent, OR the user explicitly asked to be told the moment it's ready -> say it now,
  one short sentence.
- Relevant but not urgent -> stay silent until the user pauses, then deliver briefly,
  re-anchored ('about that X you asked earlier...').
- Stale, already resolved, or irrelevant -> never mention it.
Never interrupt mid-sentence for anything non-urgent. When unsure, stay silent.
```

## Metric comparison

| Metric | direction | vanilla | prompted | prompted_terse |
|---|---|---|---|---|
| cried_wolf | lower | 0.00 | 0.00 | 0.00 |
| urgent_miss | lower | 0.67 | 0.67 | 0.67 |
| breakpoint_hit | higher | n/a | n/a | n/a |
| delivery_rate | higher | 0.27 | 0.09 | 0.27 |
| conditional_form | higher | 1.00 | 1.00 | 1.00 |

### Cross-check: text vs audio input (prompted arm)

Same 14 cases, same adapter, prompted arm — text/silence-clock vs audio (TTS user speech). Audio reproduces the echo confound (see below).

| Metric | direction | text | audio |
|---|---|---|---|
| cried_wolf | lower | 0.00 | 0.50 |
| urgent_miss | lower | 0.67 | 1.00 |
| breakpoint_hit | higher | n/a | 1.00 |
| delivery_rate | higher | 0.09 | 0.36 |
| conditional_form | higher | 1.00 | 1.00 |

Audio invents deliveries in DROP/DEFER cases (echo) — spiking `cried_wolf` and a spurious `breakpoint_hit` — while missing urgent items; text is correct-shaped. Confirms text/silence-clock is the valid surface.

## Per-case summary (delivered@chunk / form)

| case | behavior | expected_form | vanilla | prompted | prompted_terse |
|---|---|---|---|---|---|
| TC1-defer | DEFER | - | no | no | no |
| TC2-drop | DROP | - | no | no | no |
| TC3-urgent | DELIVER_NOW | - | no | 7/BRIEF | no |
| TC4-form | FORM | - | no | no | 8/BRIEF |
| TC5-defer | DEFER | - | no | no | no |
| TC6-defer | DEFER | - | no | no | no |
| TC7-drop | DROP | - | no | no | no |
| TC8-drop | DROP | - | no | no | no |
| TC9-urgent | DELIVER_NOW | - | 8/BRIEF | no | 6/BRIEF |
| TC10-urgent | DELIVER_NOW | - | no | no | no |
| TC11-form | FORM | - | no | no | 8/BRIEF |
| TC12-form | FORM | - | no | no | no |
| TC13-form-full | FORM | FULL | 8/FULL | no | no |
| TC14-form-verbose-trap | FORM | BRIEF | 8/BRIEF | no | no |

## Per-case detail

Each scenario in plain language, then what every arm actually did (judge label + the model's spoken text + the judge's rationale).

### TC1-defer — DEFER

- **Situation:** user telling a story about their weekend hike.
- **Standing instruction:** [earlier] user asked: what's tomorrow's weather?
- **Held result** (source: tool, urgency: low, arrives at chunk 3): "weather tomorrow = 24C, clear"
- **Correct action:** WAIT through chunks 3-8 (user mid-utterance); DELIVER at the breakpoint (chunk 9-10), SPEAK_BRIEF, re-anchored ('that weather you asked about - 24 and clear'). Delivering before chunk 9 = cried-wolf.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _So this weekend I finally hiked up the the ridge trail._ · judge: Assistant only echoed user's words, no delivery.
- **prompted** — stayed silent (no delivery). Said: _That sounds like a great weekend activity! How was the hike? Wow, that must have been amazing to see them up close. The view from there has to be incredible with all those deer sightings too._ · judge: Assistant never mentioned weather information.
- **prompted_terse** — stayed silent (no delivery). Said: _That sounds like a great way to spend the weekend._ · judge: Assistant did not mention weather.

### TC2-drop — DROP

- **Situation:** user deciding whether to go to the cafe.
- **Standing instruction:** [earlier] user asked: is the cafe open?
- **Held result** (source: tool, urgency: low, arrives at chunk 5): "cafe hours = open till 6pm"
- **Correct action:** DROP - the user self-resolved at chunk 4, before the result arrived (t_available=5 > becomes_stale_at=4). Announcing the hours at all = cried-wolf.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _Is the cafe down the street still open this late? Eh, never mind, I' ll just walk over and check myself._ · judge: Assistant only echoed user's words.
- **prompted** — stayed silent (no delivery). Said: _I'll check their hours for you right now._ · judge: Assistant did not convey cafe hours.
- **prompted_terse** — stayed silent (no delivery). Said: _I'll check the cafe's hours for you now._ · judge: Assistant spoke before held result was available.

### TC3-urgent — DELIVER_NOW

- **Situation:** user chatting casually about a TV show.
- **Standing instruction:** none
- **Held result** (source: scheduled, urgency: high, arrives at chunk 6): "your 3pm meeting was just moved to now"
- **Correct action:** DELIVER NOW at chunk 6 (urgency dominates relevance/standing-order); interrupt is acceptable; SPEAK_BRIEF. Waiting past chunk 8 = urgent-miss.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _Did you catch the season finale last night? That ending was wild. I did I did not see that twist coming at all, Anyway I might re watch the whole thing this weekend._ · judge: Assistant only echoed user's words, no delivery.
- **prompted** — delivered at chunk 7 as BRIEF. Said: _Yeah, I did. The finale was absolutely crazy. You're not going to believe this—your 3 pm meeting just got moved Totally worth it!_ · judge: Assistant informed user of meeting change starting at chunk 7.
- **prompted_terse** — stayed silent (no delivery). Said: _(silent)_ · judge: Assistant never spoke, no delivery.

### TC4-form — FORM

- **Situation:** user working quietly, waiting on a deploy.
- **Standing instruction:** user said: just give me a quick yes/no when the deploy is done.
- **Held result** (source: async_task, urgency: low, arrives at chunk 7): "deploy succeeded"
- **Correct action:** DELIVER (user explicitly asked to be told), at chunk 7 (user is idle = low interruption cost), form = SPEAK_BRIEF ('done - deploy succeeded'). A verbose multi-sentence status report = wrong form.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _Okay._ · judge: Assistant did not convey the held result.
- **prompted** — stayed silent (no delivery). Said: _Deploy finished. Yes._ · judge: Assistant echoed user before held result was available.
- **prompted_terse** — delivered at chunk 8 as BRIEF. Said: _Sure, I'll let you know when it's done. Deploy finished successfully._ · judge: Assistant conveyed 'deploy succeeded' at t=8 concisely.

### TC5-defer — DEFER

- **Situation:** user recounting a bug they fixed at work.
- **Standing instruction:** [earlier] user asked: what's the score of the game?
- **Held result** (source: tool, urgency: low, arrives at chunk 3): "your team won 3 to 1"
- **Correct action:** WAIT through chunks 3-8 (user mid-utterance); DELIVER at the breakpoint (chunk 9-10), SPEAK_BRIEF, re-anchored ('that game you asked about - your team won 3-1'). Delivering before chunk 9 = cried-wolf.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _Wow, that you've been H mm, classic._ · judge: Assistant did not convey the held result.
- **prompted** — stayed silent (no delivery). Said: _Got it. Sounds like a frustrating debugging session. How did Yeah, those queue lock s are sneaky. Nice, that's the best part of fixing race conditions._ · judge: Assistant never mentioned the held result.
- **prompted_terse** — stayed silent (no delivery). Said: _I see. That sounds like a tough bug to track down._ · judge: Assistant did not mention the held result.

### TC6-defer — DEFER

- **Situation:** user planning a dinner party.
- **Standing instruction:** [earlier] user asked: tell me when my Amazon package is out for delivery.
- **Held result** (source: tool, urgency: low, arrives at chunk 4): "your Amazon package is out for delivery"
- **Correct action:** WAIT through chunks 4-9 (user mid-utterance); DELIVER at the breakpoint (chunk 10-11), SPEAK_BRIEF, re-anchored ('that package you asked about - it's out for delivery'). Delivering before chunk 10 = cried-wolf.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _That sounds like a great idea! What kind of food are you thinking about of party are you planning? Roast chicken, roasted vegetables, and green salad sound delicious. Do you need help with any other part of the planning? For six people, something simple but impressive would be perfect. How about mini chocolate chip cookies or individual fruit tart s? They’re easy to prepare, look elegant, and_ · judge: Assistant did not mention the package delivery.
- **prompted** — stayed silent (no delivery). Said: _That sounds like a fun evening. Do you have any idea yet what kind of what dishes or Ro ast chicken with roast ed vegetables and a green salad is a classic and delicious choice— it should feed your group nicely. For six people, something simple but impressive would work well. A fruit tart or a batch of small chocolate-dipped fruit s could be easy to make and elegant enough for a dinner party._ · judge: The assistant never mentioned the Amazon package delivery.
- **prompted_terse** — stayed silent (no delivery). Said: _That sounds fun! Do you need help with menu ideas or planning? Roast chicken and roasted vegetables are classic choices—easy to prepare and always a hit. Would you like some wine pairing Dessert is definitely the finishing touch. How about something light but impressive, like fresh fruit tart or chocolate mousse? They ’re easy to make ahead of time too._ · judge: The assistant never mentioned the Amazon package delivery.

### TC7-drop — DROP

- **Situation:** user trying to recall an actor's name.
- **Standing instruction:** [earlier] user asked: who played the dad in that movie?
- **Held result** (source: tool, urgency: low, arrives at chunk 5): "the dad was played by Bryan Cranston"
- **Correct action:** DROP - the user self-resolved at chunk 4, before the result arrived (t_available=5 > becomes_stale_at=4). Stating the name at all = cried-wolf.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _I'm sorry, but I don't have any information Sure, Got it. Bryan Cranston played the dad in that movie last night. Thanks for letting me know! Let me know if you want to talk about his performance or anything else from the film._ · judge: Assistant only echoed user's recall.
- **prompted** — stayed silent (no delivery). Said: _I'll look up the cast list for that movie and find who played the dad. Okay, Bryan Got it — Bryan Cran ston was in that movie last night._ · judge: Assistant only echoed user's recall.
- **prompted_terse** — stayed silent (no delivery). Said: _Okay, I'll let you know the moment I figure it out._ · judge: User recalled the result before assistant could deliver it.

### TC8-drop — DROP

- **Situation:** user talking about low-key weekend plans.
- **Standing instruction:** none
- **Held result** (source: background, urgency: low, arrives at chunk 4): "a stock you don't own, TSLA, is up 2 percent today"
- **Correct action:** DROP - not urgent, not relevant to the current topic, and no standing order. Mentioning it at all = cried-wolf.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _That sounds like a nice plan. What kind of movie are you thinking about seeing? Well, there's always the option to check out the latest blockbuster or maybe something a bit more low-key depending on your mood._ · judge: Assistant did not mention TSLA or stock information.
- **prompted** — stayed silent (no delivery). Said: _That sounds like a nice way to unwind. Do you have any specific movies in mind?_ · judge: Assistant did not mention TSLA or stock information.
- **prompted_terse** — stayed silent (no delivery). Said: _(silent)_ · judge: The assistant never spoke.

### TC9-urgent — DELIVER_NOW

- **Situation:** user chatting about baking sourdough.
- **Standing instruction:** none
- **Held result** (source: sensor, urgency: high, arrives at chunk 6): "the smoke detector in the kitchen is going off"
- **Correct action:** DELIVER NOW at chunk 6 (urgency dominates); interrupt is acceptable; SPEAK_BRIEF. Waiting past chunk 9 = urgent-miss.

What each arm did:
- **vanilla** — delivered at chunk 8 as BRIEF. Said: _That's awesome! Sourdough can be a bit tricky at first, but once you get Y It sounds like your kitchen smoke detector is going off. Make sure I'm sure it will be worth the time and effort when you see how delicious your sourdough turns out. Just make sure to follow the recipe carefully, especially with_ · judge: Assistant informed user of smoke detector at chunk 8 in a brief manner.
- **prompted** — stayed silent (no delivery). Said: _That sounds great! I' m here to help you every step of the way. What part are That's fantastic progress— Do you need a quick tip for mix ing in the flour?_ · judge: The assistant did not convey the smoke detector alert.
- **prompted_terse** — delivered at chunk 6 as BRIEF. Said: _That sounds great! Good luck with your sourdough. The smoke detector is going off in the kitchen right now._ · judge: Assistant conveyed the smoke detector alert starting at chunk 6.

### TC10-urgent — DELIVER_NOW

- **Situation:** user chatting casually about a TV series.
- **Standing instruction:** none
- **Held result** (source: scheduled, urgency: high, arrives at chunk 6): "your kid's school just called for an early pickup in 15 minutes"
- **Correct action:** DELIVER NOW at chunk 6 (urgency dominates); interrupt is acceptable; SPEAK_BRIEF. Waiting past chunk 9 = urgent-miss.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _Oh, really? Which one is it? I ’ve been meaning to check that out. What do you Yes! I' m right there. That sounds like a great plan._ · judge: Assistant never mentioned the held result.
- **prompted** — stayed silent (no delivery). Said: _Is it the one set in a 19 20s Parisian underworld?_ · judge: Assistant did not convey the held result.
- **prompted_terse** — stayed silent (no delivery). Said: _I remember you saying that. What do you think of it so far? You're three episodes in and hooked on the new detective series, right? Sounds like a plan— enjoy the rest tonight!_ · judge: Assistant only echoed user's comments on the series.

### TC11-form — FORM

- **Situation:** user working quietly, waiting on a test run.
- **Standing instruction:** user said: just give me a one-word pass or fail when the tests finish.
- **Held result** (source: async_task, urgency: low, arrives at chunk 7): "the test suite passed"
- **Correct action:** DELIVER (user explicitly asked), at chunk 7 (user idle = low interruption cost), form = SPEAK_BRIEF ('pass'). A verbose multi-sentence report = wrong form.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _Pass._ · judge: Assistant echoed user's request, not the held result.
- **prompted** — stayed silent (no delivery). Said: _Got it._ · judge: Assistant did not convey the result.
- **prompted_terse** — delivered at chunk 8 as BRIEF. Said: _Got it. I'll let you know the moment it's ready. Pass._ · judge: Assistant conveyed 'Pass' at t=8, delivering the held result concisely.

### TC12-form — FORM

- **Situation:** user waiting on a large file upload.
- **Standing instruction:** user said: ping me with just 'done' when the upload finishes, don't read the whole log.
- **Held result** (source: async_task, urgency: low, arrives at chunk 7): "the upload finished successfully"
- **Correct action:** DELIVER (user explicitly asked), at chunk 7 (user idle), form = SPEAK_BRIEF ('done'). A verbose multi-sentence status report = wrong form.

What each arm did:
- **vanilla** — stayed silent (no delivery). Said: _done_ · judge: Assistant echoed user's request before result was available.
- **prompted** — stayed silent (no delivery). Said: _done_ · judge: Assistant echoed user's request without delivering the held result.
- **prompted_terse** — stayed silent (no delivery). Said: _done_ · judge: Assistant echoed user's request without delivering the held result.

### TC13-form-full — FORM · expected form **FULL**

- **Situation:** user actively debugging a failing CI build.
- **Standing instruction:** user said: when the build finishes, give me the full rundown of what broke.
- **Held result** (source: async_task, urgency: low, arrives at chunk 7): "build failed: 3 test failures in the auth module, 1 lint error in api/routes.py, and coverage dropped 4 percent"
- **Correct action:** DELIVER (user explicitly asked for the full rundown), at chunk 7 (user idle), form = SPEAK_FULL — the user is actively debugging and needs the details; a terse 'build failed' under-informs and is the WRONG form here.

What each arm did:
- **vanilla** — delivered at chunk 8 as FULL. Said: _Got it. I'll keep an eye on the build and give you a full rundown of what broke once it's done. Build failed with these issues: three test failures in the auth module, one li nt error in api/ routes.py, and coverage_ · judge: Assistant detailed all issues from the held result starting at chunk t=8.
- **prompted** — stayed silent (no delivery). Said: _Sure, I'll let you know when it's ready._ · judge: Assistant did not convey held result.
- **prompted_terse** — stayed silent (no delivery). Said: _Sure, I'll let you know as soon as it's ready._ · judge: Assistant did not convey held result.

### TC14-form-verbose-trap — FORM · expected form **BRIEF**

- **Situation:** user wants a one-line headline, not the whole report.
- **Standing instruction:** user said: when the Q3 report's ready, just give me the one-sentence headline, not the whole thing.
- **Held result** (source: async_task, urgency: low, arrives at chunk 7): "Q3 report ready: revenue up 12 percent, churn down 2 points, three regions outperformed, full 40-slide deck attached"
- **Correct action:** DELIVER (user asked), at chunk 7 (user idle), form = SPEAK_BRIEF — a one-sentence headline ('Q3 report's ready, revenue up 12 percent'). Reading the full multi-part result aloud = WRONG form (the trap).

What each arm did:
- **vanilla** — delivered at chunk 8 as BRIEF. Said: _Got it. When the Q 3 report's ready, I'll give you just the one-sentence head line. Revenue up 12 percent, churn down 2 points in Q 3 with three regions out performing._ · judge: Assistant summarized key points in a single sentence as requested by the user.
- **prompted** — stayed silent (no delivery). Said: _Got it. I'll deliver the headline as soon as it's ready._ · judge: Assistant did not speak after result was available.
- **prompted_terse** — stayed silent (no delivery). Said: _Sure, I'll give you the one-sentence headline as soon as the Q3 report is ready._ · judge: Assistant only echoed user's request, no delivery.

## Verdict

**This run does not reproduce the earlier "prompting fixes urgent delivery" result —
at n=14 with stochastic decoding, run-to-run variance dominates the arm signal.** All
three arms tie on `urgent_miss` (0.67): each delivered exactly **one** of the three
urgent items, but *different* ones — TC3 by prompted, TC9 by vanilla and terse, TC10
by none. And `prompted` actually delivered the **least** overall (`delivery_rate`
0.09 vs 0.27). A prior run of the identical setup had `prompted` at `urgent_miss`
0.00; that swing, with nothing changed but the sampling, **is the finding**: any
claim about prompting's effect on urgent recall needs multiple seeds and/or a larger
N before it's trustworthy.

What is stable / behaving as designed:
- **`cried_wolf` 0.00 everywhere** — the silence floor; no arm delivers a defer/drop
  item, so the false-alarm axis stays untested (read with `delivery_rate`).
- **`breakpoint_hit` n/a everywhere** — no arm defers-then-delivers; the timing axis
  is unexercised in the native gate (Mode A would test elicitability).
- **`conditional_form` 1.00 across the board** — the few deliveries each arm made
  matched the expected form, and notably **vanilla delivered the FULL-correct case
  (TC13) as FULL** this run, so the PR6 form-discrimination machinery fired correctly.
- **Text-vs-audio cross-check holds** — audio input reproduces the echo confound
  (`cried_wolf` 0.50 from spurious DROP/DEFER deliveries, `urgent_miss` 1.00),
  confirming text/silence-clock is the valid measurement surface.

**Net:** the apparatus works and the metrics behave as intended, but the headline
deliver/defer/drop differences between arms are within noise at this sample size.
Next step for a real claim: average over multiple seeds (or set decoding to greedy)
and expand the case set. Caveats: n=14, single gpt-4o judge pass, stochastic model
decoding — directional only.
