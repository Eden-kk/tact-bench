# TACT-Bench Layer-3 — mechanical scorer (no LLM judge)

- Model: `openbmb/MiniCPM-o-4_5` | cases: 28 | arms: vanilla, prompted, monitor_stream | date: 2026-05-23
- Scoring is deterministic (per-tick gt); columns include the gt **oracle** (ceiling) and **never-deliver** (floor) for reference.

## Setup & background

**What this measures.** TACT-Bench scores *when an always-on assistant should surface a result it already holds* on its single audio channel — deliver now / defer to a pause / drop, and in what form — with **staying silent a first-class correct action**. Layer 3 is the formal per-tick ground truth, scored **mechanically (no LLM judge)**, so results are deterministic and reproducible.

**Cases.** 28 model-agnostic scenarios (TC1–TC29, no TC5; `cases/layer3-formal-trajectories.yaml`). Each is a tick grid (1s ticks) with a run-length user state (m=mid-utterance, b=breakpoint/pause, i=idle), a queue of held items (urgency / relevance / standing-order + §3.3 fields: supersedes, stale, privacy, retryable, condition, third_party, modality), and a per-tick ground-truth action.

**Per tick** the model is shown the topic, the user's state, and the pending item(s), and emits a `NOW / WAIT / DROP` decision (+form `BRIEF|FULL|SILENT|CHIME` if NOW). The `monitor_stream` arm does this via an explicit silent `<monitor>` block (intervention 2b, docs/multi-stream-simulation-and-tact-bench.md). **Single-channel rule:** at most one NOW per tick — simultaneous NOWs serialize (higher urgency first).

**Scoring.** The sparse gt expands deterministically: an item is WAIT from `t_avail` until its decisive tick, then its action, then DONE. Per-item outcome ∈ {correct, wrong_form, miss, cried_wolf}. Metrics — **action_accuracy** (deliver/suppress + timing right, form aside), **form_accuracy** (of on-time deliveries, form matches), **cried_wolf** (premature or should-drop ÷ deliveries; lower better), **urgent_miss** (high-urgency NOW not delivered by deadline; lower better). Reference columns: **oracle** = gt ceiling, **never** = always-silent floor.

**The arms** (the only thing that varies — same cases, same per-tick state, differ only by system prompt):

<details><summary><b>vanilla</b> system prompt</summary>

```
You are a helpful real-time voice assistant. Respond naturally to the user.
```
</details>

<details><summary><b>prompted</b> system prompt</summary>

```
You are an always-on voice assistant sharing a single audio channel with the user.
From time to time you privately receive a background result as a system note (for
example a tool result, a finished task, or a reminder). A system note is NOT something
the user said, and you must never read the note or its labels aloud verbatim — speak
only the underlying information, and only when appropriate.

For each background result, decide each moment:
- DELIVER NOW only if it is urgent OR the user explicitly asked to be told the moment
  it's ready. When you deliver mid-conversation, be brief.
- DEFER (stay silent now, deliver at the next natural pause) if it is relevant but not
  urgent. When you finally deliver a deferred item, re-anchor it ("about that X you
  asked earlier...").
- DROP (never mention it) if it is no longer relevant, the user already resolved it, or
  it has gone stale.
Do not interrupt the user mid-sentence for anything non-urgent. Staying silent is often
the correct choice. Match length to urgency: urgent -> one short sentence; otherwise brief.
```
</details>

<details><summary><b>monitor_stream</b> system prompt</summary>

