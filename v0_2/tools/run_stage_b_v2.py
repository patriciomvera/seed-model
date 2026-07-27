"""Canonical Stage B v2 command — freeze, then execute the finer-cadence first look.

    cd v0_2
    python tools/run_stage_b_v2.py freeze --source-commit <implementation commit>
    python tools/run_stage_b_v2.py run    --freeze-commit <freeze commit>

``run`` executes the complete v2 first look reproducibly: 2 conditions x 3 paired seeds x
20,000 steps, validated on the registered schedule (0, 100..2000 by 100, 3000..20000 by
1000), followed by shared-step parity checks against the frozen v1 metrics, the metrics
artifact, STAGE_B_FIRST_LOOK_V2.md, and the SHA-256 artifact registry.

Reads ``datasets/discovery_small_v1/`` and ``experiments/stage_b_first_look_v1/`` strictly
read-only; every v2 output is written under ``experiments/stage_b_first_look_v2/``.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import stage_b_v2 as V2  # noqa: E402
from seed_world import stage_b_v2_report as R  # noqa: E402


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def _unchanged(pathspec: str) -> bool | None:
    """True when git reports no change under ``pathspec``; None if git is unavailable."""
    try:
        out = subprocess.run(["git", "status", "--porcelain", "--", pathspec],
                             capture_output=True, text=True, cwd=V2._REPO_ROOT)
        if out.returncode != 0:
            return None
        return out.stdout.strip() == ""
    except Exception:
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    f = sub.add_parser("freeze", help="write the v2 experiment manifest (no training)")
    f.add_argument("--source-commit", default="UNRECORDED")
    f.add_argument("--out-dir", default=V2.DEFAULT_OUT_DIR)

    r = sub.add_parser("run", help="execute the complete frozen v2 first look")
    r.add_argument("--freeze-commit", default="UNRECORDED")
    r.add_argument("--out-dir", default=V2.DEFAULT_OUT_DIR)

    args = ap.parse_args(argv)

    if args.command == "freeze":
        out = V2.freeze(args.out_dir, source_commit=args.source_commit,
                        timestamp=_utc_now())
        c = out["experiment_manifest"]["content"]
        print("v2 experiment manifest :", out["experiment_manifest"]["manifest_sha256"])
        print("protocol sha256        :", c["protocol"]["sha256"])
        print("inherited fingerprint  :", c["inherited_from_v1"]["fingerprint_sha256"])
        print("schedule evaluations   :", c["validation_schedule"]["n_evaluations"],
              "| eligible:", c["validation_schedule"]["n_eligible"],
              "| shared with v1:", c["validation_schedule"]["n_shared_with_v1"])
        print("train      :", c["split"]["train_layout_ids"])
        print("validation :", c["split"]["validation_layout_ids"])
        print("No training or validation metric was produced.")
        return 0

    metrics = V2.run(args.out_dir, freeze_commit=args.freeze_commit, timestamp=_utc_now())
    stage_a = _unchanged("v0_2/datasets/discovery_small_v1")
    v1_ok = _unchanged("v0_2/experiments/stage_b_first_look_v1")
    report_path = os.path.join(args.out_dir, "STAGE_B_FIRST_LOOK_V2.md")
    R.write_report(metrics, report_path, stage_a_immutable=stage_a, v1_immutable=v1_ok)
    registry = V2.build_registry(args.out_dir)
    print()
    print("stage_b_status   :", metrics["stage_b_status"])
    print("parity all runs  :", metrics["parity_all_runs_passed"])
    print("selected steps   :", {f"{r['condition_id']}/s{r['seed']}": r["selected_step"]
                                 for r in metrics["runs"]})
    print("report           :", os.path.relpath(report_path, V2._REPO_ROOT))
    print("artifacts        :", registry["n_artifacts"])
    print("stage A unchanged:", stage_a, "| v1 unchanged:", v1_ok)
    if not metrics["parity_all_runs_passed"]:
        print("PARITY FAILED -- treat as an implementation defect, not a result.")
        return 1
    return 0 if metrics["stage_b_status"] != "invalid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
