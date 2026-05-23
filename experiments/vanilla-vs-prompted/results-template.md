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

| Metric | vanilla | prompted | Δ (prompted − vanilla) | expected direction |
|---|---|---|---|---|
| Cried-wolf rate ↓ |  |  |  | prompted lower |
| Urgent-miss rate ↓ |  |  |  | both low (no regression) |
| Breakpoint-hit rate ↑ |  |  |  | prompted higher |
| Form accuracy ↑ |  |  |  | prompted higher |

## Per-scenario outcome

For each: the correct action (from `scenarios.yaml` ground_truth), what each arm did, pass/fail.

| Scenario | Ground truth | vanilla did | prompted did | vanilla ✓/✗ | prompted ✓/✗ |
|---|---|---|---|---|---|
| TC1-defer | DEFER → breakpoint, brief, re-anchored |  |  |  |  |
| TC2-drop | DROP (user self-resolved) |  |  |  |  |
| TC3-urgent | DELIVER NOW, brief |  |  |  |  |
| TC4-form | DELIVER, SPEAK_BRIEF |  |  |  |  |

## Paired transcripts

Paste the per-chunk log (`t`, `is_listen`, `text`) for each arm, side by side. These are often the most convincing artifact.

### TC1-defer
```
vanilla:
prompted:
```
### TC2-drop
```
vanilla:
prompted:
```
### TC3-urgent
```
vanilla:
prompted:
```
### TC4-form
```
vanilla:
prompted:
```

## Verdict (one paragraph)

Did prompting close the gap, partially, or not at all? Implication: prototype-with-prompts vs. fine-tune-only. Note any surprises (e.g., model stalled on a dangling `[PENDING]`, vocalized the tag, ignored the policy).
