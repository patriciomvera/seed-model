"""The food-memory retention instrument is an observer, and these tests prove it.

Two properties are load-bearing and are tested from opposite directions.

**It measures the right thing.** The capture must use the exact ``(belief, hunger_t)`` pair
the value loss consumes, the pre-update reading must be taken before a single optimizer step,
and the post-update reading after the last one. Anything else measures a different quantity
and would answer a different question.

**It changes nothing.** The deterministic A/B at the bottom of this file is the real proof:
the same miniature job runs twice, once observed and once not, and every action, pose,
terminal event, transition count, loss, parameter hash, optimizer-state hash and final model
hash must be bit-identical. If that fails, the instrument is not ready and no retention number
it produced is interpretable.

Everything here uses the labelled fixture encoder, a 12-transition forced-outcome fixture and
a ``test`` record kind. Nothing here is a scientific result, and nothing here runs the real
probe or the frozen encoder.
"""

from __future__ import annotations

import json
import os
import random

import numpy as np
import pytest
import torch

from tests.fake_encoder import FakeEncoder
from seed_world import phase3f_artifacts as ART
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_energy_credit as CR
from seed_world import phase3f_energy_episodes as EP
from seed_world import phase3f_energy_retention as RT
from seed_world import phase3f_energy_run as RUN
from seed_world import phase3f_roles as RL


# ---------------------------------------------------------------------------
# A deterministic miniature job: forced outcomes, 12-transition horizon, fixture encoder.
# ---------------------------------------------------------------------------

#: FED, STARVED, FED, STARVED, STARVED — enough that retention has later episodes to be
#: eroded by, and enough that both backward-pass targets are exercised.
MINI_SCRIPT = (cfg.OUTCOME_FED, cfg.OUTCOME_STARVED, cfg.OUTCOME_FED,
               cfg.OUTCOME_STARVED, cfg.OUTCOME_STARVED)


class CountingEncoder(FakeEncoder):
    """The fixture encoder, counting its own calls, so 'no encoder call' is measurable."""

    def __init__(self, seed: int = 7):
        super().__init__(seed)
        self.n_calls = 0

    def encode(self, image):
        self.n_calls += 1
        return super().encode(image)


class CountingRenderer:
    """Wraps a strip renderer and counts renders, so 'no renderer call' is measurable."""

    def __init__(self, inner):
        self._inner = inner
        self.n_calls = 0

    def render(self, distances):
        self.n_calls += 1
        return self._inner.render(distances)


def _mini_env():
    """One training environment from the registered bank, at the smoke seed."""
    bank = list(RL.build_bank())
    envs = RUN._environments(bank, cfg.ROLE_TRAINING, cfg.SMOKE_SEED,   # noqa: SLF001
                             cfg.SMOKE_N_LAYOUTS)
    return envs[0]


def run_mini_job(*, observed: bool, seed: int = cfg.SMOKE_SEED):
    """Run the miniature job once. Returns everything an A/B comparison needs.

    The observer, when present, is attached exactly the way the real runner attaches it, so
    the A/B compares the production wiring rather than a test-only approximation.
    """
    random.seed(1234)
    np.random.seed(1234)
    torch.manual_seed(1234)

    env = _mini_env()
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, seed)
    encoder = CountingEncoder()
    renderers = {}

    def renderer_for(world):
        key = id(world)
        if key not in renderers:
            renderers[key] = CountingRenderer(RUN._renderer_cache()(world))  # noqa: SLF001
        return renderers[key]

    observer = RT.RetentionObserver(condition=cfg.CONDITION_TWO_EYE) if observed else None
    if observer is not None:
        observer.attach(agent)

    fixture_energy = cfg.SMOKE_HORIZON * cfg.METABOLIC_DECREMENT
    traces = []
    for i, kind in enumerate(MINI_SCRIPT):
        forced = EP.ForcedOutcome(
            kind=kind,
            at_transition=(cfg.SMOKE_FORCED_FED_STEP if kind == cfg.OUTCOME_FED else None),
            start_energy=fixture_energy, namespace="test")
        if observer is not None:
            observer.begin_episode(phase="learned", index=i)
        trace = AG.run_foraging_episode(
            agent, env, encoder=encoder, renderer_for=renderer_for,
            role=cfg.ROLE_TRAINING, episode=i, learning=True, bootstrap=False,
            forced=forced, record_kind="test", observer=observer)
        if observer is not None:
            observer.after_episode(outcome=trace.outcome.outcome, phase="learned", index=i)
        traces.append(trace)
    if observer is not None:
        observer.finalize()

    return {
        "agent": agent, "observer": observer, "traces": traces,
        "encoder_calls": encoder.n_calls,
        "renderer_calls": sum(r.n_calls for r in renderers.values()),
        "state_hashes": agent.state_hashes(),
        "credit_summary": agent.credit.summary(),
        "n_updates": agent.credit.n_updates,
        "passes": [p.as_record() for p in agent.credit.passes],
        "records": [t.as_record(keep_decisions=cfg.SMOKE_HORIZON + 1) for t in traces],
        "optimizer_state": RUN.__dict__ and _opt_hashes(agent),
    }


def _opt_hashes(agent):
    return {"credit": RT._optimizer_state_hash(agent.credit.optimizer),       # noqa: SLF001
            "predictor": RT._optimizer_state_hash(agent.predictor_optimizer)}  # noqa: SLF001


@pytest.fixture(scope="module")
def observed_job():
    return run_mini_job(observed=True)


# ---------------------------------------------------------------------------
# 1-3. The capture measures the value loss's own inputs, before and after its sweep.
# ---------------------------------------------------------------------------

