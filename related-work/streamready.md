---
type: source
topic: multi_modality_ai_assistant
summary: StreamReady ("Learning What to Answer and When in Long Streaming Videos", arxiv 2603.08620) introduces the Answer Readiness Score — a timing-aware objective with ASYMMETRIC early/late penalties (answer-before-evidence = speculation, answer-after = lost utility) plus a lightweight readiness mechanism that gates responding until evidence is observed; the grounded source for our benchmark's asymmetric interruption-cost scoring.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[tact-bench-minicpm-instrument]], [[spot-bench]], [[intelligent-notification-systems-survey]]]
origin: https://arxiv.org/abs/2603.08620
---

# StreamReady — Answer Readiness Score (asymmetric timing)

> **Grounding note.** Distilled from the abstract + a verified fetch. Concepts (ARS, asymmetric early/late penalty, readiness mechanism, ProReady-QA, evidence windows) are source-stated; the **exact ARS formula, dataset size, and the eight comparison benchmarks were not in the fetched abstract** — pull from the paper before citing numbers. arXiv `2603.08620` is very recent. Authors: Azad, Vineet, Rawat.

## 1. Overview

StreamReady tackles *when* to answer in long streaming video: a question may be posed **before** the supporting visual evidence appears, so the model must monitor the stream and answer at the right moment. The framing the abstract makes explicit, and the reason this is our cost-asymmetry source:

> "answering before the evidence reflects **speculation**, answering after it has passed **reduces real-time utility**."

That is a clean statement of **asymmetric** timing cost — early-wrong and late-wrong are *different* failures with different costs — which the HCI interruptibility literature ([[intelligent-notification-systems-survey]]) asserts in principle and StreamReady operationalizes as a metric.

Three artifacts: the **Answer Readiness Score (ARS)** metric, the **StreamReady** framework (with a readiness mechanism), and the **ProReady-QA** benchmark.

## 2. Mechanisms / pipeline

```
question posed (possibly BEFORE its evidence)
        │
        ▼
   monitor streaming video ...
        │   ┌─ readiness mechanism: "has sufficient evidence been observed?"
        ▼   ▼
   answer fires when ready  →  scored by ARS:
        early (before evidence)  → speculation penalty
        on-window                → full credit (correctness × timing)
        late (after evidence)    → utility-decay penalty
        (early and late penalties are ASYMMETRIC)
```

- **Readiness mechanism.** A *lightweight* gate that decides if enough evidence has accumulated before responding — i.e., it learns to *defer* until ready. This is structurally our DEFER action, learned rather than prompted.
- **Answer Readiness Score (ARS).** A "timing-aware objective with asymmetric early and late penalties," combined with correctness to yield an **effective accuracy** — "not just whether a model is right, but whether it answers at the appropriate moment." *(Exact formula not in abstract.)*
- **ProReady-QA.** Benchmark with **annotated answer-evidence windows** and **proactive multi-turn questions** across local and global contexts. The evidence-window annotation is what makes "early vs. on-time vs. late" computable.
- Reported to beat prior methods on ProReady-QA and on eight other streaming/offline long-video benchmarks (names not in abstract).

## 3. Key concepts

- **Asymmetric early/late penalty** — the headline. Early = speculation (acted on insufficient info); late = lost real-time utility. These should *not* be weighted equally. Directly our "interruption cost is asymmetric" requirement.
- **Readiness gate = learned DEFER.** Deferring until evidence is sufficient is implemented as a trained gate, not a prompt — a useful contrast to our prompt/probe approach on MiniCPM-o.
- **Evidence windows** — annotated spans defining when an answer is "on time." The analog of our acceptable-response windows / breakpoints.
- **Effective accuracy** — correctness × timing in one number, so a right-but-mistimed answer scores below a right-and-timely one.

## 4. Failure modes / gotchas

- **Defer-then-emit, not drop.** StreamReady's decision space is "wait until ready, then answer" — there is **no "drop entirely / suppress" action** (every question eventually gets answered once evidence appears). Our benchmark needs DROP (irrelevant/superseded items), which ARS alone doesn't score.
- **Perceptual trigger, single question.** Evidence appears *in the video*; it's one question→one answer, not a *queue* of held results competing for one channel. No arbitration axis.
- **Formula unverified here** — the asymmetry weights are the crux; get them from the paper.

## 5. Open questions

- What are the actual early vs. late penalty weights, and are they tunable per-domain? For our setting the asymmetry differs by item type (urgent alert: late is catastrophic; casual fact: early is fine).
- Could the learned readiness gate be distilled into a prompt/probe for MiniCPM-o, or does it require the trained module? (Bears on our prompt-vs-finetune thread.)

## 6. Takeaways for the multi-modal assistant project

Mapping onto **audio + video input, audio output, persistent memory**:

- **Adopt ARS's asymmetric early/late penalty** as the cost structure in our scoring ([[tact-bench-minicpm-instrument]]), alongside SPOT-Bench's symmetric T-F1/dead-time ([[spot-bench]]). Together they cover "silence-is-correct" (SPOT) + "early≠late cost" (StreamReady).
- **Generalize the asymmetry per item type.** StreamReady has one early/late asymmetry; our delivery benchmark should make it *conditional on urgency* — for an urgent held result, late delivery (over-deferral) is the catastrophic side; for a low-value one, premature interrupt (cried wolf) is. This is the natural extension of ARS into our four-variable factorial.
- **Readiness gate ↔ our DEFER.** StreamReady learns to defer-until-ready; we test whether MiniCPM-o can *decide* to defer via gate/probe without training. The contrast (learned vs. prompted readiness) is itself worth reporting.
- **What we add:** the DROP/suppress action (StreamReady never drops), the held-result trigger (not perceptual evidence), and multi-item arbitration on one channel.
