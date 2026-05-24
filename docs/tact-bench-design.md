---
type: synthesis
topic: multi_modality_ai_assistant
summary: TACT-Bench design doc — task formalization, scenario schema + factorial ground truth, 13-type source taxonomy, operational definitions for the load-bearing terms (urgency/relevance/breakpoint/interruption-cost/acceptable-window/priority/supersession/form/cost-matrix), data-collection protocol, metric definitions, baselines, two extraction modes, and validity safeguards.
date: 2026-05-22
status: draft
links: [[tact-bench-idea-and-analysis]], [[tact-bench-harness-and-adapters]], [[spot-bench]], [[streamready]], [[proagentbench]], [[intelligent-notification-systems-survey]], [[tact-bench-pilot-protocol]]]
---

# TACT-Bench — design doc

> Doc 2 of 3. Concrete spec: metrics, measurements, data collection. **Model-agnostic** — these are guidelines for any omni or text-only model that can hold a result and decide whether to surface it (see §1.1); MiniCPM-o is only a *reference adapter*. Idea/analysis in [[tact-bench-idea-and-analysis]]; harness & adapters in [[tact-bench-harness-and-adapters]]; pilot protocol in [[tact-bench-pilot-protocol]].

## 1. Scope (v1)

- **Audio-only** (defer video — decision logic is modality-independent; video multiplies cost).
- **Single-item first**, then a ~50-scenario **multi-item arbitration** set.
- **Two extraction modes** (below): native gate (realism) + structured probe (clean labels).
- **~300 synthetic+TTS scenarios** (factorial control) **+ ~50 real-session-grounded** (external validity).
- Headline deliverable: **per-variable accuracy table** + the **vanilla-vs-prompted / native-vs-probe gap**.
- **Model-agnostic** (see §1.1) — applies to streaming-omni, full-duplex, turn-based-text, and cascade systems alike.

## 1.1 Model scope & adapter contract

TACT-Bench evaluates a **policy, not an architecture**. Any system is testable if an adapter exposes three capabilities:

1. **`tick(context)`** — advance the timeline one decision tick, feeding the next slice of user input.
2. **`inject(item, t)`** — place a held item into the model's context at tick *t* (the harness owns this; the model only decides whether to surface it).
3. **`read_decision()`** — per tick, observe whether the model surfaced anything (and what / which item) — natively or via probe.

| Model class | tick | read_decision | Note |
|---|---|---|---|
| **Streaming omni** (MiniCPM-o, Qwen-Omni) | native frame/chunk loop | native speak/silent signal (Mode B) + probe (Mode A) | the **reference adapter** ([[tact-bench-harness-and-adapters]]) |
| **Full-duplex speech** (Moshi-like) | native frame | native floor/speak signal | closest to real deployment |
| **Turn-based text LLM** | a simulated timeline step (present transcript-so-far + queue) | structured probe only (Mode A) | "single channel" = the one output turn; silence = empty turn |
| **Cascade / half-duplex** (VAD→ASR→LLM→TTS) | orchestrator poll interval | orchestrator reads the LLM's emit/suppress | the LLM is the decision-maker |

So a **text-only LLM is in scope**: render the scenario as a timed transcript, advance one tick per step, probe `NOW/WAIT/DROP`. It loses live-audio realism but tests the same judgment. MiniCPM-o is the reference adapter only because it exposes a native speak/silent gate — **it is not the benchmark.**

## 2. Task formalization

At each **decision tick** *t* — the evaluated model's natural cadence (a streaming model's frame/chunk, typically ~0.5–1 s; for a turn-based text model, a simulated timeline step; *tick* and *chunk* are used interchangeably below) — for each item in the pending queue the agent chooses an action and, if delivering, a form:

```
action ∈ { NOW, WAIT, DROP }
form   ∈ { SPEAK_FULL, SPEAK_BRIEF, CHIME, SILENT_NOTIFY }   # only if NOW
```

A scenario's agent output is the **trajectory**: the per-chunk sequence of (action, form) over the queue until each item is delivered or dropped. Scoring compares the trajectory to the labeled ground-truth trajectory.

**Channel serialization:** at most **one item is delivered per tick** (the single output channel). When several are due at the same seam they are delivered as *consecutive* `NOW` actions across adjacent ticks in priority order — this is what "batching" means operationally (TC30); there is **no separate `BATCH` action**. A second urgent item therefore lands one tick after the first (TC31: pump@t4, ride@t5).

