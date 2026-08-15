"""Canonical command for Phase 3-E (online accommodation).

    cd v0_2
    python tools/run_phase_3e.py verify                 # configuration, guard status, blockers
    python tools/run_phase_3e.py guard                  # the sensory-existence guard, alone
    python tools/run_phase_3e.py smoke                  # 1 checkpoint x 1 layout x 1 stream
    python tools/run_phase_3e.py formal                 # 5 x 4 x 4, the bounded experiment

``smoke`` and ``formal`` run **the same code with the same configuration** and differ only in
how many checkpoints, layouts and streams they cover. The exposure shape (64 static + 256
moving transitions), the world configuration, the optimizer, the one fixed online learning
rate, the reporting windows and the analysis are identical in both.

**No scientific parameter is a CLI flag.** The object's radius and speed come from the
sensory-existence guard, which derives them from the body's own ray geometry and freezes them
in the manifest before any predictor is loaded. Everything else comes from
``seed_world.phase3e_config``. The flags select a mode, an encoder, a guard file, and an
output directory — nothing else.

Nothing here opens a sealed confirmatory layout, nothing reopens Phase 3-D, and no result
computed with the fixture encoder is a scientific result.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import phase3d_checkpoints as CK          # noqa: E402
from seed_world import phase3d_import as IMP              # noqa: E402
from seed_world import phase3d_layouts as PL              # noqa: E402
from seed_world import phase3e_config as cfg              # noqa: E402
from seed_world import phase3e_run as R                   # noqa: E402
from seed_world import phase3e_sensory as SG              # noqa: E402

DEFAULT_GUARD_PATH = os.path.join(R.DEFAULT_OUT_DIR, "sensory_guard.json")


def _encoder(kind: str):
    """The frozen encoder, or a conspicuously labelled deterministic substitute.

    ``real`` constructs the guarded ``DINOv2Encoder``, which verifies the committed
    ``param_sha256`` BEFORE any inference is possible. ``fixture`` is an infrastructure
    substitute; anything computed with it certifies plumbing and nothing else.
    """
    if kind == "real":
        from seed_world.encoder import DINOv2Encoder
        return DINOv2Encoder()
    if kind == "fixture":
        sys.path.insert(0, os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests"))
        from fake_encoder import FakeEncoder
        print("[3e] ENCODER SUBSTITUTE: deterministic fixture, NOT the frozen DINOv2-small "
              "encoder. Infrastructure validation only.")
        return FakeEncoder()
    raise SystemExit(f"unknown encoder {kind!r}")


def _say(msg: str) -> None:
    print(msg, flush=True)


def cmd_verify(args) -> int:
    """Report the configuration and every condition that would block a Phase 3-E run."""
    bank = PL.build_bank()
    selection = R.guard_layout_selection(bank)
    blockers = []
    try:
        CK.assert_provenance_complete(CK.expected_formal_entries())
    except CK.CheckpointError:
        try:
            IMP.verify_all()
        except Exception as exc:                    # noqa: BLE001 - reported, not raised
            blockers.append(f"formal checkpoints unavailable: {type(exc).__name__}: {exc}")
    guard_status = None
    if os.path.isfile(args.guard):
        with open(args.guard, "r", encoding="utf-8") as fh:
            guard_status = json.load(fh)["content"]["status"]
    else:
        blockers.append(f"no frozen sensory guard at {args.guard}; run `guard` first")

    report = {
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "phase": cfg.PHASE,
        "configuration_status": cfg.CONFIGURATION_STATUS,
        "layouts": selection.record(),
        "run_shapes": {m: R.shape_for(m).record() for m in cfg.MODES},
        "online_predictor": cfg.registered_settings()["online_predictor"],
        "windows": cfg.registered_settings()["windows"],
        "sensory_guard_targets": cfg.registered_settings()["sensory_guard"]["targets"],
        "sensory_guard_status": guard_status,
        "guard_is_predictor_free": SG.assert_predictor_free(),
        "causal_contract": cfg.CAUSAL_CONTRACT,
        "blockers": blockers,
        "runnable": not blockers,
    }
    print(json.dumps(report, indent=1, sort_keys=True))
    return 0


def cmd_guard(args) -> int:
    """Run the sensory-existence guard on its own and freeze its configuration."""
    guard = R.run_sensory_guard(_encoder(args.encoder), out_path=args.guard, progress=_say)
    content = guard["content"]
    m = content["measurement"]
    print(json.dumps({
        "status": content["status"],
        "frozen_configuration": content["frozen_configuration"],
        "criteria": content["criteria"]["checks"],
        "unmet": content["criteria"]["unmet"],
        "recorded_exception": content["recorded_exception"],
        "co_visible_fraction": m["co_visible_fraction"],
        "binocular": m["binocular"],
        "guard_sha256": guard["guard_sha256"],
    }, indent=1, sort_keys=True))
    return 0 if content["status"] != SG.STATUS_FAIL else 1


def _run(args, mode: str) -> int:
    out_dir = args.out_dir or os.path.join(
        R.DEFAULT_OUT_DIR, "_smoke" if mode == cfg.MODE_SMOKE else "formal_v1")
    res = R.run(out_dir, _encoder(args.encoder), mode=mode, guard_path=args.guard,
                progress=_say)
    head = res["headline"]
    s = res["summary"]["overall"]
    print("\n[3e] ---- pre-update residuals, unweighted means over "
          f"{s['n_units']} (checkpoint, layout, stream) units ----")
    print(f"[3e] static baseline   online {s['online']['static_baseline']:.6f}   "
          f"anchor {s['anchor']['static_baseline']:.6f}")
    print(f"[3e] onset shock       online {s['online']['shock']:.6f}   "
          f"(+{s['online']['shock_increase_over_static']:+.6f} over static)")
    print(f"[3e] early moving      online {s['online']['early_moving']:.6f}   "
          f"anchor {s['anchor']['early_moving']:.6f}")
    print(f"[3e] late moving       online {s['online']['late_moving']:.6f}   "
          f"anchor {s['anchor']['late_moving']:.6f}")
    print(f"[3e] cumulative moving online {s['online']['cumulative_moving']:.6f}   "
          f"anchor {s['anchor']['cumulative_moving']:.6f}")
    print(f"[3e] recovery          {head['early_to_late_recovery']:+.6f}   "
          f"fraction {head['recovery_fraction']:.4f}")
    print(f"[3e] late anchor - online {head['late_anchor_minus_online']:+.6f}")
    print(f"[3e] action sensitivity after accommodation "
          f"{head['action_sensitivity_after']:+.6f}   "
          f"static-world error change {head['static_world_error_change']:+.6f}")
    print("[3e] evidence conditions:")
    for k, v in res["summary"]["evidence_conditions"].items():
        print(f"       {'MET ' if v['met'] else 'FAIL'}  {k}")
    print(f"[3e] causal chain first broken link: {res['chain']['first_broken_link']}")
    print(f"[3e] {cfg.INTERPRETATION_LIMIT}")
    return 0


def cmd_smoke(args) -> int:
    return _run(args, cfg.MODE_SMOKE)


def cmd_formal(args) -> int:
    return _run(args, cfg.MODE_FORMAL)


def main(argv=None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--encoder", choices=("real", "fixture"), default="real",
                        help="the frozen DINOv2-small encoder, or a labelled substitute")
    common.add_argument("--guard", default=DEFAULT_GUARD_PATH,
                        help="path of the frozen sensory-guard report")
    common.add_argument("--out-dir", default=None)

    parser = argparse.ArgumentParser(
        description="Phase 3-E — bounded exploratory online accommodation.")
    sub = parser.add_subparsers(dest="command")
    for name, fn in (("verify", cmd_verify), ("guard", cmd_guard), ("smoke", cmd_smoke),
                     ("formal", cmd_formal)):
        p = sub.add_parser(name, parents=[common])
        p.set_defaults(func=fn)
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
