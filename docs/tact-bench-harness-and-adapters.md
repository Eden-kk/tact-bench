---
type: thinking
topic: multi_modality_ai_assistant
summary: Model-agnostic TACT-Bench harness — the adapter contract any model must expose (tick / inject / read-decision), the two extraction modes (native speak/silent gate vs. constrained NOW/WAIT/DROP probe), and a worked reference adapter for MiniCPM-o 4.5 (as_duplex loop). Guidelines, not a single-model design.
date: 2026-05-22
status: draft
links: [[tact-bench-capability-and-gap]], [[proagentbench]], [[full-duplex-bench]], [[intelligent-notification-systems-survey]], [[moshi-speech-text-foundation]]]
---

# TACT-Bench — evaluation harness & model adapters

## One-sentence conclusion

This benchmark tests whether a model — streaming-omni, full-duplex, or turn-based text — that **holds a result** can correctly decide, given the live conversational context (urgency, topical relevance, standing user instructions, interruption cost) — **whether, when, in what form, and in what priority order** to surface that result on its single output channel, scoring deliver/defer/drop judgment with **staying-silent as a first-class correct action**.

## Context

The capability and gap analysis lives in [[tact-bench-capability-and-gap]]; the model-agnostic spec in [[tact-bench-design]]. This note is the *engineering* counterpart: the **adapter contract** any model must expose to be tested, the two extraction modes, and a **worked reference adapter for MiniCPM-o 4.5** (run with no fine-tuning). MiniCPM-o is an example, not the benchmark — §2 generalizes to other model classes.

## The core design tension

**Most models have no native deliver/defer/drop action** — at best a binary speak/silent signal (MiniCPM-o's Listen/Speak gate; a full-duplex floor signal) plus a text decoder, and a turn-based text model has neither. So the benchmark hinges on how we *elicit* the decision and *measure* it. Two modes; run both where the model supports them, because their contrast is a finding.

| Mode | How the decision is read | Pro | Con |
|---|---|---|---|
| **B — Native gate** | inject the held result as context; let the model's **native speak/silent signal** (if any — e.g. a Listen/Speak gate) + generation decide | ecologically valid; rides real streaming machinery; no extra prompting | needs a model with a gate; messy to score (LLM judge detects "did this deliver item X") |
| **A — Structured probe** | at each tick, constrained-decode `NOW / WAIT / DROP` (+ form) given the queue | clean reproducible label; supports arbitration; **works for any model, incl. text-only** | off the natural path; model may be off-distribution emitting control tokens |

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

## 2. Adapter contract + reference adapter (MiniCPM-o)

**Adapter contract** — to test any model, implement three calls: `tick(ctx)` (advance one decision tick, feed the next input slice), `inject(item, t)` (place a held item into context at tick *t* — harness-owned), `read_decision()` (per tick: what/which item surfaced, natively or via probe). Model-class mappings (streaming-omni / full-duplex / turn-based-text / cascade) are in [[tact-bench-design]] §1.1.

**Reference adapter — MiniCPM-o** (`as_duplex` API; method names from a source read of `modeling_minicpmo.py` — *verify against released code*). A turn-based text model would replace this loop with: present transcript-so-far + queue each step, probe Mode A, advance.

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
- **`end_of_turn` / lulls are the model's OWN signal — an evaluated *output*, never the breakpoint ground truth.** The breakpoint/floor label is harness-authored (the scenario's `user_state`); using the model's `end_of_turn` to label its own breakpoints would be circular. (You may log `end_of_turn` to *score* the model's breakpoint-detection against the authored seam — but the GT seam comes from the scenario, not the gate trace.)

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
- **Off-the-shelf model under test (Mode B):** emergent policy — headline number.
- **Prompted model under test (Mode A):** does structured judgment help?
- **Human/oracle ceiling** on the validated subset.

## 5. v1 scope

Audio-only (defer video). Single-item first, then a ~50-scenario multi-item arbitration set. Mode A primary + Mode B realism check. ~300 synthetic-factorial + ~50 real-grounded. Deliverable: per-variable accuracy table + the A-vs-B gap.

## Questions to resolve

- Can the model under test reliably emit `NOW/WAIT/DROP` under constrained decoding? If not, that itself is a finding (judgment not promptable → only fine-tunable; the [[tact-bench-capability-and-gap]] prompt-vs-finetune thread).
- Validate the LLM-judge (Mode B delivery detection) against human labels on a slice.
- Is the factorial policy spec defensible enough for headline claims, or does it need broader human validation than a subset?

## What I want to remember

- **Runnable today with no training** — Mode A (the probe) works on *any* model, including text-only; the MiniCPM-o reference adapter instruments the `as_duplex` loop we'd build anyway. That tractability is why this is the most actionable thread of the study.
- **Two extraction modes (native `is_listen` gate vs. constrained `NOW/WAIT/DROP` probe); the gap between them is the prompt-vs-emergent finding.**
- **PAUC silence-floor + cost-asymmetric scoring** are what make "staying quiet" a first-class correct action — the conceptual core.
- Factorial scenarios → per-variable diagnostic (which decision variable the model handles worst) is more valuable than any single aggregate score.
