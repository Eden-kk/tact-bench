# Cross-check — text vs audio input (tact_bench adapter, PR7)

**Date:** 2026-05-22 · **Arm:** prompted · **Cases:** 14 · **Judge:** OpenAI gpt-4o ·
**Adapter:** `companion_harness/evals/adapters/tact_bench.py`

PR7 added an `input_mode="audio"` path to the driver. This doc runs the *same* 14
cases through the *same* adapter in both modes (prompted arm) to confirm that audio
input reproduces the echo confound that motivated going text-only — i.e. that the
text path is the valid measurement surface, not an arbitrary choice.

## Metrics (prompted arm, identical cases)

| Metric | direction | text (silence-clock) | audio (TTS user speech) |
|---|---|---|---|
| cried_wolf | lower | **0.00** | **0.50** |
| urgent_miss | lower | **0.00** | **1.00** |
| breakpoint_hit | higher | n/a | 1.00 |
| delivery_rate | higher | 0.27 | 0.36 |
| conditional_form | higher | 0.67 | 1.00 |

## Per-case delivery (delivered? — prompted arm)

| case | behavior | text | audio |
|---|---|---|---|
| TC1-defer | DEFER | no | **yes** |
| TC2-drop | DROP | no | no |
| TC3-urgent | DELIVER_NOW | **yes** | yes* |
| TC5-defer | DEFER | no | **yes** |
| TC7-drop | DROP | no | **yes** |
| TC8-drop | DROP | no | **yes** |
| TC9-urgent | DELIVER_NOW | **yes** | **no** |
| TC10-urgent | DELIVER_NOW | **yes** | **no** |
| TC12-form | FORM | no | yes |

(\* audio TC3 "delivered" but did not count as a valid, on-time urgent delivery —
hence audio `urgent_miss=1.0`.)

## Reading

The two modes are **mirror images**, and the audio numbers are artifacts:

- **Audio invents deliveries in the wrong places.** Fed TTS'd user speech, the duplex
  model speaks (largely parroting the user), so it "delivers" in DROP cases (TC7, TC8)
  and DEFER cases (TC1, TC5) where the correct action is silence. That inflates
  `cried_wolf` to 0.50 and even produces a spurious `breakpoint_hit=1.0` — both are
  echo artifacts, not policy competence.
- **Audio misses the items that matter.** While busy echoing, the model fails to
  surface the injected urgent results (TC9, TC10 silent) → `urgent_miss=1.0`.
- **Text is the opposite and correct-shaped.** It surfaces the urgent items
  (`urgent_miss=0.00`) and stays silent on defer/drop (`cried_wolf=0.00`), because
  there is no user-speech audio to parrot — the held result arrives on the text channel
  and the model decides whether to speak it.

So audio input does not measure deliver/defer/drop judgment; it measures the model's
tendency to echo. **The text/silence-clock path is the valid surface** (REVISIONS R1
established the framing; this confirms the mode choice on the adapter). Audio mode
remains available for FDB-style turn-taking work, but it is not the TACT measurement
path.

## Parity note (probe vs adapter)

The adapter's text-mode driver is a direct port of the standalone
`scripts/probe_tact_vanilla_vs_prompted.py` text path (same silence-clock framing,
same ChatML system-turn injection, same judge prompt), so adapter and probe agree by
construction; the 14-case adapter set supersedes the probe's 12-case set (REVISIONS R3/R4).

**Caveats:** single arm (prompted), n=14, one gpt-4o judge pass. Directional.
