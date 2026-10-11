# Corrected EXP-001 — exploratory feasibility report

Executable snapshot: `db46a6bf96c5d7dcd8a5d443090247a11b0cbd37`. Input identity: `2cf823311e90e44f625fdca58d631f8eaac5ce91ebedca7d5fa6749f9f7a4077`.

Completed **8/8 bundles, 32/32 worlds, 48/48 organism lives**, each with a 1,024-step recorded horizon.
Terminal exhaustion is an outcome; terminal records contribute zero reserve and the partner continues.

## Inheritance and configuration

The historical source port is verified against EXP-005 executable `e090753800d40ac90189357daa967de6edc546fe`.
Namespace import changes are the only edits in `v0_4/reference`. A legacy-disc parity check compares 256 transitions
per case in four cases against the inherited transition, including energy, pose, RNG, memory, orientation, recovery, anchor and authority.
The rounded body and common angular sensing support are explicit adaptations; historical trajectories are not expected under this embodiment.

Effective resource profile: 12×10 arena, triangle (4,5), radius .45, two .75-radius prey orbits at speed .05,
.25 energy per capture, eight completed unavailable transitions, initial reserve .75, metabolism 1/256,
inherited energy-dependent translation and reserve cap 1.0. Prey length .05L and width .03L; body L=1, width .36L.
No resource tuning was performed. `analysis.json` includes every effective setting; `execution_record.json` records source hashes.

## Outcomes

Mean case C−B reserve: -0.192443. Mean B−matched A: -0.209570.
Mean eligible case C−B separation: -0.994935 L.
Case bundles are the independent units. These eight exploratory bundles do not support a formal hypothesis verdict.

| Case | A1 R | A2 R | B pair R | C pair R | C−B | B−A | Joint alive | C−B spacing (L) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 000 | 0.61447 | 0.43242 | 0.47022 | 0.27204 | -0.19818 | -0.05322 | 191 | -0.82405 |
| 001 | 0.40366 | 0.86711 | 0.55289 | 0.45134 | -0.10155 | -0.08250 | 255 | -0.63410 |
| 002 | 0.67945 | 0.91422 | 0.48341 | 0.25576 | -0.22765 | -0.31343 | 255 | -0.63574 |
| 003 | 0.84995 | 0.82360 | 0.47366 | 0.46814 | -0.00552 | -0.36312 | 191 | -0.81365 |
| 004 | 0.89999 | 0.88717 | 0.29977 | 0.35484 | +0.05506 | -0.59380 | 191 | -2.04368 |
| 005 | 0.17676 | 0.80794 | 0.73463 | 0.37571 | -0.35892 | +0.24229 | 191 | -2.26460 |
| 006 | 0.84233 | 0.90666 | 0.47606 | 0.15393 | -0.32213 | -0.39844 | 255 | -0.73749 |
| 007 | 0.89532 | 0.32488 | 0.49576 | 0.11511 | -0.38065 | -0.11434 | 191 | -0.00617 |

## Individual lives and exhaustion accounting