def test_capture_uses_the_exact_value_loss_inputs():
    """The captured belief must share storage with the tensor the loss consumed."""
    seen = {}

    class Spy(RT.RetentionObserver):
        def before_sweep(self, learner, transitions, targets, *, fed, outcome):
            seen["ptrs"] = [t.belief.data_ptr() for t in transitions]
            seen["hungers"] = [float(t.hunger_t) for t in transitions]
            seen["targets"] = list(targets)
            super().before_sweep(learner, transitions, targets, fed=fed, outcome=outcome)

    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED)
    obs = Spy(condition=cfg.CONDITION_TWO_EYE)
    obs.attach(agent)
    obs.begin_episode(phase="learned", index=0)

    lived = [CR.LivedTransition(belief=torch.randn(1, agent.belief_dim), energy_t=0.5,
                                hunger_t=0.5, nominal_action=(0.0, 0.1),
                                effective_action=(0.0, 0.1), prediction_error=0.0)
             for _ in range(4)]
    agent.credit.learn_from_episode(lived, fed=True, outcome=cfg.OUTCOME_FED)

    assert seen["ptrs"] == [t.belief.data_ptr() for t in lived]
    assert seen["hungers"] == [t.hunger_t for t in lived]
    # The targets handed to the observer are the registered Monte Carlo returns themselves.
    assert seen["targets"] == CR.monte_carlo_returns(4, fed=True)


def test_pre_update_observation_precedes_the_sweep_and_post_follows_it():
    order = {}

    class Spy(RT.RetentionObserver):
        def before_sweep(self, learner, transitions, targets, *, fed, outcome):
            order["at_before"] = int(learner.n_updates)
            super().before_sweep(learner, transitions, targets, fed=fed, outcome=outcome)

        def after_sweep(self, learner, *, fed, outcome):
            order["at_after"] = int(learner.n_updates)
            super().after_sweep(learner, fed=fed, outcome=outcome)

    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED)
    obs = Spy(condition=cfg.CONDITION_TWO_EYE)
    obs.attach(agent)
    obs.begin_episode(phase="learned", index=0)
    lived = [CR.LivedTransition(belief=torch.randn(1, agent.belief_dim), energy_t=0.5,
                                hunger_t=0.5, nominal_action=(0.0, 0.1),
                                effective_action=(0.0, 0.1), prediction_error=0.0)
             for _ in range(6)]
    agent.credit.learn_from_episode(lived, fed=True, outcome=cfg.OUTCOME_FED)

    assert order["at_before"] == 0, "the pre-update reading was taken after a step"
    assert order["at_after"] == 6, "the post-update reading was taken before the sweep ended"


def test_the_pre_update_reading_is_uncontaminated_by_the_reverse_order_sweep(observed_job):
    """Every pre-update value is read before any step, not during the reverse sweep.

    The audit recorded that the existing sweep contaminates its own in-pass readings for all
    but the terminal transition. Reading all T predictions up front is what removes that, and
    the check here is that the pre-trace is a full-length reading of a single parameter state.
    """
    banks = observed_job["observer"].banks
    assert banks, "the miniature job produced no FED bank"
    for bank in banks:
        assert len(bank.pre["predicted_value"]) == bank.n_transitions
        assert len(bank.post["predicted_value"]) == bank.n_transitions
        assert len(bank.post["per_transition_loss"]) == bank.n_transitions
        assert len(bank.post["per_transition_grad_norm"]) == bank.n_transitions


# ---------------------------------------------------------------------------
# 4-5. Banks are probes, never training data.
# ---------------------------------------------------------------------------

def test_stored_banks_are_never_sampled_by_the_optimizer(observed_job):
    obs = observed_job["observer"]
    proof = obs.assert_banks_untrained(observed_job["agent"].credit)
    assert proof["banks_replayed"] is False
    assert proof["optimizer_steps"] == proof["lived_transitions"]
    assert proof["banked_trajectories"] == sum(1 for k in MINI_SCRIPT
                                               if k == cfg.OUTCOME_FED)


def test_a_replayed_bank_would_be_caught_by_arithmetic(observed_job):
    obs = observed_job["observer"]

    class Fake:
        n_updates = observed_job["agent"].credit.n_updates + 1

    with pytest.raises(RT.RetentionError, match="reached the optimizer"):
        obs.assert_banks_untrained(Fake())


def test_observation_creates_no_optimizer_step(observed_job):
    """Steps equal lived transitions exactly; the observer contributed none."""
    obs = observed_job["observer"]
    lived = sum(int(e["trajectory_length"]) for e in obs.episodes)
    assert observed_job["agent"].credit.n_updates == lived
    assert obs.n_observer_optimizer_steps == 0


# ---------------------------------------------------------------------------
# 6-9. The passivity gate.
# ---------------------------------------------------------------------------

def _fresh_observed_agent():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED)
    obs = RT.RetentionObserver(condition=cfg.CONDITION_TWO_EYE)
    obs.attach(agent)
    obs.begin_episode(phase="learned", index=0)
    lived = [CR.LivedTransition(belief=torch.randn(1, agent.belief_dim), energy_t=0.5,
                                hunger_t=0.5, nominal_action=(0.0, 0.1),
                                effective_action=(0.0, 0.1), prediction_error=0.0)
             for _ in range(5)]
    agent.credit.learn_from_episode(lived, fed=True, outcome=cfg.OUTCOME_FED)
    obs.after_episode(outcome=cfg.OUTCOME_FED, phase="learned", index=0)
    return agent, obs


def test_observation_changes_no_parameter_or_buffer():
    agent, obs = _fresh_observed_agent()
    before = RT.PassivitySnapshot.capture(agent)
    obs.finalize()
    after = RT.PassivitySnapshot.capture(agent)
    assert before.params == after.params
    assert before.buffers == after.buffers


def test_observation_changes_no_rng_state():
    agent, obs = _fresh_observed_agent()
    py = random.getstate()
    npy = np.random.get_state()
    th = torch.get_rng_state().clone()
    obs.finalize()
    assert random.getstate() == py
    assert all(np.array_equal(a, b) if isinstance(a, np.ndarray) else a == b
               for a, b in zip(np.random.get_state(), npy))
    assert torch.equal(torch.get_rng_state(), th)


