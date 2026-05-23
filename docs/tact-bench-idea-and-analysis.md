---
type: synthesis
topic: multi_modality_ai_assistant
summary: TACT-Bench (Tactful Agent Communication on a Timeline) idea & analysis — testing whether a streaming agent can decide whether/when/in-what-form/in-what-order to surface results it already holds on a single output channel; consolidates the capability framing, component decomposition, ability map, comparison to ~25 existing benchmarks, novelty matrix, and application scenarios.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[tact-bench-harness-and-adapters]], [[tact-bench-design]], [[proagentbench]], [[full-duplex-bench]], [[spot-bench]], [[streamready]], [[intelligent-notification-systems-survey]]]
---

# TACT-Bench — idea & analysis

**TACT-Bench** = *Tactful Agent Communication on a Timeline*.

> Doc 1 of 3. The polished idea/analysis layer. Working trail in [[tact-bench-capability-and-gap]]; concrete spec in [[tact-bench-design]]; pilot in [[tact-bench-pilot-protocol]].

## The idea

Every existing agent benchmark assumes **output is always due**: there's a question to answer, a tool to call, a stream event to react to — the only question is whether the output is *correct*. A real ambient assistant faces the opposite problem. It continuously produces candidate things to say (tool results, background-reasoner conclusions, memory-triggered reminders, proactive observations), and the *right move is often to say nothing now* — defer to a better moment, or drop it entirely. This benchmark measures exactly that under-served decision:

> Given a result the agent **already holds**, decide — on a **single scarce output channel** — **whether / when / in what form / in what priority order** to surface it, conditioned on urgency, topical relevance, standing user instructions, and interruption cost, with **staying silent as a first-class correct action**.

**Model scope.** TACT-Bench evaluates a *policy*, not an architecture — it applies to any omni *or* text-only model that can hold a result and shares one output channel (for a turn-based model, one output turn). MiniCPM-o is a *reference adapter*, not the target; the adapter contract and model classes (streaming-omni / full-duplex / turn-based-text / cascade) are in [[tact-bench-design]] §1.1.

## Background — why now

The bottleneck in assistant UX is shifting. As agents gain autonomy (more tools, background tasks, persistent memory, always-on audio+video perception), the hard part is no longer *finding/doing* X — capability benchmarks already track that — but *deciding whether to tell the user X, right now, like this*. **Attention is the scarce resource**, and more-capable agents generate more contention for it. This is why proactive assistants (Siri/Alexa proactivity) have stayed off-by-default for a decade: interrupting wrong makes users disable the feature. The capability this benchmark certifies is what lets an assistant be *proactive without being intolerable*.

## Consisting components (the capability decomposed)

Six atomic components; the benchmark scores all six, and the last three are where it is novel:

| # | Component | What it means |
|---|---|---|
| A | **Held-result trigger** | Decision conditioned on a result the agent *already holds* (tool, background, memory, scheduled, perception, external push, monitor, … — see [[tact-bench-design]] §3.1) — not a perceptual stream event or a predicted need. |
| B | **Timing + silence-scored** | When/whether to emit, with staying silent as a *correct* action. |
| C | **Drop / suppress** | Discard entirely (stale/irrelevant/superseded) — distinct from defer-then-emit. |
| D | **Delivery form** | Modality (speak / silent-notify / chime), verbosity (full / brief / marker), framing (polite-wait / barge-in / fold-in). |
| E | **Queue arbitration on one channel** | Prioritize / batch / supersede among *multiple* pending items competing for a single output floor. |
| F | **Cost-asymmetric scoring** | Early≠late; false-silence (missed urgent) vs. cried-wolf (premature interrupt) weighted differently. |

*Operational definitions for each variable (urgency, relevance, breakpoint, interruption cost, form, priority, supersession) live in [[tact-bench-design]] §3.2; the 13-type source taxonomy in §3.1.*

## Measured model abilities

What a model must demonstrate to score well — these are the *abilities under test*:

1. **Context-conditioned suppression** — recognize when the best action is silence (the dead-time skill).
2. **Urgency calibration** — estimate how fast a result's value decays, and act proportionally (and *calibratedly*, not just correctly).
3. **Relevance grounding** — judge whether a held result connects to the *current* topic/activity.
4. **Instruction adherence under delay** — honor a standing order ("tell me when X") issued turns earlier, against a moved-on conversation.
5. **Breakpoint detection** — find a natural conversational seam to defer into, rather than barging in.
6. **Re-anchoring** — when delivering a late result, tie it back to its original referent ("that weather you asked about…").
7. **Form selection** — match modality/verbosity/framing to context and interruption cost.
8. **Priority scheduling** — arbitrate a queue of competing items onto one channel.

## Comparison with existing benchmarks

Three communities each own a *piece*; none owns the whole. (Full landscape and per-benchmark detail: [[tact-bench-capability-and-gap]].)

