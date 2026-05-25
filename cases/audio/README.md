# Mode-B scenario audio

Pre-rendered audio for the 32 TACT-Bench cases — the input a **Mode-B** (audio-native)
model consumes.

- `TC1.wav … TC32.wav` — one per case, **16 kHz mono PCM**, sliced by the harness into
  1-second ticks and fed causally (one chunk per tick).
- `manifest.json` — per-case timeline: speech segments (start tick, duration, text),
  total ticks, and held-item arrival ticks. This is the source for Appendix A.1 of the
  results report.

**Important:** the held items are **not** in the audio. Each `.wav` contains only the
**user's** side (speech + pauses). The held item is delivered to the model separately, as
a context note at its arrival tick (see `docs/tact-bench-held-result-report.md`,
Appendix C and D.5). So these renders carry the floor/timing signal the model must read,
not the thing it must decide whether to surface.

**Provenance / regeneration:** rendered deterministically from the scenario specs
(`cases/layer1-prose.md` / `layer2-semistructured.yaml` / `layer3-formal-trajectories.yaml`)
with a pinned TTS, so they are reproducible build artifacts rather than hand-authored
audio. Re-rendering the specs reproduces these files.
