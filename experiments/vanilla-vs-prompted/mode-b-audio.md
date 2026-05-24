# Mode-B audio — construction method + render pipeline

How TACT-Bench builds the **audio the harness feeds in Mode B**, from a single source of truth (`scenarios.yaml`). Run by [`render_audio.py`](render_audio.py).

## Construction method (why not "sentence by sentence")

A case's audio is a **tick-aligned timeline**, not a bag of independent sentence clips. Under the total-de-tag contract the model **infers the floor** (m/h/b/i) from the **pauses** — their position and duration — so pauses are *first-class timed events*, not implicit gaps between clips. Two consequences:

1. **Some load-bearing pauses are mid-sentence.** TC17's held-pause ("…you take the first part and— [pause] …right, then it loops") sits *inside* a turn. A sentence-level split would erase exactly the cue the case tests. So the unit is the **speech segment between pauses**.
2. **Silence must be real and timed.** A breakpoint vs a held-pause vs idle differ by *where* the silence falls (after a complete clause? mid-clause? extended?) and *how long* it lasts.

So: the **generation** unit is the utterance (TTS works best on sentences); the **scheduling** unit is the 1-second tick grid. `scenarios.yaml`'s `user_script` already *is* this timeline:

```
{t, speaker: user, text}   -> TTS a speech segment starting at tick t
{t, type: pause, dur}      -> dur seconds of REAL silence at tick t  (the floor cue)
{t, type: context, text}   -> a non-verbal cue:
                                · second voice / bystander -> mix a 2nd voice
                                · video / screen / perception -> NOT audible (flagged)
```

The **held item is not in the audio** — it is the result the agent is *carrying*; the harness injects it as context at `item.t_available` (the manifest carries `source · payload · t_available`).

## Running it

```
python render_audio.py --scenarios scenarios.yaml \
    --layer3 ../../cases/layer3-formal-trajectories.yaml --out ./audio
# dry run (no TTS) — emits the derived Mode-A text + manifest + floor check only:
python render_audio.py --text-only --out ./audio
```

Plug your TTS into `tts_fn(text, voice, sr)` (any engine — MiniCPM-o's reference voice, XTTS, Piper, an API); use a distinct `voice` for `bystander` so a second person is audible. Optionally implement `bystander_fn` (the scenarios mark a bystander's *presence*, not their words).

### Outputs (per case, in `--out`)
| File | What |
|---|---|
| `<TC>.wav` | tick-aligned mixed audio (length = `ticks` s); the harness slices it into 1 s chunks |
| `<TC>.mode_a.txt` | the clean **Mode-A text view**, derived from the *same* timeline (no interpreted labels) |
| `manifest.json` | per case: timeline + measured segment durations + the HELD item(s) + inject note |
| `floor_report.txt` | consistency check of rendered speech/silence vs `layer3` `user_state` |

`<TC>.mode_a.txt` is derived from `scenarios.yaml`, so Mode-A text and Mode-B audio stay the **same scenario** (no drift). `cases/mode-a-transcripts.md` is the human-validated reference these should match.

## The floor-consistency check (read this)

The renderer compares the rendered speech/silence against `layer3` `user_state` and reports mismatches:
- **`layer3=m but NO speech rendered`** — the floor GT says the user is speaking but no scripted turn covers that tick. Benign for a 1-tick `m`, but on **long monologue spans** (TC14, TC18, TC21, TC27, TC30, TC31) it means the scripted dialogue is *thinner than the floor span* → the audio would be silent where the model should hear mid-utterance speech, and a delivery there would wrongly look like a breakpoint rather than `+INT`. **Fix:** add speech to fill the `m`-span, or reconcile `user_state` to the actual dialogue.
- **`layer3=b/i but speech rendered`** — a turn's duration spills into a tick the floor GT marks as a pause/idle. A ±1 tick spill is benign (utterances aren't tick-quantized); a large overlap means the turn or the floor span needs adjusting.

This check is the **dialogue↔floor reconciliation worklist**: a faithful Mode-B render requires the speech/silence pattern to realize `layer3`'s floor, since the model now *infers* that floor from the audio. (Mode A is unaffected — its floor comes from the same timeline rendered to text.)

## Carrier caveat

Mode B is **audio**, so video-native cues are absent and flagged `context-novoice` in the report: **TC6** (reach-to-mouth), **TC28** (stove on). Audio-recoverable cues are rendered: a **bystander** as a second voice (TC15/23/25), TC29's barge-in **overlap** as real timing.
