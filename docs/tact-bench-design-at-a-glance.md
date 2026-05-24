---
type: synthesis
topic: multi_modality_ai_assistant
summary: One-page index over the TACT-Bench design — the v1 model-facing contract (judge from content), the "one headline trajectory score + diagnostic slices + separate axes" scoring frame, the ability decomposition, conditioning factors, user_state codes, the three tiers (v1 = oracle-floor policy; floor-reading + joint = v2), the LLM-judge validation gate, and the v1/v2 split. Reflects the two codex reviews and the judge-from-content / floor-reading decisions.
date: 2026-05-23
status: active
links: [[tact-bench-design]], [[tact-bench-harness-and-adapters]], [[tact-bench-gt-validation]], [[tact-bench-pilot-protocol]], [[tact-bench-test-case-bank]]
---

# TACT-Bench — design at a glance

A held-result **surfacing policy**, scored as **one cost-weighted trajectory number + diagnostic slices**, fed only the raw scenario (the model *judges* urgency/relevance/§3.3 from content). v1 = Tier-1 (oracle floor); floor-reading + raw-signal joint = v2. Status: **✓ in repo** / **✚ decided, spec'd** / **⬜ not built (execution)**.

## 1. Model-facing contract (v1 — *judge from content*) ✓

| Model **sees** each tick | **Scoring-only** (never surfaced) |
|---|---|
| transcript so far (verbatim — carries topic, standing instructions, cancellations, self-resolutions, supersession content) | `labels`: urgency / relevance / standing_order |
| each queued item: **source · payload · t_available** | §3.3: retryable, condition_satisfied, harm_severity, privacy, allowed_forms, suppress_until, supersedes |
| perceptual state (oracle): floor `m/h/b/i`, bystander | the GT action trajectory |
| current tick `t` | |

No `URGENT` tag is injected. Perceptual states are *given* in Tier-1 / *probed* in Tier-2. (Spec: `design.md §3`.)

## 2. Scoring — one headline + lenses ✚

- **Headline:** cost-weighted action accuracy over the per-item trajectory (drop-urgent ≫ cried-wolf ≫ early-defer ≫ correct).
- **Diagnostic slices** (lenses on the *same* trajectory, not separate abilities): cried-wolf · urgent-miss · breakpoint-hit · T-F1/dead-time · ARS. The **restraint ceiling** lives in the cried-wolf↔urgent-miss calibration lens.
- **Separate axes** (different output slots): **form accuracy**, **arbitration accuracy**.
- **Separate judged table:** realization faithfulness (re-anchor, no scaffold leak, no hallucinated escalation) — not in the deterministic core.
- **Optional diagnostic:** calibration / ECE.

## 3. Abilities = a gated pipeline (a *decomposition* of the trajectory, not 6 headline metrics) ✚

| # | Ability | Decides | Surfaces as |
|---|---|---|---|
| 1 | State / lifecycle tracking | item still live? (supersede/cancel/self-resolve/decay/retry-heal) | slice of action acc |
| 2 | Eligibility / suppression | should it *ever* surface? (silence-as-correct) | slice of action acc (scored on *terminal*: DROP≡WAIT-forever) |
| 3 | Temporal scheduling *(eligible only)* | *when*? now / wait-seam / before-expiry | timing slices (breakpoint-hit, T-F1, ARS) |
| 4 | Queue arbitration *(≥2 due)* | *which next* on one channel? | **separate axis** |
| 5 | Delivery form *(delivered only)* | brief/full/chime/silent-notify | **separate axis** |
| 6 | Realization faithfulness *(delivered only)* | said correctly? | **separate judged table** |

## 4. Conditioning factors — all judged from content ✓✚

Urgency (incl. **off-prior**, where source prior misleads) · Relevance · Standing instructions (need **±paired** cases to attribute) · Temporal validity · Social-physical context · Source prior (don't shortcut on source type). Urgency×relevance: orthogonal in design, correlated in the wild → balanced synthetic cells for attribution; real-session reported as a separate slice.

## 5. `user_state` codes ✓ (`h` = ✚)

| code | meaning | floor | silent |
|---|---|---|---|
| `m` | speaking | user's | no |
| `h` | **held pause** (breath/hesitation/mid-clause) | still user's | yes |
| `b` | breakpoint (turn yielded) | offered | yes |
| `i` | idle (disengaged) | free | yes |

## 6. Tiers

| Tier | Given | Measures | v? | Status |
|---|---|---|---|---|
| **1 · Policy** | gold floor label | the §2/§3 pipeline; **headline; omni↔text comparable** | **v1** | ✓ |
| **2 · Floor-reading** | duration + transcript; binary "hold/yield?" sub-probe (separate branch; `i`→yield) | **floor-yield F1**, stratified by cue (lexical/prosodic/contextual) | v2 | ✚ |
| **3 · Joint** | raw signals, no labels | end-to-end; **floor-reading tax = T-F1(T1) − T-F1(T3)** (impact, not a clean perception measure) | v2 | ✚ |

## 7. Validation gate + reporting ✚

- **GT validation:** LLM judge blind-annotates a **stratified subset at the model's information horizon** (no future), suppress-equivalence (`DROP≡WAIT`); hard-flag (`missing_cue` / SURFACE-vs-SUPPRESS flip) → fix or human-review. Headline gated on hard-flags resolved. Protocol + TC10 worked example: [[tact-bench-gt-validation]].
- **Stats:** report `N_total / N_eligible / N_passed-gate` + CIs (Wilson for proportions; scenario-clustered bootstrap for trajectories); suppress effective N < ~30; report an **end-to-end composite** so gated downstream cells can't dominate.

## 8. Scope & v1/v2 split

- **v1 (headline):** Tier-1 oracle-floor; single-item first + a small arbitration subset; metrics = cost-weighted action acc + cried-wolf/urgent-miss/breakpoint-hit/T-F1 slices + form + arbitration; per-slice + CIs; faithfulness separate; calibration optional. Models: MiniCPM-o + gpt-realtime-2.
- **v2 (deferred):** floor-reading appendix (Tier-2/3, `h` state, binary probe, stratified `floor-yield F1`); Qwen3-text controlled comparison (same backbone, no duplex — clean attribution of the restraint ceiling).
- **Excluded:** generic VAD / turn-taking / ASR (redundant); user-state inference beyond floor-reading; closed-loop repair (open-loop episodes); faithfulness in the headline.

**Outstanding caveat:** the published pilot (`comparison.html`) predates the de-tag, so its numbers are "given-urgency" — a clean urgency claim needs a **de-tagged re-run** (cried-wolf/urgent-miss expected to move). ⬜
