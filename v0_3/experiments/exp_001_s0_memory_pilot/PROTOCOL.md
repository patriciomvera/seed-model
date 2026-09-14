# EXP-001: first controlled S0 associative-memory pilot

**Status: frozen prospective pilot protocol.**

This exploratory pilot asks whether the existing bounded associative controller changes feeding
and restricted lifetime relative to its matched disabled controller in one uniform-food S0 world.
It is not a confirmatory test, parameter search, or general claim about memory utility.

The fixed configuration is [`config.json`](config.json). It specifies 32 independent starts,
with even case identifiers in the base arena and odd identifiers reflected across `y = 5`; this
balances lateral geometry without creating another ecology. Each case has one enabled and one
disabled lifetime, sharing its prepared physical start and controller RNG seed. Each lifetime
ends at terminal exhaustion or 512 completed transitions. Smoke pairs use a separate namespace,
are capped at 32 transitions, and are excluded from analysis.

The production organism is unchanged: capacity 16, trace horizon 3, trace decay 0.5, learning
rate 0.5, retention maximum age 12, and the representation defaults recorded in the configuration.
Memory can rank visible compact candidates only after ROM approach selection. Avoid, persist, and
explore remain ROM-controlled. Food is uniform in offered energy, radius, visual construction,
and reappearance convention; saturation can still make absorbed energy differ.

Primary outcome is restricted lifetime `T = min(first terminal transition index, 512)`, counted
from one. Horizon survivors receive `T = 512` and retain an explicit horizon flag. The primary
effect is the mean paired difference `T_enabled - T_disabled` over all 32 planned pairs. The
analysis uses a stratified paired bootstrap with 10,000 resamples and fixed analysis seed.

Secondary outcomes are horizon survival, paired win/tie/loss counts, first feeding/time (with
never-fed explicit), feeding transitions, individual food instances, offered/absorbed energy,
metabolic accounting, final reserve, and repeated feeding. Passive diagnostics record acquisition,
peak retained state, multi-candidate approach opportunities, distinguishable keys/actions, lookup
hits (including zero scores), score differences, selected-target changes, and actual issued-action
differences from the ROM proposal. These observer records never enter controller inputs.

`run.py --prepare` validates frozen starts, body clearance, food reachability, and local decision
opportunity before evaluation. `run.py --smoke` performs plumbing checks only. `run.py --evaluate`
executes exactly the declared cases. `analyze.py` consumes only the saved evaluation output and
creates the report inputs and reproducible SVG figures. No survival interpretation is selected in
advance; benefit, null, harm, or insufficient opportunity are all retained outcomes.
