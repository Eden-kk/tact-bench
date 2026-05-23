---
type: source
topic: multi_modality_ai_assistant
summary: The HCI interruptibility / notification literature (Horvitz cost-of-interruption, Fogarty-Hudson sensor models, Iqbal-Bailey Oasis breakpoints, and the "Intelligent Notification Systems" survey arxiv 1711.10171) is the conceptual foundation for deciding whether/when to interrupt a user — it has our exact decision variables and a cost-asymmetric scoring tradition, but predates LLM agents and is human-subjects modeling, not a model benchmark.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[proagentbench]], [[visionclaw-paper-qa]]]
origin: https://arxiv.org/pdf/1711.10171
---

# Intelligent Notification Systems & interruptibility (HCI foundation)

> **Grounding note.** This note bundles a research-cluster, not one paper: the *Intelligent Notification Systems* survey ([arxiv 1711.10171](https://arxiv.org/pdf/1711.10171)) plus the foundational HCI works it synthesizes. Accuracy figures below are as restated by the survey/citing corpus, not read off the original PDFs — treat as indicative. This is pre-LLM HCI; its value is the *decision model and variables*, not a model leaderboard.

## 1. Overview

Two decades before LLM agents, HCI researchers formalized the exact decision our ambient assistant faces: **given a piece of information and the user's current state, is now an opportune moment to interrupt, and what is the cost if it isn't?** Key works:

- **Horvitz et al. — cost-of-interruption / Lumiere.** Bayesian models predicting user attention and the *expected cost* of interrupting; reported ~82% accuracy. Origin of the "expected cost of interruption" framing.
- **Fogarty & Hudson — Predicting Human Interruptibility with Sensors** (TOCHI 2005). Sensor-based models of office-worker interruptibility, ~79.5% accuracy. The canonical "is the user interruptible right now" predictor.
- **Iqbal & Bailey — Oasis** + *Effects of Intelligent Notification Management* (CHI'08). Deliver notifications at **task breakpoints** (natural seams in activity) to minimize disruption.
- **Intelligent Notification Systems: A Survey of the State of the Art** ([1711.10171](https://arxiv.org/pdf/1711.10171)). Umbrella synthesis of interruptibility, receptivity, opportune moments, breakpoints, and content relevance/urgency.

## 2. Mechanisms / pipeline — the decision variables

The survey's taxonomy is essentially the variable set for our [[tact-bench-capability-and-gap]] (variables (a)–(d) the project keeps returning to):

```
candidate notification + user/context state
        │
        ▼
   ┌──────────────────────────────────────────────┐
   │ URGENCY        — does the content's value decay?
   │ RELEVANCE      — does it relate to current activity?
   │ RECEPTIVITY    — is the user in a state to accept it?
   │ OPPORTUNE MOMENT / BREAKPOINT — is there a seam now?
   │ INTERRUPTION COST — what does interrupting cost here?
   └──────────────────────────────────────────────┘
        │
        ▼
   deliver now  /  wait for breakpoint  /  suppress
```

- **Breakpoint delivery** (Iqbal/Oasis) is the mechanism behind our "defer to a conversational lull" policy — wait for a seam in the user's activity rather than cutting mid-task. The conversational analogue is the end-of-turn / Listen-gate boundary.
- **Expected-cost framing** (Horvitz) is why the right objective is value-net-of-interruption-cost, not raw helpfulness — the same objective [[proagentbench]] later operationalized as precision=interruption-cost.

## 3. Key concepts

- **Interruptibility ≠ urgency.** A result can be urgent yet the moment wrong, or non-urgent but a perfect breakpoint exists. The two combine; they're not one knob. (Mirrors the [[visionclaw-paper-qa]] Q4 correction: "interrupt iff the user needs it before their next dependent decision," which is not the same as urgency.)
- **Receptivity vs. interruptibility.** Interruptibility = can the user be interrupted; receptivity = will they welcome *this content*. Distinct — a user can be interruptible but unreceptive to a given topic.
- **Breakpoints** — disruption is far lower at natural activity seams; find the seam rather than minimizing latency.
- **Cost asymmetry** — false interrupt (cried wolf) vs. missed delivery have different, context-dependent costs; scoring must be cost-weighted, and ideally measure *calibration*.

## 4. Failure modes / gotchas

- **Not an agent benchmark.** Human-subjects modeling with sensor features — there's no LLM task harness, no tool-result trigger, no notion of an agent that *generated* the content. We can't run a model against it.
- **Pre-LLM feature sets.** Models keyed on calendar/sensor/activity features, not on conversational + multimodal context an ambient assistant has.
- **Accuracy figures are indicative**, restated secondhand; the absolute numbers matter less than the variable taxonomy.

## 5. Open questions

- Which of the five variables are *recoverable from the audio+video+memory context* our assistant already has, vs. require new sensing? (e.g., breakpoint detection ≈ end-of-turn detection we already do; receptivity may need a learned user model.)
- Can "breakpoint delivery" be unified with full-duplex floor-management ([[full-duplex-bench]])? A conversational breakpoint *is* a floor-yield opportunity.

## 6. Takeaways for the multi-modal assistant project

Mapping onto **audio + video input, audio output, persistent memory**:

- **This is where our four decision variables come from** — urgency, relevance, user-asked (≈ receptivity/standing instruction), interruption cost. The benchmark we design should be explicit that it is *porting the HCI interruptibility model onto an LLM-agent + tool-result trigger*. That framing is the literature gap stated precisely: HCI has the decision model but no agent; proactive-agent benchmarks have the agent but a weaker decision model.
- **Breakpoint delivery → defer-to-lull policy.** Our deferred-delivery path should target conversational breakpoints (end-of-turn, Listen-gate transitions), not just "wait N seconds." This is a concrete, grounded design rule for the async-tool harness.
- **Cost-asymmetric, calibration-aware scoring.** Inherit Horvitz's expected-cost objective: score the assistant on cost-weighted interrupt decisions and on whether its urgency estimates are *calibrated*, not just on accuracy.
- **Receptivity needs memory.** "Will the user welcome this now" depends on history (did they already ask? did I already tell them? standing preferences?) — directly couples the delivery decision to the persistent-memory pillar ([[background-memory-systems-2026]]).
