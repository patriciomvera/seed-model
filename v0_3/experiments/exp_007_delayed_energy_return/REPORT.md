# EXP-007 evaluation report

## Coverage

The final compatible identity is `76a1ee93b924253260739c0973f4cd46683e3b9cf0e33b6b6e20d02874cfe46b`. All **384/384** declared cells were collected: 64 fresh paired bundles, balanced 32 original/32 reflected, two conditions, and three arms. Earlier cache identities were excluded. The assembled payload is [evaluation.json.gz](results/evaluation.json.gz) and the fixed analysis is [analysis.json](results/analysis.json).

## Primary result

The predeclared full-horizon moving_slow restricted-reserve contrast, relative_delayed minus relative_short, was **-0.049811**, with 10,000 whole-case reflection-stratified bootstrap draws (seed `202610030701`) and descriptive 95% interval **[-0.110324, 0.008844]**. The paired counts were **18 positive / 17 tied / 29 negative**.

This does not support a reserve advantage for the delayed-return package. The negative estimate, including its adverse second-window result, is retained as an unfavorable outcome.

## Outcomes

| Condition | Arm | Mean reserve | Survivors | Captures | No capture | Mean first capture |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| static_small | short | 0.512464 | 26 | 863 | 5 | 40.58 |
| static_small | delayed | 0.514475 | 26 | 865 | 6 | 39.21 |
| static_small | frozen | 0.480339 | 23 | 807 | 6 | 39.21 |
| moving_slow | short | 0.449997 | 18 | 686 | 7 | 38.47 |
| moving_slow | delayed | 0.400186 | 16 | 578 | 6 | 39.60 |
| moving_slow | frozen | 0.420148 | 19 | 624 | 6 | 39.60 |

Delayed had fewer moving_slow captures and survivors than short and frozen. Capture count, survival, waiting, or later behavior alone are not evidence of learning.

## Secondary results

Delayed minus frozen was -0.019962 [-0.067141, 0.025309] in moving_slow and 0.034136 [-0.022144, 0.090165] in static_small. Delayed minus short was 0.002011 [-0.066649, 0.072550] in static_small. Moving_slow delayed-minus-short windows were W1 -0.013366, W2 -0.068872 [-0.138762, -0.002324], W3 -0.082390, and W4 -0.034614. Full secondary intervals and paired counts are in `analysis.json`.

## Mechanism evidence and limitations

The delayed treatment changes return definition, temporal window, and retention together; it does not isolate any one parameter or establish biological equivalence. It uses only actual capped bodily-energy changes. Pending observations advance on every physical transition, terminal observations close at observed duration, and horizon-incomplete observations are censored (mean 5.67 static and 3.58 moving pending returns per delayed life). The records contain selector eligibility, alternatives/scores, exploration, pending counts, updates, poses, and prey state, but cannot prove causal credit, useful waiting, predictive interception, an explicit sequence policy, or learned hunting. A non-exploratory action can be neutral or tie-broken rather than acquired-value driven.
