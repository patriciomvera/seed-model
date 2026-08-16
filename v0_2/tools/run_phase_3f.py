"""Canonical command for Phase 3-F (the hunger-driven agent).

    cd v0_2
    python tools/run_phase_3f.py verify           # protocol, hashes, roles, firewalls
    python tools/run_phase_3f.py step-zero        # the perception audit, alone
    python tools/run_phase_3f.py exposure-guard   # predictor-free; the ladder
    python tools/run_phase_3f.py smoke            # bounded engineering shape, real encoder
    python tools/run_phase_3f.py formal-job --job <id> --token <TOKEN>
    python tools/run_phase_3f.py campaign --token <TOKEN>
    python tools/run_phase_3f.py workload         # registered counts (read-only)
    python tools/run_phase_3f.py status           # revalidate durable artifacts

``smoke`` and ``formal-job`` run **the same code with the same configuration** and differ only
in shape. **No scientific parameter is a CLI flag**: the episode horizon and the food radius
come from the exposure guard, which derives them from the body's own walk and freezes them
before a weight exists; the conditions, seeds, roles, learning rates, discount, candidate
actions, exploration schedule and consolidation rule all come from ``phase3f_config``. The
flags select a mode, an encoder, a job id, an output directory and an authorization token —
nothing else. There is deliberately no ``--condition``, ``--seed``, ``--layout``, ``--lr``,
``--horizon`` or ``--radius``.

Nothing here opens a sealed confirmatory layout, and no result computed with the fixture
encoder is a scientific result.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import phase3f_artifacts as ART      # noqa: E402
from seed_world import phase3f_config as cfg         # noqa: E402
from seed_world import phase3f_guard as GD           # noqa: E402
from seed_world import phase3f_ledger as LG          # noqa: E402
from seed_world import phase3f_roles as RL           # noqa: E402
from seed_world import phase3f_run as R              # noqa: E402
from seed_world import phase3f_workload as WL        # noqa: E402


def _encoder(kind: str):
    """The frozen encoder, or a conspicuously labelled deterministic substitute."""
    if kind == "real":
        from seed_world.encoder import DINOv2Encoder
        return DINOv2Encoder()
    if kind == "fixture":
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
        from fake_encoder import FakeEncoder
        print("[3f] ENCODER SUBSTITUTE: deterministic fixture, NOT the frozen DINOv2-small "
              "encoder. Infrastructure validation only.", flush=True)
        return FakeEncoder()
    raise SystemExit(f"unknown encoder {kind!r}")


def _say(msg: str) -> None:
    print(msg, flush=True)


def cmd_verify(args) -> int:
    report = R.verify()
    print(json.dumps(report, indent=1, sort_keys=True, default=str))
    return 0 if report["runnable"] else 1


def cmd_step_zero(args) -> int:
    import torch
    torch.set_num_threads(cfg.TORCH_NUM_THREADS)
    record = R.run_step_zero(_encoder(args.encoder), encoder_kind=args.encoder,
                             progress=_say)
    c = record["content"]
    _say(json.dumps({"status": c["verdict"]["status"],
                     "selected_pipeline": c["selected_pipeline"],
                     "checks": c["verdict"]["checks"],
                     "coverage": {k: {"rays": v["aperture"]["retained_rays_per_eye"],
                                      "fov_deg": v["aperture"]["encoded_fov_deg_per_eye"],
                                      "bearing_zero": v["aperture"]["bearing_zero_encoded"],
                                      "overlap": v["aperture"][
                                          "binocular_overlap_survives_encoding"],
                                      "manifest": v["perception_pipeline_sha256"]}
                                  for k, v in c["arms"].items()},
                     "record_sha256": record["manifest_sha256"]}, indent=1, sort_keys=True))
    return 0 if c["verdict"]["status"] == "PASS" else 1


def cmd_exposure_guard(args) -> int:
    per_cell = (cfg.SMOKE_GUARD_EPISODES_PER_CELL if args.shape == "smoke"
                else cfg.GUARD_EPISODES_PER_CELL)
    record = R.run_exposure_guard(episodes_per_cell=per_cell, progress=_say)
    c = record["content"]
    _say(json.dumps({"status": c["status"], "selected": c["selected"],
                     "rungs_run": c["ladder"]["rungs_run"],
                     "targets_lowered": c["ladder"]["targets_lowered"],
                     "record_sha256": record["manifest_sha256"]}, indent=1, sort_keys=True))
    if c["status"] != GD.STATUS_PASS:
        _say("[3f] EXPOSURE INSUFFICIENT — the first broken link is 'accidental resolution "
             "exposure'. Adjust only the bounded first-stage geometry or horizon, before any "
             "learned-agent result. Never add a direction signal, an approach reward, a "
             "proximity bonus or a privileged cue.")
        return 1
    return 0


def _run_one(args, *, record_kind: str, condition: str, seed: int, forced: int = None) -> int:
    import torch
    torch.set_num_threads(cfg.TORCH_NUM_THREADS)
    mode = cfg.MODE_SMOKE if record_kind == cfg.SMOKE_RECORD_KIND else cfg.MODE_FORMAL_JOB
    shape = R.shape_for(mode)
    # A smoke tree is keyed by the campaign identity it was produced under, so a protocol
    # revision writes beside its predecessor rather than over it.
    root = ART.out_dir(mode, args.out_dir,
                       identity=R.campaign_record()["manifest_sha256"]
                       if mode == cfg.MODE_SMOKE else None)

    _, guard = R.load_gate_records()
    resolved = GD.resolved_shape(guard)
    horizon = shape.horizon_override or resolved["horizon"]

    jid = R.job_id(condition, seed)
    done = ART.job_is_complete(root, jid)
    if done and not args.force:
        _say(f"[3f] {jid}: already complete and revalidated at {done}; skipping")
        return 0
    attempt = ART.next_attempt(root, jid)
    outdir = ART.attempt_dir(root, jid, attempt)
    _say(f"[3f] {jid}: attempt {attempt} -> {outdir}")

    record = R.run_job(condition=condition, seed=seed, encoder=_encoder(args.encoder),
                       shape=shape, horizon=horizon, food_radius=resolved["food_radius"],
                       record_kind=record_kind, forced_resolution_step=forced,
                       progress=_say)
    ART.write(os.path.join(outdir, ART.RESULT_FILE), record)
    ART.write(os.path.join(outdir, ART.LEDGER_FILE),
              LG.build_ledger(record_kind=record_kind))
    with open(os.path.join(outdir, "EMERGENCE_LEDGER.txt"), "w", encoding="utf-8") as fh:
        fh.write(LG.render_text(LG.build_ledger(record_kind=record_kind)))
    c = record["content"]
    _say(json.dumps({"job_id": c["job_id"], "record_kind": c["record_kind"],
                     "run_status": c["run_status"], "horizon": c["horizon"],
                     "training": c["training"], "evaluation": c["evaluation"],
                     "action_sensitivity": c["action_sensitivity"],
                     "record_sha256": record["manifest_sha256"]},
                    indent=1, sort_keys=True, default=str))
    return 0


def cmd_smoke(args) -> int:
    _say(cfg.SMOKE_MARKER)
    campaign = R.campaign_record()
    ART.write(os.path.join(ART.DEFAULT_OUT_DIR, ART.ROLE_FILE), RL.build_role_manifest())
    ART.write(os.path.join(ART.DEFAULT_OUT_DIR, ART.CAMPAIGN_FILE), campaign)
    _say(f"[3f] protocol {cfg.PROTOCOL_VERSION} · campaign "
         f"{campaign['manifest_sha256'][:12]} (supersedes "
         f"{', '.join(cfg.SUPERSEDED_PROTOCOL_VERSIONS)})")
    for condition in cfg.CONDITIONS:
        rc = _run_one(args, record_kind=cfg.SMOKE_RECORD_KIND, condition=condition,
                      seed=cfg.SMOKE_SEEDS[0],
                      forced=(cfg.SMOKE_HORIZON - 2) if args.forced_resolution else None)
        if rc != 0:
            return rc
    _say(cfg.SMOKE_MARKER)
    return 0


def cmd_formal_job(args) -> int:
    auth = R.authorize_formal(token=args.token,
                              expected_protocol_sha256=args.protocol_sha256)
    _say(f"[3f] authorized: protocol {auth['protocol_sha256'][:16]}, "
         f"guard {auth['guard_sha256'][:16]}")
    jobs = {j["job_id"]: j for j in R.job_matrix()}
    if args.job not in jobs:
        raise SystemExit(f"unknown job {args.job!r}; see `campaign --dry-run`")
    job = jobs[args.job]
    return _run_one(args, record_kind=cfg.FORMAL_RECORD_KIND, condition=job["condition"],
                    seed=job["seed"])


def cmd_campaign(args) -> int:
    record = R.campaign_record()
    ART.write(os.path.join(ART.DEFAULT_OUT_DIR, ART.CAMPAIGN_FILE), record)
    jobs = record["content"]["jobs"]
    if args.dry_run:
        _say(json.dumps({"n_jobs": len(jobs), "jobs": [j["job_id"] for j in jobs],
                         "campaign_sha256": record["manifest_sha256"]},
                        indent=1, sort_keys=True))
        return 0
    R.authorize_formal(token=args.token, expected_protocol_sha256=args.protocol_sha256)
    for job in jobs:
        rc = _run_one(args, record_kind=cfg.FORMAL_RECORD_KIND,
                      condition=job["condition"], seed=job["seed"])
        if rc != 0:
            _say(f"[3f] STOPPING at first failure: {job['job_id']}")
            return rc
    return 0


def cmd_workload(args) -> int:
    """The registered workload: counts only, never an invented rate."""
    guard = None
    try:
        guard = ART.read(os.path.join(ART.DEFAULT_OUT_DIR, ART.GUARD_FILE))
    except ART.ArtifactError:
        pass
    sel = guard["content"].get("selected") if guard else None
    record = WL.workload(
        horizon=(sel["horizon"] if sel else None),
        guard_contact_rate=(sel["contact_rate"]["point"] if sel else None))
    agreement = WL.assert_matches_campaign(R.campaign_record(), record)
    ART.write(os.path.join(ART.DEFAULT_OUT_DIR, ART.WORKLOAD_FILE), record)
    print(json.dumps({"workload": record["content"], "agreement": agreement,
                      "workload_sha256": record["manifest_sha256"]},
                     indent=1, sort_keys=True))
    return 0


def cmd_status(args) -> int:
    print(json.dumps(R.status(args.out_dir), indent=1, sort_keys=True, default=str))
    return 0


def build_parser() -> argparse.ArgumentParser:
    """The whole CLI surface, exposed so a test can enumerate it rather than grep --help."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--encoder", choices=("real", "fixture"), default="real",
                        help="the frozen encoder, or a labelled infrastructure substitute")
    common.add_argument("--out-dir", default=None, help="output root (not a science knob)")
    common.add_argument("--force", action="store_true",
                        help="re-run a job that is already complete (new attempt directory)")

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser(cfg.MODE_VERIFY, parents=[common]).set_defaults(fn=cmd_verify)
    sub.add_parser(cfg.MODE_STEP_ZERO, parents=[common]).set_defaults(fn=cmd_step_zero)

    p_guard = sub.add_parser(cfg.MODE_EXPOSURE_GUARD, parents=[common])
    p_guard.add_argument("--shape", choices=("formal", "smoke"), default="formal",
                         help="sample size only; the ladder and every threshold are frozen")
    p_guard.set_defaults(fn=cmd_exposure_guard)

    p_smoke = sub.add_parser(cfg.MODE_SMOKE, parents=[common])
    p_smoke.add_argument("--forced-resolution", action="store_true",
                         help="NON-SCIENTIFIC engineering fixture: force one resolution so "
                              "the learning path is exercised deterministically")
    p_smoke.set_defaults(fn=cmd_smoke)

    p_job = sub.add_parser(cfg.MODE_FORMAL_JOB, parents=[common])
    p_job.add_argument("--job", required=True, help="exactly one matrix job id")
    p_job.add_argument("--token", default=None, help="the formal confirmation token")
    p_job.add_argument("--protocol-sha256", default=None)
    p_job.set_defaults(fn=cmd_formal_job)

    p_camp = sub.add_parser(cfg.MODE_CAMPAIGN, parents=[common])
    p_camp.add_argument("--token", default=None)
    p_camp.add_argument("--protocol-sha256", default=None)
    p_camp.add_argument("--dry-run", action="store_true",
                        help="print the derived matrix without running anything")
    p_camp.set_defaults(fn=cmd_campaign)

    sub.add_parser(cfg.MODE_WORKLOAD, parents=[common]).set_defaults(fn=cmd_workload)
    sub.add_parser(cfg.MODE_STATUS, parents=[common]).set_defaults(fn=cmd_status)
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
