# EXP-003 S0 navigation protocol

This frozen prospective comparison uses the EXP-002 S0 ecology, 64 fresh independent cases (32 base and 32 horizontal reflections), four paired arms, and a 512-completed-transition horizon. It does not create a cross-experiment pairing with EXP-002.

The arms are `legacy_rom` (all new capabilities off), `recovery_rom` (ideal bodily feedback, orientation, and recovery), `recovery_local` (those capabilities plus candidate-local association), and `recovery_local_spatial` (plus one acquired food-place anchor and return). All arms in a case receive independent generators initialized with the same frozen controller seed.

The primary endpoint is fixed-horizon reserve `R = sum(post-transition energy[1..512]) / 512`, with zero for the unexecuted remainder following terminal exhaustion. The primary contrast is `recovery_local_spatial - recovery_local`; the three contrasts against the stated baselines are secondary. Analysis uses 10,000 stratified whole-case bootstrap resamples, fixed equal stratum weights, seed `202609150301`, and NumPy linear percentile quantiles.

Observer records are passive and never reach a controller. They retain physical/internal pose, completed motion, proposal and issued actions, motor authority, association update keys, recovery/return state, arrival, and feeding. `return` is distinguished from local search by post-action anchor distance; renewed feeding is a positive energy consequence, not arrival alone. Traces are compressed JSON in the future evaluation payload.

Recovery settings are the installed engineering choices: blocked ratio 0.10, tolerance `1e-6`, two consecutive blocked movements, and four committed recovery transitions. Spatial settings are one anchor, age at most 256 completed transitions, 64-transition return budget (including interruptions), and arrival tolerance 0.5. These are not tuned in this experiment.

Before evaluation, this directory freezes `config.json`, both manifests, `run.py`, and `analyze.py`. Smoke uses two disjoint cases (one per stratum), 32 transitions, and is excluded from evaluation. The executable supports deterministic resume by independently seeded case/arm records and refuses an output whose manifest or config hash differs.
