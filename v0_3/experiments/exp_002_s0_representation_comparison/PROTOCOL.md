# EXP-002 S0 representation comparison

This prospective exploratory comparison uses 64 independent static uniform-food S0 starts, 32 in each reflection stratum, and three paired arms: `memory_disabled`, `scene_memory`, and `local_memory`. Each life has an empty newborn controller state and runs to exhaustion or 512 completed transitions. The complete fixed configuration is in `config.json`; concrete seeds and starts are frozen in the phase manifests before evaluation.

The primary endpoint is restricted mean energy reserve, `R = sum(E_t, t=1..512) / 512`, with zero assigned only to the unobserved remainder after terminal exhaustion. The primary paired contrast is `R_local_memory - R_scene_memory`. Descriptive 95% percentile bootstrap intervals use 10,000 whole-case resamples within reflection strata and seed `202609150201` with NumPy's linear quantile method. Secondary contrasts compare each memory arm to the matched disabled controller.

The endpoint was selected prospectively after EXP-001 exposed a strong restricted-survival ceiling. It does not change the learner reward, which remains completed energy delta, nor reinterpret EXP-001. This experiment charges no memory-energy cost. Circadian regulation, revised urgency, food-quality/scarcity changes, S1-S3, and other memory families are deferred.

Smoke uses two separately generated cases, one per reflection stratum, at 32 transitions. It checks arm matching, disabled-format neutrality, and observer neutrality; it is excluded from evaluation. EXP-001 records are historical only and are not EXP-002 cases.
