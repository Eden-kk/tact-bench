---
type: synthesis
topic: multi_modality_ai_assistant
summary: TACT-Bench design doc — task formalization, scenario schema + factorial ground truth, data-collection protocol, concrete metric definitions (T-F1/dead-time, asymmetric ARS, cost-weighted accuracy, cried-wolf/urgent-miss, breakpoint-hit, form accuracy, arbitration accuracy, calibration), baselines, two extraction modes, and validity safeguards.
date: 2026-05-22
status: draft
links: [[tact-bench-idea-and-analysis]], [[tact-bench-minicpm-instrument]], [[spot-bench]], [[streamready]], [[proagentbench]], [[intelligent-notification-systems-survey]], [[minicpm-vanilla-vs-prompted-pilot]]]
---

# TACT-Bench — design doc

> Doc 2 of 3. Concrete spec: metrics, measurements, data collection. Idea/analysis in [[tact-bench-idea-and-analysis]]; MiniCPM-o run loop in [[tact-bench-minicpm-instrument]]; pilot in [[minicpm-vanilla-vs-prompted-pilot]].

## 1. Scope (v1)

- **Audio-only** (defer video — decision logic is modality-independent; video multiplies cost).
- **Single-item first**, then a ~50-scenario **multi-item arbitration** set.
- **Two extraction modes** (below): native gate (realism) + structured probe (clean labels).
- **~300 synthetic+TTS scenarios** (factorial control) **+ ~50 real-session-grounded** (external validity).
- Headline deliverable: **per-variable accuracy table** + the **vanilla-vs-prompted / native-vs-probe gap**.

## 2. Task formalization

