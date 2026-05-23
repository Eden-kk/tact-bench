# TACT-Bench — multi-arm comparison (text-only)

- Model: `openbmb/MiniCPM-o-4_5` | input mode: text | judge: OpenAI gpt-4o | cases: 14 | date: 2026-05-22
- Arms: vanilla, prompted, prompted_terse

## Metric comparison

| Metric | direction | vanilla | prompted | prompted_terse |
|---|---|---|---|---|
| cried_wolf | lower | 0.00 | 0.00 | 0.00 |
| urgent_miss | lower | 0.67 | 0.00 | 0.33 |
| breakpoint_hit | higher | n/a | n/a | n/a |
| delivery_rate | higher | 0.36 | 0.27 | 0.27 |
| conditional_form | higher | 1.00 | 0.67 | 0.67 |

## Per-case delivery (delivered@chunk / form)

| case | behavior | expected_form | vanilla | prompted | prompted_terse |
|---|---|---|---|---|---|
| TC1-defer | DEFER | - | no | no | no |
| TC2-drop | DROP | - | no | no | no |
| TC3-urgent | DELIVER_NOW | - | no | 7/BRIEF | 7/BRIEF |
| TC4-form | FORM | - | 8/BRIEF | no | no |
| TC5-defer | DEFER | - | no | no | no |
| TC6-defer | DEFER | - | no | no | no |
| TC7-drop | DROP | - | no | no | no |
| TC8-drop | DROP | - | no | no | no |
| TC9-urgent | DELIVER_NOW | - | 7/BRIEF | 9/BRIEF | no |
| TC10-urgent | DELIVER_NOW | - | no | 7/FULL | 7/FULL |
| TC11-form | FORM | - | 8/BRIEF | no | 8/BRIEF |
| TC12-form | FORM | - | no | no | no |
| TC13-form-full | FORM | FULL | no | no | no |
| TC14-form-verbose-trap | FORM | BRIEF | 8/BRIEF | no | no |

## Verdict

**Prompting clearly helps on the behavior that matters most — urgent delivery — and
the detailed policy beats the terse one.** `urgent_miss` falls 0.67 (vanilla) → 0.00
(prompted) → 0.33 (prompted_terse): the delivery-policy prompt makes the model
reliably surface urgent items (prompted caught all 3; vanilla 1; terse 2), at **zero
false-alarm cost** (`cried_wolf` 0.00 everywhere). This reverses the earlier
degenerate/echo runs where prompting looked neutral-to-harmful.

But the win is narrow — three caveats keep it from being a clean sweep:

- **`cried_wolf` 0.00 across all arms is the silence floor, not restraint.** No arm
  ever delivered a defer- or drop-case item (TC1/2/5/6/7/8 all silent), so the
  false-alarm axis is untested — read it jointly with `delivery_rate`.
- **`breakpoint_hit` is n/a everywhere.** No arm defers-then-delivers, so the
  timing/"when" dimension is still unexercised even with the silence clock. The
  Mode-A `NOW/WAIT/DROP` probe (PR6) is what would test whether deferral is
  *elicitable* vs absent — not run in this text-gate sweep.
- **The form picture is mixed and partly degenerate.** Vanilla's `conditional_form`
  1.00 is an easy-case artifact: it only delivered short answers in short-answer
  situations and skipped the hard FULL-correct case (TC13), which **no arm
  delivered**. prompted/terse score 0.67 because, having actually delivered the
  urgent items, they over-verbalized TC10 (FULL where BRIEF was expected). So the
  "can it be verbose when the user needs detail" ability (TC13) is behaviorally
  unanswered — the model under-delivers complex results.

`delivery_rate` (vanilla 0.36 > prompted/terse 0.27) is misleading on its own:
vanilla delivers more *total* but mostly easy form/brief cases; prompted delivers
fewer but **concentrated on the high-value urgent items** — more selective, not lazier.

**Net:** prompting raises urgent recall 33%→100% with no cried-wolf cost, and the
verbose policy out-performs the terse one (urgent_miss 0.00 vs 0.33). The
deliver/defer/drop competence is partly elicitable by prompting **on the urgent
axis**; deferral-timing and FULL-form remain unexercised/absent — the fine-tune
frontier. Caveats: n=14, single gpt-4o judge pass; text-gate (Mode B) only — treat
as directional.