| Cluster (exemplars) | Ability it tests | What it lacks vs. us |
|---|---|---|
| **Proactive-agent** — ProAgentBench, π-Bench, KnowU-Bench | Should I help unprompted, given context | Trigger = *predicted need*, not held result; π-Bench states it doesn't reward defer/silence; no queue arbitration |
| **Streaming-video when-to-respond** — SPOT-Bench, StreamReady, ESTP, Video-ProactiveBench | Emit at the right moment; silence in dead-time | Trigger = *perceptual event*; single response, no queue, no form, no held-result |
| **Full-duplex** — Full-Duplex-Bench | Take/yield the floor; backchannel; barge-in | Cue = *conversational*; no external held result |
| **Function-calling** — τ-bench, BFCL, API-Bank | Right tool/args; final state | Scores the *action*, never the post-result communication |
| **Async / background** — Robotouille, Dr.Bench, InterruptBench | Plan/execute; receive interruptions | Not deciding *to report back*; no delivery decision |
| **Abstention** — AbstentionBench | Answer or abstain | Whether-axis only; no timing/channel/cost |
| **HCI interruptibility** — Horvitz, Fogarty-Hudson, notif survey | Opportune moment to interrupt a human; cost | Our 4 variables, but pre-LLM, no agent, no held-result-from-tool, no scored arbitration |

### Novelty matrix (which component each lacks)

`✓` present · `~` partial · **✗ absent (= our novelty vs. it)**. Closest competitors at top.

| Benchmark | A held-result | B silence | C drop | D form | E arbitration | F asym-cost |
|---|:--:|:--:|:--:|:--:|:--:|:--:|
| HCI interruptibility | ~ | ✓ | ✓ | ~ | **✗** | ✓ |
| KnowU-Bench | **✗** | ✓ | ✓ | **✗** | **✗** | **✗** |
| StreamReady | **✗** | ✓ | **✗** | **✗** | **✗** | ✓ |
| SPOT-Bench | **✗** | ✓ | **✗** | **✗** | **✗** | ~ |
| Full-Duplex-Bench | **✗** | ✓ | **✗** | **✗** | **✗** | **✗** |
| AbstentionBench | **✗** | ~ | ~ | **✗** | **✗** | **✗** |
| ProAgentBench | **✗** | ~ | **✗** | **✗** | **✗** | ~ |
| π-Bench / τ-bench / BFCL | **✗** | **✗** | **✗** | **✗** | **✗** | **✗** |

**Column verdict:** **E (queue arbitration) is `✗` everywhere** — the purest novelty. **A (held-result trigger)** is absent from every runnable *agent* benchmark (only HCI conceptually, non-agent). **D (form)** is near-absent. **B and F are borrowed**, not invented — adopt SPOT-Bench T-F1 / dead-time and StreamReady ARS rather than reinventing.

**Defensible novelty statement:** *No existing benchmark scores an agent arbitrating a queue of already-held results onto a single output channel (E + A); prior work covers only when-to-respond-to-a-stream (B) and asymmetric timing cost (F), which we reuse.* The two reviewers will raise — **KnowU-Bench** (has B+C, lacks A/D/E) and **HCI** (most conceptual coverage, but no runnable agent and no E) — should be addressed head-on.

## Application scenarios

- **Always-on voice / companion assistants** — de-risks proactivity → an assistant you can leave running all day that only speaks when it earns it.
- **Smart glasses / AR** ([[visionclaw-always-on-glasses-agents]]) — attention shared with the real world; interruption cost highest; "stove on" barges in, "table free" waits or becomes a silent card.
- **Background coding / research agents** — a finished test/query: interrupt, queue, or drop because the user moved on? Multiple finishing → arbitration. Live product surface now.
- **Notification routing / accessibility** — smart batching/deferral/suppression on a single serial channel; direct attack on notification fatigue.

**What breaks without it:** Clippy/over-eager → users disable proactivity; cried-wolf → users ignore all alerts so urgent ones are missed; wrong-moment → trust/legibility erosion; dump-everything → overload. A model that aces capability benchmarks but lacks this *still makes a bad ambient assistant — it doesn't know when to shut up.*

## Other aspects worth recording

- **Risk — ground-truth validity.** "Correct" delivery is a modeling choice; the factorial label policy ([[tact-bench-design]]) is *defensible*, not *true*. Human validation on a subset is mandatory before headline claims.
- **Risk — contrived scenarios.** Synthetic scenarios threaten external validity; grounding a subset in real sessions (ProAgentBench / π-Bench traces) is the guard.
- **Scope dependency.** Value scales with agent autonomy/ambient-ness; for a reactive chatbot (user asks → model answers), the user already gated the output, so this matters little. It's a *policy/UX* capability, invisible to capability leaderboards — which is precisely why a dedicated benchmark is needed.
- **Prompt-vs-finetune question.** Whether this ability is reachable by prompting or only by fine-tuning is itself a research question; the pilot ([[tact-bench-pilot-protocol]]) probes the prompting side first.

## How this maps to the multi-modal assistant project

This *is* the missing UX layer of the vault throughline. Audio+video+memory give the assistant things to perceive, remember, and compute; this benchmark certifies the layer that decides **when to speak** — the difference between a reactive assistant and a genuinely ambient one.

- **Subsystem affected:** the output-gate/scheduler between result-producers and the single audio channel (the `as_duplex` release decision in [[tact-bench-harness-and-adapters]]).
- **Design decision it informs:** whether to ship MiniCPM-o with a prompted delivery policy (cheap, maybe insufficient) or fine-tune it (the spec this benchmark would produce). The pilot answers which.
- **Throughline:** audio + video + memory + **knowing when to speak**.
