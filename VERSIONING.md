# TACT-Bench Versioning

## Roadmap

| Version | Status | Contents |
|---|---|---|
| **v1.0** | Frozen (continuity reference) | TACT-Dev-32: 32-case pilot with Mode A/B results, current `cases/` |
| **v1.1** | Active development | Pre-registered validity controls, canonical schema, auditable scorer, Core-MVP (~120–180 cases), rule-based Mode C, per-mode reporting |
| **v1.2** | Planned | Learned scheduler/gate trained on separate 500–1000 trajectory corpus with no scenario overlap; method paper |
| **v2.0** | Deferred | Real-session injection, multilingual, video-native, personalization |

## Versioning principles

1. **Continuity:** v1.0 results (CWS-v1, current 32 cases) remain reproducible; v1.1 adds CWS-v1.1 as a sensitivity view, **not** a replacement.
2. **Scope discipline:** New ideas land in the appropriate version, not the closest one. Learned gates do **not** belong in v1.1.
3. **Pre-registration:** Major narrative claims require a pre-registered hypothesis document committed before model runs.
4. **No retroactive expansion:** Once a version ships, its scope is frozen. Followups go into the next version.

## Why this file exists

The benchmark spent four iteration rounds (2026-05-27) narrowing from a proposed 500-case general benchmark to a 120–180 case validated MVP. This file locks the staging so future "good ideas" don't reopen v1.1 scope.

Receipts on the iteration: `docs/v1.1/design-iteration-summary.md`.

## Amendments

Adding scope to a version requires:

1. A `VERSIONING.md` edit explaining what's being added and why
2. A commit dated before any work on the new scope begins
3. Optional: a `docs/v*.amendments.md` entry describing the rationale

Removing scope (deferral) also requires a commit, but is less ceremonial — staying small is the default.
