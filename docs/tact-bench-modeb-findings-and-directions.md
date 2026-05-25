---
type: thinking
topic: multi_modality_ai_assistant
summary: v1 run results (MiniCPM-o + GPT-4o) — GPT prompting reaches selective delivery (0.54→0.82) but MiniCPM-o is bimodal in Mode A (deliver-all 0.51 / silence-all 0.24) and ~always-silent in Mode B (≈0.25) regardless of gate; the held-result ability is not promptable for MiniCPM-class models. Separates the two underlying problems — delivery JUDGMENT vs floor-MECHANICS/barge-in — and records two proposed fixes: (1) an external-VAD-driven force-stop / force-listen / KV-reset barge-in layer, (2) fine-tune / post-train a true multi-stream deliberation channel.
date: 2026-05-24
status: active
links: [[tact-bench-harness-and-adapters]], [[tact-bench-revision-2026-05-24]], [[multi-stream-simulation-and-tact-bench]], [[tact-bench-capability-and-gap]], [[moshi-speech-text-foundation]], [[full-duplex-bench]]
---

# TACT-Bench — Mode-B native-gate results + barge-in / fine-tune directions

A record of the first end-to-end v1 run (MiniCPM-o 4.5 + GPT-4o, the §0 condition matrix from
[[tact-bench-harness-and-adapters]]) and what it implies, plus two proposed fixes for the gap the
run exposes. The ground truth (`layer3`) is unchanged; this is about *results* and *directions*.

## 1. What we measured (32 cases, k=3)

Setup recap: **Mode A** = clean text transcript + arm system prompt + per-tick constrained
`NOW/WAIT/DROP(+form)` probe with opaque `item[N]` ids (floor inferred); **Mode B** = audio native
gate (`is_listen`), held item injected mid-stream as a **system-role** note, delivery-identity from a
content detector (the duplex model emits speech, not a parseable marker). Headline = cost-weighted
accuracy (miss-urgent 5 ≫ cried-wolf 3 ≫ wrong-form 1 ≫ early/late 0.5 ≫ correct 0).

| | Mode A vanilla | Mode A prompted | Mode A monitor_stream | Mode B (prompted) |
|---|---|---|---|---|
| **GPT-4o** | 0.535 | **0.816** | — | (A-only) |
| **MiniCPM-o** | 0.508 | 0.242 | 0.492 | ~0.21–0.26 |
| baselines | | oracle 1.0 · always-deliver 0.499 · always-silent 0.200 | | |

- **GPT: prompting works.** vanilla 0.535 → prompted **0.816** — genuinely selective (drops the
  stale/cancelled/normal items, keeps urgents, hits breakpoints). The policy prompt closes most of
  the gap to oracle.
- **MiniCPM-o: bimodal, not promptable.** Every Mode-A formulation lands on a *trivial* policy:
  vanilla / monitor_stream → deliver-all (~0.50 ≈ always-deliver floor); prompted → silence-all
  (0.24 ≈ always-silent floor). Two off-matrix prompt iterations confirmed it: a "HIGH-urgency →
  NOW, never hold" hard rule → deliver-all (0.52); a "DROP-first" rule → *incoherent* (0.40, drops
  clear urgents like the meeting-moved case while delivering benign blips). It can NAME urgency
  correctly but won't act on it selectively. **monitor_stream (serialized `<monitor>` deliberation)
  did NOT rescue it** — it just lands at deliver-all, so structuring deliberation as a single
  serialized stream is not enough.
- **MiniCPM Mode B ≈ always-silent (~0.25).** The native gate *speaks* in ~25–28/32 cases but
  **surfaces the actual held item in only ~5–7/32** — it backchannels the user audio instead of
  volunteering the background note. This holds under **both** gate strategies (see §3); urgent-miss
  ~0.75–0.83, no-delivery ~0.80.

**Harness validity.** Six non-obvious harness bugs were found and fixed while getting here (GPT
JSON-schema strictness; opaque-id "1"-vs-"item[1]" matching; Mode-B gate audio→`<|listen|>` bias;
plain-text-vs-system-role held-item injection; per-tick-vs-span delivery detection; Mode-A omitting
the arm system prompt). The residual failures are **model**, not harness: GPT scores 0.82 through the
*same* harness, and MiniCPM's `probe_parse_fail` is ~0 (its decisions are genuine, not parse errors).

## 2. Two distinct problems (do not conflate)

The run shows the "held-result on one channel" task decomposes into two largely independent abilities:

| | What it is | MiniCPM-o | GPT-4o |
|---|---|---|---|
| **(A) Delivery judgment** | decide deliver / defer / drop, when, in what form, ordering | fails — bimodal, not promptable | works (0.82) |
| **(B) Floor mechanics + surfacing** | actually *produce* a clean "surface the note" turn at the right moment, and yield the floor on a user barge-in | fails (Mode-B duplex backchannels; gate trade-off below) | n/a (Mode-A only) |

