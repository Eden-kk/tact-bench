# TACT-Bench v1.1 Scope

## In scope

### Tests

- Pre-registered Mode A scale-control: MiniCPM-o vs Qwen3-8B-text on TACT-Dev-32
- Pre-registered Mode B feasibility: gpt-realtime-2 in three sub-conditions (B-VAD / B-Manual / B-Native-null-attempt)
- Mode A judgment probe (gating screen, not ranked)
- Mode B native delivery (per-subcondition leaderboard)
- Mode C rule-based scheduler gates
- Mode D oracle-floor diagnostic

### Cases

- **TACT-Dev-32** (existing 32 cases, recharacterized as developer/debugging corpus — see `docs/v1.1/TACT_DEV_32.md`)
- **TACT-Core-MVP** (~120–180 cases, ~60 pre-registered meaningful cells × 2–3 cases each)
- **TACT-Tripwire-50/80** (adversarial private set, reported in model cards, **not** as leaderboard)

### Infrastructure

- Canonical scenario schema with `tact compile` regenerating all layers from a single source
- Schema validation rules
- Coverage dashboard
- Scorer with metric slices, bootstrap CIs, perturbation tests
- Delivery-detector audit (100 gold examples, 60% adversarial)
- Per-model coverage reporting (mandatory in every model card)

### Metrics

- **CWS-v1** (continuity with v1.0)
- **CWS-v1.1** sensitivity view
- Urgent recall, DROP false-alarm, WAIT-to-breakpoint accuracy
- Stale/supersession accuracy, form accuracy, arbitration accuracy
- Item-attribution accuracy
- Latency median / p90 per urgency class
- Cried-wolf per case, spoke-rate, overlap seconds
- Coverage percent (required next to every headline score)
- Bootstrap 95% CIs on everything

## Out of scope

### Deferred to v1.2

- Learned scheduler / gate (requires separate 500–1000 trajectory training corpus with no scenario overlap)
- 300+ case Core-Extended
- Multi-model leaderboard with 6+ lanes

### Deferred to v2.0

- Real-session injection (requires consent / redaction / storage process)
- Multilingual cases
- Video-native cases
- Personalization (user-specific interruption preferences)
- Adaptive / multi-turn consequence scoring

### Permanently out

- ASR / VAD evaluation as primary target
- Generic turn-taking (covered by Full-Duplex-Bench)
- Generic tool-use correctness
- Long-form factuality

## Out-of-scope rule

If a proposed addition is not in this file, it does not belong in v1.1. Amendments require a `VERSIONING.md` edit committed before work begins.
