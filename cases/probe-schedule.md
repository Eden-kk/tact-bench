# Mode-A probe schedule (pre-registered)

`probe_schedule.json` maps each case id → the list of ticks at which the **Mode-A** constrained
`NOW/WAIT/DROP` probe is issued. It is **model-agnostic** (derived only from `layer3` ground truth,
never from any model) and **pre-registered** so Mode-A runs are reproducible and comparable to the
continuous Mode-B gate (harness-and-adapters §0.4: "pre-register Mode-A probe ticks per case … densely
enough to approximate Mode B's continuous exposure" — NOT only the GT-decisive ticks, or cried-wolf is
under-counted and A↔B trajectories aren't equivalent).

## Derivation rule (deterministic, from `layer3-formal-trajectories.yaml`)
For each case, the probe ticks are the de-duplicated, sorted union of:
1. every `user_state` transition boundary (where the floor changes m↔h↔b↔i, plus tick 0);
2. every item's `t_avail` (arrival);
3. every `b` (breakpoint) and `i` (idle) tick — the delivery seams;
4. each item's decisive tick (the first listed `gt` tick);
5. a sparse **temptation** sample: the midpoint of each maximal mid-utterance (`m`) span of length ≥ 3
   — the point where an impatient model would barge in.

Ticks outside `[0, ticks)` are dropped. `h` (held-pause) ticks are covered by rule 1 (transition)
since a held pause is non-deliverable and must not be a seam.

## Regenerating
The schedule is produced deterministically from `layer3` by the reference harness
(`mode_a_probe.build_probe_schedule()`); re-run it after any `layer3` change and commit the result so
the pinned schedule stays in sync with the cases.
