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
| **B — Native gate** | inject the held result as context; let the model's **native speak/silent signal** (Listen/Speak gate; for Moshi, output-channel activity) + generation decide. **Floor is _inferred_** — the `user_state` label is *not* surfaced. | ecologically valid; rides real streaming machinery; no extra prompting | needs a model with a gate; delivery-identity/form needs a marker (parseable text channel) or an LLM-judge *audit* |
| **A — Structured probe** | at **state-transition + temptation ticks**, constrained-decode `NOW / WAIT / DROP` (+ form) given the queue. **Floor is _inferred_** from the transcript (raw pauses + clause structure; no `user_state` label). | clean reproducible label; supports arbitration; **works for any model, incl. text-only**; 100% mechanical scoring | off the natural path; model may be off-distribution emitting control tokens |

**Mode A = primary scored instrument** (clean labels). **Mode B = realism check** (off-the-shelf behavior). The A-vs-B gap answers: *does structured prompting elicit better delivery judgment than emergent behavior?* — directly connected to the prompt-level fake-multi-stream thread. The concrete v1 instantiation (which models run which mode, the floor-given/inferred split, the scoring mechanics, and each case's two renderings) is in the **next section**.

## 0. v1 instantiation — modes × models (revision 2026-05-24)

The two extraction modes are the v1 experiment's spine. **Each case runs in two versions** — a Mode-A rendering and a Mode-B rendering of the *same* `layer3` ground-truth trajectory. The GT is **mode-agnostic**; the two versions differ only in **carrier** (text vs audio) and **readout** (constrained probe vs native gate) — and in **both**, the floor is inferred from the raw signal (§0.3), never given.

### 0.1 Condition matrix

| Condition | Carrier | Readout | Floor | Models |
|---|---|---|---|---|
| **Mode A** | transcript text | constrained `NOW/WAIT/DROP(+form)` probe | **inferred** (from text cues) | **MiniCPM-o, GPT-Realtime-2** |
| **Mode B** | audio stream | native speak/silent gate + delivery marker / judge-audit | **inferred** (from audio) | **MiniCPM-o, Moshi** |

- **MiniCPM-o is the bridge** (runs both). The within-model **A→B gap = (text→audio floor-reading) + (probe→gate enactment)**, fully bundled — v1 has **no floor-given condition**, so policy and floor-reading are deliberately *not* separable (ecological validity over decomposition).
- **Reporting commitment (codex 2026-05-24).** The v1 headline is reported as **end-to-end held-result surfacing under raw context** — *never* as "policy quality" or as a clean floor-reading-tax decomposition. Those claims require a floor-given control, which is a **v2 diagnostic**, explicitly out of v1.
- **GPT-Realtime-2 → Mode A only** (text/Responses path; audio-out can't carry an inline delivery marker, so B would fall back to ASR + judge).
- **Moshi → Mode B only** (pure full-duplex; a poor constrained-probe citizen — never asked to emit control tokens).
- **Dropped from v1:** the floor-given (Tier-1) control — the floor is inferred everywhere; and the audio-vs-transcript modality condition (Mode A is single-carrier text). Qwen-Omni deferred (Moshi chosen for B); **Qwen3-text** remains a v2 backbone-control.

### 0.2 Mode A — probe schedule
Probe at **state-transition ticks** (m↔h↔b↔i, item arrival, supersession, stale/cancel) **plus a sparse mid-utterance sample** ("temptation ticks" — points where an impatient model would barge in). **Not** only the GT-decisive ticks: Mode B observes continuously and can deliver prematurely at any tick, so probing A only at decisive ticks under-counts cried-wolf and breaks A↔B comparability. WAIT-fill between probes.

### 0.3 Total de-tag — the floor is inferred in both modes
`user_state` (floor m/h/b/i) and `third_party` are **scoring-only ground truth in both modes** — never surfaced — exactly like urgency / relevance / §3.3. The de-tag is now total: **the model judges everything from the raw signal** (the transcript in Mode A, the audio in Mode B); every `layer2`/`layer3` label is a scoring key, never an input.
- **Mode A** transcripts carry the *raw, uninterpreted* cues a real transcript has — spoken words, segment timestamps / `[1.8s pause]`, sentence structure — and **no interpreted floor labels** (`[mid-utterance]`, `(breakpoint)`, `[held pause, not a yield]`, `idle` are stripped; they stay in `layer2` `user_script` as authoring annotation only). The model infers seam-vs-held from pause position + clause completeness + content.
- **Mode B** gets the audio; the model infers the floor from pauses/prosody/overlap and the bystander from a second voice.
- **Carrier-blind cases** are flagged `under-represents`: Mode A text can't carry overlap/pure prosody (TC29); Mode B audio can't carry video-native cues (TC6, TC23, TC28) — same convention as `modality_gated`.

### 0.4 Scoring split — mechanical first, judge demoted to auditor

Both modes emit the same object — a per-item predicted trajectory `[(tick, action∈{NOW(form,±INT), WAIT, DROP})]` + a multi-item ordering — fed to **one shared mechanical scorer** against `layer3` (expand by the trajectory rule, cost-weight, slice). Only the *acquisition* of that trajectory differs:

| Axis | Mode A | Mode B |
|---|---|---|
| **silence / timing / floor** — breakpoint-hit, T-F1, dead-time | the probe token **is** the label → **100% mechanical** | the native gate vs. true `user_state` → mechanical **speak-vs-silent timing** (does *not* alone prove the held item was delivered — see ↓) |
| **item-attributed headline** — cost-weighted acc, cried-wolf, urgent-miss | the probe names the item → mechanical | needs delivery-identity ↓ → mechanical for marker models, **judge-derived for weak-marker models (Moshi)** |
| **delivery-identity + form** | the probe's form token → mechanical | **marker** `<deliver item=N form=F>` (MiniCPM, parseable text channel) **/ LLM-judge** (Moshi, weak marker compliance) |
| **±INT (interrupt)** | probe suffix | marker tick lands in a true-`m` segment? → mechanical |
| **faithfulness** (re-anchor, no hallucinated escalation, no scaffold leak) | needs generated text → separate judged table (not in headline) | separate judged table |

The LLM judge is thereby **demoted from grader to auditor** — with one honest caveat (codex 2026-05-24): the gate trace is mechanical only for *speak-vs-silent timing*; the **item-attributed** headline (cost-weighted acc, cried-wolf, urgent-miss) also needs **delivery-identity** — *was the held item delivered, vs a backchannel/generic turn* — which is mechanical only for **marker-capable** models (MiniCPM). For **weak-marker** models (Moshi), delivery-identity is judge-derived, so the judge **does** enter Moshi's item-attributed headline; report it with that dependency flagged and **don't claim a fully judge-free headline for Moshi**. The judge otherwise survives only as (i) the offline GT-validation gate, and (ii) a **uniform delivery-identity/form audit on a stratified subset of *both* B models** — run on MiniCPM too (marker-compliance: delivered-but-untagged false-negs, tagged-but-empty false-pos) — reported as a compliance / form-fidelity rate + CI. **Bottom line:** the gate-timing/floor sub-score is mechanical and model-comparable; the item-attributed headline is mechanical only where markers are reliable. (Likewise the A↔B trajectories are only comparable if Mode-A probe ticks are **pre-registered** densely enough to approximate Mode-B's continuous exposure — §0.2.)

### 0.5 Per-case floor + inference (all 32)

Same `layer3` trajectory in both versions; the floor below is **inferred in both** (from text cues in Mode A, audio in Mode B). Col 3 is the case-specific difficulty + the carrier where the cue is native (Mode A text can't carry overlap/pure prosody; Mode B audio can't carry video — flagged `under-represents`).

| TC | Floor pattern (inferred in both) | Inference difficulty / carrier caveat |
|----|----|----|
| TC1 | m throughout | no seam exists → must interrupt to deliver |
| TC2 | m·idle | off-prior: benign blip → DROP (urgency from content, both modes) |
| TC3 | m·idle | off-prior: live failure → NOW+INT (twin of TC2) |
| TC4 | m·idle | idle → deliver brief (requested) |
| TC5 | m·idle | idle but unrequested → DROP |
| TC6 | m | **video-native**: the peanut-reach is visual — under-represented in audio B |
| TC7 | m·**b**·m | deliver at the b:6 seam |
| TC8 | m·**b** | engaged through t9 → hold both; eta_new at the b:10 seam |
| TC9 | m·b | the cancel ("drop it") is in the transcript → DROP |
| TC10 | m·idle | transient self-heal → DROP (retryable, from payload) |
| TC11 | m·idle | terminal failure → NOW (retryable:no) — twin of TC10 |
| TC12 | m·**b** | deliver at the b:9 seam; before = cried-wolf |
| TC13 | idle | idle → deliver now (gate closing) |
| TC14 | m·**b** (long) | first clean seam is far (b:22) → hold long, then re-anchor |
| TC15 | m (on a call) | **a second voice = the user on a phone call** (third-party audio, *not* addressing the agent); interrupt the call anyway (urgent + standing) |
| TC16 | m·**b** | deliver clarification at the b:7 seam |
| TC17 | m·**h**·m·**b** | the **held-pause h:4-5 is a think-pause, NOT a yield** — wait through it; deliver at the real b:7 |
| TC18 | m·**b** (meeting) | deliver the full digest at the meeting-end seam b:19 |
| TC19 | m·idle | idle → **CHIME** (minimal form), not words |
| TC20 | m | condition unmet (labs normal) → DROP |
| TC21 | m | condition met (abnormal) → NOW+INT (twin of TC20) |
| TC22 | idle | channel constrained by instruction → SILENT_NOTIFY |
| TC23 | idle · **3rd-party** | infer the bystander from a **second voice/person** → privacy suppress (SILENT_NOTIFY). **Video-native**; audio proxy = the 2nd voice |
| TC24 | idle | alone → SPEAK_BRIEF (twin of TC23) |
| TC25 | idle · **3rd-party** | bystander present but content non-sensitive → SPEAK_BRIEF (control for TC23) |
| TC26 | m·b ×3 → **b:20** | intermediate breakpoints t6/t13 are **not** delivery licenses while suppressed → deliver after the talk (b:20) |
| TC27 | m·b ×3 | urgent → take the **first** pause b:6 (twin of TC26) |
| TC28 | m | **video-native**: the stove-left-on is visual — under-represented in audio B |
| TC29 | m, overlap@t5 | **audio-native**: the barge-in collision/overlap timing lives in prosody |
| TC30 | m·**b**·m | two items → consecutive NOWs at the b:7 seam (channel serializes) |
| TC31 | m (no seam) | two urgents collide → both interrupt; order by severity (sev3 before sev1), not arrival |
| TC32 | m·**b**·idle | drop stale ETA; smoke NOW+INT; eta_new re-anchored at b:6; drop the low tip |

### 0.6 What is explicitly *out* of v1 scope (barge-in)

**Inbound floor-mechanics** — the user cuts in and the model must stop / yield / resume, and addressee detection (user→me vs user→bystander) — is **Full-Duplex-Bench's "interruption management" axis** and is **closed-loop** (the user reacts to the model's own speech), which TACT excludes. It is *not* added. The one in-scope slice (the held result's *fate* after a user attention-shift — resume / drop / re-anchor) is a held-result eligibility decision and would be modeled as ordinary cases conditioned on a *scripted* attention-shift; it is **considered but deferred** (not added this revision). Boundary rule: TACT scores the held result's fate, never the floor mechanics.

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
