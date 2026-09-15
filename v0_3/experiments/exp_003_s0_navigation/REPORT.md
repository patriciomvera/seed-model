# EXP-003 S0 navigation report

## Execution

The declared cohort completed on execution commit
`0a68de41904567e4a5618c86b23e5e3b68befef2`, using input identity
`459645fbac776831e9f5e17afb4b4942960129e72ee878993340b81040e7cc79`.
The resulting compressed evaluation payload has SHA-256
`308baa31b8598d69c977c2cb035b535ad41b523badb38852ab6f6dbe4682c5ed`.
The earlier preparation freeze `82120648a4fb0bbc6f324582b7e2ab9ce40d0751`
was superseded by the runner-integrity correction, not overwritten.

All 64 fresh cases and all four paired arms completed: 256 lifetimes at the
declared 512-transition horizon. The first foreground launch continued after
its host returned and assembled the payload. A concurrently launched resume
process reused its valid checkpoints and then refused to overwrite that payload
with `FileExistsError`; it changed no records. This preserved attempt history
does not affect the completed payload.

## Reserve results

The primary fixed-horizon endpoint is mean post-transition energy over 512
slots, with zero after terminal exhaustion. The primary paired contrast,
`recovery_local_spatial - recovery_local`, was **+0.0328677** (median
+0.0297661; 64 positive, 0 zero, 0 negative; stratified whole-case bootstrap
95% interval **[+0.0299307, +0.0362185]**).

| Contrast | Mean | Median | Positive / zero / negative | Bootstrap 95% interval |
|---|---:|---:|---:|---:|
| spatial − local | +0.0328677 | +0.0297661 | 64 / 0 / 0 | [+0.0299307, +0.0362185] |
| recovery − legacy | +0.0135869 | 0.0000000 | 10 / 52 / 2 | [+0.0024004, +0.0309022] |
| local − recovery | −0.0095810 | −0.0062370 | 10 / 0 / 54 | [−0.0127437, −0.0067324] |
| spatial − recovery | +0.0232867 | +0.0225677 | 64 / 0 / 0 | [+0.0224020, +0.0241803] |

| Arm | Mean reserve | Mean restricted lifetime | Horizon survivors |
|---|---:|---:|---:|
| legacy_rom | 0.9241543 | 509.90625 | 63 / 64 |
| recovery_rom | 0.9377412 | 512.0 | 64 / 64 |
| recovery_local | 0.9281602 | 512.0 | 64 / 64 |
| recovery_local_spatial | 0.9610279 | 512.0 | 64 / 64 |

## Mechanism use

The observer-only records show the installed recovery authority 30 times in
`recovery_rom`, 11 times in `recovery_local`, and once in the spatial arm. The
spatial arm recorded 2,051 positive-gain anchor acquisitions/replacements,
8,105 directed-return actions, 4,951 local-search actions, 100 entries into a
prior remembered region, and 2,051 feeding transitions. These counts show use
of the acquired destination and return authority; they do not by themselves
identify every meal as caused by recall.

## Comparison and limitations

EXP-002 is descriptive context only: it used different fresh cases, so EXP-003
case IDs are not matched to EXP-002. Under the same restricted-reserve endpoint,
EXP-003's contemporary legacy arm provides the relevant within-experiment
reference. The result supports higher fixed-horizon reserve for this installed
one-anchor spatial package in this ecology; it does not establish unlimited
survival, general navigation, biological realism, or a decomposition of the
package into independent causal effects.

Limitations remain: ideal odometry, one replaceable anchor, installed steering
and recovery, abundant uniform fixed food, a finite horizon, no added
memory-energy cost, and outcome-based scientific interpretation. The requested
horizon-survival and selected four-arm trajectory figures remain deferred;
available figures are `paired_reserve.svg` and `mean_energy.svg`.