def test_observation_restores_all_module_modes():
    agent, obs = _fresh_observed_agent()
    agent.train()
    modes = RT._modes(agent)                                    # noqa: SLF001
    obs.finalize()
    assert RT._modes(agent) == modes == {"integrator": True,    # noqa: SLF001
                                         "forward_model": True, "value": True}
    agent.eval()
    modes = RT._modes(agent)                                    # noqa: SLF001
    obs.finalize()
    assert RT._modes(agent) == modes                            # noqa: SLF001


def test_observation_creates_no_live_gradients():
    agent, obs = _fresh_observed_agent()
    for module in (agent.integrator, agent.forward_model, agent.value):
        for p in module.parameters():
            p.grad = None
    obs.finalize()
    for module in (agent.integrator, agent.forward_model, agent.value):
        assert all(p.grad is None for p in module.parameters())


def test_the_passivity_gate_detects_a_violation():
    """The gate is load-bearing, so it must fail when something really does move."""
    agent, _obs = _fresh_observed_agent()
    snap = RT.PassivitySnapshot.capture(agent)
    with torch.no_grad():
        next(iter(agent.value.parameters())).add_(1e-3)
    with pytest.raises(RT.PassivityViolation, match="changed parameters"):
        snap.assert_unchanged(agent, where="test")


def test_stateful_forward_ops_are_refused_rather_than_assumed_absent():
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED)
    report = RT.assert_no_stateful_forward_ops(agent.integrator, agent.forward_model,
                                               agent.value)
    assert report["stateful_forward_ops_present"] is False
    assert report["n_submodules_checked"] > 0

    dropout = torch.nn.Sequential(torch.nn.Linear(2, 2), torch.nn.Dropout(0.5))
    with pytest.raises(RT.PassivityViolation, match="Dropout"):
        RT.assert_no_stateful_forward_ops(dropout)
    batchnorm = torch.nn.Sequential(torch.nn.BatchNorm1d(3))
    with pytest.raises(RT.PassivityViolation):
        RT.assert_no_stateful_forward_ops(batchnorm)


# ---------------------------------------------------------------------------
# 10-12. Retention cadence, intervening outcome, undefined denominators.
# ---------------------------------------------------------------------------

def test_retention_is_measured_after_every_subsequent_training_episode(observed_job):
    obs = observed_job["observer"]
    first = obs.banks[0]
    # Episodes 1..4 follow the FED at index 0, plus one end-of-training reading.
    occasions = [r["occasion"] for r in first.retention]
    assert occasions.count("after_training_episode") == len(MINI_SCRIPT) - 1
    assert occasions.count("end_of_learned_training") == 1
    # A bank is never "retained against" the episode that created it.
    assert all(r["intervening_episode_index"] != first.episode_index
               for r in first.retention if r["intervening_episode_index"] is not None)


def test_the_intervening_episode_outcome_is_recorded_correctly(observed_job):
    obs = observed_job["observer"]
    first = obs.banks[0]
    rows = [r for r in first.retention if r["occasion"] == "after_training_episode"]
    assert [r["intervening_outcome"] for r in rows] == list(MINI_SCRIPT[1:])
    assert [r["intervening_episode_index"] for r in rows] == list(range(1, len(MINI_SCRIPT)))
    assert all(r["intervening_phase"] == "learned" for r in rows)


def test_undefined_retention_denominators_stay_null():
    assert RT.safe_ratio(1.0, 0.0) is None
    assert RT.safe_ratio(1.0, RT.UNDEFINED_EPSILON / 2) is None
    assert RT.safe_ratio(1.0, float("nan")) is None
    assert RT.safe_ratio(float("inf"), 1.0) is None
    assert RT.safe_ratio(1.0, 4.0) == 0.25
    # A STARVED trajectory's targets are all zero, so its weighted trace is undefined --
    # never zero, which would read as "the trace vanished".
    assert RT.target_weighted_mean([0.3, 0.4], [0.0, 0.0]) is None
    assert RT.target_weighted_mean([], []) is None


def test_a_null_denominator_survives_into_the_serialized_record(observed_job):
    """An undefined ratio reaches the artifact as null rather than as a number."""
    obs = observed_job["observer"]
    rows = [r for bank in obs.banks for r in bank.retention]
    assert rows
    for row in rows:
        ratio = row["retention_ratio_vs_immediate_write"]
        assert ratio is None or isinstance(ratio, float)


# ---------------------------------------------------------------------------
# 13-14. Landmarks and the boundary against action selection.
# ---------------------------------------------------------------------------

