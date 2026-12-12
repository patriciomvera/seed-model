# Seed v0.5 · EXP-003 | From internal reserves to hunting

Exploratory protocol, 2026-12-12. Parent [bb5a405](https://github.com/patriciomvera/seed-world-model/tree/bb5a405eb6a1b9d8d0ef33f5f4e5a283dfb0573b). Record this design before running the evaluation. Earlier experiments are known.

**Question.** Can a finite internal energy supply bridge a delay in access to prey? Does delivering it gradually change outcomes compared with giving the same total energy immediately?

## Intervention

Use one autonomous larva in each world. This isolates the transition to external feeding from competition. Keep the five-larva pilot's 12 × 10 arena, fixed body, two moving prey, inherited L controller, empty initial memory, orientation, movement, mouth contact, basal demand of 1/256 per active step, capacity 1, prey yield 0.25, eight unavailable steps after capture and 1,024-step horizon. Use the random return rule of EXP-002 with a new case namespace. No targeted opening. No growth, age bonus, forced meal, change in instinct or direct access to prey identity.

| Profile | Usable reserve at start | Internal pool at start | Fasting exhaustion |
| --- | ---: | ---: | ---: |
| B · Baseline | 0.75 | 0 | 192 |
| Y · Yolk | 0.75 | 0.25 | 256 |
| U · Up front | 1 | 0 | 256 |

At each live step the controller uses the previous usable reserve. The internal pool pays up to the basal demand for that step, then the remaining debit comes from usable energy. Take food only through physical capture, cap usable energy, then test exhaustion. Y uses its last internal unit on step 64. A meal on that step overlaps yolk support. Adjust the controller's basal correction to the actual debit against usable energy. The internal payment must create neither associative credit nor a new food-place memory. Track external energy lost at the cap. These constants are engineering settings in simulation units.

Withhold both prey for the first D completed steps. Set D to 0, 32, 64, 96, 128, 160, 192 or the full horizon (never). Absent prey have no sensory or physical effect. Both appear before sensing at step D+1 if the larva is alive. Use the same starting phases at release across delays. Match later random phases by case, prey and return ordinal. The larva moves while waiting. Prey access, first capture and first absorbed energy are distinct. Stop recording at death. No restart or postmortem observations.

## Matched cases and analysis

Use 16 fresh cases from the original pose and prey generator. For each partition exp003-eval-00 through exp003-eval-07 take both generated cases in order, one red and one green, always retaining slot 1 and its private random stream. Assign case keys E00 through E15. Cross each case with all three profiles and eight delays (384 solitary worlds). Engineering checks use a separate partition. Preserve all cases, including failures. The 16 cases are the units of comparison. Repeated delays and profiles within one case are dependent.

**Primary comparison.** At D = 64 report survival through 1,024 in Y versus B, paired gains, losses, both alive, both exhausted and the difference in fractions. This tests adding internal energy. **Delivery comparison.** At D = 0 compare Y with U at equal total energy. Inspect early meal absorption, cap losses, trajectories and survival. Show both comparisons at every delay. Report first capture and absorbed meal, captures through 64 and after 64, end of support, first urgent state, terminal step, time active capped at the horizon, survival and reserves. Keep failures in the denominator. No fitted threshold or population inference.

**Checks.** With no prey require the exact fasting times above, with no learning credit or anchor acquisition. Verify energy conservation and external credit throughout. Compare a disabled extension to the inherited transition on an engineering case. In the absence of prey for at least 64 steps, Y and U should converge by step 64 because forward motion saturates at 0.75 and neither reaches urgent hunger before then. Check subsequent trajectories and random streams. Repeat the run and compare raw trace digests.

[Hernandez et al.](https://pubmed.ncbi.nlm.nih.gov/30089231/) motivate studying the start of food availability separately from feeding success. No correspondence of steps to days is assumed. The pool is a minimal maintenance subsidy. No biological growth, developmental calibration, learned motor adaptation or zebrafish survival rate is being tested here.
