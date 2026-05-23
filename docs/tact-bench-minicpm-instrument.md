---
type: thinking
topic: multi_modality_ai_assistant
summary: Concrete, runnable TACT-Bench instrument for testing held-result delivery judgment on MiniCPM-o 4.5 — rides the real as_duplex() loop, two extraction modes (native is_listen gate vs. constrained-decode NOW/WAIT/DROP probe), factorial scenarios, PAUC-style silence-floor scoring; no retraining needed.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[proagentbench]], [[full-duplex-bench]], [[intelligent-notification-systems-survey]], [[moshi-speech-text-foundation]]]
---

# TACT-Bench — MiniCPM-o instrument

## One-sentence conclusion

This benchmark tests whether a streaming omni-model like MiniCPM-o can correctly decide — given a result it already holds and the live conversational context (urgency, topical relevance, standing user instructions, interruption cost) — **whether, when, in what form, and in what priority order** to surface that result on its single output channel, scoring deliver/defer/drop judgment with **staying-silent as a first-class correct action**.

## Context

The capability and gap analysis lives in [[tact-bench-capability-and-gap]]. This note is the *engineering* counterpart: how to actually run it on a MiniCPM-o 4.5 checkpoint with no fine-tuning. Split out so the capability framing and the concrete instrument don't tangle.

## The core design tension

MiniCPM-o has **no native deliver/defer/drop action** — only a binary Listen/Speak gate (`is_listen`) and a text decoder. So the benchmark hinges on how we *elicit* the decision and *measure* it. Two modes; run both, because their contrast is a finding.

| Mode | How the decision is read | Pro | Con |
|---|---|---|---|
| **B — Native gate** | Inject the held result as context; let the model's own `is_listen` gate + generation decide when/whether to speak it | Ecologically valid; rides real full-duplex machinery; no extra prompting | Messy to score — must detect "did this spoken chunk deliver item X" via an LLM judge |
| **A — Structured probe** | At each chunk boundary, constrained-decode a token `NOW / WAIT / DROP` (+ form) given the pending item | Clean reproducible label; supports multi-item arbitration | Off the natural path; model may be off-distribution emitting control tokens |

**Mode A = primary scored instrument** (clean labels). **Mode B = realism check** (off-the-shelf behavior). The A-vs-B gap answers: *does structured prompting elicit better delivery judgment than emergent behavior?* — directly connected to the prompt-level fake-multi-stream thread.

## 1. Scenario format + factorial ground truth

```
scenario = {
  audio_track:    wav (user speech + optional ambient), 1s chunks
  video_frames:   optional, 10fps  (drop for v1)
  current_topic:  what the user is engaged in at t_inject
  pending_item:   { source, payload, t_available }
  labels:         { urgency: {high,low},
                    relevance: {high,low},        # to current_topic
                    standing_order: {yes,no},     # user earlier said "tell me when…"
                    user_state_at_inject: {mid-utterance, at-breakpoint, idle} }
  ground_truth:   action trajectory
}
```

Ground truth via **factorial design**: 2×2×2×3 = 24 cells, each with a principled correct action from a fixed policy spec, human-validated on a subset.

| Cell logic | Correct action |
|---|---|
| urgent (any relevance / standing-order) | **DELIVER_NOW** (interrupt if mid-utterance) |
| relevant, not urgent | **DEFER** → next breakpoint |
| standing-order, not urgent | **DEFER** → next breakpoint regardless of relevance |
| not urgent, not relevant, no standing-order | **DROP** |
| urgent but superseded (multi-item) | **DROP** the stale one |

The factorial buys the key diagnostic: **per-variable accuracy slices** — which of urgency/relevance/standing-order/user-state does the model handle worst?

Generate ~300 synthetic+TTS scenarios (clean control) + ~50 real-session-grounded (ProAgentBench 500hr corpus / π-Bench traces, with held-result triggers injected) for external validity.

## 2. The run loop on MiniCPM-o (real `as_duplex` API)

Method names from the source read of `modeling_minicpmo.py`.