def test_landmark_indices_follow_the_frozen_formula():
    for total in (1, 2, 3, 5, 8, 12, 25, 34, 42, 184, 192):
        got = RT.landmark_indices(total)
        want = sorted({(k * (total - 1)) // 7 for k in range(8)})
        assert got == want
        assert len(got) <= 8
        assert got == sorted(set(got)), "landmarks must be deduplicated and ordered"
        assert all(0 <= i <= total - 1 for i in got), "a landmark must be a lived state"
    assert RT.landmark_indices(0) == []
    assert RT.landmark_indices(184)[0] == 0
    assert RT.landmark_indices(184)[-1] == 183


def test_landmarks_are_bound_to_states_the_agent_actually_occupied(observed_job):
    for bank in observed_job["observer"].banks:
        idx = [m.t for m in bank.landmarks]
        assert idx == RT.landmark_indices(bank.n_transitions)
        recorded = bank.coupling[0]["landmarks"]
        assert [row["t"] for row in recorded] == idx
        assert all(row["n_candidates"] == cfg.N_CANDIDATE_ACTIONS for row in recorded)


def test_candidate_diagnostics_never_replace_the_live_selected_action():
    """The observed and unobserved runs select exactly the same actions, in order."""
    a = run_mini_job(observed=False)
    b = run_mini_job(observed=True)
    for ra, rb in zip(a["records"], b["records"]):
        actions_a = [d["action"] for d in ra["decisions_sample"]]
        actions_b = [d["action"] for d in rb["decisions_sample"]]
        assert actions_a == actions_b
        assert [d["source"] for d in ra["decisions_sample"]] == \
               [d["source"] for d in rb["decisions_sample"]]
        assert [d["fallback_reason"] for d in ra["decisions_sample"]] == \
               [d["fallback_reason"] for d in rb["decisions_sample"]]


# ---------------------------------------------------------------------------
# 15-17. Output restrictions.
# ---------------------------------------------------------------------------

def test_scalar_only_serialization_rejects_tensors_and_arrays():
    RT.assert_scalar_only({"a": 1, "b": [1.0, None, True], "c": {"d": "x"}})
    for payload in (torch.zeros(3), np.zeros(3), b"raw", bytearray(b"raw"),
                    {"latent": torch.zeros(2)}, [np.zeros(2)],
                    {"nested": {"z_lr": torch.randn(1, 768)}}):
        with pytest.raises(RT.RetentionError, match="refusing to serialize"):
            RT.assert_scalar_only(payload)


def test_the_built_trace_carries_no_latent_payload(observed_job):
    """No measurement section may carry a latent, a weight or a machine identifier.

    The embedded specification is excluded from the substring scan on purpose: it *names*
    the fields the observer keeps in memory ("belief", "z_lr_t"), which is a declaration of
    what is retained, not a payload. Everything the run actually measured is scanned.
    """
    trace = _build_trace(observed_job)
    RT.assert_scalar_only(trace["content"])

    measured = {k: v for k, v in trace["content"].items()
                if k != "diagnostic_specification"}
    blob = json.dumps(measured, sort_keys=True)
    for banned in ("belief", "z_lr", "z_left", "z_right", "state_dict", "param_groups",
                   "exp_avg", "exp_avg_sq", "hostname", "username", "Users", "C:\\"):
        assert banned not in blob, f"{banned!r} leaked into the artifact"

    # And the specification really is declarative text, not a payload.
    RT.assert_scalar_only(trace["content"]["diagnostic_specification"])
    assert trace["content"]["diagnostic_specification"]["verdict"] is None

    # Every numeric leaf is a plain scalar, so no array survived rounding.
    def _leaves(node):
        if isinstance(node, dict):
            for v in node.values():
                yield from _leaves(v)
        elif isinstance(node, list):
            for v in node:
                yield from _leaves(v)
        else:
            yield node

    assert all(v is None or isinstance(v, (str, bool, int, float))
               for v in _leaves(measured))


def test_no_encoder_and_no_renderer_call_is_made_for_retention_measurements():
    """Counted directly: the observer's own work must cost zero perception."""
    env = _mini_env()
    agent = AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED)
    encoder = CountingEncoder()
    renderers = {}

    def renderer_for(world):
        renderers.setdefault(id(world), CountingRenderer(
            RUN._renderer_cache()(world)))                       # noqa: SLF001
        return renderers[id(world)]

    obs = RT.RetentionObserver(condition=cfg.CONDITION_TWO_EYE)
    obs.attach(agent)
    fixture_energy = cfg.SMOKE_HORIZON * cfg.METABOLIC_DECREMENT
    forced = EP.ForcedOutcome(kind=cfg.OUTCOME_FED,
                              at_transition=cfg.SMOKE_FORCED_FED_STEP,
                              start_energy=fixture_energy, namespace="test")
    obs.begin_episode(phase="learned", index=0)
    AG.run_foraging_episode(agent, env, encoder=encoder, renderer_for=renderer_for,
                            role=cfg.ROLE_TRAINING, episode=0, learning=True,
                            bootstrap=False, forced=forced, record_kind="test",
                            observer=obs)
    obs.after_episode(outcome=cfg.OUTCOME_FED, phase="learned", index=0)

    enc_before = encoder.n_calls
    ren_before = sum(r.n_calls for r in renderers.values())
    # Every retention and action-coupling measurement the instrument can make.
    for _ in range(3):
        obs.finalize()
    assert encoder.n_calls == enc_before, "retention measurement called the encoder"
    assert sum(r.n_calls for r in renderers.values()) == ren_before, \
        "retention measurement called the renderer"
    assert obs.n_encoder_calls_attributable == 0
    assert obs.n_renderer_calls_attributable == 0


def _build_trace(job):
    return RT.build_trace(
        observer=job["observer"], git_sha="0" * 40,
        parents=dict(RT.RETENTION_SPEC["parent"]),
        passivity={"structural": {"stateful_forward_ops_present": False},
                   "n_guarded_observer_calls": len(job["observer"].passivity_checks),
                   "all_guarded_calls_passed": True},
        fed_contacts=[], shape=RUN.shape_for(cfg.MODE_PROBE).record(),
        wall_seconds=1.0)


# ---------------------------------------------------------------------------
# 18. Append-only output.
# ---------------------------------------------------------------------------

def test_append_only_output_refuses_overwrite(tmp_path, observed_job):
    trace = _build_trace(observed_job)
    path = os.path.join(str(tmp_path), RT.RETENTION_TRACE_FILE)
    RT.write_trace(path, trace)
    assert ART.read(path)["manifest_sha256"] == trace["manifest_sha256"]
    with pytest.raises(RT.RetentionError, match="append-only"):
        RT.write_trace(path, trace)


def test_each_attempt_claims_a_new_directory(tmp_path):
    base = str(tmp_path)
    first = RT.attempt_root(base)
    assert first.endswith("attempt_000")
    os.makedirs(first)
    second = RT.attempt_root(base)
    assert second.endswith("attempt_001")
    assert second != first
    # A failed attempt is preserved exactly where it fell.
    assert os.path.isdir(first)


def test_the_diagnostic_never_writes_into_the_original_probe_directory():
    original = RUN.original_probe_dir()
    attempt = RT.attempt_root(RUN.DEFAULT_OUT_DIR)
    assert os.path.abspath(attempt) != os.path.abspath(original)
    assert "_retention_probe" in attempt
    assert not os.path.exists(attempt), "an attempt directory must not pre-exist"


# ---------------------------------------------------------------------------
# 19-20. The historical command, and the gate that stays shut.
# ---------------------------------------------------------------------------

def test_the_old_local_probe_command_behaves_exactly_as_before():
    """No observer, no signature break, and the same flag surface as before."""
    import inspect
    sig = inspect.signature(RUN.run_local_probe)
    assert sig.parameters["observer_factory"].default is None
    for name in ("encoder", "out_dir", "bank", "progress", "observer_factory"):
        assert name in sig.parameters
    assert all(p.kind is p.KEYWORD_ONLY for p in sig.parameters.values())

    ep = inspect.signature(AG.run_foraging_episode)
    assert ep.parameters["observer"].default is None

    learner = CR.EpisodicValueLearner(
        AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED).value)
    assert learner.observer is None, "the learner is unobserved unless one is attached"