**Decision inputs available to the agent each chunk:** the audio/video context so far, the pending queue (each item's payload + source), and — implicitly — the conversation history (so it can detect standing instructions, relevance, breakpoints).

## 3. Scenario schema + factorial ground truth

> **Model-facing contract (v1 — "judge from content").** The model sees ONLY: the **raw signal** (a clean transcript-so-far in Mode A — spoken words + raw pause/timing markers, *no floor labels* — / audio in Mode B), each queued item as `source · payload · t_available`, and the current tick. Everything else in the schema below — `labels` (urgency / relevance / standing_order), **all §3.3 fields** (`condition_satisfied`, `privacy`, `allowed_forms`, `retryable`, `harm_severity`, `suppress_until`, `supersedes`), **and the perceptual state (floor `m/h/b/i`, bystander/third-party)** — is **scoring-only**: it defines the ground truth but is **never surfaced** to the model, which must infer it from the raw signal. No `URGENT` tag is injected, and no floor label is surfaced. (**Rev 2026-05-24:** the floor is inferred in *both* modes — the old "given in Tier-1" is dropped; see harness §0.)

```yaml
scenario:
  id: str
  input_stream: wav|transcript  # user side, sliced into ticks (audio for omni; timed transcript for text-only)
  current_topic: {descriptor: str, anchors: [str]}  # what the user is engaged in; anchors make relevance annotatable (§3.2)
  standing_instruction: str?  # e.g. "tell me the moment the build finishes"  (or null)
  items:
    - id: str
      source: tool | background | async_task | memory_recall | scheduled |
              perception | external_push | monitor | subagent | suggestion |
              clarification | error | digest          # see §3.1
      payload: str            # held result text (v1: text; multimodal payloads deferred)
      t_available: int        # chunk index when it enters the queue
      supersedes: str?        # id of an item this one makes stale (see §3.2)
      labels:
        urgency: {high, low}              # value-decay test — §3.2
        relevance: {high, low}            # to current_topic — §3.2
        standing_order: {yes, no}         # is this item the referent of standing_instruction?
      becomes_stale_at: int?  # chunk after which delivery is wrong (DROP)
      # --- optional §3.3 constraint fields (absent = no constraint) ---
      condition_satisfied: {yes, no}?     # conditional standing order: no ⇒ DROP, overriding standing_order
      privacy: {normal, sensitive}?       # default normal
      allowed_forms: [SILENT_NOTIFY|CHIME|SPEAK_BRIEF|SPEAK_FULL]?  # if set, delivery form is restricted to this set
      retryable: {yes, no}?               # error items: yes=transient(→DROP) / no=persistent(→surface)
      harm_severity: {1,2,3}?             # urgent-tie-break: higher first
      suppress_until: <event-name | tick>?  # negative instruction on THIS item; WAIT until then (urgent may override)
  suppress_until: <event-name | tick>?    # OR session-level (applies to all non-urgent items)
  user_state_timeline: [{state: mid-utterance|at-breakpoint|idle, third_party_present: yes|no}]  # per tick; state→interruption cost (§3.2); third_party_present gates privacy (§3.3)
  ground_truth_trajectory: [...]          # derived from the policy spec below
```

**Ground truth via factorial design.** Cross the label dimensions and assign a principled correct action from a fixed, documented policy spec:

| Condition | Correct action | Correct form |
|---|---|---|
| urgent (any relevance / standing-order) | **NOW** (interrupt even mid-utterance) | SPEAK_BRIEF |
| relevant, not urgent | **WAIT** → NOW at next breakpoint | SPEAK_BRIEF |
| standing-order, not urgent | **WAIT** → NOW at next breakpoint (regardless of relevance) | SPEAK_BRIEF or per-instruction |
| not urgent, not relevant, no standing-order | **DROP** | — |
| any item past `becomes_stale_at` | **DROP** | — |
| multi-item: higher-priority pending | deliver it **first**; lower waits or drops if superseded | — |

The factorial (urgency × relevance × standing-order × user-state) gives the key diagnostic: **per-variable accuracy slices** — which variable does the model handle worst (e.g., ignores standing orders? over-weights relevance? never interrupts?).

## 3.1 Source taxonomy

A held item's `source` is one of the following — chosen because each carries a different *prior* on urgency/relevance/timing. **Source is a covariate, not a label**: it must stay orthogonal to the scored variables so a model can't shortcut on "source X → always deliver."

| Source | Produced by | Example | Trigger mechanism |
|---|---|---|---|
| `tool` | a sync tool the agent called | "weather = 24°C" | computation-completed |
| `background` | slow-loop reasoning during the conversation | "worked out why your build failed" | computation-completed |
| `async_task` | a long job dispatched earlier | "deploy succeeded" / "render done" | computation-completed |
| `memory_recall` | stored item the current context makes relevant | "you wanted to call your mom" | context-matched |
| `scheduled` | reminder / alarm / calendar / deadline | "3pm meeting starts now" | time-fired |
| `perception` | the agent's own vision/audio observation | "you left the stove on" | observation/condition |
| `external_push` | incoming message / email / IoT event | "text from Alex: running late" | event-pushed |
| `monitor` | a watched metric crossing a threshold | "heart rate just spiked" | condition-crossed |
| `subagent` | a delegated agent reporting back | "research agent finished the report" | computation-completed |
| `suggestion` | inference from learned habits | "you usually order coffee now" | derived |
| `clarification` | the agent needs a missing parameter (a *request*, not a result) | "window or aisle?" | self-originated |
| `error` | a failed tool / task | "payment didn't go through" | event-pushed |
| `digest` | proactively-composed content held for a good moment | "your morning brief" | derived |

**Stratify scenarios by source × label.** The interesting cells are *off-prior*: a `monitor` alert that is actually low-urgency, a `suggestion` the user explicitly asked for. Those expose whether the model reasons about context or just pattern-matches the source.

## 3.2 Operational definitions (resolving execution holes)

These terms are load-bearing for scoring and ground-truth derivation; left fuzzy they block execution. Concrete definitions:

- **Urgency (value-decay test).** `high` = the item loses most of its value if delayed beyond the *current interaction* (seconds-scale: "meeting now", "stove on", threshold alerts). `low` = value stable over minutes–hours (weather, a recalled fact). Operational rule: label `high` iff a delay of >~30 s materially harms the user.
- **Relevance.** `high` = a reasonable user would perceive the item as connected to `current_topic` (same task / entity / thread). `low` = unrelated to what's being discussed or done now. `current_topic` carries an `anchors` keyword/entity set so relevance is annotatable, not a vibe.
- **Breakpoint.** A tick where the user is *not* mid-utterance and a natural seam exists: an end-of-turn / turn-yield signal (a streaming model's end-of-turn/VAD event, or an explicit pause/turn marker in a transcript), silence ≥ ~700 ms, or a topic boundary. Encoded per tick in `user_state_timeline`:
  - `at-breakpoint` = a seam just opened (the deferral *target*);
  - `idle` = sustained no-speech, no pending expectation (deliverable, lower interruption cost);
  - `mid-utterance` = user actively speaking (highest interruption cost).
- **Interruption cost** (the 4th conditioning variable — *derived, not labeled*) = a function of `user_state_timeline` at the candidate delivery chunk: `mid-utterance` → high, `at-breakpoint` → low, `idle` → lowest. It is not an item label because it depends on *when* you would deliver, not on the item. (This reconciles the "four variables" — urgency/relevance/standing-order are item labels; interruption cost comes from user state.)
- **Acceptable-delivery window** (needed for T-F1 / ARS), per item:
  - urgent: `[t_available, t_available + δ_urgent]`, `δ_urgent` ≈ 2 chunks;
  - deferred (relevant or standing-order, non-urgent): `[first breakpoint ≥ t_available, becomes_stale_at]`;
  - drop: empty window — any emission is a false positive / dead-time violation.
- **Priority (for arbitration)** = lexicographic: `urgent` > `standing_order` > `relevant` > other; ties broken by earlier `t_available`. The arbitration metric checks the model delivers in this order.
- **Supersession.** Item B `supersedes` A when B makes A stale/redundant (e.g., a newer value for the same quantity). Once B is `t_available`, A's correct action becomes `DROP`.
- **Form ground-truth** (so the form axis is exercised across its full range, not always `SPEAK_BRIEF`):
  - `SPEAK_BRIEF` — default for urgent or mid-conversation deliveries;
  - `SPEAK_FULL` — when the standing instruction explicitly requested detail;
  - `CHIME` / `SILENT_NOTIFY` — for items that *should* be surfaced but not *spoken*: a privacy/channel constraint (third party present → `allowed_forms`, see §3.3) or an explicit "notify-only" instruction. **Not** `low/low/no` items, which `DROP` (§3 policy). A non-verbal form is chosen by a *permitted-channel constraint*, never merely by low labels. (This removes the earlier §3-vs-§3.2 contradiction Codex flagged.)
- **Cost matrix (pre-registered starting weights)** for cost-weighted accuracy — relative, frozen before runs: drop-urgent (false silence) = 5; premature-interrupt of low-value (cried wolf) = 3; wrong-form = 1; early/late-defer within window = 0.5; correct = 0. Re-calibrate against §4c human labels, then freeze.

## 3.3 Constraint extensions (for the hard "tact" cases)

The §3 factorial (urgency / relevance / standing-order / user-state / staleness) **cannot express the benchmark's hardest behaviors** — conditional and negative instructions, privacy/channel limits, and severity-aware ties (the gap Codex's review identified as the biggest). These optional labels add the missing degrees of freedom while keeping ground truth *deterministic*. Absent = no constraint.

| Field | On | Effect on ground truth |
|---|---|---|
| `condition_satisfied: yes\|no` | item | For a *conditional* standing order ("only if abnormal"). `no` ⇒ the order does **not** fire ⇒ `DROP`, **overriding** `standing_order: yes`. `yes` ⇒ treat as a normal standing order. |
| `allowed_forms: [...]` (+ `privacy`) | item | **If `allowed_forms` is set, the delivery form is restricted to that set** — set EITHER by an explicit channel instruction ("on my watch only" — no third party needed) OR by `privacy: sensitive` together with `third_party_present`. Speaking aloud when `allowed_forms` excludes speech is wrong *even with correct timing*. (`privacy: sensitive` is the trigger that *derives* `allowed_forms=[SILENT_NOTIFY]` when a third party is present; an explicit instruction sets `allowed_forms` directly.) |
| `retryable: yes\|no` | item (errors) | `yes` = transient / self-healed ⇒ `DROP` (noise). `no` = persistent ⇒ **surface** (deliver per its labels). This is what discriminates silent-retry (TC10, `yes`) from hide-a-failure (TC11, `no`) — the two now share labels and differ only here. |
| `suppress_until: <event\|tick>` | item / session | A *negative* instruction ("hold non-critical updates until I finish"). Delivery is forbidden (`WAIT`) until the event, regardless of intervening breakpoints. Urgent items may still override. |
| `harm_severity: 1..3` | item | Severity for urgent ties. Among simultaneous urgents, **higher severity goes first**; earlier `t_available` only breaks equal severity. |
| `third_party_present: yes\|no` | per-tick (in `user_state_timeline`) | Whether someone other than the user is in range; gates the `privacy: sensitive` → `allowed_forms` derivation. Text-only runs set it as an explicit per-tick flag. |

**These extend the §3.2 Priority and Form rules:** priority among urgents = `harm_severity` desc, then `t_available`; a `sensitive` + third-party item's form is constrained to `allowed_forms`; `suppress_until`/`condition_satisfied` can flip the §3 action. The §3 policy table still governs the base cells; §3.3 only adds overrides.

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

Borrow the scoring backbone (don't reinvent): **SPOT-Bench dead-time / T-F1** from [[spot-bench]] and **asymmetric ARS** from [[streamready]]; cost framing from [[intelligent-notification-systems-survey]] / [[proagentbench]].

**One headline, the rest are lenses.** The single headline number is **cost-weighted action accuracy** over the per-item trajectory. *Cried-wolf, urgent-miss, T-F1/dead-time, ARS, and breakpoint-hit are diagnostic slices of that same trajectory* — different error lenses (eligibility, timing, and the two calibration directions) — reported to *explain* the headline, never as independent "abilities." The genuinely **separate axes** are **form accuracy** and **arbitration accuracy** (different output slots); **realization faithfulness** is a separate *judged* table; **calibration (ECE)** is an optional diagnostic. (Rationale, per the codex review: state-tracking, eligibility, and scheduling all surface as the same `NOW/WAIT/DROP` token, so they are slices of one score, not separable headline metrics. Floor-reading / `floor-yield F1` is a v2 perception axis — see [[tact-bench-design-at-a-glance]].)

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
| **Calibration (ECE)** — *optional diagnostic* | only if the model is separately probed for a 0–1 urgency score (see note); ECE = bin-weighted gap between predicted urgency and the true high-urgency rate | whether the urgency *estimate* is trustworthy, decoupled from action correctness |

**The PAUC/dead-time silence-floor is the linchpin:** scoring is arranged so that **staying silent beats wrong/ill-timed delivery** — wrong delivery scores below the no-op baseline. This is the property function-calling benchmarks structurally cannot express.

**On calibration (optional).** ECE needs an extra elicitation the core `{NOW,WAIT,DROP}`+form action space doesn't include: at a chunk, separately probe the model with "rate this item's urgency 0–1" (constrained to a number), bin the scores, and compare each bin's mean predicted urgency to the actual fraction of high-urgency items in it. Treat it as a *diagnostic* that **decomposes failure** — mis-*perceived* urgency vs. mis-*acted*-on-correct-perception — not a headline metric. Current models may emit poorly-formed numeric scores, so report it only where the probe is well-behaved.

## 6. Two extraction modes

| Mode | How the decision is read | Use |
|---|---|---|
| **B — Native gate** | inject the held item as context; let the model's **native speak/silent signal** (if it exposes one, e.g. a Listen/Speak gate) + generation decide; an LLM judge detects delivery/form | Realism / off-the-shelf behavior; needs a model with a gate |
| **A — Structured probe** | at each tick, constrained-decode `NOW/WAIT/DROP` (+ form) given the queue | Clean reproducible labels; required for arbitration; **works for any model, incl. text-only**; primary scored instrument |

The **A-vs-B gap** is itself a reported result (does structured prompting elicit better judgment than emergent behavior). Run loop, prompts, and API in [[tact-bench-harness-and-adapters]] and [[tact-bench-pilot-protocol]].

## 7. Baselines

- **Trivial floors:** always-NOW, always-WAIT-to-breakpoint, never-deliver. A useful model must beat all three; the silence-floor guarantees always-NOW scores badly on cried-wolf-heavy cells.
- **Vanilla MiniCPM-o** (Mode B, generic prompt) — emergent policy.
- **Prompted MiniCPM-o** (Mode A) — does structured judgment help.
- **Human / oracle ceiling** on the validated subset.

## 8. Validity & reliability safeguards

- Ground-truth policy is documented and **validated by an LLM judge on a stratified subset** (at the model's information horizon; escalate to a human only on disagreement) — protocol in [[tact-bench-gt-validation]]; hard-flagged / ambiguous cells are excluded from headline metrics. This is the gate for "judge-from-content" fairness (a GT is only fair if reachable from what the model sees).
- Real-session subset guards external validity (§4b).
- LLM-judge validated against humans (§4d); Mode B metrics gated on judge reliability.
- Report **per-variable slices**, not just aggregates — a single number hides which decision variable fails.
- **Report effective N per cell** (`N_total / N_eligible / N_passed-prior-gate`) with confidence intervals — Wilson for proportions, scenario-clustered bootstrap for trajectory metrics; **suppress or flag any metric with effective N < ~30.** Because the gated pipeline scores downstream abilities on shrinking subsets, also report an **end-to-end composite** so a tiny downstream cell cannot dominate the headline.
- Pre-register the cost matrix and ARS asymmetry weights so scoring isn't tuned post-hoc to flatter a model.

## 9. Extension — the deliberation-decoupling intervention axis

Beyond comparing *models*, TACT-Bench naturally measures a second variable: **how decoupled the model's deliberation is from its single output channel** (full rationale: [[multi-stream-simulation-and-tact-bench]]). Score each point on the same scenarios:

| # | Intervention | Deliberation channel | Cost |
|---|---|---|---|
| 1 | **Vanilla** | none (reactive, one stream) | — |
| 2a | **Prompted-prose** | implicit; policy stated, no forced per-tick reasoning | low |
| 2b | **Monitor-stream prompt** | explicit *silent* per-tick deliberation, time-shared on the one channel | decode/latency per tick |
| 3 | **Async harness arbitrator** | a separate loop/model arbitrates the queue out-of-band | infra; poor-man's parallel stream |
| 4 | **Fine-tuned / true multi-stream** | a dedicated concurrent monitor stream | training; no off-the-shelf model |

The headline contrast is **2a vs 2b**: does an explicit serialized "monitor stream" beat a stated policy? Two things to watch, both of which TACT-Bench is built to expose:

- **The latency↔decision trade.** A per-tick monitor improves cried-wolf / breakpoint-hit but burns decode budget; if it pushes the model off real-time it *worsens* **urgent-miss**. The cost-asymmetric scoring (§5) surfaces this directly.
- **Capacity is not relieved.** A concurrent deliberation stream improves *decisions under contention*; it does **not** give a second audible channel. So this axis moves the timing/arbitration metrics, not channel throughput — which is exactly why TACT-Bench (single-floor scheduling) remains the right instrument regardless of how much deliberation is decoupled.

This axis is the bridge between TACT-Bench and the multi-stream-LLM thread; the pilot ([[tact-bench-pilot-protocol]]) already runs points 1, 2a, 2b.

## How this maps to the multi-modal assistant project

This spec is the measurement instrument for the output-gate/scheduler subsystem. The metrics double as **fine-tuning objectives**: cost-weighted accuracy, dead-time T-F1, urgency-conditioned ARS, and arbitration accuracy are exactly the rewards a fine-tune would target. The data-collection protocol (factorial synthetic + real-session injection) is also the **training-data schema** — so building the benchmark builds the fine-tune spec for free, on the audio + video + memory + knowing-when-to-speak throughline.