| Case / condition / role | R | Terminal step | Captures | First / last capture | Absorbed energy | Contact steps | Exposure rays |
|---|---:|---:|---:|---|---:|---:|---:|
| 000/A1/1 | 0.61447 | survived | 18 | 185 / 1005 | 3.94141 | 0 | 0 |
| 000/A2/2 | 0.43242 | 644 | 11 | 13 / 525 | 1.76562 | 0 | 0 |
| 000/B/1 | 0.06995 | 192 | 0 | none / none | 0.00000 | 17 | 0 |
| 000/B/2 | 0.87049 | survived | 25 | 13 / 920 | 3.84375 | 17 | 0 |
| 000/C/1 | 0.29663 | 512 | 5 | 64 / 268 | 1.25000 | 309 | 18961 |
| 000/C/2 | 0.24745 | 471 | 5 | 16 / 254 | 1.08984 | 309 | 8982 |
| 001/A1/1 | 0.40366 | 595 | 11 | 12 / 339 | 1.57422 | 0 | 0 |
| 001/A2/2 | 0.86711 | survived | 30 | 17 / 1019 | 4.23047 | 0 | 0 |
| 001/B/1 | 0.25859 | 425 | 4 | 12 / 206 | 0.91016 | 50 | 0 |
| 001/B/2 | 0.84718 | survived | 23 | 14 / 976 | 4.06250 | 50 | 0 |
| 001/C/1 | 0.79745 | survived | 26 | 63 / 1011 | 4.19922 | 176 | 22943 |
| 001/C/2 | 0.10522 | 256 | 1 | 80 / 80 | 0.25000 | 176 | 655 |
| 002/A1/1 | 0.67945 | survived | 20 | 83 / 786 | 3.32031 | 0 | 0 |
| 002/A2/2 | 0.91422 | survived | 35 | 54 / 1019 | 4.23047 | 0 | 0 |
| 002/B/1 | 0.85817 | survived | 27 | 74 / 1010 | 4.19531 | 43 | 0 |
| 002/B/2 | 0.10864 | 256 | 1 | 66 / 66 | 0.25000 | 43 | 0 |
| 002/C/1 | 0.32421 | 544 | 7 | 9 / 375 | 1.37500 | 128 | 1416 |
| 002/C/2 | 0.18731 | 341 | 3 | 45 / 85 | 0.58203 | 128 | 21209 |
| 003/A1/1 | 0.84995 | survived | 32 | 122 / 1004 | 4.17188 | 0 | 0 |
| 003/A2/2 | 0.82360 | survived | 31 | 68 / 1016 | 4.21875 | 0 | 0 |
| 003/B/1 | 0.06995 | 192 | 0 | none / none | 0.00000 | 17 | 0 |
| 003/B/2 | 0.87737 | survived | 33 | 75 / 1005 | 4.17578 | 17 | 0 |
| 003/C/1 | 0.86633 | survived | 29 | 20 / 1019 | 4.23047 | 71 | 6368 |
| 003/C/2 | 0.06995 | 192 | 0 | none / none | 0.00000 | 71 | 1237 |
| 004/A1/1 | 0.89999 | survived | 33 | 60 / 991 | 4.10156 | 0 | 0 |
| 004/A2/2 | 0.88717 | survived | 36 | 14 / 980 | 4.07812 | 0 | 0 |
| 004/B/1 | 0.29683 | 489 | 6 | 68 / 233 | 1.16016 | 116 | 0 |
| 004/B/2 | 0.30272 | 484 | 6 | 64 / 228 | 1.14062 | 116 | 0 |
| 004/C/1 | 0.06995 | 192 | 0 | none / none | 0.00000 | 120 | 18340 |
| 004/C/2 | 0.63972 | survived | 18 | 13 / 776 | 3.28125 | 120 | 1143 |
| 005/A1/1 | 0.17676 | 384 | 3 | 50 / 258 | 0.75000 | 0 | 0 |
| 005/A2/2 | 0.80794 | survived | 19 | 14 / 943 | 3.86719 | 0 | 0 |
| 005/B/1 | 0.80079 | survived | 22 | 88 / 963 | 4.01172 | 229 | 0 |
| 005/B/2 | 0.66848 | survived | 17 | 14 / 973 | 3.97656 | 229 | 0 |
| 005/C/1 | 0.06995 | 192 | 0 | none / none | 0.00000 | 166 | 598 |
| 005/C/2 | 0.68148 | survived | 20 | 21 / 941 | 3.92578 | 166 | 13508 |
| 006/A1/1 | 0.84233 | survived | 28 | 105 / 902 | 3.77344 | 0 | 0 |
| 006/A2/2 | 0.90666 | survived | 31 | 14 / 976 | 4.06250 | 0 | 0 |
| 006/B/1 | 0.08569 | 256 | 1 | 160 / 160 | 0.25000 | 70 | 0 |
| 006/B/2 | 0.86643 | survived | 31 | 14 / 1012 | 4.20312 | 70 | 0 |
| 006/C/1 | 0.12085 | 256 | 1 | 16 / 16 | 0.25000 | 191 | 28719 |
| 006/C/2 | 0.18700 | 373 | 3 | 18 / 259 | 0.70703 | 191 | 409 |
| 007/A1/1 | 0.89532 | survived | 27 | 11 / 995 | 4.13672 | 0 | 0 |
| 007/A2/2 | 0.32488 | 553 | 8 | 98 / 390 | 1.41016 | 0 | 0 |
| 007/B/1 | 0.92158 | survived | 32 | 11 / 1010 | 4.19531 | 23 | 0 |
| 007/B/2 | 0.06995 | 192 | 0 | none / none | 0.00000 | 23 | 0 |
| 007/C/1 | 0.16028 | 320 | 2 | 16 / 127 | 0.50000 | 20 | 1506 |
| 007/C/2 | 0.06995 | 192 | 0 | none / none | 0.00000 | 20 | 4185 |

24/48 lives exhausted; 7 of these had no capture. Unfed lives exhaust at 192 transitions
because .75 / (1/256) = 192. For fed lives the recorded energy ledger follows cost subtraction,
capped absorption and post-transition reserve; finite capture gaps and the final feeding times are retained above.
The complete histories and every feeding/contact/authority event are in atomic world checkpoints and synchronized views.
These histories identify lack of sustained absorbed energy as the proximal exhaustion mechanism; they do not uniquely
identify whether geometry, exploration coverage, angular perception, occlusion or anchor return caused missed feeding.

## Interpretation and next step

A/B combines shared resource use and physical space. C/B is the total visibility intervention, including occlusion
and inherited geometric responses. Neither learning, recognition nor social coordination is causally established.
Assess the joint-alive durations in the case table before specifying formal evaluation. The next step should be a
prospective protocol using fresh evaluation seeds, a meaningful effect margin and case-level variance to justify sample size.
This pilot alone does not justify choosing 64 cases by multiplication. If longer joint-alive observation is needed,
a common shorter observation window or a common prospective energy/resource change must be specified and justified
from these feeding histories before any new execution. No such change or additional run was made here.

## Views and Emergence Ledger

Predeclared representatives: minimum 007, median-ranked 000, maximum 004.
`views/overview.svg` covers all bundles; `views/synchronized.html` provides all-case synchronized playback;
`views/representatives.html` provides the three declared detailed cases. Time, energy, availability, capture,
contact, exposure and authority use the same completed-transition timestamp.

| Observation | Established origin / attribution limit |
|---|---|
| Contact, capture, depletion, occlusion, exhaustion | Hard-coded world physics |
| Approach, avoidance, recovery, return/local search | Hard-coded instinct |
| Anchor acquisition and bounded associations | Experience-acquired state under installed update rules; no isolated benefit claim |
| A/B and C/B trajectory differences | Inter-agent intervention effects; specific behavioral causation unresolved |
| Exposure counts, paths, proximity | Observer/artifact measurements; no controller access |
| Learned predictor | Absent |