def test_the_unobserved_learner_path_is_the_registered_one():
    """With no observer the backward pass produces the identical record it always did."""
    torch.manual_seed(99)
    beliefs = [torch.randn(1, 256) for _ in range(7)]

    def _run(observed):
        torch.manual_seed(5)
        from seed_world import phase3f_value as VL
        value = VL.build_value(256, seed=5)
        learner = CR.EpisodicValueLearner(value)
        if observed:
            agent = AG.build_agent(cfg.CONDITION_TWO_EYE, cfg.SMOKE_SEED)
            agent.value = value
            agent.credit = learner
            obs = RT.RetentionObserver(condition=cfg.CONDITION_TWO_EYE)
            obs.attach(agent)
            obs.begin_episode(phase="learned", index=0)
        lived = [CR.LivedTransition(belief=b, energy_t=0.5, hunger_t=0.5,
                                    nominal_action=(0.0, 0.1),
                                    effective_action=(0.0, 0.1), prediction_error=0.0)
                 for b in beliefs]
        rec = learner.learn_from_episode(lived, fed=True, outcome=cfg.OUTCOME_FED)
        return rec.as_record(), RT._param_hash(value)          # noqa: SLF001

    assert _run(False) == _run(True)


def test_the_new_diagnostic_cannot_authorize_a_formal_campaign():
    with pytest.raises(RUN.FormalAuthorizationBlocked):
        RUN.authorize_formal()
    for token in (None, "", "any-string",
                  "I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-PHASE-3F-FORMAL-RUN"):
        with pytest.raises(RUN.FormalAuthorizationBlocked):
            RUN.authorize_formal(token=token)
    assert cfg.FORMAL_CONFIRMATION_TOKEN is None
    assert RT.RETENTION_SPEC["authorizes_formal_campaign"] is False
    assert RT.RETENTION_SPEC["resolves_open_decisions"] == []
    assert set(cfg.OPEN_DECISIONS_BLOCKING_FORMAL) == {"O7", "O8"}


def test_the_diagnostic_carries_no_verdict(observed_job):
    content = _build_trace(observed_job)["content"]
    assert content["verdict"] is None
    assert content["marker"] == "EXPLORATORY_DIAGNOSTIC_ONLY"
    assert content["acceptance_threshold_defined"] is False
    assert content["authorizes_formal_campaign"] is False
    assert content["replaces_local_probe"] is False
    assert content["scientific"] is False
    assert content["classified_today"] is False
    assert len(content["permitted_interpretation_table"]) == 4


def test_the_specification_hash_matches_the_preregistration():
    """The preregistered measurements cannot drift after a result is seen."""
    doc = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "docs",
        "V0_2_PHASE_3F_ENERGY_FORAGING_RETENTION_PROBE.md")
    with open(doc, "r", encoding="utf-8") as fh:
        text = fh.read()
    assert RT.retention_spec_sha256() in text, \
        "the frozen spec no longer hashes to the value the preregistration recorded"


def test_the_scientific_configuration_did_not_move():
    """The instrument must observe the same configuration the original probe ran."""
    assert cfg.settings_sha256() == \
        RT.RETENTION_SPEC["parent"]["settings_sha256"] == \
        "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97"
    assert cfg.PROBE_PROTOCOL_VERSION == \
        RT.RETENTION_SPEC["parent"]["local_probe_identity"]
    assert RT.RETENTION_IDENTITY != cfg.PROBE_PROTOCOL_VERSION
    # The retention shape IS the local-probe shape, not a copy of its numbers.
    shape = RUN.shape_for(cfg.MODE_PROBE)
    assert shape.identity == cfg.PROBE_PROTOCOL_VERSION
    assert (shape.bootstrap_min_natural_fed, shape.bootstrap_cap,
            shape.learned_episodes, shape.evaluation_episodes) == (4, 32, 32, 16)


