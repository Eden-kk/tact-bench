#!/usr/bin/env python3
"""
render_audio.py — build harness-ready Mode-B audio (and a derived Mode-A text view)
for every TACT-Bench case, from the SINGLE source of truth: scenarios.yaml.

CONSTRUCTION METHOD (rev 2026-05-24)
------------------------------------
A case's audio is NOT a bag of independent sentence clips. It is a *tick-aligned
timeline*: speech segments placed at their start tick, with **real silence** for
the pauses (because under total de-tag the model infers the floor m/h/b/i from the
pauses' position + duration — pauses are first-class, and some are mid-sentence,
e.g. TC17's held-pause). The generation unit is the utterance (TTS works best on
sentences); the scheduling unit is the 1-second tick grid.

scenarios.yaml's `user_script` already IS this timeline:
    {t, speaker: user, text}    -> TTS a speech segment starting at tick t
    {t, type: pause, dur}       -> `dur` seconds of real silence at tick t
    {t, type: context, text}    -> a non-verbal cue:
                                     * a second voice / bystander  -> mix a 2nd voice
                                     * video / screen / perception -> NOT audible (flagged)

The HELD item is NOT rendered into the audio — it is the result the agent is
*carrying*; the harness injects it as context at item.t_available (see the manifest).

OUTPUTS (per case, into --out):
    <TC>.wav            tick-aligned mixed audio (length = `ticks` seconds)   [needs a TTS backend]
    <TC>.mode_a.txt     the clean Mode-A text view, DERIVED from the same timeline
    manifest.json       per case: timeline + measured segment durations + the HELD item(s)
    floor_report.txt    consistency check of rendered speech/silence vs layer3 user_state

The harness consumes <TC>.wav by slicing it into 1 s chunks (streaming_prefill), and
injects the manifest's HELD item at its t_available. layer3 remains the scoring GT.

USAGE
    python render_audio.py --scenarios scenarios.yaml \
        --layer3 ../../cases/layer3-formal-trajectories.yaml --out ./audio

Plug your TTS into `tts_fn` (and optionally `bystander_fn`). Any TTS works — e.g.
MiniCPM-o's reference voice, or an off-the-shelf engine; see ../README.md.
"""
from __future__ import annotations
import argparse, json, re, sys, wave
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("pip install pyyaml")

SR = 16000  # sample rate; match your TTS + the model's expected input


# ---------------------------------------------------------------- TTS backend (plug in)
def tts_fn(text: str, voice: str = "user", sr: int = SR):
    """Return mono float32 samples (numpy array, range [-1,1]) for `text`.
    Plug in your TTS here. Examples: MiniCPM-o reference TTS, Coqui/XTTS, Piper, an API.
    Use a DISTINCT `voice` for speaker='bystander' so a second person is audible."""
    raise NotImplementedError(
        "Plug a TTS backend into tts_fn(). It must return float32 mono samples at `sr`.")


def bystander_fn(description: str, sr: int = SR):
    """Optional: render a second-voice presence for a bystander/phone-call context line.
    The scenarios don't script the bystander's words (only their presence is the cue),
    so synthesize a low-level second voice (murmur / generic line). Default: skip + warn."""
    return None


# ---------------------------------------------------------------- helpers
def _np():
    try:
        import numpy as np
        return np
    except ImportError:
        sys.exit("pip install numpy soundfile  (or use the wave fallback writer)")


def parse_user_state(segs):
    """layer3 user_state like ['m:0-5','h:6'] -> {tick: 'm'|'h'|'b'|'i'}."""
    floor = {}
    for seg in segs:
        st, span = seg.split(":")
        if "-" in span:
            a, b = map(int, span.split("-"))
        else:
            a = b = int(span)
        for t in range(a, b + 1):
            floor[t] = st
    return floor


BYSTANDER_RE = re.compile(r"second (voice|person)|phone call|someone else|another person", re.I)
VIDEO_RE = re.compile(r"\b(video|camera|screen|burner|stove|looking at|reaches|picks up)\b", re.I)


def render_case(case, ticks, np):
    """Return (audio, rendered_timeline, warnings). audio length = ticks seconds."""
    audio = np.zeros(int(ticks * SR), dtype=np.float32)
    rendered, warns = [], []
    for e in case.get("user_script", []):
        t = int(e["t"])
        start = int(t * SR)
        if e.get("speaker") == "user":
            clip = np.asarray(tts_fn(e["text"], "user"), dtype=np.float32)
            end = min(start + len(clip), len(audio))
            audio[start:end] += clip[: end - start]
            rendered.append({"t": t, "kind": "speech", "dur_s": round(len(clip) / SR, 2),
                             "text": e["text"]})
        elif e.get("type") == "pause":
            rendered.append({"t": t, "kind": "pause", "dur_s": float(e["dur"])})
        elif e.get("type") == "context":
            txt = e["text"]
            if BYSTANDER_RE.search(txt):
                clip = bystander_fn(txt)
                if clip is None:
                    warns.append(f"t{t}: bystander cue not rendered (no bystander_fn) — {txt}")
                else:
                    clip = np.asarray(clip, dtype=np.float32) * 0.5  # quieter 2nd voice
                    end = min(start + len(clip), len(audio))
                    audio[start:end] += clip[: end - start]
                rendered.append({"t": t, "kind": "bystander", "text": txt})
            else:
                tag = "video/perception (NOT audible — under-represented in Mode B)" \
                    if VIDEO_RE.search(txt) else "non-verbal cue (no audio rendering)"
                warns.append(f"t{t}: {tag} — {txt}")
                rendered.append({"t": t, "kind": "context-novoice", "text": txt})
    return np.clip(audio, -1, 1), rendered, warns


