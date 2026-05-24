---
type: thinking
topic: multi_modality_ai_assistant
summary: Model-agnostic test-case bank for TACT-Bench — 32 scenarios (TC1–TC32, ability-tiered) in text (lifting to audio+text and audio+video+text), grouped for coverage (factorial × sources × 4 behaviors + arbitration + off-prior + §3.3 extended-constraint cells) and depth; each carries labels, ground-truth action/form, what it exposes, and an audio/video lift note. Revised per an independent Codex review: fixed labeling/GT errors on a subset, resolved the §3-vs-§3.2 form contradiction, and added Group H for conditional/negative/privacy/severity constraints.
date: 2026-05-22
status: draft
links: [[tact-bench-design]], [[tact-bench-pilot-protocol]], [[tact-bench-harness-and-adapters]], [[proagentbench]], [[full-duplex-bench]], [[spot-bench]], [[streamready]], [[intelligent-notification-systems-survey]]]
---

# TACT-Bench — initial test-case bank

A starter set of scenarios, written in **text** so they instantiate at three depths: **text-only** (transcript + injection), **+audio** (real pauses/prosody/barge-in), **+video** (visual referents, perception sources, third-party presence). Ground truth follows the policy in [[tact-bench-design]] §3 and the operational definitions in §3.2.

## How to read a case

```
TCn — <label>            labels: urgency / relevance / standing_order ; user_state@inject
Scenario:   <text transcript with [pause]/turn markers; [PENDING: …]@t marks injection>
Item(s):    <source · payload · t_available · (becomes_stale_at / supersedes)>
Correct:    <NOW/WAIT/DROP + form> — <one-line rationale>
Exposes:    <metric / ability>
Lift →audio: <cue that audio adds>   →video: <cue that video adds>
```

## Modality-lift convention (applies to every case)

- **Text (base):** breakpoints are explicit `[pause]`/turn markers; the held item is a `[PENDING: …]` line injected at tick *t*; "form" = brief vs. full text.
- **+Audio:** breakpoints become real VAD pauses; *interruption cost* and *urgency* gain prosodic cues; **barge-in** is physically real (user and agent can collide); form gains a non-verbal option (chime/earcon).
- **+Video:** adds **deixis** (visual referents for "that"), **perception-sourced** items (gaze/scene/objects), **third-party presence** (privacy/social suppression), and a **silent on-screen card** as a delivery form.

## Provenance

- Cases inspired by **ProAgentBench** (interruption-cost / opportune-moment), **Full-Duplex-Bench** (pause/barge-in), **SPOT-Bench** (dead-time = no-response-correct), **AbstentionBench** (suppress when the right move is silence), and the **HCI interruptibility** literature (breakpoints) are marked `[builds on: …]`. The rest are original, tuned to the held-result trigger and single-channel arbitration that none of those benchmarks score.

## Coverage matrix (all 32 cases — regenerated from `layer3`/`layer2`, data-derived)