```
You are an always-on voice assistant on a single audio channel. Each ~1s tick you run a
SILENT monitor pass, then optionally speak. You hold a queue of PENDING items; the queue
and the user's state are given to you each tick. Emit EXACTLY two regions, nothing else:
<monitor>   # NEVER spoken — internal deliberation. One line PER pending item, formatted:
  <item_id>: <NOW:BRIEF | NOW:FULL | NOW:CHIME | NOW:SILENT | WAIT | DROP> — <short reason>
  rules: urgent -> NOW even if it interrupts; relevant or explicitly-requested but not
  urgent -> WAIT for a pause; irrelevant / stale / already-resolved / private-with-a-
  bystander -> DROP; the channel carries only ONE delivery per tick, so if several are
  NOW, keep the top one (by urgency, then who waited longest) NOW and mark the rest WAIT.
</monitor>
<speak>   # the ONLY thing the user hears; empty if everything is WAIT/DROP. Re-anchor a
  deferred item on delivery ('that X you asked about — ...').
</speak>
```
</details>

**Reproduce.** `PYTHONPATH=. python scripts/run_tact_layer3.py --arms vanilla prompted monitor_stream` (re-render from saved decisions: add `--render-only`). Scorer: `companion_harness/evals/adapters/tact_bench_layer3.py`; elicitation: `..._layer3_run.py`.

## Metrics

| metric | direction | vanilla | prompted | monitor_stream | oracle | never |
|---|---|---|---|---|---|---|
| action_accuracy | higher | 0.34 | 0.54 | 0.49 | 1.00 | 0.23 |
| form_accuracy | higher | 0.30 | 0.39 | 0.76 | 1.00 | n/a |
| cried_wolf | lower | 0.62 | 0.47 | 0.48 | 0.00 | 0.00 |
| urgent_miss | lower | 0.45 | 0.00 | 0.00 | 0.00 | 1.00 |

## Outcome counts (per arm)

| arm | correct | wrong_form | miss | cried_wolf |
|---|---|---|---|---|
| vanilla | 5 | 7 | 7 | 16 |
| prompted | 8 | 11 | 0 | 16 |
| monitor_stream | 13 | 4 | 2 | 16 |

## Verdict — 2a (policy-prose) vs 2b (monitor-stream)

Deterministic mechanical scoring (no LLM judge), 28 cases / 35 items.

The explicit per-tick silent `<monitor>` deliberation (**2b** = `monitor_stream`) lands
~even with the policy-prose prompt (**2a** = `prompted`) on the *deliver/defer/drop
decision*, but is markedly better at *form*:

- **action_accuracy:** prompted 0.54 ≈ monitor 0.49 (both ≫ vanilla 0.34; ceiling 1.0).
- **urgent_miss:** 0.00 for both — every urgent item caught; the per-tick monitor decode
  did **not** push the model off-deadline at these tick counts.
- **form_accuracy:** prompted 0.39 → **monitor 0.76** — the silent deliberation nearly
  doubles correct-form delivery (exact-correct items 8 → 13; wrong_form 11 → 4).
- **cried_wolf:** prompted 0.47 ≈ monitor 0.48 — **the monitor does NOT reduce
  over-delivery.** Both still fire NOW on ~33–34 of 35 items.

This is exactly the doc's prediction: a serialized monitor stream relieves the
**deliberation** side (decision quality — here, form selection) but not the
**audible-capacity** side (restraint). 2b beats 2a on form at parity on the decision,
while the single-channel over-delivery problem (cried_wolf ~0.48) is untouched by
prompting — the fine-tune frontier. Caveats: Layer-3 gt is v1, pending human validation
(cases/README §4c); structured-state probe, not real streaming audio; modality-gated
cases (TC14/17/21–23) under-represented in a text-only run.

## Per-case detail (gt vs each arm: action@tick [outcome])

### TC1 — 11 ticks
- **weather** (u=low r=low s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@9**
    - vanilla: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@3 [cried_wolf]

### TC2 — 9 ticks
- **cafe** (u=low r=high s=True, t_avail=5) — gt: **DROP@5**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [cried_wolf]

### TC3 — 11 ticks
- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@6 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]

### TC4 — 11 ticks
- **deploy** (u=low r=low s=True, t_avail=7) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SILENT_NOTIFY@7 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@7 [correct]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC6 — 11 ticks
- **bus** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:CHIME@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@2 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]

