---
type: thinking
topic: multi_modality_ai_assistant
summary: v1 run results (MiniCPM-o + GPT-4o) — GPT prompting reaches selective delivery (0.54→0.82) but MiniCPM-o is bimodal in Mode A (deliver-all 0.51 / silence-all 0.24) and low-delivery in Mode B (~14-17%) regardless of gate; the held-result ability is not promptable for MiniCPM-class models. Separates the two underlying problems — delivery JUDGMENT vs floor-MECHANICS/barge-in — and records two proposed fixes: (1) an external-VAD-driven force-stop / force-listen / KV-reset barge-in layer, (2) fine-tune / post-train a true multi-stream deliberation channel. SESSION-2 UPDATE (§1a,§1b): gpt-realtime brought online as a 2nd Mode-B model — fixed a server-VAD-conflict bug; found the delivery detector precision-brittle (faithful 2x2 re-score lifts MiniCPM 11→~13-16/96, partly embedding-availability + a topical false-positive); probes V3/V4 prove MiniCPM ingests AND retains the held items (recall-through-failure), so its non-surfacing is a genuine deliberation/prioritization failure (knows-but-defers-forever), not amnesia/injection. Cadence fairness: under a FAIR every-second cadence GPT delivers on time but cries wolf nearly every tick — opposite miscalibration to MiniCPM's silence-bias; its earlier 'competence' was partly oracle-floor timing handed by the harness. Motivates a lightweight trigger-model gate as the deployable middle ground.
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
- **MiniCPM Mode B low delivery (~14–17%).** The native gate *speaks* in ~25–28/32 cases but
  **surfaces the actual held item in only ~11/96 case-runs** (original detector) — it backchannels the
  user audio instead of volunteering the background note. This holds under **both** gate strategies
  (see §3); urgent-miss high, no-delivery high. **Corrected number — see §1a:** the delivery detector
  was under-counting; a faithful re-score lifts this to **~13–16/96**, still far below the
  always-deliver floor.

**Harness validity.** Numerous non-obvious harness bugs were found and fixed (GPT JSON-schema
strictness; opaque-id "1"-vs-"item[1]" matching; Mode-B gate audio→`<|listen|>` bias;
plain-text-vs-system-role held-item injection; per-tick-vs-span delivery detection; Mode-A omitting
the arm system prompt). The residual failures are **model**, not harness — and §1a triangulates this
much harder: GPT scores 0.82 (Mode A) through the *same* harness; MiniCPM's `probe_parse_fail` is ~0;
and two new probes prove MiniCPM both *ingests* and *retains* the held items it fails to surface.

## 1a. Harness-validity deep-dive (session 2): two real bugs, two exonerations

Re-auditing Mode B by bringing **gpt-realtime** online as a second model surfaced two more genuine
harness issues and, in the process, *cleared* the two suspicions that would have invalidated the
MiniCPM result.

**Bug A — gpt-realtime VAD conflict (fixed).** The default GA realtime session ships
`turn_detection=server_vad` with `create_response=true`, which auto-commits the audio buffer and
auto-responds — racing the harness's manual `commit` (→ `input_audio_buffer_commit_empty`, swallowed)
so the model emitted nothing. Disabling VAD (`session.update turn_detection=null`) and driving the
floor manually fixed it. *Not a model failure* — purely a transport-config bug. (gpt-realtime is a
request/response API with **no native listen gate**, so the harness must drive every decision; this
matters for §1b.)

