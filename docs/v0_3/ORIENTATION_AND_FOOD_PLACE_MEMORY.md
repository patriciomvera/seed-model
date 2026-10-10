# Orientation and food-place memory direction

## Current status

**2026-10-10 closure update.** v0.3 is closed; the
[canonical closure](V0_3_CLOSURE.md) identifies the EXP-005 reference organism,
central moving-prey results, and unresolved storage-versus-steering question.
EXP-006 completed evaluation; its historical expansion proposal and stage notes
below are preserved, not an authorization for further work.

The stages below are historical design notes written before implementation and evaluation.
Orientation, bounded recovery, and the one-anchor spatial package are now implemented. EXP-003
and EXP-004 have completed their declared evaluations; see [the architecture and findings
synthesis](ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md), [EXP-003](../../v0_3/experiments/exp_003_s0_navigation/REPORT.md),
and [EXP-004](../../v0_3/experiments/exp_004_s0_food_value_response/REPORT.md). These later
results do not turn the stage notes into a retroactive protocol or establish a learned route.

The historical EXP-006 expansion from ideal self-orientation to bounded visual tracking and
short-horizon motion estimation is defined separately in the
[expanded orientation contract](ORIENTATION_CONTRACT.md). It does not change the implemented
orientation, ROM persistence, or one-anchor package described here.

## Historical stage notes

EXP-002 recorded substantially more candidate-local retrieval and action influence without an
aggregate restricted-reserve advantage in its fixed S0 condition; each arm had 62 of 64 lives at
the horizon. Its associative keys contain no remembered place and can rank only visible compact
candidates, so those observations do not establish navigation.

Stage 1 adds an explicitly opt-in ideal bodily-motion sensor and a newborn-relative internal
orientation state. After physical resolution the simulator adapter converts collision-resolved,
weakness-adjusted displacement into the body's pre-transition forward/lateral axes and reports
actual signed rotation. The organism integrates that measurement from `(0, 0, 0)` with ideal
precision. It receives neither physical poses nor a world reference. Feeding preserves this
state; birth resets it independently. Sensor noise, drift correction, visual odometry, recovery,
food-place acquisition, return authority, and EXP-003 remain pending.

Stage 2 adds opt-in bounded innate recovery. Two consecutive attempted translations are treated
as blocked when total ideal measured body displacement is below `max(1e-6, 10% of the
weakness-adjusted expected forward distance)`. The next four transitions commit to the opposite
of the last failed turn (zero-turn ties choose negative), using inherited 20-degree turn and 0.2
forward support. Measured progress exits the bout; repeated failure exhausts it and ordinary
arbitration retries. This fixed working state is installed instinct, not acquired memory. It is
subordinate only to physical collision resolution and does not add food-place memory, return
navigation, or EXP-003 execution.

Stage 3 adds one opt-in acquired anchor, not a route or map. A strictly positive completed net
energy change stores the post-motion internal position, gain, and update transition, replacing any
prior anchor. It remains eligible through age 256 and expires when older; retrieval does not
refresh it. Zero-net feeding at saturation does not acquire or refresh it. When ordinary local
arbitration is in explore or persist and no higher-priority recovery, avoidance, or visible
approach applies, the anchor can issue a legal directed return action. The installed return rule
uses a 0.5 internal-unit arrival tolerance and a 64-transition budget (including interruptions);
timeout invalidates the anchor. The destination is acquired, but orientation, steering, and
timeout behavior are installed mechanisms. Scientific benefit and EXP-003 execution remain
pending.

This is an engineering abstraction, conceptually informed by navigation literature rather than a
copied neural module: [Virtual Fly Brain central complex](https://www.virtualflybrain.org/docs/anatomy-diagrams/anatomy-of-the-central-complex/)
and [Hulse et al. (2021)](https://elifesciences.org/articles/66039) provide anatomical context;
[Goulard et al. (2021)](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009383)
and [Stone et al. (2017)](https://pubmed.ncbi.nlm.nih.gov/28988858/) provide computational
antecedents. No code or runtime dependency is reused in this stage.
