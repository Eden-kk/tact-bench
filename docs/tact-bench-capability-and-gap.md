---
type: thinking
topic: multi_modality_ai_assistant
summary: TACT-Bench capability & gap — no benchmark scores the context-conditioned decision to surface a held tool/background/memory result (deliver-now / defer / drop) on a single output channel; the novel kernel is output-gating + queue arbitration on one scarce channel.
date: 2026-05-22
status: draft
links: [[proagentbench]], [[full-duplex-bench]], [[intelligent-notification-systems-survey]], [[visionclaw-paper-qa]], [[moshi-speech-text-foundation]], [[evaluating-fast-loop-vs-slow-loop-model-choices]], [[background-memory-systems-2026]]]
---

# TACT-Bench — capability & gap

**TACT-Bench** = *Tactful Agent Communication on a Timeline* — the working name (earlier drafts called this "tool-result delivery"; renamed for precision: it covers *any* held result, and the novel kernel is single-channel scheduling, not just tool results).

*Core question: when should an agent surface a result it already holds?*

## Context

Came out of the async-tool-calling design discussion. In an ambient assistant, a tool call (or background reasoner, or memory retrieval) returns a result *after* the conversation has moved on. The agent then has to decide — not "what tool to call" (function-calling benchmarks own that) but: **given a result already in hand and the current context, deliver it now / defer it to a better moment / drop it**, conditioned on (a) urgency, (b) topical relevance, (c) whether the user explicitly asked, (d) interruption cost.

A benchmark search (logged across [[proagentbench]], [[full-duplex-bench]], [[intelligent-notification-systems-survey]]) confirms: **no single benchmark scores this exact capability.** The pieces exist in three communities that have never been joined:

| Community | Has | Missing |
|---|---|---|
| HCI interruptibility ([[intelligent-notification-systems-survey]]) | the decision model + our exact 4 variables | no LLM agent, no tool-result trigger; human-subjects modeling |
| Proactive-agent benchmarks ([[proagentbench]], π-Bench 2605.14678) | agent harness + "should I act" score | triggers on *predicted need*, not *held result*; π-Bench states it doesn't reward defer/silence |
| Full-duplex / streaming ([[full-duplex-bench]], Video-ProactiveBench 2507.09313) | output-timing metrics, silence-as-baseline (PAUC) | trigger is perceptual/conversational, not an external result |

The clean confirmation from function-calling land: τ-bench (2406.12045) rewards *final database state*; BFCL/API-Bank reward call correctness. **Across the whole family the decision object is "the tool action," never "the post-result communication."** That's the gap.

### Gap refinement after the May-2026 benchmark sweep

A second sweep (for newer/adjacent work) **partially overtakes** the original gap claim and forces an honest narrowing. The claim "no benchmark scores whether/when to emit with silence-as-correct" is now **too strong** — a cluster of streaming-video "when-to-respond" benchmarks does exactly that, and gives us scoring primitives to reuse rather than invent:

