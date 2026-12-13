# Agreement report

Human scores in `data/replies.csv` were frozen before any LLM-judge run for this repo. The judge has not been run yet unless a judge section appears below.

## Summary

| Scorer | Valid | Invalid | Exact match | Within one point | Cohen's kappa | Mean abs. error |
|---|---:|---:|---:|---:|---:|---:|
| Keyword scorer | 40 | 0 | 50.0% | 70.0% | 0.182 | 0.90 |

## LLM judge

Not run yet. No judge model or API key has been chosen for this repo, so there are no judge scores, no judge confusion table, and no judge findings to report. `judge.py` reads `JUDGE_API_KEY` / `JUDGE_MODEL` from the environment and refuses to invent scores without them.
