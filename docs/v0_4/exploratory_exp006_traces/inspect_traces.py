"""Read recorded EXP-006 checkpoints and write a separate post-hoc HTML view.

Run from repository root. No simulator, third-party packages or network required.
"""
import argparse
import gzip
import hashlib
import json
import math
from html import escape
from itertools import groupby
from pathlib import Path, PureWindowsPath


IDENTITY = "2b5e2158c3ea350412f6c0e0dda09b12e817ad5379b306826d9012fb1163384b"
EXP = Path("v0_4/experiments/exp_006_feeding_conditioning")
EPS = 1e-6  # Frozen movement threshold.


def table(headers, rows):
    header = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row)
                   + "</tr>" for row in rows)
    return f"<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table>"


def render(record, initial, summary):
    life = record["autonomous"]
    rows = [r for r in life["trace"] if r["organisms"][0]["authority"] != "terminal"]
    if [r["step"] for r in rows] != list(range(1, summary["autonomous"]["active"] + 1)):
        raise ValueError("Active trace differs from the published case summary")
    objs = life["geometry"]["objects"]
    poses = [initial] + [r["organisms"][0]["pose"] for r in rows]
    points = lambda xy: " ".join(f"{x:.4f},{y:.4f}" for x, y, *_ in xy)
    objects = "".join('<polygon points="{}" fill="{}" stroke="#444" stroke-width=".02"/>'
                      .format(points(o["vertices"]), "#20bd54" if record["mapping"] == "red" else "#e13535")
                      for o in objs)
    turns, details, stall_rows = [], [], []
    previous_credit = {}
    for j, row in enumerate(rows):
        own = row["organisms"][0]
        al = own.get("action_learning")
        # Retrieve from earlier transitions only; today's credit follows today's decision.
        prior_credit = previous_credit.get(tuple(al["key"])) if al else None
        update, credit = own.get("memory_update"), own.get("memory_credit")
        if update and update["credited_key_count"] and credit:
            for entry in credit["after"]["entries"]:
                if entry["last_update_transition"] == credit["after"]["completed_transitions"]:
                    previous_credit[tuple(entry["key"])] = (row["step"], credit["reward"],
                        sorted({oid for e in row["solver_events"] for oid in e["object_ids"]}))
        if not (al and al["retrieval"] and own["authority"] == "proposal"
                and al["selected"] == "reorientation" and al["draw"] < .75
                and abs(own["body_motion"]["rotation_rad"]) > EPS):
            continue
        turns.append((row["step"], own["pose"]))
        bins = own["sensory"]["provenance"]["contribution_bins"]
        prior = rows[j-1]["polygon_separations"][0] if j else {}
        # Each octagon has its own visibility/gap/contact history. Do not assign
        # a target from hue alone or treat a missing hit in a short window as proof.
        for obj in (o for o in objs if o["episode_enabled"]):
            oid = obj["object_id"]
            seen = bins.get(f"static-{obj['polygon_index']}", 0)
            before = prior.get(oid)
            after = row["polygon_separations"][0][oid]
            window = rows[max(0,j-8):min(len(rows),j+9)]
            hits = [w["step"] for w in window if any(oid in e["object_ids"] for e in w["solver_events"])]
            capture = next((w["step"] for w in rows[j:] if w["organisms"][0]["fed_ids"]), None)
            details.append((row["step"], prior_credit or "—", oid, seen, "—" if before is None else f"{before:.3f}",
                            f"{after:.3f}", f'{al["draw"]:.3f} / {al["approach_probability"]:.3f}',
                            f'{window[0]["step"]}–{window[-1]["step"]}',
                            ", ".join(map(str, hits)) or "none", capture or "—"))
    if len(turns) != summary["mechanism"]["counts"]["realized_changed_turn"]:
        raise ValueError("Turn count differs from frozen mechanical count")
    stationary = lambda r: math.hypot(*(r["organisms"][0]["body_motion"][k]
                                       for k in ("forward", "lateral"))) <= EPS
    for is_still, it in groupby(rows, key=stationary):
        span = list(it)
        if not is_still or len(span) < 8:
            continue
        beings = [r["organisms"][0] for r in span]
        contacts = sorted({oid for r in span for e in r["solver_events"] for oid in e["object_ids"]})
        stall_rows.append((span[0]["step"], span[-1]["step"], len(span),
                           str([round(k, 3) for k in poses[span[0]["step"]-1][:2]]),
                           sum(abs(o["effective"][1]) > EPS for o in beings),
                           sum(abs(o["body_motion"]["rotation_rad"]) > EPS for o in beings),
                           sum(o.get("action_learning") is not None for o in beings),
                           sum(any(e["wall"] for e in r["solver_events"]) for r in span),
                           ", ".join(contacts) or "none"))
    marks = "".join(f'<circle cx="{p[0]}" cy="{p[1]}" r=".068" fill="#1557ae"><title>t={t}</title></circle>'
                    for t,p in turns)
    w,h = life["geometry"]["width"],life["geometry"]["height"]
    title = f'Case {record["case_id"]} · {record["condition"]} · food {record["mapping"]}'
    svg = (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
           f'<g transform="translate(0,{h}) scale(1,-1)">{objects}<polyline points="{points(poses)}" '
           f'fill="none" stroke="#7759a7" stroke-width=".025"/>{marks}</g></svg>')
    return (f"<section><h2>{escape(title)}</h2>{svg}<p>{len(turns)} changed, executed turns with actual "
            f"rotation; {summary['autonomous']['captures']} captures in {len(rows)} active transitions.</p>"
            "<details><summary>Turn windows (one row per turn and costly obstacle)</summary>" +
            table(("Step","Prior credit: step, reward, solver objects","Obstacle","Visible bins before choice","Prior gap (L)","End gap (L)",
                   "Draw / P(approach)","Window","Solver hits on this obstacle","Next capture, inclusive"),details)
            + "</details><details><summary>Runs without translation (8+ steps)</summary>" +
            table(("Start","End","Length","Start XY","Forward commands","Actual rotations",
                   "Eligible decisions","Steps with wall hit","Object hits"),stall_rows) + "</details></section>")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", nargs="+", default=["007","020","026","030","031"])
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    dest = args.out.resolve()
    if dest.is_relative_to(EXP.resolve()) or dest.is_relative_to(Path(".git").resolve()):
        ap.error("Choose an output outside the EXP-006 directory and outside .git")
    base = EXP / "results" / IDENTITY
    read = lambda p: json.loads(p.read_bytes())
    index = {PureWindowsPath(x["path"]).name:x for x in read(base/"raw_manifest.json")}
    cases = {c["case_id"]:c for c in read(EXP/"case_manifest.json")["cases"]}
    stats = {s["case_id"]:s for s in read(base/"analysis.json")["cases"]}
    panels = []
    for cid in args.cases:
        if cid not in cases:
            ap.error(f"Unknown case {cid}")
        group = []
        for arm in ("R","L","D"):
            name = f"{cid}_{arm}.json.gz"
            data = (base/"checkpoints"/name).read_bytes()
            if hashlib.sha256(data).hexdigest() != index[name]["sha256"]:
                raise ValueError(f"Checkpoint hash mismatch: {name}")
            env = json.loads(gzip.decompress(data))
            if not env["complete"] or (env["input_identity"], env["case_id"], env["condition"]) != (IDENTITY, cid, arm):
                raise ValueError(f"Unexpected assignment: {name}")
            group.append(render(env["record"], cases[cid]["poses"][0], stats[cid]["arms"][arm]))
        panels.append('<div class="group">' + "".join(group) + "</div>")
    with dest.open("x", encoding="utf-8") as f:
        f.write('<!doctype html><meta charset=utf-8><title>EXP-006 trace inspection</title>'
                '<style>body{font:16px system-ui;margin:2rem}svg{width:100%;background:#fafafa}'
                '.group{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1em}'
                'details{overflow-x:auto}td,th{padding:.4em;border:1px solid #ddd}table{border-collapse:collapse}'
                '@media(max-width:800px){.group{grid-template-columns:1fr}}</style>'
                '<h1>EXP-006 · recorded autonomous trajectories</h1><p>Purple: center path. Blue: actual turn '
                'changed by prior memory vs. a neutral score with the same draw. Polygons: static geometry; '
                'moving prey are not drawn. Hover a blue marker for its step. A nearby mark does not '
                'establish which object caused the turn. Compare at equal exposure and time alive.</p>'
                '<p>Turn tables show both costly obstacles, including unseen ones. Solver-hit windows use '
                'up to eight active steps before/after the turn. A missing hit is not a counterfactual '
                'collision prevented. Stillness rows exclude terminal padding; rotation may continue.</p>'
                + "".join(panels))
    print(dest)


if __name__ == "__main__":
    main()
