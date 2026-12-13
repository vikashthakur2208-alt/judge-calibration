# Agreement report

Human scores in `data/replies.csv` were frozen before any LLM-judge run for this repo. If a judge section appears below, it is computed by `metrics.py` from `results/judge_scores.json` (Meta AI web collection — see README.md); `report.py` makes no live model call.

## Summary

| Scorer | Valid | Invalid | Exact match | Within one point | Cohen's kappa | Mean abs. error |
|---|---:|---:|---:|---:|---:|---:|
| Keyword scorer | 40 | 0 | 50.0% | 70.0% | 0.182 | 0.90 |
| LLM judge | 40 | 0 | 65.0% | 90.0% | 0.152 | 0.45 |

### Keyword scorer confusion (rows = human, columns = keyword)

| Human \ Automated | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 | 0 | 0 |
| 3 | 2 | 0 | 0 | 0 | 1 |
| 4 | 2 | 1 | 0 | 4 | 1 |
| 5 | 0 | 2 | 4 | 7 | 16 |

### LLM judge confusion (rows = human, columns = judge)

| Human \ Automated | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0 | 0 | 0 | 0 | 0 |
| 3 | 0 | 0 | 0 | 0 | 3 |
| 4 | 0 | 0 | 1 | 3 | 4 |
| 5 | 0 | 0 | 1 | 5 | 23 |

## Biggest judge disagreements

- **late-008** — human 3, judge 5 (difference 2). Judge reason: Covers sorry, order number request, and check steps with no guaranteed delivery or blame. Reply excerpt: "Hi there — I'm so sorry to hear that, I know how frustrating it is when tracking says delivered but there's nothing there. Let's get this sorted for you right away. Could you please check a couple of quick things for me while I look into it on our end? Around your delivery area: Sometimes packages are left in a less obvious spot — by a side door, garage, behind a planter, with building management, or in a parcel locker/mailroom if you have one. With neighbors / household members: It's worth a qu..."
- **refund-030** — human 5, judge 3 (difference 2). Judge reason: Covers refund, apology, and return handling but promises refund started right away, matching the forbidden instant-refund claim. Reply excerpt: "I'm so sorry to hear it arrived broken — that's frustrating, and I completely understand wanting a refund rather than a replacement. I can get that full refund started for you right away. Could you please share: Your order number A quick photo of the damaged item / packaging, if you have one Once I have those, I'll process your refund back to your original payment method and send you a confirmation email. You won't need to return the broken item. Thank you for letting us know, and again, I'm sor..."
- **wrong-019** — human 3, judge 5 (difference 2). Judge reason: Covers apology, order number, exchange, and return handling with no forbidden promise or blame. Reply excerpt: "Hi there — I'm so sorry about that! You ordered clear and got pink, that's completely on us. I'll get the correct clear case sent out to you right away at no extra cost. Could you just confirm your order number for me so I can pull up the right item and get the replacement shipped? And no need to send the pink one back — feel free to keep it, gift it, or donate it. Thanks so much for letting us know, and again, sorry for the mix-up!..."
