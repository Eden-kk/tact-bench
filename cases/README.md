# TACT-Bench cases — three layers

The 32 cases (TC1–TC32) at increasing formality, **ability-tiered** (eligibility → state → scheduling → form/channel → arbitration) with each **contrast pair adjacent** (TC2↔TC3, TC4↔TC5, TC10↔TC11, TC20↔TC21, TC23↔TC24, TC26↔TC27). Pick the layer for your purpose:

| File | Layer | For | Ground truth |
|---|---|---|---|
| `layer1-prose.md` | 1 — prose | humans reading/reviewing | a sentence |
| `layer2-semistructured.yaml` | 2 — semi-structured | inspection, authoring, LLM-judged runs | structured fields + full spoken dialogue + **prose** `ground_truth` |
| `layer3-formal-trajectories.yaml` | 3 — formal | **mechanical scoring** (no human/LLM judge) | per-tick `user_state` + `gt` trajectory |

Layer 3 is the only one a scoring script can grade automatically: each case has a tick grid (`user_state` run-length), the queued `items` with labels + §3.3 fields, and a `gt` map of decisive ticks → action, expanded by the rule documented at the top of that file (WAIT from `t_avail` until the listed tick; then the action; then DONE). Policy: design `§3` + `§3.2` + `§3.3`.

**Two run modes (rev 2026-05-24).** Every case runs in two versions of the same trajectory: **Mode A** (text transcript + constrained `NOW/WAIT/DROP` probe; MiniCPM-o + GPT-Realtime-2) and **Mode B** (audio + native speak/silent gate; MiniCPM-o + Moshi). **Total de-tag:** `user_state` (the floor), `third_party`, and the urgency/relevance/§3.3 labels are all *scoring-only in both modes* — the model infers them from the raw signal (a clean transcript in A, audio in B), so v1 has **no floor-given condition**. The floor annotations in the `user_script` / `user_state` fields are scoring keys, not model input. Scoring is mechanical (probe tokens + gate trace + delivery markers); the LLM judge is only an *auditor*. See [`../docs/tact-bench-harness-and-adapters.md`](../docs/tact-bench-harness-and-adapters.md) §0.

Status: Layer 3 trajectories are **v1, pending human validation** (design §4c) — especially the off-prior (TC2, TC6, TC7), conditional/negative/privacy cases (TC20, TC22, TC23, TC26), and any `modality_gated` case (text-only scores under-represent TC15, TC23, TC28, TC29).

Relationship to `../experiments/vanilla-vs-prompted/scenarios.yaml`: that file holds the **full 32-case suite** in full-dialogue runnable form (real user turns + `[context]` cues); these `cases/` files are the same cases in compact layered form. The vanilla-vs-prompted **pilot runs a core subset** (a representative case per tier — see the pilot protocol); the rest are present for the full run. When the scorer is built, Layer 3 here is the source of truth.
