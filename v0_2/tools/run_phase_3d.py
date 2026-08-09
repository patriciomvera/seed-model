"""Canonical command for Phase 3-D (Dynamic-World Discovery).

    cd v0_2
    python tools/run_phase_3d.py verify                       # config, manifests, blockers
    python tools/run_phase_3d.py coverage-audit               # calibration-only, no encoder
    python tools/run_phase_3d.py dry-run                      # manifests only, no evaluation
    python tools/run_phase_3d.py smoke                        # the NON-SCIENTIFIC smoke test
    python tools/run_phase_3d.py package --campaign-dir <dir> # export packages
    python tools/run_phase_3d.py validate --campaign-dir <dir>          # one-command validator
    python tools/run_phase_3d.py validate --export-dir <dir> --dest <d> # reconstruct + validate
    python tools/run_phase_3d.py discovery ...                # REFUSES: see below

``smoke`` is the default mode and uses **calibration layouts only**. ``discovery`` cannot run
in this repository state and says exactly why: the protocol is a draft, all eleven candidate
scientific decisions are unapproved, and the formally selected ``f_self`` checkpoint artifacts
are not present here.

**No scientific parameter is a CLI default.** The flags select a manifest, a mode, an output
directory, or an execution substitute. Every scientific value — the movement law, the velocity
distribution, the boundary rule, the object geometry, the reset interval, the exposure, the
layout and replicate counts, the checkpoint set, the shuffle construction — comes from
``seed_world.phase3d_config`` as a *candidate awaiting approval* and, at run time, from a
hashed manifest. The smoke-shape flags exist only to make the non-scientific smoke small and
are rejected outright by the discovery guard.

Nothing here opens a sealed confirmatory layout, and no smoke record enters a discovery index.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import phase3d_artifacts as ART        # noqa: E402
from seed_world import phase3d_checkpoints as CK       # noqa: E402
from seed_world import phase3d_config as cfg           # noqa: E402
from seed_world import phase3d_coverage as COV         # noqa: E402
from seed_world import phase3d_dynamics as DYN         # noqa: E402
from seed_world import phase3d_layouts as PL           # noqa: E402
from seed_world import phase3d_resets as RS            # noqa: E402
from seed_world import phase3d_run as R                # noqa: E402
from seed_world.online_records import write_json       # noqa: E402


def _encoder(kind: str):
    """Build the encoder for a run.

    ``real`` constructs the guarded ``DINOv2Encoder``, which verifies the committed
    ``param_sha256`` BEFORE any inference is possible and refuses to run on drifted weights.
    ``fixture`` is a deterministic substitute for the local engineering smoke; it is
    conspicuously labelled in the provenance record and produces nothing with perceptual
    meaning. Unpinned weights are never downloaded and the frozen encoder is never silently
    replaced.
    """
    if kind == "real":
        from seed_world.encoder import DINOv2Encoder
        return DINOv2Encoder()
    if kind == "fixture":
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
        from fake_encoder import FakeEncoder
        print("[smoke] ENCODER SUBSTITUTE: deterministic fixture, NOT the frozen DINOv2-small "
              "encoder. Infrastructure validation only.")
        return FakeEncoder()
    raise SystemExit(f"unknown encoder {kind!r}")


def cmd_verify(args) -> int:
    """Report configuration integrity and every condition that blocks a discovery run."""
    bank = PL.build_bank()
    split_manifest = PL.build_split_manifest(bank)
    dynamics = DYN.build_dynamics()
    reset_policy = RS.ResetPolicy(interval=cfg.CANDIDATE_RESET_INTERVAL)
    formal = CK.expected_formal_entries()

    blockers = []
    if cfg.PROTOCOL_STATUS != "FROZEN":
        blockers.append(f"protocol status is {cfg.PROTOCOL_STATUS} ({cfg.PROTOCOL_PATH})")
    for key in cfg.unresolved_decisions():
        blockers.append(f"unapproved scientific decision: {key}")
    try:
        CK.assert_provenance_complete(formal)
    except CK.CheckpointError as exc:
        blockers.append(str(exc).split(". A real")[0])

    report = {
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "manifest_hashes": {
            "layout_split": split_manifest["manifest_sha256"],
            "world_dynamics": dynamics.manifest()["manifest_sha256"],
            "reset_policy": reset_policy.manifest()["manifest_sha256"],
        },
        "layout_bank": {s: len(PL.split_layout_ids(bank, s)) for s in cfg.SPLITS},
        "prior_bank_disjointness": PL.assert_disjoint_from_prior_banks(bank),
        "formal_checkpoint_identities": [e.identity() for e in formal],
        "right_censoring": cfg.bridge_right_censoring(),
        "discovery_blockers": blockers,
        "discovery_runnable": not blockers,
    }
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0


def cmd_coverage_audit(args) -> int:
    """The calibration-only spatial-coverage diagnostic. No encoder, no predictor."""
    intervals = args.intervals or [8, 16, 32, 64]
    rec = COV.recommend_reset_interval(
        candidate_intervals=intervals, n_streams_per_layout=args.streams_per_layout,
        n_transitions=args.transitions, layout_ids=None)
    out = args.out_dir or os.path.join(R.DEFAULT_CAMPAIGN_DIR, "_coverage_audit")
    path = COV.write_audit(os.path.join(out, "coverage_audit.json"), rec)
    print(json.dumps({k: v for k, v in rec.items() if k != "candidates"}, indent=1,
                     sort_keys=True, default=str))
    for c in rec.get("candidates", []):
        print(f"  interval={str(c.get('interval')):>5}  "
              f"interior={c.get('interior_fraction'):.4f}  "
              f"cells={c.get('cell_coverage'):.4f}  "
              f"contact={c.get('contact_fraction'):.4f}  "
              f"realized/attempted={c.get('realized_over_attempted'):.4f}  "
              f"meets_criterion={c.get('meets_criterion')}")
    print(f"[coverage-audit] written -> {path}")
    print(f"[coverage-audit] recommended interval: {rec.get('recommended_interval')} "
          f"(approval status: {rec.get('approval_status')})")
    print("[coverage-audit] ADVISORY ONLY. The reset interval is a decision for Pato "
          f"({cfg.DECISION_RESET_INTERVAL}) and may never be chosen from residual outcomes.")
    return 0


def cmd_dry_run(args) -> int:
    """Write every manifest without evaluating anything."""
    config = R.smoke_config(**_shape(args))
    out_dir = args.out_dir or os.path.join(R.DEFAULT_CAMPAIGN_DIR, "_dry_run")
    bank = PL.build_bank()
    hashes = R.write_provenance(
        out_dir, config=config, encoder=_encoder(args.encoder),
        dynamics=DYN.build_dynamics(), reset_policy=config.reset_policy(),
        split_manifest=PL.build_split_manifest(bank),
        checkpoint_manifest=CK.build_checkpoint_manifest(
            CK.expected_formal_entries()),
        timestamp=R.utc_now())
    print(json.dumps({"mode": config.mode, "manifest_hashes": hashes,
                      "unresolved_decisions": cfg.unresolved_decisions(),
                      "evaluation_performed": False}, indent=1, sort_keys=True))
    return 0


def cmd_smoke(args) -> int:
    """The NON-SCIENTIFIC, calibration-only engineering smoke."""
    config = R.smoke_config(**_shape(args))
    out_dir = args.out_dir or os.path.join(R.DEFAULT_CAMPAIGN_DIR, "_smoke")
    res = R.run_smoke(out_dir, config, _encoder(args.encoder), session_id=args.session_id)
    print(f"[smoke] session {res['session_id']}: {res['n_streams']} paired streams, "
          f"{res['n_units']} checkpoint-block x layout units")
    for c in res["cells"]:
        ident = c.checkpoint_identity
        print(f"[smoke] {ident['block_id']} (formal replicate {ident['formal_replicate']}, "
              f"selected update {ident['selected_update']}, right-censored="
              f"{ident['right_censored']}) {c.layout_id}: "
              + "  ".join(f"{k}={c.cell_means[k]:.6f}" for k in cfg.CELLS))
    if args.package:
        pk = ART.build_packages(out_dir, overwrite=True)
        print(f"[smoke] packages: "
              + ", ".join(f"{k} ({v['bytes']} bytes)" for k, v in pk["packages"].items()))
    report = ART.validate_campaign(out_dir, strict=False)
    print(f"[smoke] campaign validation: ok={report['ok']} "
          f"({report['n_entries']} indexed artifacts, {len(report['errors'])} errors)")
    print(f"[smoke] {cfg.SMOKE_MARKER}")
    return 0 if report["ok"] else 1


def cmd_package(args) -> int:
    root = args.campaign_dir
    index = ART.build_campaign_index(root)
    ART.write_campaign_index(root, index)
    ART.write_sha256sums(root, index)
    ART.assert_no_secrets(root, index)
    pk = ART.build_packages(root, max_bytes=args.max_bytes, overwrite=args.overwrite)
    print(json.dumps(pk, indent=1, sort_keys=True))
    return 0


def cmd_validate(args) -> int:
    """One command that validates a campaign — in place, or reconstructed from its exports."""
    if args.export_dir:
        dest = args.dest or os.path.join(args.export_dir, "_reconstructed")
        report = ART.validate_reconstructed(args.export_dir, dest, strict=False)
    else:
        report = ART.validate_campaign(args.campaign_dir, strict=False)
    print(json.dumps(report, indent=1, sort_keys=True, default=str))
    return 0 if report["ok"] else 1


def cmd_factorial(args) -> int:
    """One bounded exploratory factorial run with the five imported formal checkpoints.

    Explicitly EXPLORATORY: the world parameters are reversible candidates, recorded and
    hashed but not frozen and not approved. It is discovery, it confirms nothing, and it never
    opens the sealed confirmatory split.
    """
    import time
    from seed_world import phase3d_experiment as EXP
    from seed_world import phase3d_import as IMP
    from seed_world.online_records import write_json as wj

    config = EXP.ExploratoryConfig(
        streams_per_layout=args.streams_per_layout,
        transitions_per_stream=args.transitions_per_stream,
        n_discovery_layouts=args.n_discovery_layouts,
        n_calibration_layouts=args.n_calibration_layouts)
    out_dir = args.out_dir or os.path.join(R.DEFAULT_CAMPAIGN_DIR, "exploratory_factorial_v1")

    imported = IMP.import_formal_checkpoints(source_commit=R.git_commit(),
                                             timestamp=R.utc_now())
    manifest = imported["manifest"]
    predictors = CK.load_manifest_ordered(manifest, IMP.LOCAL_ARTIFACT_DIR)
    print(f"[factorial] {len(predictors)} formal checkpoints verified and frozen:")
    for p in predictors:
        i = p.identity()
        print(f"           block {i['block_id']}  formal replicate {i['formal_replicate']}  "
              f"update {i['selected_update']}  right_censored={i['right_censored']}  "
              f"{i['checkpoint_sha256'][:16]}")

    encoder = _encoder(args.encoder)
    bank = PL.build_bank()
    t0 = time.time()

    def progress(split, lid, k, cursor):
        print(f"[factorial] {split:11} {lid} stream {k}  {cursor} pairs  "
              f"{time.time() - t0:6.0f}s", flush=True)

    splits = {}
    for split, n in ((cfg.SPLIT_CALIBRATION, config.n_calibration_layouts),
                     (cfg.SPLIT_DISCOVERY, config.n_discovery_layouts)):
        splits[split] = EXP.build_split_data(bank, split, config, encoder, n_layouts=n,
                                             progress=progress)

    results = {}
    for split, data in splits.items():
        cells = EXP.run_factorial(data, predictors)
        results[split] = {"cells": cells, "summary": EXP.summarize(cells, data)}

    disc = results[cfg.SPLIT_DISCOVERY]["summary"]
    print(f"\n[factorial] DISCOVERY overall cells: "
          + "  ".join(f"{k}={disc['cells'][k]:.6f}" for k in cfg.CELLS))
    print(f"[factorial] DISCOVERY contrasts:      "
          + "  ".join(f"{k}={disc['contrasts'][k]:+.6f}" for k in cfg.CONTRASTS))
    print(f"[factorial] delta_world relative to E_SC: "
          f"{disc['delta_world_relative_to_E_SC']:+.4%}")
    c = disc["consistency"]
    print(f"[factorial] consistency: overall>0={c['delta_world_positive_overall']}  "
          f"layouts {c['layouts_positive']}/{c['layouts_total']}  "
          f"checkpoints {c['checkpoints_positive']}/{c['checkpoints_total']}  "
          f"survives co-location exclusion={c['survives_co_location_exclusion']}")
    print(f"[factorial] co-located {disc['n_co_located']}/{disc['n_matched_pairs']}  "
          f"visible change {disc['n_visible_change']}/{disc['n_matched_pairs']}")

    payload = {
        "schema": "phase3d_exploratory_factorial_result",
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "phase": "discovery (NOT confirmation)",
        "configuration": config.record(),
        "checkpoint_manifest_sha256": manifest["manifest_sha256"],
        "checkpoints": [p.identity() for p in predictors],
        "right_censoring": cfg.bridge_right_censoring(),
        "splits": {s: results[s]["summary"] for s in results},
        "qualifies_for_threshold_step": EXP.qualifies(disc),
        "wall_clock_seconds": round(time.time() - t0, 1),
    }

    if EXP.qualifies(disc):
        payload["threshold_evaluation"] = EXP.threshold_evaluation(
            results[cfg.SPLIT_CALIBRATION]["cells"], results[cfg.SPLIT_DISCOVERY]["cells"],
            splits[cfg.SPLIT_DISCOVERY], config)
        o = payload["threshold_evaluation"]["overall"]
        print(f"\n[factorial] fixed threshold (calibration {config.static_percentile}th pct), "
              f"applied once to held-out discovery layouts:")
        print(f"           static false-positive rate {o['static_false_positive_rate']:.4f}  "
              f"moving detection {o['moving_detection_rate']:.4f}  "
              f"AUROC {o['auroc_static_vs_moving']:.4f}")
    else:
        payload["threshold_evaluation"] = None
        print("\n[factorial] consistency criteria NOT met -> no detector is built, no "
              "parameter is tuned, and no further experiment is launched.")

    wj(os.path.join(out_dir, "exploratory_factorial_result.json"), payload)
    wj(os.path.join(out_dir, "f_self_checkpoint_manifest.json"), manifest)
    for split, data in splits.items():
        wj(os.path.join(out_dir, f"raw_cells_{split}.json"),
           {"split": split,
            "note": ("per-transition errors are included so the run can be re-analysed "
                     "without re-encoding; they are ~20k floats, not heavy data"),
            "units": [c.as_record(include_per_transition=True)
                      for c in results[split]["cells"]]})
        wj(os.path.join(out_dir, f"sidecar_{split}.json"),
           {"split": split, "note": "god's-eye only; never a predictor input",
            "rows": data.annotations})
    print(f"\n[factorial] written -> {out_dir}")
    return 0


def cmd_discovery(args) -> int:
    """The discovery entry point. It refuses, and it says exactly why."""
    config = R.RunConfig(mode=cfg.MODE_DISCOVERY, split=args.split)
    approvals = None
    if args.approvals:
        with open(args.approvals, "r", encoding="utf-8") as fh:
            approvals = json.load(fh)
    try:
        R.guard_discovery(config, confirm=args.confirm, approvals=approvals,
                          manifest_hashes=None,
                          checkpoint_entries=CK.expected_formal_entries(),
                          out_dir=args.out_dir)
    except R.DiscoveryRefused as exc:
        print(f"REFUSED: {exc}")
        return 2
    print("The guard passed, but no discovery execution path is wired in this repository "
          "state. Running a real Phase 3-D campaign is a separate, separately authorized "
          "task; green infrastructure is not a reason to run one.")
    return 3


def _shape(args) -> dict:
    """Smoke-shape overrides only. These are engineering sizes, never scientific values."""
    out = {}
    for name in ("n_layouts", "streams_per_layout", "transitions_per_stream",
                 "reset_interval", "n_checkpoint_blocks"):
        v = getattr(args, name, None)
        if v is not None:
            out[name] = v
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command")
    ap.set_defaults(command=cfg.DEFAULT_MODE)

    def shape_flags(p, *, default_encoder="fixture"):
        p.add_argument("--out-dir", default=None)
        p.add_argument("--encoder", choices=["real", "fixture"], default=default_encoder,
                       help="'fixture' is a labelled deterministic substitute for local "
                            "engineering runs; it is never used for a scientific result")
        p.add_argument("--session-id", default=None)
        for name in ("n_layouts", "streams_per_layout", "transitions_per_stream",
                     "reset_interval", "n_checkpoint_blocks"):
            p.add_argument(f"--{name.replace('_', '-')}", type=int, default=None,
                           help="engineering smoke size only; rejected by the discovery guard")

    sub.add_parser("verify", help="configuration integrity and discovery blockers")

    cov = sub.add_parser("coverage-audit",
                         help="calibration-only spatial coverage; no encoder, no predictor")
    cov.add_argument("--out-dir", default=None)
    cov.add_argument("--intervals", type=int, nargs="*", default=None)
    cov.add_argument("--streams-per-layout", type=int, default=2)
    cov.add_argument("--transitions", type=int, default=120)

    shape_flags(sub.add_parser("dry-run", help="manifests only; no evaluation"))
    sm = sub.add_parser("smoke", help="the NON-SCIENTIFIC calibration-only smoke test")
    shape_flags(sm)
    sm.add_argument("--package", action="store_true", help="also build export packages")

    pk = sub.add_parser("package", help="build export packages from a campaign directory")
    pk.add_argument("--campaign-dir", required=True)
    pk.add_argument("--max-bytes", type=int, default=cfg.EXPORT_MAX_BYTES_DEFAULT)
    pk.add_argument("--overwrite", action="store_true")

    va = sub.add_parser("validate", help="one-command campaign validation")
    va.add_argument("--campaign-dir", default=None)
    va.add_argument("--export-dir", default=None,
                    help="validate a campaign reconstructed from its export packages")
    va.add_argument("--dest", default=None)

    fa = sub.add_parser("factorial",
                        help="one bounded EXPLORATORY factorial with the formal checkpoints")
    fa.add_argument("--out-dir", default=None)
    fa.add_argument("--encoder", choices=["real", "fixture"], default="real")
    fa.add_argument("--streams-per-layout", type=int, default=4)
    fa.add_argument("--transitions-per-stream", type=int, default=64)
    fa.add_argument("--n-discovery-layouts", type=int, default=4)
    fa.add_argument("--n-calibration-layouts", type=int, default=4)

    dc = sub.add_parser("discovery", help="the real discovery run (refuses in this state)")
    dc.add_argument("--split", default=cfg.SPLIT_DISCOVERY)
    dc.add_argument("--out-dir", default=None)
    dc.add_argument("--confirm", default=None)
    dc.add_argument("--approvals", default=None,
                    help="path to a JSON approvals record resolving every candidate decision")

    args = ap.parse_args(argv)
    handlers = {"verify": cmd_verify, "coverage-audit": cmd_coverage_audit,
                "dry-run": cmd_dry_run, "smoke": cmd_smoke, "package": cmd_package,
                "validate": cmd_validate, "factorial": cmd_factorial,
                "discovery": cmd_discovery}
    if args.command == "validate" and not (args.campaign_dir or args.export_dir):
        ap.error("validate needs --campaign-dir or --export-dir")
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
