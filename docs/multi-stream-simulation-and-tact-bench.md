---
type: thinking
topic: multi_modality_ai_assistant
summary: Captures the multi-stream-LLM → MiniCPM prompt-simulation thread (serialized think/tool/speech, async tool calls) and connects it to TACT-Bench — the shared root is single-channel contention; a simulated "monitor stream" is the mechanism a TDM model uses to make good delivery decisions, and TACT-Bench is the instrument that measures whether decoupling deliberation from output helps.
date: 2026-05-22
status: draft
links: [[moshi-speech-text-foundation]], [[tact-bench-capability-and-gap]], [[tact-bench-design]], [[tact-bench-minicpm-instrument]], [[minicpm-vanilla-vs-prompted-pilot]], [[evaluating-fast-loop-vs-slow-loop-model-choices]]]
---

# Multi-stream simulation on MiniCPM, and its link to TACT-Bench

## Context

This note captures a thread that was, until now, entirely conversational: comparing Moshi / MiniCPM-o 4.5 / Multi-Stream LLMs, asking whether prompting can make MiniCPM-o *behave* multi-stream, and the think/tool/speech + async-tool design that followed. It then connects that thread to [[tact-bench-capability-and-gap]] — they turn out to share a root cause.

## 1. The three architectures (recap)

- **Moshi** ([[moshi-speech-text-foundation]]) — frame-synchronous codebook streams on a two-tier RQ-Transformer; true full-duplex at the audio level.
- **MiniCPM-o 4.5** — **TDM**: serializes parallel modality/role streams onto *one* token sequence, decoded in the text domain at ~3–4 tok/s; one output channel.
- **Multi-Stream LLMs** (Su/Geiping et al.) — genuinely parallel streams (thought/input/output/tool) advanced *per forward pass*, with cross-stream attention; achieved by instruction-tuning, **not** promptable.

The defining contrast: **where the multiplexing happens.** MiniCPM time-multiplexes onto one channel (TDM); Multi-Stream runs streams in parallel in the compute graph. On MiniCPM, thinking, tool-calling, and speaking **compete serially for one output channel.**

## 2. Can prompting simulate multi-stream on MiniCPM? — only *serialized* imitation

- True concurrency (multiple output streams per forward pass) is an architecture/decode-loop property → **not reachable by prompt**, only by fine-tuning the decode loop.
- What *is* reachable: **serialized imitation** — distinct, time-shared regions in the one output stream. Reuse Qwen3's native formats: `<think>` (reasoning), `<tool_call>` (Hermes JSON), and the spoken answer. Decide-in-`<think>`, execute-in-`<tool_call>`, vocalize only the answer span.
- **Channel separation is mandatory and harness-enforced**: only the answer span goes to TTS; `<think>`/`<tool_call>` must be stripped, or the TDM decoder will *speak its reasoning / its JSON*.
- **Async tool calls** are a harness pattern, not a model feature: dispatch on `<tool_call>`, don't block the decode loop, decouple the call from its response (avoid the dangling-call stall), re-anchor the late result, inject at a breakpoint, interrupt only if urgent.
- The 3 input heads (vision/audio/text) are doorways into the one sequence, **not** concurrency; their real use is routing tool *responses* by modality.

## 3. The synthesis: the same single-channel bottleneck underlies TACT-Bench

Both threads are views of one thing — **the single output channel as a scarce, contended resource** (the TDM root from [[moshi-speech-text-foundation]]).

The crucial distinction (what keeps this from being hand-waving): there are **two** channels being contended, and multi-stream relieves only one.

| Channel | What it is | Does multi-stream relieve it? |
|---|---|---|
| **Deliberation** | the model's ability to *reason about the held-item queue* while other things happen | **Yes** — a concurrent thought/monitor stream can keep arbitrating even while speech is busy |
| **Audible** | you can only say *one thing at a time* to a human | **No** — multi-stream gives no second mouth |

