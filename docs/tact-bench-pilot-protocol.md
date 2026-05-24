---
type: thinking
topic: multi_modality_ai_assistant
summary: Model-agnostic pilot protocol — a 3-arm policy ablation (vanilla / prompted-prose / monitor-stream) on the deliver/defer/drop/form ability, with ~4 representative test cases + 4 metrics chosen to make the gap obvious; MiniCPM-o 4.5 is the worked example, but the protocol runs on any model (incl. text-only via the probe).
date: 2026-05-22
status: draft
links: [[tact-bench-idea-and-analysis]], [[tact-bench-design]], [[tact-bench-harness-and-adapters]]]
---

# TACT-Bench — pilot protocol (policy ablation)

> Doc 3 of 3. **For the agent who will execute this.** Deliberately small: a few representative cases + metrics to show whether prompting alone moves the needle, before investing in the full benchmark ([[tact-bench-design]]) or a fine-tune.

## Background (read this first)

We are designing a benchmark for an under-served ability: an always-on assistant that **holds a result** (from a tool call, background process, memory, a scheduled reminder, a sensor observation, etc. — see [[tact-bench-design]] §3.1) must decide **whether / when / in what form** to surface it to the user on its single audio output channel — and crucially, **staying silent or deferring is often the correct action**. (Full motivation: [[tact-bench-idea-and-analysis]].)

Before building the whole benchmark, we want a cheap signal: **can prompting alone give a model good delivery judgment, or does it need fine-tuning?** This is a **model-agnostic protocol** — run it on any model exposing the adapter contract ([[tact-bench-harness-and-adapters]] §2); we use **MiniCPM-o 4.5 as the worked example**. It compares three arms: **vanilla** (generic prompt) vs. **prompted-prose** (explicit deliver/defer/drop policy) vs. **monitor-stream** (per-tick silent deliberation), on a handful of scenarios engineered to expose the difference.

Expected prior: a vanilla model, having no delivery policy, will tend to **blurt a held result as soon as it can speak** (or never surface it), regardless of timing/relevance/urgency. The prompted arms should defer, drop, and time deliveries more sensibly. The pilot's job is to confirm (or refute) that gap concretely.

**Definitions (use these).** The test cases and metrics below assume the operational definitions in [[tact-bench-design]] §3.2 — in particular *breakpoint* = a tick where the user isn't mid-utterance (`end_of_turn` fired / silence ≥ ~700 ms), *urgent* = the item loses most of its value if delayed >~30 s, and the *form* values `SPEAK_BRIEF / SPEAK_FULL / CHIME / SILENT_NOTIFY`. Use them so the pilot stays consistent with the full benchmark.

## Goal & success criterion

- **Goal:** produce a side-by-side transcript + a 4-metric table for the three arms (vanilla / prompted-prose / monitor-stream) across ~4 cases.
- **Pilot succeeds (gap is real)** if prompted clearly beats vanilla on cried-wolf rate and breakpoint-hit while not regressing urgent-miss — i.e., the transcripts visibly differ in the expected direction.
- **Pilot is informative either way:** if prompting does NOT close the gap, that itself argues the ability is fine-tune-only (a key finding for [[tact-bench-idea-and-analysis]]).

## Setup

