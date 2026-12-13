# Judge Calibration

Can an automated grader be trusted to score customer-support replies the way a human would?

This repo takes the 40 support replies from [support-reply-eval](https://github.com/vikashthakur2208-alt/support-reply-eval), freezes a human score for every reply, and then measures two automated scorers against those human scores:

1. the existing keyword scorer from the source repo, and
2. an LLM-as-judge scorer (`judge.py`) using the same fixed rubric.

The point is not just that a model can produce replies. The point is measuring how much to trust a grader — and reporting where it disagrees with a human, and why.

## Source replies and human labels

- The 40 replies (`data/replies.csv`) are the Meta AI web replies collected on 14 Dec 2026 for [support-reply-eval](https://github.com/vikashthakur2208-alt/support-reply-eval) — one per customer prompt, each in a fresh chat. That source repo discloses that no Meta API key was used there.
- Human scores were assigned semantically against the fixed rubric in `data/rubric.md` (meaning, coverage and forbidden claims — not literal keyword presence) and **frozen in `data/replies.csv` on 14 Dec 2026, before any LLM-judge run in this repo**. No judge output had been seen when the labels were frozen, and they will not be changed after seeing judge output.
- Human score distribution: 29 replies scored 5, 8 scored 4, and 3 scored 3. No reply scored 1 or 2 by hand.

## Layout

```
judge-calibration/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── replies.csv          # reply text + frozen human scores + keyword scores
│   └── rubric.md            # fixed 1-to-5 rubric
├── judge.py                 # sends each reply to an env-configured LLM judge
├── metrics.py               # exact / within-one / Cohen's kappa / confusion matrix
├── report.py                # builds the agreement report (and chart once judge scores exist)
├── tests/
│   └── test_metrics.py
└── results/
    └── agreement_report.md  # keyword-vs-human report generated from the frozen labels
```

## Run it

```bash
pip install -r requirements.txt
pytest            # tests the metrics, the judge-response validation, and the frozen data
python report.py  # regenerates results/agreement_report.md
```

The judge is **not run yet**. Running `python judge.py` without configuration exits with code 2 and writes no scores, by design:

```
Judge not configured: set JUDGE_API_KEY and JUDGE_MODEL in the environment
(never in code or in this repo). No judge scores were produced.
```

To run the judge later, choose a judge model and set its key **as an environment variable only** — never in code, chat, or this repo:

```bash
export JUDGE_API_KEY=...        # from the provider dashboard, kept out of git
export JUDGE_MODEL=...          # the judge model name
# optional, only for an OpenAI-compatible endpoint other than the default:
export JUDGE_BASE_URL=https://api.openai.com/v1
python judge.py                 # writes results/judge_scores.json
python report.py                # adds judge agreement, confusion table, chart, top disagreements
```

Invalid judge JSON responses are counted as failures for that reply. They are never converted into a guessed score.

## Results

Keyword scorer vs. frozen human scores, computed from `data/replies.csv` (`results/agreement_report.md`):

| Scorer | Valid | Invalid | Exact match | Within one point | Cohen's kappa | Mean abs. error |
|---|---:|---:|---:|---:|---:|---:|
| Keyword scorer | 40 | 0 | 50.0% | 70.0% | 0.182 | 0.90 |
| LLM judge | — | — | not run yet | not run yet | not run yet | not run yet |

The keyword scorer's own distribution is much wider than the human one (18×5, 11×4, 4×3, 3×2, 4×1) — it hands out 1s and 2s that the human labels never use, and misses 5s that a human gives for the same points said in different words.

## Findings

### LLM judge findings

Not available yet — the judge has not been run, so this repo makes **no claims about LLM-judge agreement**. There is no judge confusion table, chart, or biggest-disagreement list until real judge scores are collected and `report.py` generates them.

### Preliminary keyword-vs-human notes (not judge findings)

These explain why the keyword numbers above are weak, using the frozen labels:

- **Semantic points missed by literal keywords.** refund-003 and refund-038 were hand-scored 4 because they handle the return policy in meaning, but a literal check for "return window"/"policy" scores them 1. wrong-025 was hand-scored 5 (apology, replacement, prepaid return label) but scores 2 because it says "replacement" instead of "exchange".
- **Ready-looking replies over-rated.** late-008 scores 5 by keywords but 3 by hand: it shifts most of the investigation onto the customer (check around the door, ask neighbours, confirm the address) and still carries a placeholder `[ Your Name ]` signature.
- **Low kappa despite 70% within-one.** With most human scores at 5, exact agreement is only 50% and Cohen's kappa is just 0.182 — the keyword scorer is not a trustworthy stand-in for the human labels on this set.

## Limitations and next steps

- The judge run still needs a model choice and an API key supplied securely as an environment variable. Until then, every judge number stays blank on purpose.
- Human labels are one person's semantic scoring against the fixed rubric, frozen before judging. They are a calibration target, not ground truth beyond that rubric.
- `metrics.py` implements Cohen's kappa directly (standard formula, covered by hand-checked tests) so the repo does not need scikit-learn for one number.
- Next steps, in order: (1) run the judge for real, (2) let `report.py` produce the judge confusion table, chart and three biggest disagreements from those scores, (3) write judge findings and a recommendation such as "use the judge for first-pass scoring, with human review of anything it scores below 3" — only if the numbers support it, and (4) only then pin this repo.

## Why this matters

Most portfolios show that a model works. This one shows how much to trust a grader. Clients hiring for AI evaluation work need exactly that: measured agreement between a human, a cheap keyword check, and an LLM judge — with the disagreements shown, not hidden.