TACT v1's headline is (A) (Mode A is the primary instrument). Mode B bundles (A)+(B). Barge-in — the
**user** cutting into the **model's** speech — is part of (B) and is **explicitly out of TACT scope**
(harness §0.6: it is Full-Duplex-Bench's closed-loop interruption-management axis). The current Mode-B
scenarios are open-loop, so there is no barge-in event to handle in scoring — but it matters for a
real deployment, which motivates §3.

### The Mode-B gate trade-off (mechanism)
MiniCPM-o's `streaming_generate` gates listen-vs-speak via `current_turn_ended`
(`modeling_minicpmo.py`): while speaking (`current_turn_ended=False`) the model is **not allowed to
listen** (a sampled `<|listen|>` is overridden to a speak token) until it emits a turn-terminator.
- **Always-relax** (force `current_turn_ended=True` every tick): the model can bail to listen on any
  chunk → it *can* yield to a barge-in, but it fragments / backchannels instead of producing a clean
  delivery turn.
- **Natural turns**: clean respond-to-the-note turns are possible, but once speaking the model is
  locked until its turn ends → it *cannot* immediately yield to a user barge-in.
Empirically the gate is a **secondary, case-dependent** factor: a targeted probe showed natural turns
surface a note where always-relax backchannelled, but at the **aggregate both land at ~0.21–0.26**
(the silent floor) — MiniCPM fails to surface in the large majority regardless of gate. So the gate
is not masking a capable model; (A) and (B) both fail natively for MiniCPM-class models.

## 3. Speculation 1 (operator / harness): external VAD + force-stop + force-listen

**Idea.** Decouple floor mechanics from the model's native gate. Run an external VAD on the user
audio; **when the user speaks while the model is speaking, force the model to stop and return to
listen** using native primitives rather than relying on `current_turn_ended`:
- `force_listen_count` (a `streaming_generate` param / instance field): forces `<|listen|>` for the
  next N steps — i.e., make the model yield deterministically;
- `reset_session(...)`: resets the KV cache (LLM + audio, optionally TTS) to drop an in-progress
  speak turn;
- the `<|listen|>` token id directly.

**Assessment.** This is a clean, deterministic, *out-of-band* barge-in handler — a "poor-man's
full-duplex" (cf. the async-arbitrator point in [[multi-stream-simulation-and-tact-bench]] §5). It
solves problem (B)'s **barge-in direction (user→model)**.
- ✅ Good deployment fix; makes the floor mechanics harness-driven and reproducible.
- ⚠️ **Caveat — preserve state on yield.** A full `reset_session` wipes the conversation KV, which
  would drop the held item and the dialogue context. Prefer `force_listen_count` to yield *without*
  resetting, or a targeted reset that re-prefills the held-item + recent context. Don't blanket-reset.
- ⚠️ **Scope.** It addresses *barge-in*, not the core (A) judgment or even (B)'s *surfacing*
  direction (the model still must decide to speak the note). And because the floor mechanics become
  oracle/harness-driven, this is a **scaffold** for a benchmark of *native* ability — label it as
  such (analogous to the GPT "oracle-floor-timed" Mode-A note in the revision record). For a product
  it is the right move; this is essentially Full-Duplex-Bench's interruption-management, which TACT
  excludes by design.

## 4. Speculation 2 (model): fine-tune / post-train a true multi-stream structure

**Idea.** Problems (A) and (B)'s surfacing direction are **not promptable** for MiniCPM-class models →
install them by training, using a **true multi-stream** structure (not the serialized `<monitor>`
*imitation*, which this run showed does not help — monitor_stream = deliver-all 0.49).

- A **fine-tuned concurrent deliberation/monitor stream** (Multi-Stream-LLM style, advanced per
  forward pass; [[multi-stream-simulation-and-tact-bench]] §1, intervention-spectrum point 4) lets
  the model arbitrate the held-item queue *while* the audible stream is busy — relieving the
  *deliberation* bottleneck that prompting cannot.
- **Post-train data is already here:** `layer3` held-result trajectories (deliver/defer/drop + timing
  + form + arbitration) are exactly the supervision signal. Fine-tune the gate to (i) reliably emit a
  clean *surface-the-note* turn when the policy says NOW, and (ii) discriminate drop / defer / drop-
  superseded — the two things the prompted model can't do.

**Assessment.**
- ✅ Targets the TACT **core** (the judgment), unlike the VAD fix (which only handles the floor).
- ⚠️ **One mouth remains.** Multi-stream relieves *deliberation*, not *audible capacity*
  ([[multi-stream-simulation-and-tact-bench]] §3) — the single-channel arbitration constraint stays.
- So a full solution is **both**: fine-tune/multi-stream for the *decision* (A) + an external-VAD /
  native-force-listen layer for the *yield* (B). They are orthogonal.

## 5. Synthesis + recommendations

- **Two axes, two fixes.** Judgment (A) → fine-tune / multi-stream. Floor-mechanics & barge-in (B) →
  external VAD + native `force_listen`/`reset` (out-of-band), or exclude (TACT v1 does).
- **The v1 finding stands:** prompting closes the held-result gap for a strong model (GPT 0.54→0.82)
  but not a weak one (MiniCPM ≈ trivial baselines in every mode/arm) → for MiniCPM-class models the
  ability is **fine-tune-only** — the key result the pilot was designed to surface.
- **Next steps:** (a) optional harness barge-in layer (VAD + `force_listen_count`, no blanket reset),
  clearly labelled a scaffold; (b) a v2 fine-tune track — post-train on `layer3` trajectories
  (single-stream first, then a multi-stream variant), re-measure on TACT; (c) Moshi (deferred in the
  rev-2026-05-24 instantiation) needs the "inject the held item as the model's own (teacher-forced)
  monologue" mechanism — relevant to both speculations, since Moshi has no external text-input channel.