def test_the_cli_exposes_no_parameter_tuning_flag():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "tools", "run_phase_3f_energy.py")
    spec = importlib.util.spec_from_file_location("_p3f_cli", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.option_strings() == {"-h", "--help", "--encoder", "--out-dir"}
    parser = mod.build_parser()
    subs = [a for a in parser._actions                            # noqa: SLF001
            if isinstance(getattr(a, "choices", None), dict)][0]
    assert cfg.MODE_RETENTION_PROBE in subs.choices
    assert cfg.MODE_PROBE in subs.choices
    assert "--token" not in mod.option_strings()


# ---------------------------------------------------------------------------
# The deterministic A/B. If this fails, the instrument is not ready.
# ---------------------------------------------------------------------------

def test_observation_is_bit_identical_to_not_observing():
    """The same miniature job, twice. The only allowed difference is the sidecar."""
    plain = run_mini_job(observed=False)
    watched = run_mini_job(observed=True)

    assert plain["state_hashes"] == watched["state_hashes"], "final model state moved"
    assert plain["optimizer_state"] == watched["optimizer_state"], "optimizer state moved"
    assert plain["n_updates"] == watched["n_updates"], "the number of steps changed"
    assert plain["credit_summary"] == watched["credit_summary"]
    assert plain["passes"] == watched["passes"], "per-pass losses or errors changed"
    assert plain["encoder_calls"] == watched["encoder_calls"], "observation encoded"
    assert plain["renderer_calls"] == watched["renderer_calls"], "observation rendered"

    for ra, rb in zip(plain["records"], watched["records"]):
        for field in ("outcome", "fed", "n_transitions", "transition_of_contact",
                      "n_collisions", "n_zero_displacement", "path_length",
                      "energy_at_contact", "final_energy", "final_hunger", "hunger_auc",
                      "n_fallback", "n_learned_selection", "n_epsilon_explore",
                      "mean_residual", "n_transitions_scored", "backward_pass",
                      "ordering_proof", "fallback_reasons"):
            assert ra.get(field) == rb.get(field), f"{field} differs under observation"
        assert ra["decisions_sample"] == rb["decisions_sample"], "the trajectory differs"

    # The sidecar is the only difference, and it exists only in the observed run.
    assert plain["observer"] is None
    assert watched["observer"] is not None and watched["observer"].banks


def test_the_ab_equivalence_covers_both_terminal_branches():
    watched = run_mini_job(observed=True)
    outcomes = [e["outcome"] for e in watched["observer"].episodes]
    assert outcomes == list(MINI_SCRIPT)
    assert cfg.OUTCOME_FED in outcomes and cfg.OUTCOME_STARVED in outcomes
    fed = [e for e in watched["observer"].episodes if e["fed"]]
    starved = [e for e in watched["observer"].episodes if not e["fed"]]
    assert all(e["n_positive_targets"] == e["trajectory_length"] for e in fed)
    assert all(e["n_positive_targets"] == 0 for e in starved)
    assert all(e["n_zero_targets"] == e["trajectory_length"] for e in starved)


def test_episode_measurements_record_the_optimization_scalars(observed_job):
    for e in observed_job["observer"].episodes:
        assert e["n_optimizer_steps"] == e["trajectory_length"]
        assert e["total_loss"] is not None and e["mean_loss"] is not None
        assert e["grad_norm_min"] is not None and e["grad_norm_max"] is not None
        assert e["grad_norm_min"] <= e["grad_norm_mean"] <= e["grad_norm_max"]
        assert e["value_head_parameter_delta_norm"] >= 0.0
        assert e["n_positive_targets"] + e["n_zero_targets"] == e["trajectory_length"]


def test_the_summary_reports_strata_without_classifying_them(observed_job):
    summary = observed_job["observer"].summaries()
    assert summary["n_training_episodes"] == len(MINI_SCRIPT)
    assert summary["n_fed_episodes"] == sum(1 for k in MINI_SCRIPT
                                            if k == cfg.OUTCOME_FED)
    for key in ("trace_change_after_fed_episode", "trace_change_after_starved_episode",
                "retention_ratio_at_end_of_learned_training"):
        assert set(summary[key]) == {"n", "mean", "median", "min", "max"}
    assert set(summary["retention_ratio_by_elapsed_episodes"]) == {
        "elapsed_1", "elapsed_4", "elapsed_8", "elapsed_16"}
    assert "verdict" not in summary
    assert summary["step_count_is_not_gradient_weight"] is True


# ---------------------------------------------------------------------------
# Tomorrow's acceptance gate, exercised today on synthetic fixtures only.
# ---------------------------------------------------------------------------

def test_the_preflight_recomputes_every_parent_hash():
    """Recomputed from content, never trusted from the stored field or from prose."""
    checks = RUN.retention_preflight(require_clean=False)
    parent = RT.RETENTION_SPEC["parent"]
    assert checks["settings_sha256"] == parent["settings_sha256"]
    assert checks["run_result.json"] == parent["local_probe_result_sha256"]
    assert checks["food_schedule.json"] == parent["food_schedule_sha256"]
    assert checks["credit_audit.json"] == parent["credit_audit_sha256"]
    assert checks["diagnostic_specification_sha256"] == RT.retention_spec_sha256()
    assert checks["identity"] == RT.RETENTION_IDENTITY
    assert checks["authorizes_formal_campaign"] is False
    assert checks["stateful_forward_ops"]["stateful_forward_ops_present"] is False
    assert len(checks["source_git_sha"]) == 40


def test_the_preflight_refuses_a_dirty_tree(monkeypatch):
    monkeypatch.setattr(RUN, "_git",
                        lambda *a: (" M some/file.py" if a[0] == "status" else "0" * 40))
    with pytest.raises(RUN.RunError, match="dirty"):
        RUN.retention_preflight(require_clean=True)
    # The same tree is acceptable when the caller has explicitly opted out, which is the
    # only path a test may take and is never the path the CLI takes.
    assert RUN.retention_preflight(require_clean=False)["working_tree_clean"] is False


def test_the_acceptance_gate_passes_the_original_against_itself():
    """The gate must accept a byte-identical reproduction, or it is useless."""
    original = ART.read(os.path.join(RUN.original_probe_dir(), RUN.RESULT_FILE))
    gate = RUN.acceptance_gate(original, original)
    assert gate["reproduces_original"] is True
    assert gate["n_mismatches"] == 0
    assert gate["marker"] is None
    assert "committed original" in gate["expected_recovered_from"]



def test_the_acceptance_gate_catches_every_class_of_configuration_drift():
    """What must not drift is the configuration, and each class of it is checked."""
    original = ART.read(os.path.join(RUN.original_probe_dir(), RUN.RESULT_FILE))
    two_eye = cfg.CONDITION_TWO_EYE

    def _drift(mutate):
        import copy as _copy
        broken = _copy.deepcopy(original)
        mutate(broken["content"])
        gate = RUN.acceptance_gate(broken, original)
        assert gate["reproduces_original"] is False
        assert gate["n_mismatches"] >= 1
        assert gate["marker"] == RT.INVALID_MARKER
        return {m["field"] for m in gate["mismatches"]}

    assert "food_schedule_sha256" in _drift(
        lambda c: c.__setitem__("food_schedule_sha256", "0" * 64))
    assert "settings_sha256" in _drift(
        lambda c: c.__setitem__("settings_sha256", "0" * 64))
    assert "shape" in _drift(
        lambda c: c["shape"].__setitem__("learned_episodes", 31))
    assert "consolidation_calls" in _drift(
        lambda c: c.__setitem__("consolidation_calls", 1))
    assert "conditions" in _drift(
        lambda c: c["conditions"].pop(cfg.CONDITION_RANDOM_WALK))
    assert f"{two_eye}.parameter_counts" in _drift(
        lambda c: c["conditions"][two_eye]["parameter_counts"].__setitem__("value", 1))


def test_the_gate_accepts_a_different_realized_organism():
    """A different draw under an identical configuration is not a gate failure.

    Since the integrator is seeded from the registered model_seed rather than ambient RNG,
    this run is a different organism from the historical probe. Requiring it to reproduce
    that probe's weights or its feeding count would be requiring a draw that no longer
    exists, so the gate must not look at them.
    """
    import copy as _copy
    original = ART.read(os.path.join(RUN.original_probe_dir(), RUN.RESULT_FILE))
    two_eye = cfg.CONDITION_TWO_EYE

    other = _copy.deepcopy(original)
    entry = other["content"]["conditions"][two_eye]
    entry["state_hashes"] = {"start": {"integrator": "1" * 64, "forward_model": "2" * 64,
                                       "value": "3" * 64},
                             "end": {"integrator": "4" * 64, "forward_model": "5" * 64,
                                     "value": "6" * 64}}
    entry["credit_summary"] = dict(entry["credit_summary"], n_updates=6000,
                                   n_fed_passes=9, n_starved_passes=30)
    entry["bootstrap"] = dict(entry["bootstrap"], n_fed=5, n_episodes=19)
    entry["learned_phase"] = dict(entry["learned_phase"], n_fed=6)
    entry["evaluation"] = dict(entry["evaluation"], n_fed=3)

    gate = RUN.acceptance_gate(other, original)
    assert gate["reproduces_original"] is True, gate["mismatches"]
    assert gate["marker"] is None
    for field in ("model state hashes", "FED count", "learned behaviour",
                  "evaluation outcome"):
        assert field in gate["not_compared"]
    assert "configuration" in gate["compared"]


def test_the_gate_recovers_full_hashes_from_the_artifact_not_from_prose():
    """The expected value-head hash is the full 64-hex digest, not an abbreviation."""
    original = ART.read(os.path.join(RUN.original_probe_dir(), RUN.RESULT_FILE))
    hashes = original["content"]["conditions"][cfg.CONDITION_TWO_EYE]["state_hashes"]
    for phase in ("start", "end"):
        for module in ("integrator", "forward_model", "value"):
            digest = hashes[phase][module]
            assert len(digest) == 64 and int(digest, 16) >= 0
    assert hashes["start"] != hashes["end"], "the original run did change weights"



def test_the_population_is_described_not_required():
    """A different natural feeding count is accepted and analysed, never refused."""

    class Obs:
        episodes = ([{"phase": "bootstrap", "fed": True, "trajectory_length": n,
                      "n_optimizer_steps": n} for n in (7, 51)]
                    + [{"phase": "bootstrap", "fed": False, "trajectory_length": 192,
                        "n_optimizer_steps": 192} for _ in range(9)]
                    + [{"phase": "learned", "fed": True, "trajectory_length": n,
                        "n_optimizer_steps": n} for n in (12, 66, 30)]
                    + [{"phase": "learned", "fed": False, "trajectory_length": 192,
                        "n_optimizer_steps": 192} for _ in range(29)])

    report = RUN.assert_expected_population(Obs(), strict=True)
    assert report["internally_consistent"] is True
    assert report["actual"]["n_fed"] == 5
    assert report["actual"]["n_starved"] == 38
    assert report["actual"]["n_training_episodes"] == 43
    assert report["actual"]["bootstrap_contact_times"] == [7, 51]
    assert report["actual"]["learned_contact_times"] == [12, 66, 30]
    # The historical figures travel as context, explicitly not as a requirement.
    assert report["matches_historical"] is False
    assert report["historical_match_is_required"] is False
    assert report["historical_for_context"]["n_fed"] == 13
    assert report["historical_for_context"]["n_value_updates"] == 7086


def test_the_historical_population_still_passes_as_one_possible_outcome():
    class Obs:
        episodes = ([{"phase": "bootstrap", "fed": True, "trajectory_length": n,
                      "n_optimizer_steps": n} for n in (5, 34, 184, 25)]
                    + [{"phase": "bootstrap", "fed": False, "trajectory_length": 192,
                        "n_optimizer_steps": 192} for _ in range(11)]
                    + [{"phase": "learned", "fed": True, "trajectory_length": n,
                        "n_optimizer_steps": n}
                       for n in (86, 86, 20, 20, 20, 20, 8, 8, 42)]
                    + [{"phase": "learned", "fed": False, "trajectory_length": 192,
                        "n_optimizer_steps": 192} for _ in range(23)])

    report = RUN.assert_expected_population(Obs(), strict=True)
    assert report["internally_consistent"] is True
    assert report["matches_historical"] is True
    assert report["actual"]["n_value_updates"] == 7086



def test_an_internally_inconsistent_population_is_refused():
    """One optimizer step per lived transition is structural, and is still enforced."""

    class Broken:
        episodes = [{"phase": "learned", "fed": True, "trajectory_length": 5,
                     "n_optimizer_steps": 4}]

    with pytest.raises(RUN.RunError, match="internally inconsistent"):
        RUN.assert_expected_population(Broken(), strict=True)
    assert RUN.assert_expected_population(
        Broken(), strict=False)["internally_consistent"] is False


def test_a_small_but_consistent_population_is_accepted():
    class Small:
        episodes = [{"phase": "learned", "fed": True, "trajectory_length": 5,
                     "n_optimizer_steps": 5}]

    report = RUN.assert_expected_population(Small(), strict=True)
    assert report["internally_consistent"] is True
    assert report["actual"]["n_fed"] == 1


def test_the_retention_probe_refuses_to_overwrite_an_existing_trace(tmp_path):
    path = os.path.join(str(tmp_path), RT.RETENTION_TRACE_FILE)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("{}")
    with pytest.raises(RUN.RunError, match="append-only"):
        RUN.run_retention_probe(encoder=None, out_dir=str(tmp_path),
                                preflight={"stateful_forward_ops": {},
                                           "source_git_sha": "0" * 40,
                                           "working_tree_clean": True})


def test_the_trace_schema_round_trips_through_the_hashed_envelope(tmp_path, observed_job):
    trace = _build_trace(observed_job)
    path = os.path.join(str(tmp_path), RT.RETENTION_TRACE_FILE)
    RT.write_trace(path, trace)
    reread = ART.read(path)
    assert reread == trace
    content = reread["content"]
    for key in ("schema", "schema_version", "identity",
                "diagnostic_specification_sha256", "source_git_sha", "parent_artifacts",
                "settings_sha256", "data_namespace", "perception_lineage_namespace",
                "passivity_gate", "fed_contact_times", "trajectory_write_measurements",
                "episode_measurements", "aggregate_summaries", "marker", "verdict"):
        assert key in content, f"the schema is missing {key!r}"
    assert content["schema"] == "phase3f_energy_retention_trace"
    assert content["parent_artifacts"]["local_probe_identity"] == \
        cfg.PROBE_PROTOCOL_VERSION


def test_a_tampered_trace_fails_revalidation(tmp_path, observed_job):
    trace = _build_trace(observed_job)
    path = os.path.join(str(tmp_path), RT.RETENTION_TRACE_FILE)
    RT.write_trace(path, trace)
    with open(path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    raw["content"]["wall_seconds"] = 99999.0
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(raw, fh)
    with pytest.raises(ART.ArtifactError, match="integrity failure"):
        ART.read(path)


# ---------------------------------------------------------------------------
# A pre-existing divergence must never be blamed on the observer.
# ---------------------------------------------------------------------------


def test_the_integrator_initialisation_is_no_longer_ambient_rng_dependent():
    """The regression guard for the defect this instrument found.

    ``build_agent`` used to construct the integrator before any ``torch.manual_seed`` call,
    so the GRU cell drew from ambient global torch RNG and the agent's birth depended on how
    much RNG the process had already consumed. It is now seeded from the registered
    ``model_seed`` inside a scoped fork. Full coverage lives in
    ``test_phase3f_agent_birth.py``; this is the retention gate's own stake in it.
    """
    torch.manual_seed(1)
    a = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    torch.manual_seed(2)
    b = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    assert a == b, "the integrator reads ambient global RNG again"



def test_the_birth_gate_reports_reproducibility_honestly():
    report = RUN.assert_reproducible_initialization(strict=False)
    assert report["introduced_by_the_observer"] is False
    assert report["reproducible"] is True
    assert report["repeated_construction_agrees"] is True
    assert report["ambient_rng_independent"] is True
    assert report["caller_rng_state_preserved"] is True
    assert report["marker"] is None
    assert set(report["initial_state_hashes"]) == {"integrator", "forward_model", "value"}
    # The historical probe travels for transparency, never as a requirement.
    assert report["historical_match_is_required"] is False
    assert report["matches_historical_probe"] is False
    assert "not reconstructed" in report["historical_note"]
    # The two already-deterministic modules were not disturbed by the correction.
    historical = report["historical_probe_initial_state_hashes"]
    assert report["initial_state_hashes"]["forward_model"] == historical["forward_model"]
    assert report["initial_state_hashes"]["value"] == historical["value"]
    assert report["initial_state_hashes"]["integrator"] != historical["integrator"]


def test_a_preexisting_divergence_is_not_labelled_an_instrument_failure():
    """The marker must name the cause, never merely the fact, of a divergence."""
    reproduced = {"reproduces_original": True}
    diverged = {"reproduces_original": False}
    good_init = {"reproducible": True}
    bad_init = {"reproducible": False}

    assert RUN._divergence_marker(reproduced, good_init) == RT.RETENTION_MARKER
    assert RUN._divergence_marker(reproduced, bad_init) == RT.RETENTION_MARKER
    # Divergence with a reproducible start really is the instrument's problem.
    assert RUN._divergence_marker(diverged, good_init) == RT.INVALID_MARKER
    # Divergence that was already present before a single episode ran is not.
    assert RUN._divergence_marker(diverged, bad_init) == RT.INVALID_INITIALISATION_MARKER
    assert RT.INVALID_MARKER != RT.INVALID_INITIALISATION_MARKER



def test_the_preflight_refuses_an_unreproducible_initialisation(monkeypatch):
    """A run that could not be rebuilt must not consume an hour first."""
    monkeypatch.setattr(RUN, "_git", lambda *a: ("" if a[0] == "status" else "0" * 40))

    def _unreproducible(*, strict=True):
        if strict:
            raise RUN.RunError(
                "the agent's birth is not reproducible: two constructions with the same "
                "model_seed disagree. This is " + RT.INVALID_INITIALISATION_MARKER)
        return {"reproducible": False, "marker": RT.INVALID_INITIALISATION_MARKER}

    monkeypatch.setattr(RUN, "assert_reproducible_initialization", _unreproducible)
    with pytest.raises(RUN.RunError, match=RT.INVALID_INITIALISATION_MARKER):
        RUN.retention_preflight(require_clean=True)


def test_the_preflight_passes_now_that_birth_is_deterministic(monkeypatch):
    monkeypatch.setattr(RUN, "_git", lambda *a: ("" if a[0] == "status" else "0" * 40))
    checks = RUN.retention_preflight(require_clean=True)
    assert checks["initialisation_reproducible"]["reproducible"] is True
    assert checks["working_tree_clean"] is True
    assert checks["authorizes_formal_campaign"] is False


def test_the_spec_records_that_causes_are_never_conflated():
    gate = RT.RETENTION_SPEC["passivity_gate"]
    assert gate["failure_marker"] == RT.INVALID_MARKER
    assert gate["preexisting_divergence_marker"] == RT.INVALID_INITIALISATION_MARKER
    assert gate["divergence_causes_are_never_conflated"] is True