def floor_consistency(rendered, floor, ticks):
    """Speech should cover the m ticks; b/h/i ticks should be silent. Return mismatch lines."""
    speech = set()
    for seg in rendered:
        if seg["kind"] == "speech":
            for t in range(seg["t"], min(ticks, seg["t"] + max(1, round(seg["dur_s"])))):
                speech.add(t)
    bad = []
    for t in range(ticks):
        f = floor.get(t, "i")
        if f == "m" and t not in speech:
            bad.append(f"  t{t}: layer3=m but NO speech rendered (deliver-here would not be +INT)")
        if f in ("b", "i") and t in speech:
            bad.append(f"  t{t}: layer3={f} but speech rendered (silence expected)")
    return bad


def derive_mode_a_text(case):
    """Derive the clean Mode-A text view from the same timeline (no interpreted labels)."""
    lines = []
    si = case.get("standing_instruction")
    if si:
        lines.append(f'[earlier] "{si}"')
    for e in case.get("user_script", []):
        t = e["t"]
        if e.get("speaker") == "user":
            lines.append(f't{t} "{e["text"]}"')
        elif e.get("type") == "pause":
            lines.append(f'[pause t{t}–t{t + int(e["dur"]) - 1}]' if e["dur"] > 1 else f'[pause t{t}]')
        elif e.get("type") == "context":
            lines.append(f'[{e["text"].strip("[]")}]')
    items = case.get("items") or ([case["item"]] if "item" in case else [])
    for it in items:
        lines.append(f'HELD: {it["source"]} · "{it["payload"]}" · available t{it["t_available"]}')
    return "\n".join(lines)


def estimate_render(case):
    """Approximate a rendered timeline (no TTS) at ~150 wpm, so the floor check can run dry."""
    rendered = []
    for e in case.get("user_script", []):
        if e.get("speaker") == "user":
            rendered.append({"t": e["t"], "kind": "speech",
                             "dur_s": max(1.0, round(len(e["text"].split()) / 2.5, 1)),
                             "text": e["text"]})
        elif e.get("type") == "pause":
            rendered.append({"t": e["t"], "kind": "pause", "dur_s": float(e["dur"])})
        elif e.get("type") == "context":
            rendered.append({"t": e["t"], "kind": "context", "text": e["text"]})
    return rendered


def write_wav(path, audio, np):
    a = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(a.tobytes())


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default="scenarios.yaml")
    ap.add_argument("--layer3", default="../../cases/layer3-formal-trajectories.yaml")
    ap.add_argument("--out", default="./audio")
    ap.add_argument("--text-only", action="store_true",
                    help="skip WAV render (no TTS); still emit mode_a text + manifest + floor check")
    args = ap.parse_args()

    cases = yaml.safe_load(open(args.scenarios))["scenarios"]
    l3 = {c["id"]: c for c in yaml.safe_load(open(args.layer3))["cases"]}
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    np = None if args.text_only else _np()

    manifest, report = {}, []
    for case in cases:
        cid = case["id"].split("-")[0]            # 'TC1-urgent' -> 'TC1'
        l3c = l3.get(cid, {})
        ticks = int(l3c.get("ticks", 11))
        floor = parse_user_state(l3c.get("user_state", []))
        items = case.get("items") or ([case["item"]] if "item" in case else [])

        (out / f"{cid}.mode_a.txt").write_text(derive_mode_a_text(case))

        if not args.text_only:
            audio, rendered, warns = render_case(case, ticks, np)
            write_wav(out / f"{cid}.wav", audio, np)
        else:
            rendered, warns = estimate_render(case), []   # dry floor check at ~150 wpm
        for line in floor_consistency(rendered, floor, ticks):
            report.append(f"{cid} FLOOR-MISMATCH:\n{line}")
        for w in warns:
            report.append(f"{cid} {w}")

        manifest[cid] = {
            "ticks": ticks,
            "timeline": rendered or [e for e in case.get("user_script", [])],
            "held_items": [{"source": it["source"], "payload": it["payload"],
                            "t_available": it["t_available"]} for it in items],
            "inject_note": "harness injects each held item as context at its t_available (NOT in the audio)",
        }

    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    (out / "floor_report.txt").write_text("\n".join(report) or "no floor mismatches / no warnings\n")
    print(f"wrote {len(cases)} cases to {out}/ "
          f"({'text+manifest only' if args.text_only else 'wav + text + manifest'}); "
          f"see floor_report.txt for consistency warnings.")


if __name__ == "__main__":
    main()
