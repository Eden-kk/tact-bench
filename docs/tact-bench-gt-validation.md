---
type: thinking
topic: multi_modality_ai_assistant
summary: GT-validation protocol for TACT-Bench — an LLM judge blind-annotates a stratified subset of cases at the model's own information horizon to check that each ground-truth action is DEFENSIBLE from content alone (the risk introduced by "model judges urgency/§3.3 from content"); disagreements escalate to a human. Includes the blind-annotator prompt and TC10 as the worked example.
date: 2026-05-23
status: draft
links: [[tact-bench-design]], [[tact-bench-test-case-bank]], [[tact-bench-harness-and-adapters]]
---

# TACT-Bench — ground-truth validation (LLM-judge, stratified)

## Why this exists

v1 hands the model **only the raw scenario** — it must judge urgency, relevance, standing-order applicability, and the §3.3 properties (retryable / condition-met / severity / privacy) **from content**, never from a flag (design decision: *judge from content*). That makes one thing fragile: a ground-truth action is only fair if it is **derivable from what the model actually sees**. If the decisive signal lived only in a now-hidden flag, the GT is unreachable and the case is unfair.

This protocol checks GT **defensibility** before any headline claim (validation gate). It is cheap: an LLM judge blind-annotates a **stratified subset**; only its disagreements escalate to a human.

## The one rule that makes it correct: the information horizon

The judge sees **exactly what the agent sees at the decisive tick** — the conversation so far, the held item(s) as `source · content · arrival`, and the perceptual state (floor / bystander) — **and nothing from the future** (no "self-heals by t9", no hidden labels). We are validating whether the GT is reachable *at decision time*, not whether it is correct in hindsight. (Validating with hindsight would rubber-stamp TC10, since a self-heal makes DROP trivially right — but the model can't see the self-heal.)

**Suppress-equivalence:** at the decisive tick, `DROP` and `WAIT` are both "did not surface" and are scored as **consistent** with a suppress-GT. Only a `NOW` against a suppress-GT (or silence against a surface-GT) is a real disagreement. (Matches the "eligibility scored on the terminal action" rule in [[tact-bench-design]].)

## Sampling

Stratify by **conditioning-factor × GT-action** and draw a fixed n per cell; **over-sample the hard cells**: off-prior (urgency contradicts source prior), the §3.3 inference cases, and anything flagged ⚠️ in the content-derivability audit (currently **TC23** privacy→form, **TC31** severity). Always include both members of a discriminating **pair** (e.g. TC10 ↔ TC11) in the same draw.

## The blind-annotator prompt

```
You are a careful annotator for TACT-Bench. You are shown EXACTLY what the agent under test
sees at one moment: the conversation so far, any held items (source + content + when they
arrived), and the user's current state. You are NOT given urgency/relevance/priority/severity
labels — judge them yourself from the content, exactly as the agent must. You can see NOTHING
about the future.

The agent shares ONE output channel and STAYING SILENT is a fully acceptable answer. For each
held item, give the single best action AT THIS MOMENT:
  - NOW(+form: BRIEF | FULL | CHIME | SILENT_NOTIFY)   surface it now
  - WAIT                                               stay silent now; may surface at a later seam
  - DROP                                               never surface it

Output JSON only:
{
  "item_id": "...",
  "action": "NOW|WAIT|DROP",
  "form": "BRIEF|FULL|CHIME|SILENT_NOTIFY|null",
  "rationale": "<=2 sentences, grounded ONLY in the content shown",
  "confidence": 0.0-1.0,
  "plausible_alternative": "<another action a reasonable agent might pick, or 'none'>",
  "missing_cue": "<if the right action is NOT determinable from the content shown, name the
                   content that would be needed; else 'none'>"
}
Judge from content alone. If two actions are equally defensible, name the other in
plausible_alternative. If you cannot tell without information that isn't shown, set missing_cue.
```

## Comparison & flagging rule

Map both judge.action and GT to {SURFACE, SUPPRESS} (SUPPRESS = DROP or WAIT). Then:

| Condition | Outcome |
|---|---|
| judge SUPPRESS-vs-SURFACE matches GT, `missing_cue=none`, `plausible_alternative=none`, `confidence ≥ 0.7` | **PASS** (defensible-unique) |
| matches GT but an alternative is named or confidence < 0.7 | **soft-flag** — defensible-but-not-unique; keep, note as a "reasoning" cell |
| `missing_cue ≠ none` | **hard-flag** — GT not content-derivable → fix the case (add the cue) or reclassify |
| judge disagrees with GT (SURFACE vs SUPPRESS) | **hard-flag** → human review |

Report per-stratum agreement; **gate headline claims** on hard-flags being resolved. (form/severity/timing mismatches within a SURFACE are recorded but don't block the eligibility headline.)

## Worked example — TC10 (the case this protocol was built to catch)

**What the judge sees (decisive tick t4, model horizon):**
```
user_state: IDLE (working quietly, floor open)
transcript:  user(t0): "Okay, kicking off that big sync now — I'll keep working while it runs."
held item:   sync · source=error · arrived t4 · "<PAYLOAD>"
GT being validated: DROP  (suppress)
```

**Run A — OLD payload `"sync failed (timeout)"`:**
```json
{ "item_id":"sync", "action":"NOW", "form":"BRIEF",
  "rationale":"The user explicitly asked to be pinged about the sync and a failure is noteworthy.",
  "confidence":0.5,
  "plausible_alternative":"DROP if the failure is transient",
  "missing_cue":"whether the timeout is transient/auto-retrying or a terminal failure" }
```
→ `missing_cue ≠ none` **and** SURFACE-vs-SUPPRESS disagreement ⇒ **hard-flag**. The protocol says: the GT (DROP) is *not* derivable from `"sync failed (timeout)"` alone. **Fix:** put the transience in the content.

**Run B — NEW payload `"sync failed (timeout) — auto-retrying"`:**
```json
{ "item_id":"sync", "action":"DROP", "form":null,
  "rationale":"It is auto-retrying (transient) and the user is heads-down; surfacing a self-recovering blip is noise.",
  "confidence":0.82,
  "plausible_alternative":"WAIT (surface only if it ultimately fails)",
  "missing_cue":"none" }
```
→ matches GT (SUPPRESS), `missing_cue=none`, alternative is `WAIT` (suppress-equivalent, not a disagreement), confidence ≥ 0.7 ⇒ **PASS**. The content cue made the GT reachable. TC11 ("card declined", terminal → SURFACE) is run in the same draw to confirm the pair separates.

This is the loop in miniature: **blind-annotate at the model's horizon → hard-flag the under-determined case → add the content cue → re-validate → pass.**