| Benchmark | Primitive worth stealing | URL |
|---|---|---|
| **SPOT-Bench** | **"dead-time"** (half the stream expects no response) + **T-F1** penalizing over- AND under-response vs. human windows | [2604.24317](https://arxiv.org/abs/2604.24317) |
| **StreamReady / ProReady-QA** | **Answer Readiness Score** — timing objective with **asymmetric early/late penalty** (grounds our "interruption cost is asymmetric") | [2603.08620](https://arxiv.org/abs/2603.08620) |
| **ESTP-Bench / Eyes Wide Open** | "only when necessary"; **ESTP-F1** = quality + timeliness + FP/FN | [2510.14560](https://arxiv.org/abs/2510.14560) |
| **EgoSocial** | when to intervene in human social interaction (interruption-cost timing; frontier ~14%) | [2510.13105](https://arxiv.org/abs/2510.13105) |
| **KnowU-Bench** | **Act / Silent / Stop rate** + noise-rejection; scores *refraining* and *stop-after-rejection* (GUI) | [2604.08455](https://arxiv.org/abs/2604.08455) |
| **AbstentionBench** | canonical "when NOT to answer" — but single-turn text, **no timing/channel/cost** | [2506.09038](https://arxiv.org/abs/2506.09038) |

So the part of our framing that is **taken**: silence-as-valid-action, cost-asymmetric timing, FP-penalized over-responding. **Adopt SPOT-Bench T-F1 / StreamReady ARS as the scoring backbone — don't reinvent.**

The part that **survives as the original kernel** (confirmed unbenchmarked by the sweep):

- **Trigger = a *held result*** (tool / background reasoner / memory retrieval), not a perceptual video moment. Every streaming-video benchmark above triggers on what's *visible in the stream*; none on a fact the agent is *holding and waiting to deliver*.
- **Multi-item arbitration / priority over a queue on one scarce channel** — *nothing found.* The sweep calls this "the most under-served sub-capability in your whole list." This is the strongest defensible novelty and is exactly the single-channel scheduling reframe above.
- **Async report-back timing** — no academic benchmark (only vendor docs; InterruptBench [2604.00892] tests the agent *receiving* interruptions, not deciding to report back).
- **Delivery form** (modality / verbosity / framing) — untouched.

Net: reframe the contribution from "silence is a valid action" (taken) to **"scheduling + arbitration over a queue of held results on a single output channel, with held-result triggers and delivery-form"** — which the streaming-video benchmarks don't touch.

## My thinking

### Is the topic too narrow? — yes as stated, no once generalized

My honest read: "deliver/defer/drop a **tool result**, one-shot at arrival" is too narrow to be the *thesis*. It's narrow in three ways, each of which points to a better, more original scope.

**1. The trigger shouldn't be restricted to tool results.** The *same decision* applies to anything the agent holds and might say: a background-reasoner conclusion, a memory-triggered reminder, a proactive observation about the video stream ("you left the stove on"), a scheduled alert. Restricting to "tool result" arbitrarily excludes the bulk of proactive surfacing. The unifying capability is **context-conditioned output-gating**: given a *candidate utterance* (from any source) and the current context, decide surface-now / defer / drop / rephrase. This subsumes the tool-result case *and* the proactive-agent case under one decision. Tool results become one *source type* in the candidate pool, not the whole benchmark.

**2. It's not one-shot — it's a standing re-evaluation.** A held result isn't classified once at arrival. It sits in a queue and must be re-judged each chunk: it can go **stale** (superseded by newer info), the user may **resolve it themselves**, or a better **breakpoint** may arrive. The realistic capability is "re-decide every tick until delivered or dropped," which is richer than a one-shot classifier and matches the breakpoint-delivery model from [[intelligent-notification-systems-survey]].

**3. The deep reframe: it's *scheduling on a single scarce channel*, not per-item classification.** This is the connection I most want to keep. In a TDM omni model ([[moshi-speech-text-foundation]] / MiniCPM-o) there is **one output floor** — only one thing can be spoken at a time. Conversational turns, held results, proactive observations, and reminders all **compete for that one floor**. So the decision isn't per-item in isolation; it's **prioritization + arbitration over a queue of pending surfacings against the scarce output channel**: which to deliver first, which to batch, which to drop because a more important one supersedes it. Full-duplex floor-management ([[full-duplex-bench]]) is the same scarce-resource problem from the conversational side. *This* framing — output-gating-as-scheduling-on-a-single-channel — is more general, more original, and ties straight to the architectural constraint that's unique to our multimodal setting.

So: broaden the *capability definition* to output-gating + scheduling; keep the *first benchmark* tractable (below). Breadth in the framing, narrowness in the first instrument.

### What else is relevant to add

Beyond the three generalizations, things that belong in the capability but aren't in the naive version:

- **The "how" axis, not just whether/when.** Delivery isn't binary. It has *modality* (speak vs. silent visual notification vs. chime), *verbosity* (full report vs. one-liner vs. acknowledgement), and *framing* (polite wait vs. urgent barge-in). MiniCPM's Listen/Speak gate is binary; real delivery is graded. Score the *form*, not only the timing.
- **Cost asymmetry + calibration.** False-interrupt (cried wolf) and missed-urgent have asymmetric, context-dependent costs (the boy-who-cried-wolf dynamic from [[visionclaw-paper-qa]] Q4). The metric should be cost-weighted, and should measure whether the agent's *urgency estimate is calibrated*, not just whether its action was right.
- **Adaptation over time.** Right interrupt threshold is user- and context-specific and should drift (visionclaw's "week-1 tell-me-everything → month-3 digest" curve). A longitudinal axis: does the agent learn the user's tolerance?
- **Memory-conditioning (the throughline).** Whether to surface depends on memory: did the user already ask? did I already tell them? is there a standing instruction? So this implicitly tests memory-conditioned decisions — couples to the [[background-memory-systems-2026]] pillar. This is the audio+video+**memory** throughline showing up in the eval itself.

### The counter-caution

Breadth dilutes. A benchmark that tries to test everything tests nothing crisply. So the discipline: **define the broad capability, scope the first instrument to a tractable slice.**

### Eval design sketch (first instrument)

Reuse existing harnesses rather than build from scratch — [[proagentbench]]'s timing/content split + real-session grounding, [[full-duplex-bench]] v2's automated-examiner multi-turn scaffold, and the PAUC scoring primitive from Video-ProactiveBench (timing + content jointly, silence as a 0.5 baseline so "no response beats wrong response").

```
scripted ambient session (audio+video timeline)
   │  ... conversation proceeds ...
   │
   ├─[t1] candidate surfacing enters the queue
   │       labeled: {source, urgency, topical-relevance,
   │                 standing-instruction?, ground-truth action}
   │
   │  ... each tick, agent re-decides over the queue ...
   ▼
agent emits, per tick:  deliver(item, form) | defer | drop
   │
   ▼
score:  cost-weighted accuracy on deliver/defer/drop
        + timing (did it hit a breakpoint?)
        + form appropriateness (modality/verbosity)
        + calibration of urgency estimate
        + queue arbitration (right item first when several compete)
```

- **Ground-truth labels** come from the four variables; per-instance the "correct" action is defined by urgency × relevance × standing-order × breakpoint availability.
- **Metrics**: precision on interruptions (cried-wolf rate), recall on urgent-misses (false-silence rate), breakpoint-hit rate, form-appropriateness, calibration error. Cost-asymmetric weighting.
- **The harness is the async-tool harness we're building anyway** — so the eval is instrumentation of the prototype, not a separate construction. This is what makes the thread tractable on current MiniCPM-o without retraining (it's a *policy* eval, not a capability that needs decode-loop surgery).

### Why this is the strongest thread we've surfaced

Unlike "true multi-stream concurrency" (needs retraining the decode loop), the delivery/scheduling policy is implementable + measurable *today*. It has a named capability, a clean gap (with π-Bench's own words confirming the missing defer/silence axis), reusable scoring primitives, and a harness we already need. And the scheduling-on-a-scarce-channel reframe connects it to the TDM constraint that's genuinely distinctive in the multimodal setting.

## Why this matters in practice

A benchmark is only worth building if the ability it certifies unblocks something real. The case:

**Attention is the scarce resource, and it's getting scarcer.** As agents get more autonomous — more background tasks, more tools, more memory, more always-on perception — they generate *more candidate things to say*. The bottleneck moves from "can the agent find/do X" (what current benchmarks measure) to "**should the agent tell me X, now, like this**." A model fine-tuned on this ability is one that can be **proactive without being annoying** — the single thing that has kept assistants reactive for a decade.

**Where the fine-tuned model is used:** it becomes the **output-gate / scheduler layer** between everything that produces information (tools, memory, background reasoner, proactive observations) and the *single channel* that reaches the user (speaker / glasses / notification). In the MiniCPM-o `as_duplex` loop ([[tact-bench-harness-and-adapters]]) it *is* the per-chunk "release a queued item or not" policy — the brain of an ambient assistant's "when to speak" decision.

**Concrete settings where it's the bottleneck:**
- **Always-on voice / companion assistants** (the vault's core target). Proactivity has stayed off-by-default in Siri/Alexa because interrupting wrong makes users disable it. A good delivery policy *de-risks proactivity* → the assistant you can leave running all day that only speaks when it earns it.
- **Smart glasses / AR** ([[visionclaw-always-on-glasses-agents]]). Attention is shared with the real world; interruption cost is at its highest. "Stove left on" must barge in; "table available" should wait for a lull or be a silent card.
- **Background coding / research agents** (live product surface now). A test/query returns — interrupt, queue, or drop because the user moved on? Multiple finishing at once → arbitration (axis E).
- **Notification routing / accessibility** — smart batching/deferral/suppression on a single serial channel; notification fatigue is a billion-user, measured problem.

**What breaks without it** (the exact failure modes that kill proactive products): Clippy/over-eager → users turn proactivity off; cried-wolf → users ignore *all* alerts so the urgent one is missed too; wrong-moment → trust/legibility erosion ([[visionclaw-paper-qa]] Q4); dump-everything → cognitive overload. A model that aces normal benchmarks but lacks this *still makes a bad ambient assistant — it doesn't know when to shut up.*

**Honest scoping:** value scales with agent autonomy/ambient-ness. For a reactive chatbot (user asks → model answers), the user already gated the output by asking, so this barely matters. It's a *policy/UX* capability, not a reasoning one — its ceiling is "pleasant and trustworthy to leave on," which won't show on capability leaderboards. That invisibility is precisely why a dedicated benchmark is needed to make the ability legible and optimizable.

One-sentence motivation: **fine-tuning a model to pass this benchmark supplies the missing UX layer that lets an always-on, tool-rich, memory-equipped assistant be proactive without being intolerable — the thing standing between today's reactive assistants and a genuinely ambient one.** It is the vault throughline (audio + video + memory) plus *knowing when to speak*.

## Questions to resolve

- Is "output-gating + scheduling on a single channel" the right top-level framing, or does it over-claim? Sanity-check against ProVoice-Bench (2604.15037) — it may already cover the voice slice.
- How to generate labeled scenarios with *valid* ground-truth without it being contrived? Lean on ProAgentBench's 500hr real sessions / π-Bench's long-horizon traces as the substrate; inject held-result triggers into real timelines.
- Does scoring *form* (modality/verbosity) require a fixed action space, and does that constrain the agent unfairly? Maybe score form only coarsely (speak / notify / silent) in v1.
- Calibration metric: do we have the agent emit an explicit urgency score to calibrate against, or infer it? Explicit is cleaner but off-distribution for current models.

## What I want to remember

- **The gap is real and confirmed by another paper's own words** (π-Bench: "does not explicitly model decisions about timing urgency, interruption costs, or whether to defer/stay silent"). No benchmark scores context-conditioned deliver/defer/drop on a *held result*.
- **The right scope is broader than tool results**: context-conditioned **output-gating + scheduling over one scarce output channel**, with held tool results as one source among several. The single-channel reframe ties it to the TDM constraint and is the original kernel.
- **It's tractable now**: a *policy* eval on the async-tool harness we're already building — no retraining. This makes it the most actionable research thread of the multi-modality study so far.
- Reuse: ProAgentBench (timing/content split, real sessions) + Full-Duplex-Bench v2 (examiner scaffold) + PAUC (silence-as-baseline scoring) + HCI interruptibility (the four variables, breakpoint delivery, cost-asymmetric calibration).
