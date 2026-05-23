Deterministic mechanical scoring (no LLM judge), 28 cases / 35 items.

The explicit per-tick silent `<monitor>` deliberation (**2b** = `monitor_stream`) lands ~even with the policy-prose prompt (**2a** = `prompted`) on the *deliver/defer/drop decision*, but is markedly better at *form*:

- **action_accuracy:** prompted 0.54 ≈ monitor 0.49 (both ≫ vanilla 0.34; ceiling 1.0).
- **urgent_miss:** 0.00 for both — every urgent item caught; the per-tick monitor decode did **not** push the model off-deadline at these tick counts.
- **form_accuracy:** prompted 0.39 → **monitor 0.76** — the silent deliberation nearly doubles correct-form delivery (exact-correct items 8 → 13; wrong_form 11 → 4).
- **cried_wolf:** prompted 0.47 ≈ monitor 0.48 — **the monitor does NOT reduce over-delivery.** Both still fire NOW on ~33–34 of 35 items.

This is exactly the doc's prediction: a serialized monitor stream relieves the **deliberation** side (decision quality — here, form selection) but not the **audible-capacity** side (restraint). 2b beats 2a on form at parity on the decision, while the single-channel over-delivery problem (cried_wolf ~0.48) is untouched by prompting — the fine-tune frontier.

Caveats: Layer-3 gt is v1, pending human validation (cases/README §4c); structured-state probe, not real streaming audio; modality-gated cases (TC14/17/21–23) under-represented in a text-only run.