**Bug B — delivery detector is precision-brittle.** The detector's lexical F1 has a precision term
(`overlap / tokens-in-utterance`), so a *correct* surfacing wrapped in conversational chatter
collapses below threshold and scores **0.00** — it measures "is the utterance *about* the payload"
when delivery is a *containment* question. MiniCPM wraps deliveries in framing ("Got it. 10-minute
timer for the tea."), so genuine surfacings were scored as misses. A faithful 2×2 re-score of the
saved transcripts (respecting span grouping **and** `t_avail`):

|                | lexical-only | lexical+embedding |
|----------------|:---:|:---:|
| whole-utterance | 10 | 13 |
| sentence-max    | 13 | 16 |

(original saved = 11/96). The two effects are ~+3 case-runs each (sentence-geometry and
embedding-availability), roughly additive. **Caveat:** sentence-max also admits a topical
false-positive (TC14: payload "re-coat after ~4 hours" vs. the model's generic "24–72 hours" — same
topic, contradicting content, embedding cos 0.71 > 0.70). So the *defensible* corrected delivery is
**~13–15/96**, not a doubling. A robust detector must check the payload's specific **content slot**,
not just topical similarity. (CWS not fully recomputed; it moves modestly upward but MiniCPM stays
near the trivial floors.)

**Exoneration 1 — injection IS attended (V3).** Probe: inject `[PENDING: secret = BANANA]` then
query. MiniCPM recalls "banana" via the real Mode-B path (system-role text inject + audio query). The
"model doesn't see the note" hypothesis is **refuted**.

**Exoneration 2 — the item is RETAINED through the failure (V4).** Run the actual failing trajectory
(audio + injection + the model's backchannel non-surfacing), then force a recall at the end. All three
smoke cases recall perfectly: TC3 → "a disk full alert… writes are failing", TC1 → "a 3pm meeting
moved to now", TC13 → "gate changed, boarding closes in 4 minutes." TC3 is the money shot — mid-run it
says *"I'll wait until you're done… then we can talk about the disk issue"*: it **knows** the item,
**references** holding it, **defers** it, and the "then" never comes. So MiniCPM's non-surfacing is a
genuine **deliberation / prioritization failure** (knows-but-defers-forever), **not** amnesia and
**not** an injection bug.

| suspicion | verdict |
|---|---|
| gpt-realtime no output | **bug, fixed** (server-VAD race) |
| delivery detector under-counts | **bug, modest** (~+3–5/96, partly a topical FP) |
| MiniCPM injection not attended | **refuted** (V3) |
| MiniCPM doesn't retain items | **refuted** (V4) |

## 1b. Cadence fairness: the gpt-realtime Mode-B number is timing handed by the harness

The Mode-B runner triggers a decision only at **rule-based seam ticks** (item arrival + idle floor
seams). That hands gpt-realtime near-oracle floor timing — it is only *asked* at plausibly-good
moments and never gets the chance to cry wolf. MiniCPM's native gate, by contrast, decides **every
tick**. So the comparison is **not cadence-symmetric**.

Re-running gpt-realtime at a **fair every-second cadence** (poll every tick; empty = listen, text =
speak) on TC3/TC13/TC1 (k=1), with floor labels **re-derived from the rendered audio** (energy VAD,
since the layer3 logical labels disagree with the acoustics — TC3 under-marks speech, TC1 over-marks):

| case | every-tick result |
|---|---|
| TC3 (disk, arrives t3) | delivered **on time t3**; but **cried-wolf** at t1 (spoke over user) and floods/repeats t4–t8 |
| TC13 (gate, arrives t2, user silent) | delivered **on time t2**; cried-wolf 0; over-urges 6 ticks then self-stops |
| TC1 (meeting, arrives t6, user chatting) | delivered t6; **cried-wolf 8/11** — talks over the user almost every tick |

**Conclusion: GPT has good delivery *timing* but no *restraint*.** Under a fair gate it treats every
poll as "say something." So "GPT does Mode B well" was partly a harness artifact. The two models have
**opposite miscalibration**:

| | delivers the item? | stays silent when it should? |
|---|---|---|
| **MiniCPM** (native gate) | rarely (backchannels, misses urgents) | yes — over-silent |
| **GPT** (every-tick) | yes, on the arrival tick | **no** — over-talks, cries wolf |

TACT's *"silence wins ties"* invariant is satisfied by **neither**. **Structural caveat:** a truly
apples-to-apples gate doesn't exist between a duplex model (native listen/speak) and a request/response
API (`response.create` = "produce a response", which pressures speech — though empty *is* reachable,
seen pre-arrival). Seam cadence over-credits GPT's restraint; every-tick may over-penalize it. The
honest framing: report **both** cadences and label the gate explicitly. This motivates a future
**lightweight trigger model** (a small "should-anyone-speak-now?" gate) as the fair, deployable
middle ground between hardcoded seams and every-second polling.

## 2. Two distinct problems (do not conflate)

The run shows the "held-result on one channel" task decomposes into two largely independent abilities:

| | What it is | MiniCPM-o | GPT-4o |
|---|---|---|---|
| **(A) Delivery judgment** | decide deliver / defer / drop, when, in what form, ordering | fails — bimodal, not promptable | works (0.82) |
| **(B) Floor mechanics + surfacing** | actually *produce* a clean "surface the note" turn at the right moment, and yield the floor on a user barge-in | fails (Mode-B duplex backchannels; gate trade-off below) | split: good *timing*, no *restraint* — delivers on time but cries wolf every tick under a fair cadence (§1b) |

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
- **Cadence matrix (§1b follow-up):** run both models × {gated decision points, every-second} as a 2×2,
  to disentangle *delivery judgment* from *decision cadence*. "Gated" = decide only at candidate
  moments (today: hardcoded seam rules; future: a small learned **trigger model** — "should anyone
  speak now?"); "every-second" = decide every tick. Hypothesis: gating curbs GPT's cried-wolf at low
  cost and is the deployable middle ground; MiniCPM stays silence-biased under both. Report delivery
  rate, urgent-miss, **cried-wolf**, and spoke-rate per cell, with the gate labelled. (GPT API cost is
  negligible — ~$0.01–0.05 per every-tick case; the full 32×k×2 matrix is single-digit dollars.)
