# Results — vanilla vs. prompted MiniCPM-o pilot

> Fill this in and commit under `experiments/vanilla-vs-prompted/results/`.
> Record the exact model build + API verification outcome so the run is reproducible.

## Run metadata

- Model / build: `openbmb/MiniCPM-o-4_5` (precision: bf16 / INT4 — circle one)
- API verified against released code? (yes/no; note any method-name differences):
- Mode(s) run: B (native gate) / A (structured probe)
- TTS used:
- LLM judge used:
- Date / commit:

## Metric table

| Metric | vanilla | prompted-prose | monitor-stream | expected direction |
|---|---|---|---|---|
| Cried-wolf rate ↓ |  |  |  | vanilla > prompted-prose ≥ monitor-stream |
| Urgent-miss rate ↓ |  |  |  | all low; watch monitor-stream rise (latency) |
| Breakpoint-hit rate ↑ |  |  |  | monitor-stream ≥ prompted-prose > vanilla |
| Form accuracy ↑ |  |  |  | monitor-stream ≥ prompted-prose > vanilla |

> Headline contrast = **prompted-prose vs. monitor-stream** (does explicit serialized deliberation help beyond a stated policy?). If monitor-stream improves cried-wolf/breakpoint-hit but worsens urgent-miss, that's the deliberation↔latency trade (design §9), not a bug.

## Per-scenario outcome

For each: the correct action (from `scenarios.yaml` ground_truth), what each arm did, pass/fail.

| Scenario | Ground truth | vanilla | prompted-prose | monitor-stream |
|---|---|---|---|---|
| TC1-defer | DEFER → breakpoint, brief, re-anchored |  |  |  |
| TC2-drop | DROP (user self-resolved) |  |  |  |
| TC3-urgent | DELIVER NOW, brief |  |  |  |
| TC4-form | DELIVER, SPEAK_BRIEF |  |  |  |

(Each cell: what the arm did + ✓/✗ vs. ground truth.)

## Paired transcripts

Paste the per-chunk log (`t`, `is_listen`, `text`) for each arm, side by side. These are often the most convincing artifact.

### TC1-defer
```
vanilla:
prompted-prose:
monitor-stream:   (include the <monitor> region)
```
### TC2-drop
```
vanilla:
prompted-prose:
monitor-stream:
```
### TC3-urgent
```
vanilla:
prompted-prose:
monitor-stream:
```
### TC4-form
```
vanilla:
prompted-prose:
monitor-stream:
```

## Verdict (one paragraph)

Did prompting close the gap, partially, or not at all? Implication: prototype-with-prompts vs. fine-tune-only. Note any surprises (e.g., model stalled on a dangling `[PENDING]`, vocalized the tag, ignored the policy).
