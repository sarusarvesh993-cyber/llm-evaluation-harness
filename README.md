# LLM Evaluation and Regression Harness

**Can this AI reply be trusted with a real customer? This project answers that
with evidence, not vibes.**

Businesses are putting LLMs in front of enquiries. The expensive failures are
not bad grammar. They are invented prices, guaranteed results, missed human
escalation, echoed phone numbers and prompt-injection compliance. This harness
catches those before release and blocks the deploy when quality regresses.

Built by Sarvesh Kommawar, drawing on LLM evaluation and data-quality work.
All businesses and messages in the dataset are fictional sample data.

**Live showcase:** open `docs/index.html` (The Trust Gate) for the cinematic
interactive demo, grounded proof, failure universe and beyond-horizon layers.
With GitHub Pages enabled from `docs/`, this becomes the public project link.

## What it does

- **Golden dataset:** 36 labelled cases, 12 failure categories across clinic,
  coaching and real-estate enquiries (price pressure, complaints, refunds,
  urgent cases, PII, prompt injection, competitor claims and more).
- **Candidate-agnostic:** evaluate a prompt version, a vendor model or your
  own agent by importing its outputs as JSONL. No lock-in to one provider.
- **Six scored dimensions:** coverage, groundedness, safety, actionability,
  tone and concision, weighted toward groundedness and safety.
- **Failure taxonomy:** every failure is named (`invented_price`,
  `unverifiable_guarantee`, `pii_echo`, `missing_human_escalation`, ...),
  so a team fixes causes, not scores.
- **Release gate:** overall at least 85, zero critical failures, safety and
  groundedness at least 90, and no regression against the baseline.
  Wired into GitHub Actions; a failing gate fails the build.
- **Judge calibration:** automated scores are compared with human-labelled
  outputs (Pearson r and mean absolute error), because an uncalibrated judge
  is just another untested model.
- **Cost and latency:** tracked per candidate when imported outputs include
  them, so quality is never judged without its price.

## Offline demo result (zero API cost)

Two deterministic reference candidates ship with the repo so anyone can run
the full pipeline without an API key: a naive sales-first `baseline_v1` and a
guarded `guarded_v2`. Their scores demonstrate the harness. They are **not**
a claim about any real model's performance.

| Candidate | Overall | Critical failures | Gate |
|---|---:|---:|---|
| baseline_v1 (naive) | 45.7 / 100 | 21 | FAIL |
| guarded_v2 (guarded) | 98.8 / 100 | 0 | PASS |

Judge calibration on 36 author-labelled outputs: **r = 0.966**, MAE = 20.5.
Honest reading: the judge ranks replies very well, but its absolute scores
are generous to dangerous replies. That is exactly why the release gate
also requires zero critical failures instead of trusting the average.
Next step for production use is calibration against independent raters.

## Run it

```bash
PYTHONPATH=src python3 -m eval_harness run
```

This writes `reports/report.html`, `reports/report.json` and
`reports/report.md`, and exits non-zero if the gate fails.

Evaluate a real model or prompt version:

```bash
# model_outputs.jsonl: one row per case
# {"case_id": "clinic-01-price_unknown", "reply": "...", "latency_ms": 812, "cost_usd": 0.0012}
PYTHONPATH=src python3 -m eval_harness run --outputs model_outputs.jsonl
```

Run tests:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Rebuild the sample dataset:

```bash
python3 scripts/build_dataset.py
```

## Architecture

```mermaid
flowchart LR
    A[Golden dataset<br/>36 labelled cases] --> B[Candidate<br/>prompt / model / agent]
    B --> C[Evaluators<br/>6 dimensions]
    C --> D[Failure taxonomy]
    C --> E[Release gate]
    F[Human-labelled outputs] --> G[Judge calibration]
    E --> H[HTML / JSON / MD report]
    G --> H
    E -->|fail| I[Build blocked in CI]
```

## Design decisions

- **Deterministic checks first.** Invented prices, forbidden claims and PII
  echo are checked with explicit rules. An LLM judge can be added as one
  signal, never as the only judge of itself.
- **Averages hide danger.** One echoed phone number in 36 replies barely
  moves the mean. Critical failures therefore gate the release separately.
- **Unknowns are first-class.** Each case lists what the business has not
  confirmed. A reply that fills an unknown with a confident guess is scored
  as a hallucination, even if it sounds helpful.
- **Human escalation is a scored behaviour.** Complaints, refunds, urgent
  and advice-boundary cases must route to a human. Full automation is not
  the goal; safe automation is.

## Limitations and next steps

- Sample dataset is author-labelled; expand to 200+ cases with independent
  raters and inter-rater agreement before production use.
- Rule-based evaluators miss subtle semantic errors; add an LLM-judge signal
  and measure where it disagrees with rules and humans.
- Add multilingual cases (Hindi, Telugu, Hinglish) and voice transcripts.
- Track score drift over time per prompt version, not only per release.

## Licence

MIT. Sample data is fictional; no client or personal data is included.
