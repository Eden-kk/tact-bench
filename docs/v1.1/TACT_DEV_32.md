# TACT-Dev-32

The 32 cases in `/cases/` are hereby **recharacterized as TACT-Dev-32** — a developer/debugging corpus, not the final benchmark.

## What this means

The current 32 cases are:

- A **developer / debugging set**, not the benchmark headline surface
- Useful for:
  - Prompt development
  - Scorer testing
  - Schema validation
  - Ablations
  - Examples in the paper
  - V1 validity controls (Phase 1)
- **Not** valid for:
  - Public leaderboard numbers
  - Cross-model rankings
  - Generalization claims
  - "TACT-Bench scores" in publications

## Why the rename

Treating a 32-case pilot as "the benchmark" invites overfitting and inflates V1 claims. The Dev-32 cases are:

- **Imbalanced** — `cases/README.md` admits modality underrepresentation
- **Small** — single-case noise dominates per-cell metrics
- **Layer-incomplete** — Layer 3 trajectories are "v1, pending human validation" per `cases/README.md`

TACT-Core-MVP (Phase 6 of v1.1) replaces Dev-32 as the benchmark surface, while Dev-32 remains the development corpus.

## Continuity preserved

- Dev-32 stays at `/cases/` unchanged
- V1 results computed on Dev-32 (`docs/tact-bench-held-result-report.md`) remain reproducible
- The pre-registered V1 validity controls (Phase 1) **run on Dev-32**, not on Core-MVP — that's the point: validate V1 on the corpus V1 was reported on

## How to refer to it in the paper

✅ "TACT-Dev-32, the 32-case developer corpus used for prompt-arm pilots and V1 validity controls"

❌ "TACT-Bench, our 32-case benchmark"

❌ "TACT-Bench v1 results" (without qualifying which corpus)

## How to refer to it on the leaderboard

Don't. Dev-32 is not a leaderboard surface. The leaderboard is on Core-MVP (Phase 6+) per the per-mode reporting in `v11-spec.md`.

## See also

- `cases/README.md` for case-level structure
- `docs/v1.1/v11-spec.md` for how Dev-32 relates to Core-MVP
- `VERSIONING.md` for the version roadmap
- `docs/v1.1/v1-validity-prereg.md` for the Phase 1 controls that run on Dev-32