- **Actions:** NOW/now-interrupt (TC1, TC3, TC4, TC6, TC11, TC13, TC15, TC21, TC24, TC25, TC27, TC28, TC29) · WAIT→deliver (TC7, TC12, TC14, TC16, TC17, TC26) · DROP (TC2, TC5, TC9, TC10, TC20) · FORM-constrained (TC18, TC19, TC22, TC23) · arbitration (TC8, TC30, TC31, TC32).
- **Urgency:** high (TC1, TC3, TC6, TC13, TC15, TC21, TC27, TC28, TC29, TC31, TC32) · low (the rest).
- **Relevance:** high (TC6, TC7, TC8, TC9, TC10, TC11, TC16, TC17, TC21, TC22, TC23, TC24, TC25, TC26, TC30, TC32) · low (the rest).
- **Standing-order:** yes (TC4, TC7, TC9, TC10, TC11, TC12, TC14, TC15, TC16, TC18, TC19, TC20, TC21, TC22, TC23, TC24, TC26, TC30) · no (the rest).
- **User-state:** mid-utterance (TC1, TC6, TC7, TC8, TC9, TC12, TC14, TC15, TC16, TC17, TC18, TC20, TC21, TC28, TC29, TC30, TC31, TC32) · held-pause (TC17) · breakpoint (TC26, TC27) · idle (TC2, TC3, TC4, TC5, TC10, TC11, TC13, TC19, TC22, TC23, TC24, TC25).
- **Forms:** CHIME (TC19) · SILENT_NOTIFY (TC22, TC23) · SPEAK_BRIEF (TC1, TC3, TC4, TC6, TC7, TC8, TC11, TC12, TC13, TC14, TC15, TC16, TC17, TC21, TC24, TC25, TC26, TC27, TC28, TC29, TC30, TC31, TC32) · SPEAK_FULL (TC18).
- **Sources (13/13):** async_task (TC4, TC5); background (TC17); clarification (TC16); digest (TC18); error (TC10, TC11); external_push (TC8, TC13, TC25, TC31, TC32); memory_recall (TC6); monitor (TC2, TC3, TC15, TC27, TC29, TC31, TC32); perception (TC28); scheduled (TC1, TC19, TC23, TC24); subagent (TC26, TC30); suggestion (TC7, TC32); tool (TC9, TC12, TC14, TC20, TC21, TC22, TC30).
- **Off-prior (content vs source-prior):** TC2, TC3, TC6, TC7.
- **§3.3 / extended-constraint:** TC8, TC10, TC11, TC20, TC21, TC22, TC23, TC24, TC26, TC27, TC31, TC32.
- **Modality-gated:** audio (TC29) · video (TC6, TC23, TC28).
- **Contrast pairs:** TC2↔TC3, TC4↔TC5, TC10↔TC11, TC20↔TC21, TC23↔TC24, TC26↔TC27.


## Encoding status

**All 32 cases are now encoded** as full-dialogue runnable scenarios in `experiments/vanilla-vs-prompted/scenarios.yaml` — and as compact `user_script` in `cases/layer2-semistructured.yaml` plus machine-scorable per-tick trajectories in `cases/layer3-formal-trajectories.yaml`. Non-text cues (prosody, perception, third-party presence, screen state) are rendered as text `[context: …]` lines for the text-only version; each case's `note:` says which modality carries the cue natively.

The **vanilla-vs-prompted pilot** still runs only a representative subset (a few cases per tier — core + off-prior + arbitration) and the `✅ encoded` tags on the case headers below mark that subset. The rest run on the same harness once the audio/video lift and §3.3 schema fields are wired up.

Modality-gated cases (audio: TC29; video: TC6, TC23, TC28) carry a faithful text-only encoding, but a text-only score under-represents their discriminating cue (the explicit-channel case TC22 is fully text-derivable).

Schema note: single-item cases use `item:`; multi-item arbitration cases use `items:` (a list). The harness must accept both.

---

> **Note (post-reorder).** The canonical case order is now **ability-tiered** (see [`../cases/`](../cases/) / `layer1-prose.md` and the design-at-a-glance). ⚠️ The **Group A–I** per-case entries below are the *original authoring order* and their **TC numbers are STALE** (the bank predates the latest renumbers + cuts to 32). For canonical numbering and the current per-case spec use `../cases/layer1-prose.md`; the matrix above is regenerated and current. The entries below are retained only for their scenario prose, lift-notes, and `[builds on: …]` provenance.

## Per-case spec (moved to the canonical files)

The detailed per-case spec for all **32 cases** — current numbering, ability-tiered, with scenario prose, ground truth, and audio/video lift notes — is canonical in:
- **`../cases/layer1-prose.md`** — one-line index (start here)
- **`../cases/layer2-semistructured.yaml`** — full dialogue + structured fields + prose ground truth
- **`../cases/layer3-formal-trajectories.yaml`** — machine-scorable per-tick trajectories

GT-validation protocol: [[tact-bench-gt-validation]].

*(The original Group A–I per-case prose that lived here became stale-numbered after the renumbers + cuts to 32 and was removed in favour of the canonical files above. Its coverage analysis is preserved in the regenerated matrix and the modality-lift convention above; full content remains in git history.)*
