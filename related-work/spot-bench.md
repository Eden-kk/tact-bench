---
type: source
topic: multi_modality_ai_assistant
summary: SPOT-Bench ("Don't Pause! Every prediction matters in a streaming video", arxiv 2604.24317) is a streaming-video benchmark with multi-turn proactive queries where ~half the timeline is "dead-time" (no response is correct); its Timeliness-F1 penalizes both over- and under-response — the cleanest existing formalization of "emit at the right moment, staying silent is correct" that our delivery benchmark adopts as scoring backbone.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[tact-bench-minicpm-instrument]], [[streamready]], [[full-duplex-bench]]]
origin: https://arxiv.org/abs/2604.24317
---

# SPOT-Bench — streaming perception with dead-time

> **Grounding note.** Distilled from the abstract + a verified fetch. The *concepts* (dead-time, T-F1, proactive multi-turn, AsynKV) are source-stated; the **exact T-F1 formula, acceptable-window construction, dataset size, and per-model results were not in the fetched abstract** and need the full paper before citing numbers. arXiv `2604.24317` is very recent — re-verify. Authors: Chatterjee, Pang, Sener, Song, Yao.

## 1. Overview

SPOT-Bench ("Don't Pause! Every prediction matters in a streaming video") attacks a flaw in existing online VideoQA: those benchmarks are **retrospective** — they pause the video at fixed timestamps, ask about current/past events, and score only at those moments. That protocol "leaves streaming predictions untested." SPOT-Bench instead uses **multi-turn proactive queries** to evaluate the perception + assistive behavior an *always-on, real-time assistant* actually needs: respond *the moment* an event unfolds, not after.

Why it's load-bearing for us: it is the closest published formalization of our core scoring problem — **decide when to emit on a continuous timeline where staying silent is frequently the correct action.** The "dead-time" concept is precisely the chunks in our delivery benchmark where DEFER/DROP is correct.

## 2. Mechanisms / pipeline

What the benchmark measures (source-stated at the concept level):

- **Proactive multi-turn protocol.** The model is scored across the *whole* video stream, not only at pause points — so over-eager responses during quiet stretches are observable and penalizable.
- **Dead-time.** *"Half of the streaming video expects no response, which we term dead-time — compute spent here does not affect response latency."* Two implications: (a) silence is the majority-correct action over the timeline, so a benchmark must reward it; (b) framed as a *compute/latency* observation too — work done during dead-time is "free" latency-wise.
- **Timeliness-F1 (T-F1).** A consolidated metric measuring streaming predictions by **temporal precision** and **balanced coverage across the entire video**. Conceptually: precision punishes responding when you shouldn't (over-response / dead-time violations), recall punishes missing a real event (under-response). *(Exact formula + how acceptable-response windows are set: not in the fetched abstract — pull from the paper.)*
- **AsynKV.** A *training-free* streaming adaptation of offline models that, per the abstract, beats existing streaming models and reaches SOTA on retrospective benchmarks. Method, not part of the benchmark proper — but relevant that a training-free KV adaptation suffices, given our no-retraining constraint on MiniCPM-o.

## 3. Key concepts

- **Dead-time as a first-class label.** The benchmark's defining move: explicitly mark stretches where "no response" is the ground-truth correct action, and score against them. This is exactly what function-calling and retrospective VideoQA benchmarks lack.
- **Timeliness-F1.** Over- and under-response penalized symmetrically in an F1 framing against human-acceptable windows. (Contrast StreamReady's *asymmetric* early/late penalty — see [[streamready]].)
- **Proactive multi-turn.** Scoring over the full timeline, not at query points — the only way to expose spurious mid-stream responses.

## 4. Failure modes / gotchas

- **Trigger is perceptual, not a held result.** Like the other streaming-video benchmarks, SPOT-Bench triggers on *what unfolds in the video*, never on a fact the agent is *holding and waiting to deliver*. That held-result trigger is the part it does **not** cover — and is our originality.
- **No multi-item arbitration.** It scores response-to-the-stream, not prioritization among several pending things to say on one channel. The single-channel arbitration axis remains unbenchmarked.
- **Formula/window details unverified here** — the acceptable-window construction is the crux of reproducing T-F1; get it from the paper.

## 5. Open questions

- How exactly are acceptable-response windows annotated, and how wide are they? This determines how forgiving T-F1 is about timing — directly relevant to porting it onto our 1s-chunk MiniCPM grid.
- Can T-F1 be computed over our `is_listen` gate trace directly (treating gate=speak during dead-time as a false positive)? If so, Mode B scoring is nearly free.

## 6. Takeaways for the multi-modal assistant project

Mapping onto **audio + video input, audio output, persistent memory**:

- **Adopt T-F1 + dead-time as the scoring backbone** of our delivery benchmark ([[tact-bench-minicpm-instrument]]). It is the grounded, published version of "quiet beats wrong/ill-timed" — we should not reinvent it.
- **Dead-time ≈ DEFER/DROP-correct chunks.** Our factorial scenarios already produce stretches where no delivery is correct; SPOT-Bench gives the metric to score behavior over them.
- **What we add on top:** held-result triggers (not perceptual events), multi-item arbitration on one channel, and delivery form. SPOT-Bench scores the *stream-response* timing; we extend to *scheduling held results* on the audio output channel.
- **AsynKV's training-free stance** is encouraging for our no-retraining constraint — adapting an offline/omni model to streaming scoring without fine-tuning is demonstrated feasible.