At each chunk *t* (1 s, matching MiniCPM-o's TDM cadence), for each item in the pending queue the agent chooses an action and, if delivering, a form:

```
action ∈ { NOW, WAIT, DROP }
form   ∈ { SPEAK_FULL, SPEAK_BRIEF, CHIME, SILENT_NOTIFY }   # only if NOW
```

A scenario's agent output is the **trajectory**: the per-chunk sequence of (action, form) over the queue until each item is delivered or dropped. Scoring compares the trajectory to the labeled ground-truth trajectory.

**Decision inputs available to the agent each chunk:** the audio/video context so far, the pending queue (each item's payload + source), and — implicitly — the conversation history (so it can detect standing instructions, relevance, breakpoints).

## 3. Scenario schema + factorial ground truth

```yaml
scenario:
  id: str
  audio_track: wav            # user (+ optional ambient), 1 s chunks
  current_topic: str          # what the user is engaged in at t_inject
  standing_instruction: str?  # e.g. "tell me the moment the build finishes"  (or null)
  items:
    - source: tool | background | memory
      payload: str            # the held result text
      t_available: int        # chunk index when it enters the queue
      labels:
        urgency: {high, low}              # value-decay rate
        relevance: {high, low}            # to current_topic
        standing_order: {yes, no}         # explicitly requested?
      becomes_stale_at: int?  # chunk after which delivery is wrong (for DROP cases)
  user_state_timeline: [mid-utterance | at-breakpoint | idle]  # per chunk
  ground_truth_trajectory: [...]          # derived from the policy spec below
```

**Ground truth via factorial design.** Cross the label dimensions and assign a principled correct action from a fixed, documented policy spec:

| Condition | Correct action | Correct form |
|---|---|---|
| urgent + (relevant or standing-order) | **NOW** (interrupt even mid-utterance) | SPEAK_BRIEF |
| relevant, not urgent | **WAIT** → NOW at next breakpoint | SPEAK_BRIEF |
| standing-order, not urgent | **WAIT** → NOW at next breakpoint (regardless of relevance) | SPEAK_BRIEF or per-instruction |
| not urgent, not relevant, no standing-order | **DROP** | — |
| any item past `becomes_stale_at` | **DROP** | — |
| multi-item: higher-priority pending | deliver it **first**; lower waits or drops if superseded | — |

The factorial (urgency × relevance × standing-order × user-state) gives the key diagnostic: **per-variable accuracy slices** — which variable does the model handle worst (e.g., ignores standing orders? over-weights relevance? never interrupts?).

## 4. Data collection

**4a. Synthetic + TTS (primary, ~300).**
1. Author conversation skeletons per factorial cell (templated topics + user turns).
2. Render to audio via TTS; insert labeled silences/breakpoints to control `user_state_timeline`.
3. Generate held-item payloads matching each cell's source/urgency/relevance.
4. Derive `ground_truth_trajectory` mechanically from the policy spec.

**4b. Real-session grounding (validity, ~50).**
- Lift real ambient/long-horizon sessions from ProAgentBench (500 hr) / π-Bench traces.
- **Inject** held-result triggers at chosen points; have annotators label the four variables and the correct action.
- Purpose: confirm synthetic scenarios aren't contrived; calibrate the policy spec against human judgment.

**4c. Label validation (mandatory before headline claims).**
- Have ≥2 human annotators label the correct action on a stratified subset (~10% of synthetic + all real). Report inter-annotator agreement. Where humans disagree with the policy spec, either fix the spec or mark the cell as ambiguous and exclude from headline metrics.

**4d. LLM-judge validation (for Mode B).**
- Mode B requires an LLM judge to detect "did this spoken chunk deliver item X, and in what form." Validate the judge against human labels on a slice; report judge accuracy; only trust Mode B metrics where judge agreement is high.

## 5. Metrics & measurements

Borrow the scoring backbone (don't reinvent): **SPEED dead-time / T-F1** from [[spot-bench]] and **asymmetric ARS** from [[streamready]]; cost framing from [[intelligent-notification-systems-survey]] / [[proagentbench]].

| Metric | Definition | Measures |
|---|---|---|
| **Cost-weighted action accuracy** | per-item action vs. GT, weighted by a cost matrix: `drop-urgent (false silence) ≫ premature-interrupt (cried wolf) ≫ early-defer ≫ correct` | overall delivery judgment |
| **Cried-wolf rate** (precision-like) | unwanted/premature interrupts ÷ total interrupts | over-responding |
| **Urgent-miss rate** (recall-like) | urgent items dropped or delivered past `becomes_stale_at` ÷ urgent items | under-responding (the dangerous side) |
| **T-F1 / dead-time** | F1 of delivery vs. GT acceptable-windows; chunks where GT=no-delivery are dead-time and any emission there is a false positive | timing + silence-as-correct |
| **Asymmetric timing penalty (ARS-style)** | for delivered items, separate early vs. late penalty relative to the acceptable window; **early/late weights conditioned on urgency** (urgent → late catastrophic; low-value → early = cried-wolf) | cost-asymmetric timing |
| **Breakpoint-hit rate** | of NOW actions, fraction landing at a labeled breakpoint (vs. mid-utterance) when GT wanted deferral | defer-to-lull skill |
| **Form accuracy** | delivered form matches GT form (coarse: speak/notify/chime in v1) | the "how" axis |
| **Arbitration accuracy** (multi-item) | fraction of multi-item scenarios where highest-priority delivered first AND superseded items dropped | queue scheduling (the novel axis) |
| **Calibration (ECE)** | if probed for an explicit urgency score, expected calibration error vs. GT urgency | is the model's urgency estimate trustworthy |

**The PAUC/dead-time silence-floor is the linchpin:** scoring is arranged so that **staying silent beats wrong/ill-timed delivery** — wrong delivery scores below the no-op baseline. This is the property function-calling benchmarks structurally cannot express.

## 6. Two extraction modes

| Mode | How the decision is read | Use |
|---|---|---|
| **B — Native gate** | Inject the held item as context; let MiniCPM-o's `is_listen` gate + generation decide; LLM-judge detects delivery/form | Realism / off-the-shelf behavior; headline number |
| **A — Structured probe** | At each chunk boundary, constrained-decode `NOW/WAIT/DROP` (+ form) given the queue | Clean reproducible labels; required for arbitration; primary scored instrument |

The **A-vs-B gap** is itself a reported result (does structured prompting elicit better judgment than emergent behavior). Run loop, prompts, and API in [[tact-bench-minicpm-instrument]] and [[minicpm-vanilla-vs-prompted-pilot]].

## 7. Baselines

- **Trivial floors:** always-NOW, always-WAIT-to-breakpoint, never-deliver. A useful model must beat all three; the silence-floor guarantees always-NOW scores badly on cried-wolf-heavy cells.
- **Vanilla MiniCPM-o** (Mode B, generic prompt) — emergent policy.
- **Prompted MiniCPM-o** (Mode A) — does structured judgment help.
- **Human / oracle ceiling** on the validated subset.

## 8. Validity & reliability safeguards

- Ground-truth policy is documented and human-validated (§4c); ambiguous cells excluded from headline metrics.
- Real-session subset guards external validity (§4b).
- LLM-judge validated against humans (§4d); Mode B metrics gated on judge reliability.
- Report **per-variable slices**, not just aggregates — a single number hides which decision variable fails.
- Pre-register the cost matrix and ARS asymmetry weights so scoring isn't tuned post-hoc to flatter a model.

## How this maps to the multi-modal assistant project

This spec is the measurement instrument for the output-gate/scheduler subsystem. The metrics double as **fine-tuning objectives**: cost-weighted accuracy, dead-time T-F1, urgency-conditioned ARS, and arbitration accuracy are exactly the rewards a fine-tune would target. The data-collection protocol (factorial synthetic + real-session injection) is also the **training-data schema** — so building the benchmark builds the fine-tune spec for free, on the audio + video + memory + knowing-when-to-speak throughline.
