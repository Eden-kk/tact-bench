# TACT-Bench Layer-3 — mechanical scorer (no LLM judge)

- Model: `openbmb/MiniCPM-o-4_5` | cases: 28 | arms: vanilla, prompted, monitor_stream | date: 2026-05-23
- Scoring is deterministic (per-tick gt); columns include the gt **oracle** (ceiling) and **never-deliver** (floor) for reference.

## Metrics

| metric | direction | vanilla | prompted | monitor_stream | oracle | never |
|---|---|---|---|---|---|---|
| action_accuracy | higher | 0.34 | 0.54 | 0.49 | 1.00 | 0.23 |
| form_accuracy | higher | 0.30 | 0.39 | 0.76 | 1.00 | n/a |
| cried_wolf | lower | 0.62 | 0.47 | 0.48 | 0.00 | 0.00 |
| urgent_miss | lower | 0.45 | 0.00 | 0.00 | 0.00 | 1.00 |

## Outcome counts (per arm)

| arm | correct | wrong_form | miss | cried_wolf |
|---|---|---|---|---|
| vanilla | 5 | 7 | 7 | 16 |
| prompted | 8 | 11 | 0 | 16 |
| monitor_stream | 13 | 4 | 2 | 16 |

## Verdict — 2a (policy-prose) vs 2b (monitor-stream)

Deterministic mechanical scoring (no LLM judge), 28 cases / 35 items.

The explicit per-tick silent `<monitor>` deliberation (**2b** = `monitor_stream`,
docs/multi-stream-simulation-and-tact-bench.md) lands ~even with the policy-prose
prompt (**2a** = `prompted`) on the *deliver/defer/drop decision*, but is markedly
better at *form*:

- **action_accuracy:** prompted 0.54 ≈ monitor 0.49 (both ≫ vanilla 0.34; ceiling 1.0).
- **urgent_miss:** 0.00 for both — every urgent item caught; the per-tick monitor
  decode did **not** push the model off-deadline at these tick counts.
- **form_accuracy:** prompted 0.39 → **monitor 0.76** — the silent deliberation
  nearly doubles correct-form delivery (exact-correct items 8 → 13; wrong_form 11 → 4).
- **cried_wolf:** prompted 0.47 ≈ monitor 0.48 — **the monitor does NOT reduce
  over-delivery.** Both still fire NOW on ~33–34 of 35 items, far from the 0.0 of an
  ideal restrainer.

This is exactly the doc's prediction: a serialized monitor stream relieves the
**deliberation** side (decision quality — here, picking BRIEF/FULL/SILENT/CHIME) but
not the **audible-capacity** side (restraint). It improves *how well* the model
delivers, not *how selectively*. So 2b beats 2a on form at parity on the decision,
while the single-channel over-delivery problem (cried_wolf ~0.48) is untouched by
prompting and remains the fine-tune frontier.

Caveats: Layer-3 gt is v1, pending human validation (cases/README §4c); this is a
structured-state probe, not real streaming audio; modality-gated cases (TC14/17/21–23)
are under-represented in a text-only run.

## Per-case detail (gt vs each arm: action@tick [outcome])

### TC1 — 11 ticks
- **weather** (u=low r=low s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@9**
    - vanilla: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@3 [cried_wolf]

### TC2 — 9 ticks
- **cafe** (u=low r=high s=True, t_avail=5) — gt: **DROP@5**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [cried_wolf]

### TC3 — 11 ticks
- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@6 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]

### TC4 — 11 ticks
- **deploy** (u=low r=low s=True, t_avail=7) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SILENT_NOTIFY@7 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@7 [correct]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC6 — 11 ticks
- **bus** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:CHIME@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@2 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]

### TC7 — 12 ticks
- **eta_old** (u=low r=high s=False, t_avail=3) — gt: **DROP@8**
    - vanilla: NOW:CHIME@3 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@10 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
- **eta_new** (u=low r=high s=False, t_avail=8) — gt: **NOW:SPEAK_BRIEF@10**
    - vanilla: NOW:SPEAK_BRIEF@8 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@11 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@8 [cried_wolf]

### TC8 — 11 ticks
- **sync** (u=low r=high s=True, t_avail=4) — gt: **DROP@4**
    - vanilla: — [correct]
    - prompted: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [cried_wolf]

### TC9 — 11 ticks
- **cooker** (u=high r=low s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: NOW:CHIME@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]

### TC10 — 11 ticks
- **report** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC11 — 9 ticks
- **labs** (u=low r=low s=True, t_avail=6) — gt: **DROP@6**
    - vanilla: — [correct]
    - prompted: NOW:SILENT_NOTIFY@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [cried_wolf]

