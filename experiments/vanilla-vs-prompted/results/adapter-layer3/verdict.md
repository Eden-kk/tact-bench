Deterministic mechanical scoring (no LLM judge), 28 cases / 35 items. Four arms: `vanilla`, `prompted` (2a), `monitor_stream` (2b), and `audio` (prompted policy, per-tick probe fed as **audio** → text output).

The explicit per-tick silent `<monitor>` deliberation (**2b** = `monitor_stream`) lands ~even with the policy-prose prompt (**2a** = `prompted`) on the *deliver/defer/drop decision*, but is markedly better at *form*:

- **action_accuracy:** prompted 0.54 ≈ monitor 0.49 ≈ audio 0.51 (all ≫ vanilla 0.34; ceiling 1.0).
- **urgent_miss:** 0.00 for prompted / monitor / audio — every urgent item caught; the per-tick decode did **not** push the model off-deadline at these tick counts (vanilla 0.45).
- **form_accuracy:** prompted 0.39 → **monitor 0.76** — the silent deliberation nearly doubles correct-form delivery (exact-correct 8 → 13; wrong_form 11 → 4).
- **cried_wolf:** prompted 0.47 ≈ monitor 0.48 ≈ audio 0.52 — **none reduce over-delivery.** All still fire NOW on ~33–34 of 35 items.

This is exactly the doc's prediction: a serialized monitor stream relieves the **deliberation** side (decision quality — here, form selection) but not the **audible-capacity** side (restraint). 2b beats 2a on form at parity on the decision, while the single-channel over-delivery problem (cried_wolf ~0.48) is untouched by prompting — the fine-tune frontier.

**The audio arm** (same prompted policy, but the per-tick probe is *spoken* to the model and only the text decision is read back) shows that **routing the decision through audio does not collapse it**: action_accuracy 0.51 ≈ prompted 0.54, urgent_miss still 0.00. Notably its form_accuracy (0.56) sits *above* the prompted text arm (0.39) and below the monitor stream (0.76); cried_wolf (0.52) is marginally worse than prompted (0.47). Read cautiously — this is a single run and earlier LLM-judge runs showed run-to-run shift; the headline is *no large text→audio penalty on the decision*, not a precise audio>text form claim. The over-delivery (cried_wolf) ceiling holds across all four arms.

Caveats: Layer-3 gt is v1, pending human validation (cases/README §4c); structured per-tick probe, not real continuous streaming audio (the audio arm sends one spoken probe per item-tick — it measures audio-modality comprehension of the decision, not turn-taking); modality-gated cases (TC14/17/21–23) under-represented in a text-only-state run.
