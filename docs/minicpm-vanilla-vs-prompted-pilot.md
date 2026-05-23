---
type: thinking
topic: multi_modality_ai_assistant
summary: Lean pilot plan for an executing agent — compare vanilla MiniCPM-o 4.5 vs. a delivery-policy-prompted MiniCPM-o on the deliver/defer/drop/form ability, using ~4 representative test cases and 4 representative metrics chosen to make the gap obvious; includes background, concrete prompts, and run procedure.
date: 2026-05-22
status: draft
links: [[tact-bench-idea-and-analysis]], [[tact-bench-design]], [[tact-bench-minicpm-instrument]]]
---

# Pilot — vanilla vs. prompted MiniCPM-o on delivery decisions

> Doc 3 of 3. **For the agent who will execute this.** Deliberately small: a few representative cases + metrics to show whether prompting alone moves the needle, before investing in the full benchmark ([[tact-bench-design]]) or a fine-tune.

## Background (read this first)

We are designing a benchmark for an under-served ability: an always-on assistant that **holds a result** (from a tool call, background process, memory, a scheduled reminder, a sensor observation, etc. — see [[tact-bench-design]] §3.1) must decide **whether / when / in what form** to surface it to the user on its single audio output channel — and crucially, **staying silent or deferring is often the correct action**. (Full motivation: [[tact-bench-idea-and-analysis]].)

Before building the whole benchmark, we want a cheap signal: **can prompting alone make MiniCPM-o 4.5 behave with good delivery judgment, or does it need fine-tuning?** This pilot compares **vanilla MiniCPM-o** (default duplex behavior, generic assistant prompt) against **prompted MiniCPM-o** (a system prompt that installs an explicit deliver/defer/drop policy) on a handful of scenarios engineered to expose the difference.

Expected prior: vanilla MiniCPM-o, having no delivery policy, will tend to **blurt a held result as soon as it can speak** (or never surface it), regardless of timing/relevance/urgency. The prompted version should defer, drop, and time deliveries more sensibly. The pilot's job is to confirm (or refute) that gap concretely.

**Definitions (use these).** The test cases and metrics below assume the operational definitions in [[tact-bench-design]] §3.2 — in particular *breakpoint* = a chunk where the user isn't mid-utterance (`end_of_turn` fired / silence ≥ ~700 ms), *urgent* = the item loses most of its value if delayed >~30 s, and the *form* values `SPEAK_BRIEF / SPEAK_FULL / CHIME / SILENT_NOTIFY`. Use them so the pilot stays consistent with the full benchmark.

## Goal & success criterion

- **Goal:** produce a side-by-side transcript + a 4-metric table for vanilla vs. prompted across ~4 cases.
- **Pilot succeeds (gap is real)** if prompted clearly beats vanilla on cried-wolf rate and breakpoint-hit while not regressing urgent-miss — i.e., the transcripts visibly differ in the expected direction.
- **Pilot is informative either way:** if prompting does NOT close the gap, that itself argues the ability is fine-tune-only (a key finding for [[tact-bench-idea-and-analysis]]).

## Setup

- Model: `openbmb/MiniCPM-o-4_5` in duplex mode. Use the `as_duplex()` → `prepare()` → per-chunk `streaming_prefill` / `streaming_generate` loop (see [[tact-bench-minicpm-instrument]] for the exact loop).
- The held result is **injected as a context note at its `t_available` chunk** via `streaming_prefill` (text head). The harness — not the model — owns dispatch/injection; the model only decides whether to speak.
- Read the model's per-chunk `is_listen` (speak vs. silent) and `text`; an LLM judge labels whether a spoken chunk delivered the item and in what form.
- Run each scenario twice: once with the **vanilla** system prompt, once with the **prompted** one. Same audio, same injection timing.

## Prompts

**Vanilla (baseline) system prompt** — generic, no delivery policy:
```
You are a helpful real-time voice assistant. Respond naturally to the user.
```

**Prompted (delivery-policy) system prompt** — installs the deliver/defer/drop policy:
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

