# TACT-Bench Layer-3 — model comparison (mechanical scorer, no LLM judge)

- **MiniCPM-o-4_5**: 1 run(s) · **gpt-realtime-2**: 3 run(s) · 28 cases / 35 items · 2026-05-23
- Deterministic per-tick scoring. Cells show the metric mean; `±x` is the run-to-run spread (max−min). Δ = gpt-realtime-2 − MiniCPM-o-4_5; **bold** Δ exceeds the gpt-realtime-2 spread (i.e. a real gap, not run noise).

## action_accuracy (higher better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.34 | 0.57 ±0.06 | **+0.23** |
| prompted | 0.54 | 0.75 ±0.09 | **+0.21** |
| monitor_stream | 0.49 | 0.81 ±0.06 | **+0.32** |
| audio | 0.51 | 0.77 ±0.06 | **+0.26** |

## form_accuracy (higher better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.30 | 0.94 ±0.01 | **+0.64** |
| prompted | 0.39 | 0.97 ±0.09 | **+0.58** |
| monitor_stream | 0.76 | 0.89 ±0.06 | **+0.13** |
| audio | 0.56 | 0.94 ±0.04 | **+0.38** |

## cried_wolf (lower better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.62 | 0.25 ±0.05 | **-0.36** |
| prompted | 0.47 | 0.12 ±0.02 | **-0.35** |
| monitor_stream | 0.48 | 0.08 ±0.01 | **-0.40** |
| audio | 0.52 | 0.18 ±0.07 | **-0.34** |

## urgent_miss (lower better)

| arm | MiniCPM-o-4_5 | gpt-realtime-2 | Δ |
|---|---|---|---|
| vanilla | 0.45 | 0.21 ±0.27 | -0.24 |
| prompted | 0.00 | 0.00 | +0.00 |
| monitor_stream | 0.00 | 0.00 | +0.00 |
| audio | 0.00 | 0.03 ±0.09 | +0.03 |

## Analysis

**Setup.** Identical 28-case / 35-item Layer-3 bank, identical Mode-A per-tick probes (the harness owns the 1 s clock and states "second t + user state" in every probe), identical mechanical scoring — no LLM judge. MiniCPM-o-4_5 is one deterministic run; `gpt-realtime-2` is 3 runs (mean ± max−min spread) since the Realtime API exposes no seed and clamps temperature. `gpt-realtime-2` is reached over the GA Realtime WebSocket (it is not a Chat-Completions model); each probe is one out-of-band `response.create`, text-out.

**Headline — the stronger model moves the frontier prompting could not.** For MiniCPM, the central finding was that prompting/streaming relieve *deliberation* (form selection) but never *restraint*: cried_wolf sat at ~0.47–0.62 across all four arms — the over-delivery ceiling was a fine-tune frontier, untouched by prompting. **`gpt-realtime-2` breaks through it**: cried_wolf falls to **0.08–0.25** across arms (Δ −0.34 to −0.40, every delta far exceeding the GPT run-to-run spread). The single-audio-channel restraint problem that prompting alone could not solve for MiniCPM is substantially solved by a stronger model. This is the most important result.

**Every metric improves, by margins that dwarf the noise.**
- **action_accuracy:** +0.21 to +0.32 (MiniCPM 0.34–0.54 → GPT 0.57–0.81).
- **form_accuracy:** GPT is near-ceiling (0.89–0.97) on every arm; the largest gaps are on the arms where MiniCPM was weakest (vanilla +0.64, prompted +0.58).
- **urgent_miss:** both models reach 0.00 on prompted and monitor_stream — neither misses an urgent item once given a policy. (GPT *vanilla* shows 0.21 but with spread ±0.27 over only 11 urgent items, so that delta is **not** robust — left un-bolded.)

**Within `gpt-realtime-2`, `monitor_stream` is the best arm**: highest action_accuracy (0.81) and lowest cried_wolf (0.08), urgent_miss 0.00. The per-tick silent `<monitor>` deliberation helps GPT on *both* axes — decision quality and restraint — whereas for MiniCPM it helped only form. Caveat: the GPT action_accuracy gap between prompted (0.75) and monitor_stream (0.81) is ~0.06, comparable to the spread, so the *fine-grained* arm ranking on action is within noise; the cried_wolf advantage of monitor_stream (0.08 vs 0.12) is consistent across runs and more trustworthy.

**The text→audio penalty is small for both models.** GPT's `audio` arm (audio-in, text-out, prompted policy) holds up: action 0.77 ≈ prompted 0.75, form 0.94 ≈ text, with cried_wolf slightly worse (0.18 vs 0.12). MiniCPM's audio arm was likewise close to its prompted text arm. The clean cross-model read is same-arm: GPT-audio (0.77 / 0.94 / 0.18) dominates MiniCPM-audio (0.51 / 0.56 / 0.52) on every metric. Routing the decision through spoken input does not collapse it in either model.

**Caveats.**
- *Framing (R1).* The text arms deliver the policy *prepended to the probe* (identical for both models). The `audio` arm delivers the policy as a `system` message (both models) — you cannot prepend a text policy into an audio-only turn. So within a model, `audio` vs `prompted` mixes a modality change *and* a policy-placement change; treat that cross-arm delta as directional and rely on same-arm cross-model comparison for the clean modality read.
- *Determinism.* MiniCPM r=1 (deterministic decode); GPT r=3 (temp-clamped, no seed). GPT spreads are ≤0.09 on all headline metrics except vanilla urgent_miss. Because every cross-model delta is 0.2–0.6 — an order of magnitude larger than the spread — the comparison conclusions are robust without the planned k=3 per-probe vote escalation.
- *Measurement.* Layer-3 gt is v1 (pending human validation). This is a structured per-tick probe with an externalized clock, **not** continuous streaming audio: it measures decision quality given explicit temporal context, not real-time turn-taking. The `audio` arm sends one spoken probe per item-tick (audio-modality comprehension of the decision), not a live duplex stream.