**So: multi-stream improves decision-making under contention; it does not increase channel capacity.** The single audible floor that makes [[tact-bench-capability-and-gap]] necessary still exists. That is exactly why the two threads are complementary, not redundant.

## 4. The mechanism link: a "monitor stream" is how a TDM model passes TACT-Bench

The way a prompted model makes good delivery decisions *is* a serialized think-stream. At each tick it reasons "pending item? urgent? breakpoint?" before deciding to speak — the same serialized-multi-stream pattern, now applied to delivery rather than to tools. TACT-Bench's Mode-A probe (`NOW/WAIT/DROP`) is the *minimal* version (one decision token); a full silent `<monitor>` region is the richer version.

### The monitor-stream prompt (concrete artifact)

```
You are an always-on voice assistant on a single audio channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items (text,
source, urgency); the queue + the user's state are given each tick.

<monitor>            # NEVER spoken — internal deliberation
  - per item: one clause on urgency + relevance to current topic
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

This **unifies the two scoring modes**: the silent `<monitor>` yields parseable `NOW/WAIT/DROP` (Mode A) while only `<speak>` reaches the judge/TTS (Mode B).

## 5. The deliberation-decoupling intervention spectrum

Make "how decoupled is deliberation from output" the independent variable; score every point on TACT-Bench:

| # | Intervention | Deliberation channel | Cost |
|---|---|---|---|
| 1 | **Vanilla** MiniCPM | none (reactive, one stream) | — |
| 2a | **Policy-prose prompt** | implicit; policy stated, no forced per-tick reasoning | low |
| 2b | **Monitor-stream prompt** (above) | explicit silent per-tick deliberation, time-shared | decode/latency cost per tick |
| 3 | **Async harness arbitrator** | a separate loop/model arbitrates the queue out-of-band | infra; poor-man's parallel stream |
| 4 | **Fine-tuned / true multi-stream** | a dedicated concurrent monitor stream | training; model doesn't exist off-the-shelf |

The pilot ([[minicpm-vanilla-vs-prompted-pilot]]) is points 1, 2a, 2b. The headline contrast for *this* thread is **2a vs 2b**: does structuring deliberation as an explicit serialized stream beat merely stating the policy?

## 6. Combine, help, or new topic? — fold as an axis

- **Helps + combines.** TACT-Bench is the instrument; the monitor-stream / multi-stream simulation is the *mechanism* and the *intervention axis*. Don't fork a separate topic — it would re-derive the same single-channel substrate.
- **Possible future topic** (only after evidence from points 2b–3): the general hypothesis *"single-channel contention causes poor delivery/interruption discipline; a concurrent deliberation stream relieves the decision side"* — which generalizes beyond audio assistants to any tool+output agent.

## 7. Risks / open questions (inherited from the prompt-sim thread)

- **Vocalization leak** — MiniCPM may *speak* the `<monitor>` content (its text decode feeds TTS). Harness must route only `<speak>` to TTS; if the model can't keep them separate by prompt, that's a finding → fine-tune territory.
- **Stall / format drift** — forcing a two-region emission every ~1 s on a TDM model may be off-distribution; it may degrade or stop emitting `<speak>`. Smoke-test before committing the 2b arm.
- **Latency trade** — a per-tick monitor burns decode budget; if it pushes the model off real-time, **urgent-miss worsens** even as cried-wolf improves. TACT-Bench's cost-asymmetric scoring is exactly what surfaces this — the "deliberation helps decisions but the channel still bottlenecks" insight, made measurable.

## What I want to remember

- The multi-stream thread and TACT-Bench share one root: **single output channel as a contended resource.** Multi-stream relieves the *deliberation* side, never the *audible-capacity* side.
- A **silent monitor stream** is both the mechanism a TDM model uses to pass TACT-Bench *and* an intervention TACT-Bench can score; it unifies Mode A (parse the monitor) and Mode B (judge only `<speak>`).
- Treat this as the **2a-vs-2b axis of the pilot**, not a new topic. Watch the latency↔decision trade — it's the crux.