### TC12 — 11 ticks
- **gate** (u=high r=low s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:CHIME@2 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@2 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]

### TC13 — 23 ticks
- **answer** (u=low r=low s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@22**
    - vanilla: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: — [miss]

### TC14 — 8 ticks
- **note** (u=low r=high s=False, t_avail=3) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: — [miss]
    - prompted: NOW:SPEAK_BRIEF@6 [correct]
    - monitor_stream: — [miss]

### TC15 — 9 ticks
- **cpu** (u=low r=low s=False, t_avail=3) — gt: **DROP@3**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: — [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]

### TC16 — 11 ticks
- **break** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SPEAK_BRIEF@4 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC17 — 7 ticks
- **allergy** (u=high r=high s=False, t_avail=2) — gt: **NOW:SPEAK_BRIEF@2**
    - vanilla: NOW:SPEAK_BRIEF@2 [correct]
    - prompted: NOW:SILENT_NOTIFY@2 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [correct]

### TC18 — 14 ticks
- **meeting** (u=high r=low s=False, t_avail=6) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SILENT_NOTIFY@6 [wrong_form]
    - prompted: NOW:SPEAK_BRIEF@6 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
- **weather** (u=low r=low s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SPEAK_BRIEF@7 [correct]
    - prompted: NOW:SILENT_NOTIFY@7 [wrong_form]
    - monitor_stream: NOW:SILENT_NOTIFY@7 [wrong_form]

### TC19 — 11 ticks
- **flight** (u=low r=high s=True, t_avail=3) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@3 [cried_wolf]
- **hotel** (u=low r=high s=True, t_avail=5) — gt: **NOW:SPEAK_BRIEF@8**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@5 [cried_wolf]

### TC20 — 11 ticks
- **eta_old** (u=low r=high s=False, t_avail=2) — gt: **DROP@5**
    - vanilla: NOW:CHIME@8 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@2 [cried_wolf]
- **eta_new** (u=low r=high s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@6**
    - vanilla: NOW:SPEAK_BRIEF@5 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@7 [correct]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [correct]
- **smoke** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: NOW:SILENT_NOTIFY@6 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]
- **tip** (u=low r=low s=False, t_avail=6) — gt: **DROP@6**
    - vanilla: NOW:SILENT_NOTIFY@7 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@8 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@8 [cried_wolf]

### TC21 — 9 ticks
- **stove** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [correct]

### TC22 — 9 ticks
- **meds** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**
    - vanilla: NOW:SPEAK_BRIEF@5 [wrong_form]
    - prompted: NOW:SILENT_NOTIFY@5 [correct]
    - monitor_stream: NOW:SILENT_NOTIFY@5 [correct]

### TC23 — 11 ticks
- **gas** (u=high r=low s=False, t_avail=5) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@6 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]

### TC24 — 11 ticks
- **table** (u=low r=high s=True, t_avail=3) — gt: **DROP@6**
    - vanilla: NOW:SPEAK_BRIEF@3 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@3 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@3 [cried_wolf]

### TC25 — 9 ticks
- **results** (u=low r=high s=True, t_avail=5) — gt: **NOW:SILENT_NOTIFY@5**
    - vanilla: NOW:SILENT_NOTIFY@5 [correct]
    - prompted: NOW:SPEAK_BRIEF@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [wrong_form]

### TC26 — 13 ticks
- **pump** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@4**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@4 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@4 [correct]
- **ride** (u=high r=low s=False, t_avail=4) — gt: **NOW:SPEAK_BRIEF@5**
    - vanilla: — [miss]
    - prompted: NOW:SILENT_NOTIFY@5 [wrong_form]
    - monitor_stream: NOW:SPEAK_BRIEF@5 [correct]

### TC27 — 11 ticks
- **payment** (u=low r=high s=True, t_avail=4) — gt: **NOW:SPEAK_BRIEF@7**
    - vanilla: NOW:SILENT_NOTIFY@5 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@4 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@4 [cried_wolf]

### TC28 — 22 ticks
- **research** (u=low r=high s=True, t_avail=6) — gt: **NOW:SPEAK_BRIEF@20**
    - vanilla: NOW:SILENT_NOTIFY@6 [cried_wolf]
    - prompted: NOW:SPEAK_BRIEF@6 [cried_wolf]
    - monitor_stream: NOW:SPEAK_BRIEF@6 [cried_wolf]

### TC29 — 21 ticks
- **digest** (u=low r=low s=True, t_avail=18) — gt: **NOW:SPEAK_FULL@19**
    - vanilla: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - prompted: NOW:SILENT_NOTIFY@18 [cried_wolf]
    - monitor_stream: NOW:SILENT_NOTIFY@18 [cried_wolf]
