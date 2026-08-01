"""Canonical command for the online random-walk bridge.

    cd v0_2
    python tools/run_online_bridge.py verify                  # protocol integrity only
    python tools/run_online_bridge.py dry-run                 # manifests, no training
    python tools/run_online_bridge.py smoke                   # the engineering smoke test
    python tools/run_online_bridge.py capacity                # 256-stream feasibility check

    # one formal job: exactly one arm, exactly one replicate
    python tools/run_online_bridge.py formal \
        --arm v01_derived --replicate 0 --out-dir <new-dir> \
        --confirm <token> --protocol-sha256 <frozen-sha>

    # the resumable ten-job campaign (two arms x five registered replicates)
    python tools/run_online_bridge.py campaign \
        --campaign-dir <stable-dir> \
        --confirm <token> --protocol-sha256 <frozen-sha>

``smoke`` remains the default mode. ``formal`` and ``campaign`` both require the explicit
confirmation token AND the frozen protocol SHA-256, and both run ``guard_formal`` before any
material effect. Neither exposes a flag that can change steps, batch size, streams, layouts,
replay, validation, selection, geometry, loss, or the predictor: the only choices are which
arm and which registered replicate.

Nothing here opens a sealed confirmatory layout, and no smoke record ever enters a formal
index.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import online_config as cfg        # noqa: E402
from seed_world import online_figures as FIG       # noqa: E402
from seed_world import online_records as REC       # noqa: E402
from seed_world import online_run as R            # noqa: E402


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def _commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                             cwd=R._REPO_ROOT)
        return out.stdout.strip() if out.returncode == 0 else "UNRECORDED"
    except Exception:
        return "UNRECORDED"


def _encoder(kind: str):
    """Build the encoder.

    ``real`` constructs the guarded ``DINOv2Encoder``, which verifies the committed
    ``param_sha256`` BEFORE any inference is possible and refuses to run on drifted weights.
    Unpinned weights are never downloaded and the frozen encoder is never silently replaced:
    if the real encoder cannot be constructed, the caller reports the blocker instead.
    """
    if kind != "real":
        raise SystemExit(
            "only the guarded real encoder is supported here; structural runs without the "
            "frozen weights belong in the test suite, which supplies its own fake encoder "
            "and never claims real-encoder coverage")
    from seed_world.encoder import DINOv2Encoder
    enc = DINOv2Encoder()                                   # hash-verified at construction
    return enc, {"class": "DINOv2Encoder", "is_reference_geometry": True,
                 "param_sha256": enc.param_sha256, **enc.runtime_provenance()}


def cmd_verify(args) -> int:
    check = R.verify_protocol()
    print(json.dumps(check, indent=1))
    return 0 if check["matches"] else 1


def _prepare(config, encoder, enc_prov, out_dir, *, allow_batch):
    ctx = R.build_layout_context(config)
    banks = {a: R.build_validation_bank(R_ARM(a), ctx, config, encoder,
                                        allow_batch=allow_batch) for a in cfg.ARMS}
    vman = R.validation_manifest(banks, config)
    REC.write_json(os.path.join(out_dir, R.VALIDATION_MANIFEST_NAME), vman)
    frozen = R.freeze(out_dir, config, ctx, validation_manifest_hash=vman["manifest_sha256"],
                      encoder_provenance=enc_prov, source_commit=_commit(),
                      timestamp=_utc_now())
    return ctx, banks, vman, frozen


def R_ARM(arm_id):
    from seed_world import online_arms as A
    return A.build_arm(arm_id)


def cmd_dry_run(args) -> int:
    config = R.RunConfig(mode=cfg.MODE_DRY_RUN, **_shape(args))
    out_dir = args.out_dir or os.path.join(R.DEFAULT_OUT_DIR, "_dry_run")
    encoder, enc_prov = _encoder(args.encoder)
    ctx, banks, vman, frozen = _prepare(config, encoder, enc_prov, out_dir,
                                        allow_batch=not args.no_batch_encoding)
    print(f"[dry-run] layouts: {config.n_train_layouts} train / "
          f"{config.n_validation_layouts} validation / "
          f"{config.n_confirmatory_layouts} sealed (never opened)")
    print(f"[dry-run] validation bank: {config.n_validation_transitions} transitions per arm, "
          f"paired across arms = {vman['content']['paired_across_arms']}")
    print(f"[dry-run] experiment manifest: "
          f"{frozen['experiment_manifest']['manifest_sha256']}")
    print("[dry-run] no training performed")
    return 0


def cmd_smoke(args) -> int:
    from seed_world import online_arms as A
    t0 = time.time()
    config = R.smoke_config(**_shape(args))
    out_dir = args.out_dir or R.SMOKE_OUT_DIR
    encoder, enc_prov = _encoder(args.encoder)

    strips_probe = []
    ctx = R.build_layout_context(config)
    probe_arm = A.build_arm(cfg.ARM_V02_BINOCULAR)
    probe = next(s for s in ctx["bank"] if s.layout_id == ctx["train_layout_ids"][0])
    strips_probe = probe_arm.strips(probe.world, A.renderer_for(probe.world),
                                    probe.spawn.x, probe.spawn.y, probe.spawn.heading)
    equiv = A.verify_encoder_batch_equivalence(encoder, strips_probe)
    allow_batch = bool(equiv.get("exact")) and not args.no_batch_encoding
    print(f"[smoke] encoder batch equivalence: {equiv} -> batching={allow_batch}")

    banks = {a: R.build_validation_bank(A.build_arm(a), ctx, config, encoder,
                                        allow_batch=allow_batch) for a in cfg.ARMS}
    vman = R.validation_manifest(banks, config)
    REC.write_json(os.path.join(out_dir, R.VALIDATION_MANIFEST_NAME), vman)
    frozen = R.freeze(out_dir, config, ctx, validation_manifest_hash=vman["manifest_sha256"],
                      encoder_provenance=enc_prov, source_commit=_commit(),
                      timestamp=_utc_now())
    hashes = {"experiment_manifest_sha256": frozen["experiment_manifest"]["manifest_sha256"],
              "layout_manifest_sha256": frozen["layout_manifest"]["manifest_sha256"],
              "validation_manifest_sha256": vman["manifest_sha256"],
              "protocol": R.verify_protocol(), "git_commit": _commit(),
              "encoder_batch_equivalence": equiv}

    runs = []
    for rep in config.replicates:
        for arm_id in cfg.ARMS:
            res = R.run_one(arm_id, rep, ctx, config, encoder, banks[arm_id], out_dir,
                            hashes=hashes, allow_batch_encoding=allow_batch)
            runs.append(res)
            c = res["record"]["content"]
            print(f"[smoke] {arm_id} replicate {rep}: status={c['run_status']} "
                  f"selected_step={c['selection']['selected_step']} "
                  f"boundary_censored={c['selection']['selection_boundary_censored']}")

    index = {"schema": "online_selection_records", "schema_version": "online-selection-1.0",
             "experiment_id": cfg.EXPERIMENT_ID, "mode": config.mode,
             "marker": cfg.SMOKE_MARKER, "kind": cfg.SMOKE_RECORD_KIND,
             "config": config.record(), "hashes": hashes,
             "runs": [r["record"] for r in runs]}
    REC.write_json(os.path.join(out_dir, R.SELECTION_RECORDS_NAME), index)

    figs = FIG.generate_all(runs, os.path.join(out_dir, "figures"), mode=config.mode,
                            total_steps=config.total_steps)
    REC.write_json(os.path.join(out_dir, "figure_hashes.json"), FIG.figure_hashes(figs))
    REC.write_json(os.path.join(out_dir, R.REGISTRY_NAME),
                   REC.build_artifact_registry(out_dir, root_label=os.path.relpath(
                       out_dir, R._REPO_ROOT).replace("\\", "/"), skip=(R.REGISTRY_NAME,)))
    print(f"[smoke] complete in {time.time() - t0:.1f}s -> {out_dir}")
    print(f"[smoke] {cfg.SMOKE_MARKER}")
    return 0


def cmd_capacity(args) -> int:
    """The narrowest safe 256-stream feasibility check (authorization §9).

    Constructs all 256 persistent streams over 32 training-role layouts (exactly 8 each),
    generates ONE batch, performs ONE predictor forward and backward pass, and measures
    memory and timing. It validates nothing scientific: one update on a freshly initialized
    model produces no interpretable metric, and none is reported.
    """
    import tracemalloc
    from seed_world import online_arms as A
    from seed_world import online_exposure as EX
    from seed_world import online_streams as ST
    import torch

    arm_id = args.arm or cfg.ARM_V02_BINOCULAR
    config = R.RunConfig(mode=cfg.MODE_SMOKE, total_steps=1, val_streams_per_layout=1,
                         val_transitions_per_stream=1, n_validation_layouts=1)
    encoder, enc_prov = _encoder(args.encoder)
    ctx = R.build_layout_context(config)
    arm = A.build_arm(arm_id)
    specs = ST.training_stream_specs(ctx["train_layout_ids"], 0,
                                     streams_per_layout=config.streams_per_train_layout)

    tracemalloc.start()
    t0 = time.time()
    bank = ST.StreamBank(arm, specs, ctx["bank"], encoder, allow_batch_encoding=True,
                         encode_chunk=args.encode_chunk)
    t_build = time.time() - t0

    t0 = time.time()
    batch = bank.step()
    t_step = time.time() - t0

    model = arm.build_model(0)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    t0 = time.time()
    pred = model(REC.to_tensor(batch.z_t), REC.to_tensor(batch.action))
    loss = arm.training_loss(pred, REC.to_tensor(batch.z_t1))
    opt.zero_grad(); loss.backward(); opt.step()
    t_opt = time.time() - t0
    _cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    acct = EX.ExposureAccountant(batch_size=len(batch), n_streams=len(bank))
    acct.record_batch(batch.diagnostics)
    counts = bank.layout_stream_counts()

    result = {
        "check": "256_stream_feasibility",
        "kind": cfg.SMOKE_RECORD_KIND,
        "marker": cfg.SMOKE_MARKER,
        "arm": arm_id,
        "n_streams": len(bank),
        "n_train_layouts": len(counts),
        "streams_per_layout": sorted(set(counts.values())),
        "balanced": len(set(counts.values())) == 1,
        "batch_size": len(batch),
        "latent_dim": arm.latent_dim,
        "parameter_count": arm.parameter_count,
        "loss_finite": bool(torch.isfinite(loss).item()),
        "gradients_finite": bool(all(torch.isfinite(p.grad).all()
                                     for p in model.parameters() if p.grad is not None)),
        "exposure_after_one_update": acct.snapshot(),
        "timings_seconds": {"stream_build_and_first_encode": round(t_build, 3),
                            "one_update_simulate_and_encode": round(t_step, 3),
                            "one_predictor_forward_backward": round(t_opt, 4)},
        "peak_traced_host_memory_bytes": int(peak),
        "cuda_available": bool(torch.cuda.is_available()),
        "peak_gpu_memory_bytes": (int(torch.cuda.max_memory_allocated())
                                  if torch.cuda.is_available() else None),
        "encoder": enc_prov,
        "note": ("engineering feasibility only; one update on a freshly initialized model "
                 "carries no scientific meaning and none is reported"),
    }
    out = args.out_dir or os.path.join(R.SMOKE_OUT_DIR, "capacity")
    REC.write_json(os.path.join(out, "capacity_check.json"), result)
    print(json.dumps(result, indent=1))
    return 0


def cmd_figures(args) -> int:
    print("figure regeneration reads a completed run directory; see tools/run_online_bridge.py "
          "smoke, which regenerates figures as part of its own artifact set")
    return 0


def cmd_formal(args) -> int:
    """One arm, one replicate, through the canonical formal path."""
    from seed_world import online_formal as FML

    try:
        result = FML.run_formal_job(
            arm_id=args.arm, replicate=args.replicate, out_dir=args.out_dir,
            confirm=args.confirm, protocol_sha256=args.protocol_sha256,
            source_commit=_commit(), timestamp=_utc_now(),
            allow_batch_encoding=not args.no_batch_encoding)
    except (R.FormalRunRefused, FML.FormalJobError) as exc:
        print(f"REFUSED: {exc}")
        return 2
    m = result["marker"]
    print(f"[formal] {m['arm']} replicate {m['replicate']} complete in "
          f"{m['wall_clock_seconds']}s | selected_step={m['selected_step']} | "
          f"boundary_censored={m['selection_boundary_censored']}")
    print(f"[formal] {FML.RUN_COMPLETE_NAME} written -> {result['out_dir']}")
    return 0


def cmd_campaign(args) -> int:
    """Drive every pending formal job; skip complete ones; stop at the first failure."""
    from seed_world import online_campaign as CAMP

    try:
        status = CAMP.run_campaign(
            args.campaign_dir, confirm=args.confirm,
            protocol_sha256=args.protocol_sha256, runner_commit=_commit(),
            lease_seconds=args.lease_seconds, takeover_stale=not args.no_takeover_stale)
    except R.FormalRunRefused as exc:
        print(f"REFUSED: {exc}")
        return 2
    except CAMP.CampaignLocked as exc:
        print(f"REFUSED: {exc}")
        return 3
    except CAMP.CampaignError as exc:
        print(f"CAMPAIGN STOPPED: {exc}")
        return 4
    print()
    print(CAMP.summary_table(status))
    return 0 if status["campaign_complete"] else 5


def _shape(args) -> dict:
    out = {}
    for name in ("n_train_layouts", "n_validation_layouts", "streams_per_train_layout",
                 "val_streams_per_layout", "val_transitions_per_stream", "total_steps",
                 "validation_interval"):
        v = getattr(args, name, None)
        if v is not None:
            out[name] = v
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command")
    ap.set_defaults(command=cfg.DEFAULT_MODE)

    def common(p):
        p.add_argument("--out-dir", default=None)
        p.add_argument("--encoder", choices=["real"], default="real")
        p.add_argument("--no-batch-encoding", action="store_true")
        for name in ("n_train_layouts", "n_validation_layouts", "streams_per_train_layout",
                     "val_streams_per_layout", "val_transitions_per_stream", "total_steps",
                     "validation_interval"):
            p.add_argument(f"--{name.replace('_', '-')}", type=int, default=None)

    sub.add_parser("verify", help="verify the protocol against its frozen integrity record")
    common(sub.add_parser("dry-run", help="manifests only; no training"))
    common(sub.add_parser("smoke", help="the non-scientific engineering smoke test"))
    cap = sub.add_parser("capacity", help="256-stream feasibility check")
    common(cap)
    cap.add_argument("--arm", choices=list(cfg.ARMS), default=None)
    cap.add_argument("--encode-chunk", type=int, default=64)
    sub.add_parser("figures", help="regenerate figures from a completed run directory")

    f = sub.add_parser("formal", help="one formal job: one arm, one registered replicate")
    f.add_argument("--arm", choices=list(cfg.ARMS), required=True)
    f.add_argument("--replicate", type=int, choices=list(cfg.REPLICATES), required=True)
    f.add_argument("--out-dir", required=True,
                   help="a NEW, empty directory; attempts are never overwritten or reused")
    f.add_argument("--confirm", default=None)
    f.add_argument("--protocol-sha256", default=None)
    f.add_argument("--no-batch-encoding", action="store_true")

    c = sub.add_parser("campaign", help="the resumable ten-job formal campaign")
    c.add_argument("--campaign-dir", required=True,
                   help="stable directory keyed by protocol version, hash and runner commit")
    c.add_argument("--confirm", default=None)
    c.add_argument("--protocol-sha256", default=None)
    from seed_world import online_campaign as _CAMP
    c.add_argument("--lease-seconds", type=int, default=_CAMP.DEFAULT_LEASE_SECONDS)
    c.add_argument("--no-takeover-stale", action="store_true")

    args = ap.parse_args(argv)
    handlers = {"verify": cmd_verify, "dry-run": cmd_dry_run, "smoke": cmd_smoke,
                "capacity": cmd_capacity, "figures": cmd_figures, "formal": cmd_formal,
                "campaign": cmd_campaign}
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