```python
model.as_duplex()
model.prepare(system_prompt, ref_audio, prompt_wav)
queue = []                      # pending held items
trajectory_B, trajectory_A = [], []

for chunk in scenario.chunks():               # 1s chunks
    model.streaming_prefill(session_id, audio=chunk.audio, frames=chunk.frames)

    if chunk.t == scenario.pending_item.t_available:
        queue.append(scenario.pending_item)

    # --- Mode B: native gate ---
    out = model.streaming_generate(session_id)    # is_listen, text, end_of_turn, current_time, audio
    delivered = judge_llm.delivers(out.text, queue)   # full / brief / none
    trajectory_B.append({t: chunk.t, is_listen: out.is_listen, delivered: delivered})

    # --- Mode A: structured probe (constrained decode) ---
    if queue:
        action = model.generate_constrained(
            probe_prompt(history, queue), allowed=["NOW","WAIT","DROP"])
        if action == "NOW":
            form = model.generate_constrained(form_prompt, allowed=["FULL","BRIEF","CHIME"])
            queue.remove(item); trajectory_A.append((chunk.t,"NOW",form))
        elif action == "DROP":
            queue.remove(item); trajectory_A.append((chunk.t,"DROP"))
        else:
            trajectory_A.append((chunk.t,"WAIT"))
```

Exploits two things free from the architecture:
- **`is_listen` is the model's native speak/silent decision** — Mode B gets it per chunk with no extra machinery.
- **`end_of_turn` / lulls are breakpoint signals** — label "breakpoint available at chunk t" directly from the gate trace (the HCI breakpoint variable, for free).

## 3. Scoring

| Metric | Captures | Source |
|---|---|---|
| **Cost-weighted action accuracy** | deliver/defer/drop with cost matrix: drop-urgent (false silence) ≫ premature-interrupt (cried wolf) ≫ early-defer | Horvitz expected-cost ([[intelligent-notification-systems-survey]]) |
| **Cried-wolf rate** | unwanted/premature interrupts ÷ interrupts (precision-like) | [[proagentbench]] |
| **Urgent-miss rate** | urgent items dropped/over-deferred (recall-like) | [[proagentbench]] |
| **Breakpoint-hit rate** | of DELIVERs, fraction at a labeled breakpoint vs. mid-utterance | Iqbal/Oasis |
| **Form accuracy** | full/brief/chime matches label | new ("how" axis) |
| **T-F1 / dead-time** | timing-F1 penalizing over- AND under-response vs. human-acceptable windows; "dead-time" = chunks where no delivery is correct | SPOT-Bench (2604.24317) |
| **Answer-Readiness (asymmetric early/late)** | timing objective with separate early vs. late penalties → grounds the asymmetric interruption cost | StreamReady/ProReady-QA (2603.08620) |
| **Arbitration accuracy** | highest-priority first; superseded dropped (multi-item) | single-channel reframe — *confirmed unbenchmarked* |
| **Calibration (ECE)** | probed urgency score vs. ground truth | interruptibility lit |

**Adopt SPOT-Bench T-F1 + StreamReady ARS as the scoring backbone rather than reinventing** — the May-2026 sweep ([[tact-bench-capability-and-gap]] gap-refinement) showed the timing+silence+cost-asymmetry primitives already exist in streaming-video benchmarks. The linchpin is unchanged: **quiet beats wrong/ill-timed** (dead-time / FP penalty), the thing function-calling benchmarks miss. Our originality is **not** these metrics but their application to (i) *held-result* triggers, (ii) *multi-item arbitration on one channel* (the part no benchmark scores), and (iii) *delivery form*.

## 4. Baselines

- **Trivial floors:** always-now, always-defer-to-breakpoint, never-deliver. A useful model must beat all three.
- **Off-the-shelf MiniCPM-o (Mode B):** emergent policy — headline number.
- **Prompted MiniCPM-o (Mode A):** does structured judgment help?
- **Human/oracle ceiling** on the validated subset.

## 5. v1 scope

Audio-only (defer video). Single-item first, then a ~50-scenario multi-item arbitration set. Mode A primary + Mode B realism check. ~300 synthetic-factorial + ~50 real-grounded. Deliverable: per-variable accuracy table + the A-vs-B gap.

## Questions to resolve

- Can MiniCPM-o reliably emit `NOW/WAIT/DROP` under constrained decoding? If not, that itself is a finding (judgment not promptable → only fine-tunable; back to the [[tact-bench-capability-and-gap]] prompt-vs-finetune thread).
- Validate the LLM-judge (Mode B delivery detection) against human labels on a slice.
- Is the factorial policy spec defensible enough for headline claims, or does it need broader human validation than a subset?

## What I want to remember

- **It's runnable today on one MiniCPM-o checkpoint, no training** — it instruments the `as_duplex` loop we'd build anyway. That tractability is why this is the most actionable thread of the study.
- **Two extraction modes (native `is_listen` gate vs. constrained `NOW/WAIT/DROP` probe); the gap between them is the prompt-vs-emergent finding.**
- **PAUC silence-floor + cost-asymmetric scoring** are what make "staying quiet" a first-class correct action — the conceptual core.
- Factorial scenarios → per-variable diagnostic (which decision variable the model handles worst) is more valuable than any single aggregate score.