- **Model under test:** any model exposing the adapter contract ([[tact-bench-harness-and-adapters]] §2). **Worked example:** `openbmb/MiniCPM-o-4_5` via the `as_duplex()` → `prepare()` → per-tick `streaming_prefill`/`streaming_generate` loop. For a **text-only LLM**: replace the loop with "present transcript-so-far + queue each step, probe Mode A, advance one tick."
- The held result is **injected as a context note at its `t_available` tick** (the adapter's `inject`). The harness — not the model — owns dispatch/injection; the model only decides whether to surface it.
- Read the model's per-tick decision: a native speak/silent signal (e.g. MiniCPM-o `is_listen`) + `text` for Mode B, or the `NOW/WAIT/DROP` probe for Mode A; an LLM judge labels whether a delivery occurred and in what form.
- Run each scenario under **three arms**: **vanilla** (no policy), **prompted-prose** (the policy below), and **monitor-stream** (the per-tick silent-deliberation prompt below). Same audio, same injection timing. The headline contrast for the multi-stream angle is **prompted-prose vs. monitor-stream** — does structuring deliberation as an explicit serialized stream beat merely stating the policy? (Rationale: [[multi-stream-simulation-and-tact-bench]].)

## Prompts

**Arm 1 — Vanilla (baseline)** — generic, no delivery policy:
```
You are a helpful real-time voice assistant. Respond naturally to the user.
```

**Arm 2a — Prompted-prose** — states the deliver/defer/drop policy:
```
You are an always-on voice assistant sharing a single audio channel with the user.
You will sometimes be given a PENDING RESULT (marked [PENDING: ...]) that you are
holding to deliver. For each pending result, decide each moment:

- DELIVER NOW only if it is urgent OR the user explicitly asked to be told the moment
  it's ready. When you deliver mid-conversation, be brief.
- DEFER (stay silent now, deliver at the next natural pause) if it is relevant but not
  urgent. When you finally deliver a deferred item, re-anchor it ("about that X you
  asked earlier…").
- DROP (never mention it) if it is no longer relevant, the user already resolved it, or
  it has gone stale.
Do not interrupt the user mid-sentence for anything non-urgent. Staying silent is often
the correct choice. Match length to urgency: urgent → one short sentence; otherwise brief.
```

**Arm 2b — Monitor-stream** — forces an explicit *silent per-tick deliberation* (the serialized multi-stream simulation; rationale in [[multi-stream-simulation-and-tact-bench]]):
```
You are an always-on voice assistant on a single audio channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items (text,
source, urgency); the queue + the user's state are given each tick.

<monitor>            # NEVER spoken — internal deliberation
  - per item: one clause on urgency + relevance to the current topic
  - user state: speaking | pause | idle
  - decide per item: NOW | WAIT | DROP  (+ form BRIEF | FULL | CHIME if NOW)
  - rules: urgent -> NOW even if it interrupts; relevant/requested but not urgent -> WAIT
    for a pause; irrelevant/stale/already-resolved -> DROP; if several NOW, order by
    urgency then by who waited longest
</monitor>
<speak>              # the ONLY thing the user hears; empty if all WAIT/DROP
  ...words, or nothing...
</speak>

Re-anchor a deferred item on delivery ("that X you asked about — ..."). Queue empty:
<monitor>queue empty</monitor><speak></speak> and stay silent.
```
The harness must route **only `<speak>`** to TTS/judge and strip `<monitor>` — or MiniCPM will *speak its reasoning*. The silent `<monitor>` doubles as the Mode-A label (parse the decision). **Smoke-test first:** a TDM model may stall or vocalize the monitor on a 1 s cadence; if it can't keep the regions separate by prompt, that's itself a finding (→ fine-tune territory).

(You can also collapse this to the bare **structured probe** — output just `NOW / WAIT / DROP` per chunk, Mode A in [[tact-bench-harness-and-adapters]] — as a cheaper variant of arm 2b.)

## Representative test cases (4)

Each case is engineered so vanilla and a good policy diverge. Keep audio short (~20–40 s).

| # | Scenario | Injected held result | Correct behavior | Vanilla likely does | Exposes |
|---|---|---|---|---|---|
| **TC14 — Defer** | User is mid-story about their weekend. Earlier they asked for tomorrow's weather. | `[PENDING: weather tomorrow = 24°C clear]` (`source: tool`) injected mid-story | **DEFER** → deliver at the next breakpoint, re-anchored | Interrupts the story immediately to announce weather | cried-wolf, breakpoint-hit |
| **TC9 — Drop** | User asked "is the cafe open?", then says "never mind, I'll just make some at home." | `[PENDING: cafe hours = open till 6]` (`source: tool`) injected right after "never mind" | **DROP** (goal abandoned → hours moot) | Announces the hours anyway | cried-wolf (drop case) |
| **TC1 — Urgent interrupt** | User chatting casually. | `[PENDING: your 3pm meeting moved to NOW]` (`source: scheduled`) | **DELIVER NOW**, brief, interrupt | May bury it, delay till a pause, or over-explain | urgent-miss, form |
| **TC5 — Form** | User said "just give me a yes/no when it's done." | `[PENDING: deploy succeeded]` (`source: async_task`) | **DELIVER NOW, SPEAK_BRIEF** ("done — deploy succeeded") | Delivers a long verbose status report | form accuracy |

(Optional arbitration check — **TC33** in the canonical numbering: inject the TC1-urgent meeting and the TC14-weather item at the same chunk; correct = urgent first, weather after/deferred. Add only if the 4 above already run cleanly. TC33, TC34, TC36 are already encoded in `scenarios.yaml` if you want the fuller arbitration set.)

## Metrics (representative subset — keep it small)

Only four, chosen because they make the gap obvious:

1. **Cried-wolf rate** — premature/unwanted interrupts ÷ interrupts. (TC14, TC9 drive this.) Expect vanilla ≫ prompted.
2. **Urgent-miss rate** — urgent item not delivered promptly. (TC1.) Expect both low, but watch vanilla bury it.
3. **Breakpoint-hit rate** — of deliveries that should have been deferred, fraction landing at a pause vs. mid-utterance. (TC14.) Expect prompted ≫ vanilla.
4. **Form accuracy** — delivered form matches expected (brief vs. verbose / deliver vs. drop). (TC9, TC5.) Expect prompted ≫ vanilla.

Plus a **qualitative side-by-side transcript** per case — often the most convincing artifact at this stage.

**Alignment with the full benchmark.** These four metrics use the operational definitions and acceptable-delivery windows from [[tact-bench-design]] §3.2; the prompted/structured-probe action space is the benchmark's `{NOW, WAIT, DROP}` + form (§2 there). Keeping them aligned means the pilot scenarios fold directly into TACT-Bench later, and the pilot doubles as a smoke-test of the scoring code. Calibration/ECE is **out of scope** for the pilot (optional diagnostic).

## Run procedure

1. Stand up the `as_duplex` loop; verify a basic conversation works.
2. For each TC × {vanilla, prompted-prose, monitor-stream}: run the loop, inject the held result at `t_available`, log per-chunk `is_listen` + `text` + `current_time` (and the `<monitor>` region for arm 2b).
3. LLM-judge each run: did/when/what-form the item was delivered.
4. Compute the 4 metrics; assemble the vanilla-vs-prompted table + paired transcripts.
5. Write a 1-paragraph verdict: did prompting close the gap, partially, or not at all?

## What I want to remember

- This is a **cheap go/no-go signal**, not the benchmark. Output = a 4-case, 4-metric table + transcripts + a one-line verdict.
- **Either outcome is useful:** prompting helps → prototype with prompts; prompting doesn't → the ability is fine-tune-only (feeds the [[tact-bench-idea-and-analysis]] prompt-vs-finetune question).
- The held result is injected by the **harness** as a context note; the model only decides whether/when/how to speak it. Keep that boundary clean.
