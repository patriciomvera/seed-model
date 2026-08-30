"""Canonical command for the revised Phase 3-F path (energy-bounded foraging).

    cd v0_2
    python tools/run_phase_3f_energy.py verify        # identity, gates, firewalls, decisions
    python tools/run_phase_3f_energy.py manifests     # write every durable declaration
    python tools/run_phase_3f_energy.py workload      # registered counts (read-only)
    python tools/run_phase_3f_energy.py smoke         # ENGINEERING plumbing, forced fixtures
    python tools/run_phase_3f_energy.py local-probe   # NON-SCIENTIFIC bounded natural probe
    python tools/run_phase_3f_energy.py retention-probe  # EXPLORATORY_DIAGNOSTIC_ONLY observer
    python tools/run_phase_3f_energy.py food-memory-probe  # the bounded-memory condition
    python tools/run_phase_3f_energy.py innate-foraging-probe  # the v0.2 survival ROM
    python tools/run_phase_3f_energy.py status        # revalidate durable artifacts

Two modes exist only so that attempting them fails loudly and explains itself::

    python tools/run_phase_3f_energy.py formal-job
    python tools/run_phase_3f_energy.py campaign

Both refuse. Open decisions **O7** (formal success thresholds) and **O8** (the causal
hunger-probe acceptance threshold) are unresolved, and the unresolved-decision check runs
before any token is examined. There is no ``--token`` flag on this CLI, because no token
exists and offering one would suggest that the gate is a credential problem rather than a
scientific one.

**No scientific parameter is a CLI flag.** The energy contract, the horizon, the food radius
and schedule, the credit rule, the bootstrap thresholds, the episode counts, the checkpoint
schedule and the exploration rates all come from ``phase3f_energy_config``. There is
deliberately no ``--condition``, ``--seed``, ``--episodes``, ``--horizon``, ``--radius``,
``--epsilon``, ``--lr`` or ``--token``. The flags select a mode, an encoder and an output
directory, and nothing else.

``retention-probe`` runs the **same** local-probe configuration, schedule and seeds with a
strictly passive food-memory observer attached. It is ``EXPLORATORY_DIAGNOSTIC_ONLY``, carries
``verdict: null``, runs no formal gate, needs no token, resolves neither O7 nor O8, and writes
into a fresh append-only attempt directory so no earlier artifact can be overwritten. Its
preflight and passivity guards run **before** the frozen encoder is loaded, and it refuses to
start if a parent artifact hash differs or the source tree is dirty. ``local-probe`` itself is
unchanged: with no observer attached the executed path is byte-for-byte the registered one.

``food-memory-probe`` runs the **same** local-probe configuration, schedule, seeds and
observer as ``retention-probe``, with exactly one difference: the agent is built with the
one-slot food memory and the atomic episode-level value update
(:mod:`seed_world.phase3f_energy_memory`). It shares ``retention-probe``'s preflight, is
``EXPLORATORY_DIAGNOSTIC_ONLY``, carries ``verdict: null``, runs no formal gate, needs no
token, resolves neither O7 nor O8, and writes into its own append-only attempt directory
under its own identity, so no control artifact is reachable from it. Its trajectories are
**not** expected to match the control's after learning begins: the memory changes the value
head, and the value head scores the actions.

``innate-foraging-probe`` runs the **v0.2 innate-foraging condition**
(:mod:`seed_world.phase3f_innate`): the v0.2 survival ROM chooses the action that is actually
executed, the learned value selector is not consulted, feeding restores energy without ending
the bout, and the next source of a schedule fixed before the bout becomes active. It carries
its own protocol identity, is ``EXPLORATORY_INNATE_FORAGING_PROBE``, carries ``verdict: null``,
runs no formal gate, needs no token, resolves neither O7 nor O8, uses no food-memory mechanism
and writes under its own root, so no historical artifact is reachable from it. Every directed
behaviour it can produce is hard-coded instinct, declared in ``INSTINCT_MANIFEST`` and entered
in the Emergence Ledger as not claimable.

Nothing here opens a sealed confirmatory layout, nothing here opens a consolidation layout,
and no result computed with the fixture encoder is a scientific result.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import phase3f_energy_config as cfg          # noqa: E402
from seed_world import phase3f_energy_run as R               # noqa: E402
from seed_world import phase3f_energy_workload as WL         # noqa: E402


def _encoder(kind: str):
    """The frozen encoder, or a conspicuously labelled deterministic substitute."""
    if kind == "real":
        from seed_world.encoder import DINOv2Encoder
        from seed_world.phase3f_perception import Phase3FEncoder
        return Phase3FEncoder(DINOv2Encoder())
    if kind == "fixture":
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
        from fake_encoder import FakeEncoder
        print("[3f-energy] ENCODER SUBSTITUTE: deterministic fixture, NOT the frozen "
              "DINOv2-small encoder. Infrastructure validation only.", flush=True)
        return FakeEncoder()
    raise SystemExit(f"unknown encoder {kind!r}")


def _say(msg: str) -> None:
    print(msg, flush=True)


def _threads() -> None:
    import torch
    torch.set_num_threads(cfg.TORCH_NUM_THREADS)


def cmd_verify(args) -> int:
    report = R.verify()
    print(json.dumps(report, indent=1, sort_keys=True, default=str))
    return 0


def cmd_manifests(args) -> int:
    written = R.write_manifests(args.out_dir)
    print(json.dumps({"written": written, "protocol_version": cfg.PROTOCOL_VERSION,
                      "settings_sha256": cfg.settings_sha256()},
                     indent=1, sort_keys=True))
    return 0


def cmd_workload(args) -> int:
    """The registered workload: counts only, never an invented rate."""
    record = WL.workload(feeding_rate=None)
    check = WL.assert_no_consolidation(record)
    print(json.dumps({"workload": record["content"],
                      "consolidation_check": check,
                      "workload_sha256": record["manifest_sha256"]},
                     indent=1, sort_keys=True))
    return 0


def cmd_smoke(args) -> int:
    _threads()
    _say(cfg.SMOKE_MARKER)
    record = R.run_smoke(encoder=_encoder(args.encoder), out_dir=args.out_dir,
                         progress=_say)
    content = record["content"]
    summary = {c: {"episodes": [(e["outcome"], e["n_transitions"]) for e in v["episodes"]],
                   "weights_changed": v.get("weights_changed")}
               for c, v in content["conditions"].items()}
    _say(json.dumps({"result_sha256": record["manifest_sha256"],
                     "wall_seconds": content["wall_seconds"],
                     "summary": summary}, indent=1, sort_keys=True))
    _say(cfg.SMOKE_MARKER)
    return 0


def cmd_local_probe(args) -> int:
    _threads()
    _say(cfg.PROBE_MARKER)
    record = R.run_local_probe(encoder=_encoder(args.encoder), out_dir=args.out_dir,
                              progress=_say)
    content = record["content"]
    _say(json.dumps({"result_sha256": record["manifest_sha256"],
                     "wall_seconds": content["wall_seconds"],
                     "conditions": {
                         c: {"bootstrap": v["bootstrap"]["status"],
                             "natural_fed": v["bootstrap"]["n_natural_fed"],
                             "learned_success": v["learned_phase"]["feeding_success_rate"],
                             "eval_success": v["evaluation"]["feeding_success_rate"]}
                         for c, v in content["conditions"].items()}},
                    indent=1, sort_keys=True))
    _say(cfg.PROBE_MARKER)
    return 0


def cmd_retention_probe(args) -> int:
    """The observed local probe. Preflight first, encoder second -- deliberately."""
    preflight = R.retention_preflight()
    _say(cfg.DIAGNOSTIC_MARKER)
    _say(json.dumps({"preflight": {k: v for k, v in preflight.items()
                                   if not isinstance(v, dict)}},
                    indent=1, sort_keys=True, default=str))
    _threads()
    out = R.run_retention_probe(encoder=_encoder(args.encoder), out_dir=args.out_dir,
                                progress=_say, preflight=preflight)
    content = out["retention_trace"]["content"]
    _say(json.dumps({"root": out["root"],
                     "retention_trace_sha256": out["retention_trace"]["manifest_sha256"],
                     "diagnostic_specification_sha256":
                         content["diagnostic_specification_sha256"],
                     "marker": content["marker"],
                     "verdict": content["verdict"],
                     "acceptance_gate": {
                         "reproduces_original": out["acceptance_gate"][
                             "reproduces_original"],
                         "n_mismatches": out["acceptance_gate"]["n_mismatches"]},
                     "passivity": {
                         "n_guarded_observer_calls":
                             content["passivity_gate"]["n_guarded_observer_calls"],
                         "all_guarded_calls_passed":
                             content["passivity_gate"]["all_guarded_calls_passed"]},
                     "wall_seconds": content["wall_seconds"]},
                    indent=1, sort_keys=True))
    _say(cfg.DIAGNOSTIC_MARKER)
    return 0 if out["acceptance_gate"]["reproduces_original"] else 3


def cmd_food_memory_probe(args) -> int:
    """The bounded-memory condition. Same preflight, same instrument, one changed learner."""
    preflight = R.retention_preflight()
    _say(cfg.DIAGNOSTIC_MARKER)
    _say(json.dumps({"preflight": {k: v for k, v in preflight.items()
                                   if not isinstance(v, dict)}},
                    indent=1, sort_keys=True, default=str))
    _threads()
    out = R.run_food_memory_probe(encoder=_encoder(args.encoder), out_dir=args.out_dir,
                                  progress=_say, preflight=preflight)
    content = out["retention_trace"]["content"]
    analysis = out["analysis"]["content"]
    _say(json.dumps({"root": out["root"],
                     "retention_trace_sha256": out["retention_trace"]["manifest_sha256"],
                     "food_memory_manifest_sha256":
                         out["food_memory_manifest"]["manifest_sha256"],
                     "analysis_sha256": out["analysis"]["manifest_sha256"],
                     "identity": content["identity"],
                     "marker": content["marker"],
                     "verdict": content["verdict"],
                     "acceptance_gate": {
                         "reproduces_original": out["acceptance_gate"][
                             "reproduces_original"],
                         "n_mismatches": out["acceptance_gate"]["n_mismatches"]},
                     "passivity": {
                         "n_guarded_observer_calls":
                             content["passivity_gate"]["n_guarded_observer_calls"],
                         "all_guarded_calls_passed":
                             content["passivity_gate"]["all_guarded_calls_passed"]},
                     "control_definitions_reproduced":
                         analysis["control_definitions_reproduced"]["reproduces_control"],
                     "headlines": {r["field"]: {"control": r["control"],
                                                "food_memory": r["food_memory"]}
                                   for r in analysis["headline_comparison"]["rows"]},
                     "wall_seconds": content["wall_seconds"]},
                    indent=1, sort_keys=True))
    _say(cfg.DIAGNOSTIC_MARKER)
    return 0 if out["acceptance_gate"]["reproduces_original"] else 3


def cmd_innate_probe(args) -> int:
    """The innate-foraging condition. One organism, one seed, no tuning, no memory."""
    from seed_world import phase3f_innate as INN

    _threads()
    _say(INN.INNATE_MARKER)
    out = INN.run_innate_probe(encoder=_encoder(args.encoder), out_dir=args.out_dir,
                               progress=_say)
    content = out["result"]["content"]
    summary = content["summary"]
    _say(json.dumps({"root": out["root"],
                     "result_sha256": out["result"]["manifest_sha256"],
                     "instinct_version": content["instinct"]["version"],
                     "policy_source": content["instinct"]["policy_source"],
                     "instinct_manifest_sha256": content["instinct"]["manifest_sha256"],
                     "emergence_ledger_sha256": content["emergence_ledger_sha256"],
                     "marker": content["marker"], "verdict": content["verdict"],
                     "mode_counts": summary["mode_counts"],
                     "n_natural_feedings": summary["n_natural_feedings"],
                     "n_episodes_with_repeated_feeding":
                         summary["n_episodes_with_repeated_feeding"],
                     "orientation": summary["orientation"],
                     "pursuit": summary["pursuit"],
                     "collision_rate": summary["collision_rate"],
                     "n_fallback_replacements": summary["n_fallback_replacements"],
                     "functional_closure": content["functional_closure"],
                     "wall_seconds": content["wall_seconds"]},
                    indent=1, sort_keys=True))
    _say(INN.INNATE_MARKER)
    return 0


def cmd_status(args) -> int:
    print(json.dumps(R.status(args.out_dir), indent=1, sort_keys=True, default=str))
    return 0


def cmd_blocked(args) -> int:
    """Refuse a formal mode, and say exactly why in terms a reader can act on."""
    try:
        R.authorize_formal()
    except R.FormalAuthorizationBlocked as exc:
        print(json.dumps({"mode": args.cmd, "authorized": False, "reason": str(exc),
                          "blocking_open_decisions":
                              list(cfg.OPEN_DECISIONS_BLOCKING_FORMAL),
                          "token_flag_exists": False,
                          "token_minted": cfg.FORMAL_CONFIRMATION_TOKEN is not None},
                         indent=1, sort_keys=True), file=sys.stderr)
        return 2
    raise SystemExit(                       # pragma: no cover - unreachable while O7/O8 open
        "the formal gate opened while open decisions remain; this is a defect")


def build_parser() -> argparse.ArgumentParser:
    """The whole CLI surface, exposed so a test can enumerate it rather than grep --help."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--encoder", choices=("real", "fixture"), default="real",
                        help="the frozen encoder, or a labelled infrastructure substitute")
    common.add_argument("--out-dir", default=None, help="output root (not a science knob)")

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser(cfg.MODE_VERIFY, parents=[common]).set_defaults(fn=cmd_verify)
    sub.add_parser("manifests", parents=[common]).set_defaults(fn=cmd_manifests)
    sub.add_parser(cfg.MODE_WORKLOAD, parents=[common]).set_defaults(fn=cmd_workload)
    sub.add_parser(cfg.MODE_SMOKE, parents=[common]).set_defaults(fn=cmd_smoke)
    sub.add_parser(cfg.MODE_PROBE, parents=[common]).set_defaults(fn=cmd_local_probe)
    sub.add_parser(cfg.MODE_RETENTION_PROBE,
                   parents=[common]).set_defaults(fn=cmd_retention_probe)
    sub.add_parser(cfg.MODE_FOOD_MEMORY_PROBE,
                   parents=[common]).set_defaults(fn=cmd_food_memory_probe)
    sub.add_parser(cfg.MODE_INNATE_PROBE,
                   parents=[common]).set_defaults(fn=cmd_innate_probe)
    sub.add_parser(cfg.MODE_STATUS, parents=[common]).set_defaults(fn=cmd_status)

    for blocked in (cfg.MODE_FORMAL_JOB, cfg.MODE_CAMPAIGN):
        p = sub.add_parser(blocked, parents=[common],
                           help="REFUSED while open decisions O7/O8 remain unresolved")
        p.set_defaults(fn=cmd_blocked)
    return parser


def option_strings() -> set:
    """Every flag the CLI actually accepts, across every subcommand."""
    parser = build_parser()
    found = set()

    def _walk(p):
        for action in p._actions:                       # noqa: SLF001 - introspection is
            found.update(action.option_strings)         # the point of this helper
            if isinstance(action, argparse._SubParsersAction):   # noqa: SLF001
                for sp in action.choices.values():
                    _walk(sp)

    _walk(parser)
    return found


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
