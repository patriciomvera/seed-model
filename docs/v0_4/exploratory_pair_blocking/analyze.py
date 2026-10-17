"""Reproduce OBS-003 from existing EXP-004 case 001 checkpoints; never simulate."""

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path


SOURCE_COMMIT = "5e8c73f7e47e4f28c75e7484368fa5cf989d15e5"
IDENTITY = "c3e4f94c3bb534f4d11a1df2eebb417190f0132db1d434224c0fa9c6ac4e127a"
CHECKPOINTS = (
    Path("v0_4/experiments/exp_004_contact_cost/results") / IDENTITY / "checkpoints"
)
BLOBS = {
    "K0": "c5882c6aee1a0021943d0944298191b1ed447dec",
    "K1": "4a63cc7660d2d2bdd1edc4458085e99d1701bc5c",
}
EPS = 1e-6


def runs(steps):
    result = []
    for step in steps:
        if result and step == result[-1][1] + 1:
            result[-1][1] = step
        else:
            result.append([step, step])
    return result


def distance(organism):
    motion = organism["body_motion"]
    return math.hypot(motion["forward"], motion["lateral"])


def pair_event(row, role):
    return any(e["pair"] and e["role"] == role for e in row["solver_events"])


def analyze(path, condition):
    raw = path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    assert blob == BLOBS[condition], "Checkpoint bytes differ from source commit"
    wrapper = json.loads(gzip.decompress(raw))
    assert wrapper["complete"] and wrapper["input_identity"] == IDENTITY
    assert wrapper["case_id"] == "001" and wrapper["condition"] == condition
    record = wrapper["record"]
    digest = hashlib.sha256(json.dumps(
        record, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()
    assert digest == wrapper["record_integrity"], "Record integrity mismatch"
    trace = record["trace"]
    assert [t["step"] for t in trace] == list(range(1, 1025))
    summaries = []
    for index, role in enumerate(record["roles"]):
        active = [t for t in trace if t["organisms"][index]["authority"] != "terminal"]
        outcome = record["outcomes"][index]
        assert outcome["role"] == role
        prior_energy = 0.75
        for row in trace:
            organism = row["organisms"][index]
            ledger = organism["ledger"]
            expected = (prior_energy - ledger["metabolic_applied"]
                        - ledger["contact_applied"] + ledger["food_absorbed"])
            assert expected == organism["energy"], "Energy ledger mismatch"
            prior_energy = organism["energy"]
        captures = sum(len(t["organisms"][index]["fed_ids"]) for t in trace)
        assert captures == outcome["captures"]
        assert len(active) == outcome["active_pretransition_count"]
        pair_steps = [t["step"] for t in active if pair_event(t, role)]
        stationary = [t["step"] for t in active if distance(t["organisms"][index]) <= EPS]
        debits = [{"step": t["step"], "amount": t["organisms"][index]["ledger"]["contact_applied"]}
                  for t in active if t["organisms"][index]["ledger"]["contact_applied"] > 0]
        assert sum(d["amount"] for d in debits) == outcome["contact_applied"]
        summaries.append({
            "role": role, "active_transitions": len(active),
            "pair_blocked_transitions": len(pair_steps), "pair_blocked_runs": runs(pair_steps),
            "stationary_transitions": len(stationary), "stationary_runs": runs(stationary),
            "captures": captures, "terminal_step": outcome["terminal_step"],
            "horizon_survivor": outcome["survivor"], "final_energy": prior_energy,
            "contact_debits": debits,
        })
    joint_steps = [t["step"] for t in trace if all(
        o["authority"] != "terminal" and distance(o) <= EPS and pair_event(t, role)
        for role, o in zip(record["roles"], t["organisms"])
    )]
    joint_runs = runs(joint_steps)
    longest = max(joint_runs, key=lambda span: span[1] - span[0], default=None)
    window = None
    if longest:
        start, end = longest
        rows = trace[start - 1:end]
        window = {
            "start": start, "end": end, "length": end - start + 1,
            "static_or_wall_blocking_transitions": sum(any(
                e["object_ids"] or e["wall"] for e in t["solver_events"]
            ) for t in rows),
            "roles": [],
        }
        for index, role in enumerate(record["roles"]):
            organisms = [t["organisms"][index] for t in rows]
            previous = trace[start - 2]["organisms"][index] if start > 1 else None
            window["roles"].append({
                "role": role,
                "maximum_translation_L": max(map(distance, organisms)),
                "positions_exactly_unchanged": previous is not None and all(
                    o["pose"][:2] == previous["pose"][:2] for o in organisms
                ),
                "rotation_transitions": sum(abs(o["body_motion"]["rotation_rad"]) > EPS for o in organisms),
                "recovery_transitions": sum(o["authority"] == "recovery" for o in organisms),
                "transitions_with_body_visual_exposure": sum(o["exposure_rays"] > 0 for o in organisms),
                "body_visual_exposure_ray_count": sum(o["exposure_rays"] for o in organisms),
                "minimum_commanded_forward": min(o["effective"][1] for o in organisms),
                "energy_before": previous["energy"] if previous else None,
                "energy_after": organisms[-1]["energy"],
                "captures": sum(len(o["fed_ids"]) for o in organisms),
                "contact_debit": sum(o["ledger"]["contact_applied"] for o in organisms),
            })
    return {
        "condition": condition, "source_path": str(CHECKPOINTS / path.name),
        "git_blob_sha1": blob, "record_sha256": digest,
        "roles": summaries, "joint_stationary_pair_runs": joint_runs,
        "longest_joint_stationary_pair_run": window,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint-dir", type=Path,
                        default=Path(__file__).resolve().parents[3] / CHECKPOINTS)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).with_name("analysis.json"))
    args = parser.parse_args()
    result = {
        "observation": "V04-OBS-003", "status": "post-hoc selected-case analysis",
        "source_commit": SOURCE_COMMIT, "input_identity": IDENTITY,
        "selection": "Case 001 identified visually within the predeclared representative cases",
        "translation_threshold_L": EPS, "rotation_threshold_rad": EPS,
        "conditions": [analyze(args.checkpoint_dir / f"001_{c}.json.gz", c) for c in BLOBS],
    }
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Verified both source blobs, record hashes, feeding counts and energy ledgers: {args.output}")


if __name__ == "__main__":
    main()
