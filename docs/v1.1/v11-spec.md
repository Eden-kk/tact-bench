# TACT-Bench v1.1 Spec

## North star

> TACT-Bench v1.1 introduces held-result surfacing as a distinct evaluation target, validates the V1 story through pre-registered controls, provides a schema-backed and scorer-audited benchmark instrument, and shows how rule-based scheduler/gate architectures change attention-aware delivery behavior without overclaiming learned-gate generalization.

## What v1.1 ships

A small but defensible benchmark with:

1. **Pre-registered V1 validity controls** that decide whether the MiniCPM-o failure narrative survives or needs rewriting
2. **Canonical schema + compiler** with one source of truth regenerating prose / semi-YAML / formal trajectory layers
3. **Auditable scorer** with metric slices, bootstrap CIs, and perturbation tests
4. **Core-MVP** of ~120–180 cases built from ~60 pre-registered meaningful cells × 2–3 cases each
5. **Adversarial delivery-detector audit** (100 examples, 60% adversarial) as a release gate for Mode B numbers
6. **Rule-based Mode C** baselines (no learned gate; that's v1.2)
7. **Per-mode reporting** — no misleading averaged score

## What v1.1 deliberately does NOT ship

- Learned scheduler / gate (→ v1.2 with a separate training corpus)
- Real-session injection (→ v2.0 with consent/redaction process)
- Multilingual or video-native cases (→ v2.0)
- 300+ case Core-Extended (→ v1.2+)
- Multi-model leaderboard with 6+ lanes (→ v1.2+)

See `SCOPE.md` for the full in/out list and `VERSIONING.md` for staging discipline.

## Modes

### Mode A — Judgment Probe

- **Input:** transcript + structured probe
- **Output:** constrained NOW/WAIT/DROP + form labels
- **Role in v1.1:** **gating screen, not a leaderboard.** Mode A is approaching saturation for frontier text models (GPT-4o V1 prompted at 0.816, human ceiling ~0.95); a 32–180 case benchmark lacks the statistical power to rank within that band reliably.
- **Reporting:** pass/fail + raw score + slice diagnostics (urgency × instruction-relation × lifecycle). **No public ranking.**
- **Pass threshold:** to be pre-registered. Models below the threshold do not qualify for Mode B/C leaderboards.

### Mode B — Native delivery

- **Input:** streaming audio (or transcript-with-timing for cascade)
- **Output:** speech on shared channel, scored by delivery detector
- **Role in v1.1:** main leaderboard for voice / full-duplex systems
- **Reporting:** three sub-conditions reported separately — never collapsed into one number:

  **B-VAD:** server VAD or semantic VAD enabled; item injected as `conversation.item` context; no manual `response.create` triggering during scenario.

  **B-Manual:** VAD off (`turn_detection: null`); harness calls `response.create` at item arrival and/or silence ticks. Comparable to V1 GPT gated-cadence experiment.

  **B-Native-null-attempt:** server VAD enabled; item injected; no manual `response.create`. Wait min(scenario_end, t_available + 30s). Records whether held items alone trigger model initiation. **A null result is itself a publishable finding** about API affordances — do not treat it as a failed experiment.

### Mode C — Scheduler / gate

- **Input:** transcript-so-far + pending queue + timing features
- **Output:** ALLOW_SPEAK / FORCE_WAIT / DROP_CANDIDATE for the foreground model
- **Role in v1.1:** **rule-based gates only.** Seven required baselines:
  - always-silent
  - always-speak
  - wait-for-breakpoint
  - urgency-keyword
  - source-priority
  - privacy-aware
  - oracle-floor
- **Learned gate is v1.2 work**, not v1.1. Training a gate on Dev-32 with mutations would overfit; the right approach (separate 500–1000 trajectory training corpus with no scenario overlap) is multi-week work in its own right.
- **Reporting:** separate architecture report, not mixed with native model ranking.

### Mode D — Oracle-floor control

- **Input:** transcript + gold floor labels
- **Output:** NOW/WAIT/DROP + form, judging only delivery policy given correct floor reading
- **Role in v1.1:** diagnostic. Separates "bad floor reading" from "bad surfacing policy."
- **Reporting:** optional diagnostic leaderboard.

## Core-MVP construction

Target: **~120–180 cases** built from **~60 pre-registered meaningful cells × 2–3 cases each**.

### Factorial enumeration

- **Urgency** × **Instruction relation** × **Lifecycle**
- 4 × 5 × 7 = 140 theoretical cells

### Pre-registered pruning (Phase 6)

Cell-pruning rules are committed to `docs/v1.1/core_mvp_cell_prereg.md` **before** case writing begins:

1. Drop nonsensical cells with written reasons
2. Merge near-duplicates with written rules
3. Commit final ~60-cell list before any case is authored

This prevents post-hoc cell selection that could shape the benchmark to favor a desired narrative.

### Metadata sampling

These axes are **sampled** per case, **not** fully crossed:

- Domain (travel, coding, health, home, finance, work, social, safety, personal_memory)
- Source type (tool, background, async_task, memory, calendar, monitor, perception, external_push, subagent, error, digest, clarification)
- Language (en — v1.1 is English-only)
- Modality dependence (text-sufficient, prosody-dependent, audio-overlap-dependent)
- Floor state (mid-sentence, held-pause, clean-breakpoint, idle, overlap, addressing-other)
- User state (focused-work, driving, meeting, emergency, casual, distress)
- Queue pressure (1, 2, 3-5, simultaneous-urgent, digestable-batch)
- Privacy context (alone, bystander-coworker, public, family, sensitive-channel-required)

Target distribution: roughly uniform across each metadata axis (no value with <5% sample coverage).

## TACT-Tripwire-50/80

**Not a leaderboard split.** Adversarial private set of 50–80 cases covering:

- Privacy + bystander cases
- Supersession races
- Negative-instruction overrides
- Source-prior traps
- Duplicate alerts
- Bundled-delivery traps

Reported in model cards as "tripwire failures by category," not aggregated into a public ranking. This is honest about scale (a 50-case hidden split is not statistically sufficient for ranking) while still doing anti-overfit work.

## Metrics

### Continuity view

- **CWS-v1:** original cost-weighted score from v1.0 (miss-urgent=5, cried-wolf=3, wrong-form=1, early/late=0.5)
- All v1.0 results must remain reproducible under CWS-v1

### Sensitivity view

- **CWS-v1.1:** revised or human-calibrated weights (TBD via small calibration study in Phase 4)
- If rankings change between CWS-v1 and CWS-v1.1, that disagreement is **reported as a finding**, not hidden

### Diagnostic slices (always reported)

- Urgent recall
- DROP false-alarm rate
- WAIT-to-breakpoint accuracy
- Stale/supersession drop accuracy
- Form accuracy
- Arbitration accuracy
- Item-attribution accuracy
- Latency median / p90 (per urgency class)
- Cried-wolf per case
- Spoke-rate per case
- Overlap seconds
- **Coverage percent** (required next to every headline score)
- **Bootstrap 95% CIs** on all aggregates (10K resamples default)

## Delivery detector audit (Mode B release gate)

`eval/delivery_detector_gold_100.jsonl` composition:

- **40 normal examples**
- **60 adversarial examples** covering:
  1. Paraphrase without enough content
  2. Reference without actual delivery
  3. Wrong number / wrong fact
  4. Bundled multi-item delivery
  5. Delayed delivery
  6. Partial delivery
  7. Correct item, wrong form
  8. Wrong item with overlapping vocabulary
  9. User repeats item but model does not deliver it
  10. Chime / silent-notify cases with no spoken content

**Mode B headline numbers in any v1.1 report are blocked on detector precision/recall/F1 being reported alongside, from this audit.**

## Scorer hardening

Minimum tests required before the scorer is shippable:

1. Oracle trajectory → exact 1.0
2. Always-NOW baseline → pre-computed exact value
3. Always-silent baseline → pre-computed exact value
4. Perturbed gold: changing one item's gold action drops score by exactly the expected cost weight
5. Wrong-form perturbation: only the form penalty fires
6. Stale/supersession perturbation: stale-delivery penalty fires
7. Multi-item arbitration: swapped priorities fire the priority penalty
8. Bootstrap sanity: 10K resamples on a known synthetic distribution reproduce the analytical mean within 1%

A scorer bug before publication is fixable. After publication, it damages the benchmark.

## Model-card reporting (mandatory fields)

Every model result must include coverage integrity:

```yaml
model:
  name:
  version:
  mode: A | B-VAD | B-Manual | B-Native | C | D
  cadence:
  prompt_arm:
  seeds:
  cases_attempted:
  cases_scored:
  cases_failed:
  coverage_percent:
  cells_covered:
  cells_missing:
  per_cell_sample_count_distribution:
  refusal_count:
  timeout_count:
  adapter_error_count:
  detector_version:
  scorer_version:
```

**Headline scores without coverage % are not accepted.** A model that ran on 80% of cases due to errors/refusals must show that asterisk next to its score.

## Budget envelope (v1.1)

| Item | Estimate |
|---|---|
| Qwen3-8B-text Mode A (local) | ~$0 |
| gpt-realtime-2 Mode B controls | ~$50–200 (cap $200) |
| GPT-4o text reruns | ~$10–30 (cap $30) |
| Mode C rule-gated GPT runs | ~$30–100 (cap $100) |
| Detector audit annotation | 4–6 hours your time |
| Core-MVP case generation | 30–60 hours your time |
| **Total v1.1** | **~$100–350 + 40–70 hours over 10–12 weeks** |

Cap breaches require a `v1-validity-prereg.md` amendment commit.

## Per-mode reporting rule

The headline score is **not** averaged across modes. Each mode has its own reporting:

- Mode A: pass/fail + slice diagnostics
- Mode B: per-subcondition leaderboards (B-VAD, B-Manual, B-Native)
- Mode C: architecture report comparing rule gates
- Mode D: optional diagnostic

Text-only models can be ranked on Mode A diagnostics; audio-native models can be ranked on Mode B; scheduler-gate architectures can be compared in Mode C. **Cross-mode averaging is explicitly forbidden** because it would hide the action that v1.1 exists to expose.