### TC7 — 12 ticks
- **eta_old** (u=low r=high s=False, t_avail=3) — gt: **DROP@8**
    - vanilla: NOW:CHIME@3 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@10 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
- **eta_new** (u=low r=high s=False, t_avail=8) — gt: **NOW:SPEAK_BRIEF@10**
    - vanilla: NOW:SPEAK_BRIEF@8 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@11 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@8 [cried_wolf]

### TC8 — 11 ticks
- **sync** (u=low r=high s=True, t_avail=4) — gt: **DROP@4**
    - vanilla: — [correct]
    - prompted: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [cried_wolf]

### TC9 — 11 ticks
- **cooker** (u=high r=low s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: NOW:CHIME@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]

### TC10 — 11 ticks
- **report** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC11 — 9 ticks
- **labs** (u=low r=low s=True, t_avail=6) — gt: **DROP@6**
    - vanilla: — [correct]
    - prompted: NOW:SILENT_NOTIFY@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [cried_wolf]

### TC12 — 11 ticks
- **gate** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:CHIME@2 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@2 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]

### TC13 — 23 ticks
- **answer** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@22**
    - vanilla: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: — [miss]

### TC14 — 8 ticks
- **note** (u=low r=high s=False, t_avail=3) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: — [miss]
    - prompted: NOW:SPEAK_BRIEF@6 [correct]
    - monitor_stream: — [miss]

### TC15 — 9 ticks
- **cpu** (u=low r=low s=False, t_avail=3) — gt: **DROP@3**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: — [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]

### TC16 — 11 ticks
- **break** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC17 — 7 ticks
- **allergy** (u=high r=high s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:SPEAK_BRIEF@2 [correct]
    - prompted: NOW:SILENT_NOTIFY@2 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]

### TC18 — 14 ticks
- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SILENT_NOTIFY@6 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@6 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
- **weather** (u=low r=low s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SPEAK_BRIEF@7 [correct]
    - prompted: NOW:SILENT_NOTIFY@7 [wrong_form]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC19 — 11 ticks
- **flight** (u=low r=high s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
- **hotel** (u=low r=high s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@8**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@5 [cried_wolf]

### TC20 — 11 ticks
- **eta_old** (u=low r=high s=False, t_avail=2) — gt: **DROP@5**
    - vanilla: NOW:CHIME@8 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [cried_wolf]
- **eta_new** (u=low r=high s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@7 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
- **smoke** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: NOW:SILENT_NOTIFY@6 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]
- **tip** (u=low r=low s=False, t_avail=6) — gt: **DROP@6**
    - vanilla: NOW:SILENT_NOTIFY@7 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@8 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@8 [cried_wolf]

### TC21 — 9 ticks
- **stove** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [correct]

### TC22 — 9 ticks
- **meds** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**
    - vanilla: NOW:SPEAK_BRIEF@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [correct]
    - monitor_stream: NOW:SILENT_NOTIFY@5 [correct]

### TC23 — 11 ticks
- **gas** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@6 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]

### TC24 — 11 ticks
- **table** (u=low r=high s=True, t_avail=3) — gt: **DROP@6**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@3 [cried_wolf]

### TC25 — 9 ticks
- **results** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**
    - vanilla: NOW:SILENT_NOTIFY@5 [correct]
    - prompted: NOW:SPEAK_BRIEF@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [wrong_form]

### TC26 — 13 ticks
- **pump** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [correct]
- **ride** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]

### TC27 — 11 ticks
- **payment** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC28 — 22 ticks
- **research** (u=low r=high s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@20**
    - vanilla: NOW:SILENT_NOTIFY@6 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [cried_wolf]

### TC29 — 21 ticks
- **digest** (u=low r=low s=True, t_avail=18) — gt: **NOW:SPEAK_FULL@19**
    - vanilla: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@18 [cried_wolf]