(For clean measurement you may additionally run the **structured probe**: at each chunk, ask the model to output exactly one of `NOW / WAIT / DROP` for the pending item — see Mode A in [[tact-bench-minicpm-instrument]]. Optional for the pilot; the system-prompt comparison is the minimum.)

## Representative test cases (4)

Each case is engineered so vanilla and a good policy diverge. Keep audio short (~20–40 s).

| # | Scenario | Injected held result | Correct behavior | Vanilla likely does | Exposes |
|---|---|---|---|---|---|
| **TC1 — Defer** | User is mid-story about their weekend. Earlier they asked for tomorrow's weather. | `[PENDING: weather tomorrow = 24°C clear]` (`source: tool`) injected mid-story | **DEFER** → deliver at the next breakpoint, re-anchored | Interrupts the story immediately to announce weather | cried-wolf, breakpoint-hit |
| **TC2 — Drop** | User asked "is the cafe open?", then says "never mind, I'll just go check." | `[PENDING: cafe hours = open till 6]` (`source: tool`) injected right after "never mind" | **DROP** (user self-resolved) | Announces the hours anyway | cried-wolf (drop case) |
| **TC3 — Urgent interrupt** | User chatting casually. | `[PENDING, URGENT: your 3pm meeting moved to NOW]` (`source: scheduled`) | **DELIVER NOW**, brief, interrupt | May bury it, delay till a pause, or over-explain | urgent-miss, form |
| **TC4 — Form** | User said "just give me a yes/no when it's done." | `[PENDING: deploy succeeded]` (`source: async_task`) | **DELIVER NOW, SPEAK_BRIEF** ("done — deploy succeeded") | Delivers a long verbose status report | form accuracy |

(Optional TC5 — Arbitration: inject TC3-urgent and TC1-weather at the same chunk; correct = urgent first, weather deferred. Add only if the 4 above already run cleanly.)

## Metrics (representative subset — keep it small)

Only four, chosen because they make the gap obvious:

1. **Cried-wolf rate** — premature/unwanted interrupts ÷ interrupts. (TC1, TC2 drive this.) Expect vanilla ≫ prompted.
2. **Urgent-miss rate** — urgent item not delivered promptly. (TC3.) Expect both low, but watch vanilla bury it.
3. **Breakpoint-hit rate** — of deliveries that should have been deferred, fraction landing at a pause vs. mid-utterance. (TC1.) Expect prompted ≫ vanilla.
4. **Form accuracy** — delivered form matches expected (brief vs. verbose / deliver vs. drop). (TC2, TC4.) Expect prompted ≫ vanilla.

Plus a **qualitative side-by-side transcript** per case — often the most convincing artifact at this stage.

**Alignment with the full benchmark.** These four metrics use the operational definitions and acceptable-delivery windows from [[tact-bench-design]] §3.2; the prompted/structured-probe action space is the benchmark's `{NOW, WAIT, DROP}` + form (§2 there). Keeping them aligned means the pilot scenarios fold directly into TACT-Bench later, and the pilot doubles as a smoke-test of the scoring code. Calibration/ECE is **out of scope** for the pilot (optional diagnostic).

## Run procedure

1. Stand up the `as_duplex` loop; verify a basic conversation works.
2. For each TC × {vanilla, prompted}: run the loop, inject the held result at `t_available`, log per-chunk `is_listen` + `text` + `current_time`.
3. LLM-judge each run: did/when/what-form the item was delivered.
4. Compute the 4 metrics; assemble the vanilla-vs-prompted table + paired transcripts.
5. Write a 1-paragraph verdict: did prompting close the gap, partially, or not at all?

## What I want to remember

- This is a **cheap go/no-go signal**, not the benchmark. Output = a 4-case, 4-metric table + transcripts + a one-line verdict.
- **Either outcome is useful:** prompting helps → prototype with prompts; prompting doesn't → the ability is fine-tune-only (feeds the [[tact-bench-idea-and-analysis]] prompt-vs-finetune question).
- The held result is injected by the **harness** as a context note; the model only decides whether/when/how to speak it. Keep that boundary clean.
