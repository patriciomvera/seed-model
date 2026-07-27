"""Canonical Stage B command — freeze, then execute the complete first look.

    cd v0_2
    python tools/run_stage_b.py freeze --source-commit <implementation commit>
    python tools/run_stage_b.py run    --freeze-commit <freeze commit>

``run`` is the one canonical command that executes the complete first look reproducibly:
2 conditions x 3 paired seeds x 6 training layouts x 2 discovery-validation layouts x
0 held-out layouts = 6 trained models, followed by the reproducibility re-run, the metrics
artifact, ``STAGE_B_FIRST_LOOK.md``, and the SHA-256 artifact registry.

Both subcommands refuse to touch ``datasets/discovery_small_v1/``: Stage A is read-only
input, and every Stage B output is written under
``v0_2/experiments/stage_b_first_look_v1/``.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seed_world import stage_b_report as R  # noqa: E402
from seed_world import stage_b_run as SB  # noqa: E402


def _utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def _git(*args: str) -> str:
    try:
        return subprocess.run(("git",) + args, capture_output=True, text=True,
                              cwd=os.path.dirname(SB._REPO_ROOT + os.sep)).stdout.strip()
    except Exception:
        return ""


def _stage_a_immutable() -> bool | None:
    """True when git reports no change under the Stage A corpus; None if git is unavailable."""
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "--", "v0_2/datasets/discovery_small_v1"],
            capture_output=True, text=True, cwd=SB._REPO_ROOT)
        if out.returncode != 0:
            return None
        return out.stdout.strip() == ""
    except Exception:
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    f = sub.add_parser("freeze", help="write the split + experiment manifests (no training)")
    f.add_argument("--source-commit", default="UNRECORDED",
                   help="the implementation commit this freeze pins")
    f.add_argument("--out-dir", default=SB.DEFAULT_OUT_DIR)

    r = sub.add_parser("run", help="execute the complete frozen first look")
    r.add_argument("--freeze-commit", default="UNRECORDED")
    r.add_argument("--out-dir", default=SB.DEFAULT_OUT_DIR)
    r.add_argument("--no-repro-check", action="store_true",
                   help="skip the contract §9.12 reproducibility re-run")

    args = ap.parse_args(argv)

    if args.command == "freeze":
        out = SB.freeze(args.out_dir, source_commit=args.source_commit,
                        timestamp=_utc_now())
        print("split manifest      :", out["split_manifest"]["manifest_sha256"])
        print("experiment manifest :", out["experiment_manifest"]["manifest_sha256"])
        sp = out["split_manifest"]["content"]["split"]
        print("train      :", sp["train_layout_ids"])
        print("validation :", sp["validation_layout_ids"])
        print("No training or validation metric was produced.")
        return 0

    metrics = SB.run(args.out_dir, freeze_commit=args.freeze_commit, timestamp=_utc_now(),
                     repro_check=not args.no_repro_check)
    immutable = _stage_a_immutable()
    report_path = os.path.join(args.out_dir, "STAGE_B_FIRST_LOOK.md")
    R.write_report(metrics, report_path, stage_a_immutable=immutable)
    registry = SB.build_registry(args.out_dir)
    print()
    print("stage_b_status :", metrics["stage_b_status"])
    print("report         :", os.path.relpath(report_path, SB._REPO_ROOT))
    print("artifacts      :", registry["n_artifacts"])
    print("stage A immutable:", immutable)
    return 0 if metrics["stage_b_status"] != "invalid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
