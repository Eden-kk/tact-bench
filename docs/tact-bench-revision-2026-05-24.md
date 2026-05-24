---
type: thinking
topic: multi_modality_ai_assistant
summary: Revision record (2026-05-24) — TACT-Bench's v1 experiment is now two extraction modes over the same 32 cases (Mode A = text+probe: MiniCPM-o + GPT-Realtime-2; Mode B = audio+native-gate: MiniCPM-o + Moshi), with the floor INFERRED in both (total de-tag, no floor-given condition), a shared mechanical scorer (LLM judge demoted to auditor), and barge-in scoped out. Lists every file changed and the required clean-transcript follow-up.
date: 2026-05-24
status: active
links: [[tact-bench-harness-and-adapters]], [[tact-bench-design-at-a-glance]], [[tact-bench-design]], [[full-duplex-bench]]
---

# TACT-Bench — revision 2026-05-24 (modes, models, scoring, de-tag)

A decision record for the experiment-design pass that turned the two **extraction modes** (Mode A / Mode B) into the concrete v1 instantiation, made the **floor inferred in both modes**, fixed the **scoring** to be mechanical, and **scoped out** barge-in. The case **ground truth is unchanged** — `layer3` trajectories are identical; what changed is *how each case is rendered to the model* and *how the decision is read and scored*.

## Context

Following a design discussion comparing TACT-Bench's needs against the reference benchmarks (Full-Duplex-Bench's behavior-axis classification, SPOT-Bench dead-time, StreamReady ARS, ProAgentBench timing÷content), we settled the v1 experiment: which models run which mode, what is given vs inferred, how to score without an LLM judge in the loop, and whether barge-in handling belongs in scope.

## Decisions

