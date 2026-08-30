"""Canonical command for the Phase 3-F innate-foraging **closure campaign**.

    cd v0_2
    python tools/run_phase_3f_innate_closure.py verify        # identity, seeds, config, gates
    python tools/run_phase_3f_innate_closure.py status        # which registered jobs are done
    python tools/run_phase_3f_innate_closure.py campaign      # every pending replicate
    python tools/run_phase_3f_innate_closure.py validate      # revalidate all five jobs
    python tools/run_phase_3f_innate_closure.py summarize     # aggregate, replicate-level
    python tools/run_phase_3f_innate_closure.py export-web    # browser-readable replay
    python tools/run_phase_3f_innate_closure.py archive       # one portable zip + its hash

``run-replicate`` exists so ``campaign`` can give each replicate its own process. It takes
the replicate **index**, never a seed: the seed comes from the committed registry in
:mod:`seed_world.phase3f_innate_closure` and there is deliberately no way to supply one.

**No scientific parameter is a CLI flag.** There is no ``--seed``, no ``--bouts``, no
``--horizon``, no ``--epsilon``, no ``--condition``, no ``--layouts``, no ``--memory`` and no
``--token``. The flags select a campaign directory, an encoder and an output location, and
nothing else. The seed matrix, the eight bouts per replicate, the closure criteria and the
three-of-five support threshold are all frozen in the module and hashed into the
specification before any replicate runs.

The campaign is **resumable by construction**. Each replicate writes into a fresh append-only
``attempt_NNN`` directory; a completed attempt is revalidated and skipped; a failed or
interrupted one is preserved exactly as it was and retried under the identical registered seed
in a new attempt directory. A Colab disconnection is therefore a technical interruption, not a
new scientific draw, and re-running continues from the first incomplete registered replicate.

Nothing here commits, pushes, or touches a notebook.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import phase3f_innate as INN                # noqa: E402
from seed_world import phase3f_innate_closure as CL         # noqa: E402
from seed_world import phase3f_instinct as INST             # noqa: E402
from seed_world import phase3f_replay as RP                 # noqa: E402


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
        print("[closure] ENCODER SUBSTITUTE: deterministic fixture, NOT the frozen "
              "DINOv2-small encoder. Infrastructure validation only.", flush=True)
        return FakeEncoder()
    raise SystemExit(f"unknown encoder {kind!r}")


def _say(msg: str) -> None:
    print(msg, flush=True)


def _threads() -> None:
    import torch
    from seed_world import phase3f_energy_config as cfg
    torch.set_num_threads(cfg.TORCH_NUM_THREADS)


def _dump(obj) -> None:
    print(json.dumps(obj, indent=1, sort_keys=True, default=str))


def cmd_verify(args) -> int:
    """Every identity the notebook checks before it is allowed to start anything."""
    report = {
        "campaign_id": CL.CLOSURE_CAMPAIGN_ID,
        "marker": CL.CLOSURE_MARKER,
        "contract_document": CL.CONTRACT_DOC,
        "specification_sha256": CL.specification_sha256(),
        "seed_registry_sha256": CL.seed_registry_sha256(),
        "frozen_configuration_sha256": CL.frozen_configuration_sha256(),
        "instinct": {"version": INST.INSTINCT_VERSION,
                     "policy_source": INST.POLICY_SOURCE,
                     "manifest_sha256": INST.manifest_hash()},
        "replay_schema_version": RP.REPLAY_SCHEMA_VERSION,
        "matrix": {"n_replicates": CL.N_REPLICATES,
                   "bouts_per_replicate": CL.BOUTS_PER_REPLICATE,
                   "total_bouts": CL.TOTAL_BOUTS,
                   "jobs": [j.job_id for j in CL.job_matrix()]},
        "seed_bundles": [b.as_record() for b in CL.SEED_REGISTRY],
        "closure_criteria": list(CL.CLOSURE_CRITERIA),
        "min_replicates_meeting_closure": CL.MIN_REPLICATES_MEETING_CLOSURE,
        "food_memory_condition_enabled": False,
        "permitted_conclusion": CL.PERMITTED_CONCLUSION,
        "prohibited_claims": list(CL.PROHIBITED_CLAIMS),
    }
    _dump(report)
    return 0


def cmd_status(args) -> int:
    _dump(CL.campaign_status(args.campaign_dir))
    return 0


def cmd_run_replicate(args) -> int:
    """One registered replicate, in this process. The seed comes from the registry."""
    _threads()
    _say(CL.CLOSURE_MARKER)
    bundle = CL.bundle_for(args.replicate)
    _say(f"[closure] replicate {bundle.replicate}: world_seed={bundle.world_seed} "
         f"model_seed={bundle.model_seed} ({bundle.origin})")
    out = CL.run_replicate(encoder=_encoder(args.encoder),
                           campaign_dir=args.campaign_dir,
                           replicate=int(args.replicate), progress=_say)
    c = out["record"]["content"]
    _dump({"job_id": c["job_id"], "attempt": c["attempt"],
           "attempt_dir": out["attempt_dir"],
           "result_sha256": c["result_sha256"],
           "replay_bouts": c["replay"]["n_bouts"],
           "validity_all_passed": c["validity"]["all_passed"],
           "meets_all_closure_criteria":
               c["replicate_summary"]["meets_all_closure_criteria"],
           "wall_seconds": c["wall_seconds"]})
    _say(CL.CLOSURE_MARKER)
    return 0


def cmd_campaign(args) -> int:
    """Every pending registered replicate, each in its own process, no pauses."""
    _say(CL.CLOSURE_MARKER)
    out = CL.run_campaign(campaign_dir=args.campaign_dir, encoder_kind=args.encoder,
                          progress=_say)
    _dump(out["status"])
    _say(CL.CLOSURE_MARKER)
    return 0


def cmd_validate(args) -> int:
    record = CL.validate_campaign(args.campaign_dir)
    _dump({"validation_sha256": record["manifest_sha256"],
           "n_jobs": record["content"]["n_jobs"],
           "all_valid": record["content"]["all_valid"]})
    return 0


def cmd_summarize(args) -> int:
    record = CL.summarize_campaign(args.campaign_dir)
    c = record["content"]
    _dump({"summary_sha256": record["manifest_sha256"],
           "n_replicates": c["n_replicates"], "n_bouts": c["n_bouts"],
           "totals": c["totals"], "closure": c["closure"],
           "descriptive_only": c["descriptive_only"],
           "reference_replicate_reproduces":
               c["reference_replicate"].get("reproduces_committed_local_run"),
           "conclusion_this_run": c["conclusion_this_run"],
           "verdict": c["verdict"]})
    return 0


def cmd_export_web(args) -> int:
    out = CL.export_web(args.campaign_dir, out_dir=args.out_dir)
    _dump({"web_dir": out["web_dir"], "n_replicates": out["n_replicates"],
           "n_bouts": out["n_bouts"],
           "index_sha256": out["index"]["replay_sha256"],
           "manifest_sha256": out["manifest"]["replay_sha256"],
           "schema_version": RP.REPLAY_SCHEMA_VERSION})
    return 0


def cmd_archive(args) -> int:
    _dump(CL.archive_campaign(args.campaign_dir, out_path=args.out_dir))
    return 0


def build_parser() -> argparse.ArgumentParser:
    """The whole CLI surface, exposed so a test can enumerate it rather than grep --help."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--campaign-dir", required=True,
                        help="the stable campaign directory (not a science knob)")
    common.add_argument("--encoder", choices=("real", "fixture"), default="real",
                        help="the frozen encoder, or a labelled infrastructure substitute")

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("verify", help="identity, seed registry, frozen configuration")
    v.set_defaults(fn=cmd_verify)

    sub.add_parser("status", parents=[common]).set_defaults(fn=cmd_status)
    sub.add_parser("campaign", parents=[common]).set_defaults(fn=cmd_campaign)
    sub.add_parser("validate", parents=[common]).set_defaults(fn=cmd_validate)
    sub.add_parser("summarize", parents=[common]).set_defaults(fn=cmd_summarize)

    w = sub.add_parser("export-web", parents=[common])
    w.add_argument("--out-dir", default=None, help="output root (not a science knob)")
    w.set_defaults(fn=cmd_export_web)

    a = sub.add_parser("archive", parents=[common])
    a.add_argument("--out-dir", default=None, help="archive path (not a science knob)")
    a.set_defaults(fn=cmd_archive)

    r = sub.add_parser("run-replicate", parents=[common],
                       help="one registered replicate; used by 'campaign' per process")
    r.add_argument("--replicate", type=int, required=True,
                   choices=list(CL.REPLICATES),
                   help="the registered replicate INDEX; the seed comes from the registry")
    r.set_defaults(fn=cmd_run_replicate)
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
