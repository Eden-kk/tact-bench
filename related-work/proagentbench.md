---
type: source
topic: multi_modality_ai_assistant
summary: ProAgentBench (arxiv 2602.04482) scores proactive assistance from 28k+ real-session events with a two-part framework — timing prediction + assist-content generation — where precision is interruption cost and recall is need coverage; the closest existing benchmark to a context-conditioned "should I surface this now" decision.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[full-duplex-bench]], [[intelligent-notification-systems-survey]], [[visionclaw-paper-qa]]]
origin: https://arxiv.org/abs/2602.04482
---

# ProAgentBench — proactive assistance benchmark

> **Grounding note.** This note is distilled from the abstract + a verified fetch of the paper by a research pass, not a full line-by-line read. Mechanism claims at the "how it scores" level are confirmed; finer methodology (exact reward model, dataset construction) is abstract/intro-level and flagged where uncertain. arXiv ID `2602.04482` is recent (Feb 2026) — re-verify before citing as load-bearing.

## 1. Overview

ProAgentBench evaluates whether an LLM agent should *proactively* assist a user — act or speak without being explicitly prompted — based on the observed context of an ongoing activity. It is built from **28,000+ events drawn from 500+ hours of real user sessions**, which matters: the trigger distribution is naturalistic, not synthetic vignettes.

The reason it's the most relevant benchmark for our [[tact-bench-capability-and-gap]] question is its **hierarchical decomposition**: it separates *when to intervene* (timing prediction) from *what to say* (assist-content generation), and scores them on a precision/recall framing where:

- **precision = interruption cost** (how often the agent interrupts when it shouldn't — alert fatigue),
- **recall = need coverage** (how often the agent catches a real need).

This is exactly the cost-asymmetric framing the HCI interruptibility literature ([[intelligent-notification-systems-survey]]) has used for two decades, now ported onto an LLM-agent task harness. That join — interruptibility decision model + agent harness — is rare.

## 2. Mechanisms / pipeline

What the benchmark actually scores (grounded at the framework level):

```
observed user activity / context event
        │
        ▼
   timing prediction      ──►  should the agent intervene at this moment? (precision/recall)
        │
        ▼
   assist-content gen      ──►  given that it intervenes, what does it say/do?
```

- The **trigger is an observed user-activity event / inferred need**, not a result the agent already holds. This is the single most important difference from our target capability: ProAgentBench asks "is there a need here I should jump on?", whereas the tool-result-delivery problem asks "I already computed something — is *now* the moment to surface it?". The decision *shape* is identical (act-now / hold); the *input* differs (predict-a-need vs. deliver-a-held-result).
- Precision-as-interruption-cost means the scoring already punishes over-eager interruption — the "boy who cried wolf" failure from [[visionclaw-paper-qa]] Q4 is baked into the metric.

## 3. Key concepts

- **Timing/content split** — the architectural move worth stealing: never score "did it help" as one number; score "did it pick the right moment" and "was the content right" separately. A correct message at the wrong moment and a wrong message at the right moment are *different* failures.
- **Precision = interruption cost** — interruptions are scored as a *cost*, so the optimal policy is not "help as much as possible" but "help only when expected value clears the interruption tax."
- **Real-session grounding** — 500+ hrs of real activity gives a realistic base rate of "moments where help is / isn't wanted," which contrived scenarios can't.

## 4. Failure modes / gotchas

- **Trigger mismatch for our use case.** It does not model a *returned tool/background result* as the trigger — so it can't, as-is, measure deliver/defer/drop on a held result.
- **No confirmed defer-vs-drop axis.** The act/don't-act framing doesn't (from what's verified) distinguish "hold and surface later at a better moment" from "drop entirely." Those are different policies with different downstream costs.
- **No explicit standing-instruction conditioning.** "The user told me to tell them when X" is a hard override that the act/don't-act framing doesn't obviously encode.
- Recent arxiv ID — methodology details (reward model reliability, leakage between the 28k events) unverified.

## 5. Open questions

- Can the precision/recall framing be re-instrumented with the trigger swapped from "predicted need" to "held result"? If so, ProAgentBench's harness is most of the way to our benchmark.
- Does its content-generation score reward *brevity-appropriate-to-context* (a chime vs. a sentence vs. a full report), or just content correctness? The "how to deliver" axis is missing from most proactive benchmarks.

## 6. Takeaways for the multi-modal assistant project

Mapping onto **audio + video input, audio output, persistent memory**:

- **Adopt the timing/content split as our primary scoring axis.** For the ambient assistant, "when to speak" and "what to say" are genuinely separable failures; our eval ([[tact-bench-capability-and-gap]]) should inherit this rather than collapse to one success number.
- **Precision-as-interruption-cost is the right default objective**, and it operationalizes the legibility/cried-wolf trade-off from [[visionclaw-paper-qa]]. The assistant should optimize expected value net of interruption tax, not raw helpfulness.
- **What we'd have to add to make it ours**: (i) trigger = a held tool/background/memory result, not a predicted need; (ii) an explicit **defer** vs. **drop** distinction; (iii) per-instance conditioning on standing user instructions; (iv) multi-item arbitration over a single output channel (the TDM-scarce-floor framing from [[moshi-speech-text-foundation]] / MiniCPM). ProAgentBench gives us the harness skeleton; those four additions are the contribution.
