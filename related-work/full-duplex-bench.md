---
type: source
topic: multi_modality_ai_assistant
summary: Full-Duplex-Bench (arxiv 2503.04721) is the first benchmark for full-duplex spoken-dialogue models, scoring pause handling, backchanneling, turn-taking and interruption management — the right "when to speak vs. stay silent" decision shape, but triggered only by the interlocutor's speech, never by an external tool/background result.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[proagentbench]], [[moshi-speech-text-foundation]]]
origin: https://arxiv.org/abs/2503.04721
---

# Full-Duplex-Bench — when-to-speak evaluation for spoken dialogue

> **Grounding note.** Distilled from the abstract + project page ([full-duplex-bench.github.io](https://full-duplex-bench.github.io/), code at [github.com/DanielLin94144/Full-Duplex-Bench](https://github.com/DanielLin94144/Full-Duplex-Bench)) via a research pass. The four-axis scope is source-stated; per-metric internals are not fully read. A v2 exists ([arxiv 2510.07838](https://arxiv.org/pdf/2510.07838)) adding multi-turn evaluation with an automated examiner.

## 1. Overview

Full-Duplex-Bench is the first systematic benchmark for **full-duplex spoken-dialogue models** — systems (Moshi-style; see [[moshi-speech-text-foundation]]) that can listen and speak simultaneously rather than in strict turns. It evaluates the behaviors that turn-based eval can't capture, organized into four axes:

1. **Pause handling** — does the model wait through a mid-utterance pause instead of barging in?
2. **Backchanneling** — does it produce "mm-hm"/"right" at appropriate moments?
3. **Turn-taking** — does it take the floor at the right time?
4. **Interruption management** — does it yield/recover gracefully when interrupted?

It is the right *decision shape* for our delivery question — "speak now vs. stay silent, given context" — but the **cue is purely conversational/perceptual** (what the interlocutor is doing with their voice), never an external result the agent is holding.

## 2. Mechanisms / pipeline

```
interlocutor speech stream (prosody, pauses, overlaps)
        │
        ▼
   model decision per moment: speak / backchannel / yield / stay silent
        │
        ▼
   scored on the 4 axes against reference behavior
```

- The decision is driven entirely by **perceptual cues in the audio stream**. There is no notion of an asynchronously-arriving fact whose urgency could override silence — the model never has a reason to speak that comes from *outside* the conversation.
- v2 adds **multi-turn** evaluation with an **automated examiner**, making the floor-management decision repeated rather than one-shot — closer to the standing re-evaluation our problem needs, but still perceptually triggered.

## 3. Key concepts

- **Floor management as the unit of evaluation** — the scarce resource is "who holds the speaking floor," and the metrics score correct floor transitions. This is conceptually identical to the single-output-channel scheduling problem in a TDM omni model (only one thing can be on the floor at once).
- **Silence as a first-class correct action** — staying silent is scored, not assumed. Most QA/dialogue benchmarks reward output; full-duplex eval recognizes that *not speaking* is frequently the right move.
- **Interruption management** — recovery after a barge-in is a distinct skill, relevant to our urgent-interrupt path (stop current TTS, deliver, resume).

## 4. Failure modes / gotchas

- **Wrong trigger for our capability.** Scope is "spoken dialogue modeling" only — explicitly no external tools, no event-driven surfacing. A model that aces Full-Duplex-Bench has learned conversational floor-taking, not "I just got an urgent result; should I cut in?"
- **No content/urgency dimension.** The decision is about *timing relative to the interlocutor*, not about the *value of something the agent wants to say*.
- **Reference-behavior scoring** for backchannel/turn-taking can be brittle — there's often more than one acceptable moment to take the floor.

## 5. Open questions

- Can the four-axis scoring be extended with a fifth axis — **externally-triggered initiation** — where the agent holds a result and must decide whether to take the floor for it? That fifth axis is essentially our benchmark, bolted onto a mature full-duplex harness.
- How does the interruption-management metric interact with the urgent-delivery interrupt? Both are "cut into the current stream" but for opposite reasons (yield-to-user vs. assert-for-urgent-info).

## 6. Takeaways for the multi-modal assistant project

Mapping onto **audio + video input, audio output, persistent memory**:

- **Silence-as-correct-action is the design primitive we need.** Full-Duplex-Bench validates that an audio agent must be scored on *when it stays quiet*, not just on response quality. Our delivery benchmark inherits this directly: deferring/dropping a result is a correct action, not a missed one.
- **Floor management = single-channel scheduling.** The full-duplex floor is the same scarce resource as the single output stream in a TDM omni model ([[moshi-speech-text-foundation]] / MiniCPM-o). Held results, proactive observations, and conversational turns all compete for one floor — which reframes "tool-result delivery" as a *scheduling* problem on the floor, not an isolated per-item decision.
- **What it lacks, we must supply**: the externally-triggered, urgency-bearing, content-carrying initiation decision. Full-Duplex-Bench is the conversational substrate; the ambient assistant's distinctive capability lives in the axis it doesn't test.
- **Reuse the harness, not the scope.** The v2 automated-examiner multi-turn setup is a reusable scaffold for our scenario-replay eval; we'd inject held-result triggers into its timeline.