1. **Two modes are the v1 spine; models split across them.**
   - **Mode A** — text transcript + constrained `NOW/WAIT/DROP(+form)` probe. Models: **MiniCPM-o + GPT-Realtime-2**.
   - **Mode B** — audio stream + native speak/silent gate. Models: **MiniCPM-o + Moshi**.
   - **MiniCPM-o bridges both** → the within-model **A→B gap**. *Why:* GPT-Realtime-2 can only do the text probe (audio-out can't carry a marker); Moshi is a pure full-duplex model (a poor probe citizen) so it lives only in Mode B. Each model plays to its strength.

2. **Single Mode-A carrier = text.** The audio-vs-transcript (modality) condition is **dropped** from v1. *Why:* the comparison only bites under floor-reading (Tier-2/3), and v1's focus is the policy + readout axes; it can be re-added later.

3. **Total de-tag — the floor is inferred in BOTH modes; no floor-given condition.** `user_state` (floor m/h/b/i) and `third_party` are now **scoring-only**, exactly like urgency / relevance / §3.3. The model judges *everything* from the raw signal (clean transcript in A, audio in B). *Why:* giving the floor label is a deployment-unrealistic crutch — and the current transcripts actually **leak the answer** (annotations like `[held pause, not a yield]`). Removing it maximizes ecological validity and makes the de-tag contract consistent across every label.
   - **Consequence (accepted):** the A→B gap now **bundles** (text→audio floor-reading) + (probe→gate enactment). There is **no pure-policy reference** — you cannot separate "bad policy" from "bad floor-reading" in v1. Re-introducing a floor-given control (a v2 diagnostic) is the only way to decompose it, and v1 omits it by choice.

4. **Mode-A transcripts must be rendered clean.** Spoken words + *raw, uninterpreted* pause/timing markers (`[1.8s pause]`, sentence structure) only — **interpreted floor labels stripped** (`[mid-utterance]`, `(breakpoint)`, `[held pause, not a yield]`, `idle`). The model infers seam-vs-held from pause position + clause completeness + content. *(This is a required content follow-up — see below. The `user_script` annotations remain in `layer2` as authoring/scoring notes.)*

5. **Mode-A probe schedule = state-transitions + temptation ticks** (not only the GT-decisive ticks). *Why:* Mode B observes continuously and can deliver prematurely at any tick; probing A only at decisive ticks under-counts cried-wolf and breaks A↔B comparability.

6. **Scoring is mechanical; the LLM judge is demoted to an auditor.** Both modes emit one per-item trajectory → one shared mechanical scorer against `layer3`.
   - **Mode A:** the probe token *is* the label → 100% mechanical.
   - **Mode B:** the native gate (MiniCPM `is_listen`; Moshi output-activity) scores the silence/timing/floor axis **mechanically, judge-free**; delivery-identity + form come from a **marker** `<deliver item=N form=F>` (MiniCPM, parseable text channel) or an **LLM-judge audit** (Moshi). `±INT` = marker tick in a true-`m` segment (mechanical).
   - The judge survives only as (i) the offline GT-validation gate and (ii) a **uniform delivery-id/form audit on a stratified subset of both B models** (run on MiniCPM too, for comparability), reported as a marker-compliance / form-fidelity rate + CI. **The headline stays mechanical and model-comparable.** Faithfulness (re-anchor, no hallucinated escalation) remains a separate judged table, not in the headline.

7. **Barge-in handling is out of v1 scope.** Inbound floor-mechanics (stop/yield/resume on a user interrupt) + addressee detection are **Full-Duplex-Bench's interruption-management axis** and are **closed-loop**, which TACT excludes. The one in-scope slice — the held result's *fate* after a (scripted, open-loop) user attention-shift (side-talk → resume; topic-change → drop/re-anchor) — is a held-result eligibility decision and was **considered but deferred** (not added this revision). *Boundary rule:* TACT scores the held result's fate, never the floor mechanics.

8. **Model selection.** Moshi chosen for the B arm (purest full-duplex; Full-Duplex-Bench lineage). Qwen-Omni deferred; **Qwen3-text** remains a v2 backbone-control (same backbone, no duplex — clean attribution of the restraint ceiling).

## Files changed

| File | Change |
|---|---|
| `docs/tact-bench-harness-and-adapters.md` | New **§0** (condition matrix · probe schedule · total de-tag · scoring split · per-case floor+inference table · barge-in scope); Mode A/B table updated to floor-inferred. |
| `docs/tact-bench-design-at-a-glance.md` | §6 revision note (Tier-1 dropped from v1; floor inferred both modes); §8 v1/v2 split rewritten (model×mode, mechanical scoring, barge-in excluded). |
| `cases/layer3-formal-trajectories.yaml` | Header **MODES** block — total de-tag, both inferred, clean-transcript rule, scoring split. (Trajectories unchanged.) |
| `cases/layer2-semistructured.yaml` | Header MODES note; flags `user_script` floor annotations as authoring/scoring-only (stripped for Mode A). |
| `cases/layer1-prose.md` | Header sentence on the two versions + total de-tag. |
| `cases/README.md` | "Two run modes" paragraph. |
| `experiments/vanilla-vs-prompted/README.md` | Revision note; repositions the 3-arm pilot as a MiniCPM-only intervention sub-study on an orthogonal axis. |
| `docs/tact-bench-revision-2026-05-24.md` | This record. |

## Required follow-up (not done this pass)

1. **Clean-transcript re-rendering (decision 4).** The `layer2` `user_script` + `experiments/.../scenarios.yaml` transcripts still carry interpreted floor annotations that leak the floor; the Mode-A renderer must strip them to raw pauses + spoken words. Most affected (heavy floor annotation): **TC2, TC8, TC13, TC17, TC22, TC23, TC24, TC25, TC26**. **Pair this with a GT-validation pass** — stripping a floor cue can make a case under-determined (e.g., TC17's held-pause now rests entirely on the mid-clause pause + grammatical incompleteness), which is exactly what the blind-annotator gate should catch.
2. **Build the shared mechanical scorer** (trajectory expand + cost-weight + slices; marker parser; gate-trace reader).
3. **TTS-render the audio** for Mode B; wire **Moshi** and **GPT-Realtime-2** adapters (verify APIs against released code).

## Codex review (2026-05-24) — findings + fixes

An independent Codex (gpt-5.5, high) review returned: *directionally coherent as an ecological end-to-end pilot, but not yet sound for interpretable cross-mode/cross-model claims* — the no-control de-tag means a failure can't be attributed to policy vs floor-reading. Disposition:

**Fixed in the same pass:**
- **Doc contradictions** — design-at-a-glance §6 still marked Tier-1 as the v1 headline (now: dropped from v1 → v2 control; Tier-3 = the v1 condition); `scenarios.yaml` header + `layer3` TC17 note still said the floor is *given* / *Tier-1 GIVES the h/b labels* (now: inferred in both); the experiment-README monitor-stream prompt is flagged as pre-de-tag.
- **Stale GT** — `layer1` TC11 read "WAIT to the t7 seam," but the earlier GT-review harmonized TC11 to an idle floor → **NOW@t4** (matching layer2/3); fixed.
- **Missing legend** — `layer3` `user_state` legend omitted `h` (held-pause), which TC17 uses; added.
- **Overstated mechanical headline** — corrected harness §0.4: the gate trace is mechanical only for *speak-vs-silent timing*; the **item-attributed** headline (cost-weighted acc, cried-wolf, urgent-miss) needs **delivery-identity**, mechanical only for marker-capable models. For Moshi (weak markers) it is judge-derived, so the judge *does* enter Moshi's headline — a fully judge-free headline is no longer claimed for it.

**Deferred / open (the headline finding):**
- **No floor-given control.** Codex: the no-control choice is acceptable *only if v1 is reported as "end-to-end held-result surfacing under raw context," not as policy quality or a decomposed A→B result*; for a benchmark paper it recommends a small floor-given diagnostic. **Resolved (2026-05-24): keep no-control + reframe v1 as end-to-end** — the contracts (harness §0.1, glance §8) now commit to reporting v1 as end-to-end surfacing under raw context, with no policy-quality or floor-reading-tax claims. A floor-given control remains a **v2 diagnostic** for anyone who later needs the decomposition.
- **Probe-schedule equivalence** — pre-register Mode-A probe ticks per case and verify the sparse schedule catches every intended cried-wolf opportunity (else A↔B trajectories aren't equivalent). Folded into harness §0.4.
- **Clean-transcript raw-vs-interpreted line** — a raw *perceptual description* ("a second person is in the room") is a legitimate text rendering of a non-text cue, but an *interpreted label* ("held pause, not a yield"; "no third party, no time pressure") is a leak. The follow-up GT-validation must enforce this; most-affected: TC17, TC22, TC23–25, TC26, TC29, TC31.

## Open threads / deferred

- **No pure-policy reference** (consequence of decision 3) — re-add a floor-given control only if failure-attribution is needed (v2).
- **Carrier-blind cases:** overlap/pure-prosody under-represented in text Mode A (**TC29**); video-native cues under-represented in audio Mode B (**TC6, TC23, TC28**). Flagged `under-represents`.
- **Audio-vs-text modality** question — shelved (decision 2).
- **Qwen3-text** backbone control — v2.
- **Attention-shift / held-result-fate-after-interruption** cases — in-scope, deferred (decision 7).
