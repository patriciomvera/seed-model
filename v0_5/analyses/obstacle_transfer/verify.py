"""Check the archived evidence and headline counts without running the simulator."""
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def check(actual, expected, label):
    if actual != expected:
        raise SystemExit(f"{label}: expected {expected!r}, got {actual!r}")


def records(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def verify_files():
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = (ROOT / name).resolve()
        check(path.is_relative_to(ROOT), True, name)
        check(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)
    for study in ("pilot", "geometry", "g04"):
        subprocess.run([sys.executable, "-B", str(ROOT / study / "verify.py")], check=True)


def verify_pilot():
    paired = [r for r in records("pilot/data/continuations.csv") if r["paired"] == "1"]
    for arm in ("own", "swap"):
        rows = [r for r in paired if r["arm"] == arm]
        check((len(rows), sum(int(r["meals128"]) for r in rows)), (46, 106), arm)
        c = next(r for r in rows if r["pair"] == "O48" and r["history"] == "C")
        check((int(c["meals"]), c["alive"]), (12 if arm == "own" else 9, "1"), "O48 C")
    swaps = [r for r in records("pilot/data/within_host.csv") if r["alternative"] == "swap"]
    changes = [int(r["first_meals_delta"]) for r in swaps]
    check((sum(x > 0 for x in changes), sum(x < 0 for x in changes), changes.count(0)),
          (14, 13, 19), "early catches")
    survival = [int(r["survival_delta"]) for r in swaps]
    check((survival.count(1), survival.count(-1)), (2, 4), "survival reversals")
    c = json.loads((ROOT / "pilot/follow48/C_one.json").read_bytes())
    check((sum(bool(f["caught"]) for f in c["frames"]), c["frames"][-1]["t"], c["alive"]),
          (4, 961, False), "O48 C after one neutral lookup")


def verify_geometry():
    sites = [r for r in records("geometry/data/sites.csv") if r["comparison"] == "memory"]
    matched = sum(int(r["tt"]) + int(r["hh"]) for r in sites)
    other = sum(int(r["th"]) + int(r["ht"]) for r in sites)
    check((len(sites), sum(bool(r["pose"]) for r in sites), matched, other),
          (64, 55, 84, 87), "paths and site entries")
    blank = {r["case"]: r for r in records("geometry/blank/blank.csv") if r["comparison"] == "MT"}
    for case in ("G30", "G42", "G57"):
        check((blank[case]["empty_at_192"], blank[case]["identical_frames"]),
              ("1", "1"), f"{case} empty record control")
    check(sum(int(r["TH"]) for r in records("geometry/data/sets.csv")), 63, "triangle first")
    recovery = records("geometry/recovery/recovery.csv")
    canceled = [r for r in recovery if r["arm"] == "R"]
    check((len(canceled), sum(r["command"] == "193" for r in canceled)),
          (11, 5), "first command after removal")
    g57 = {r["arm"]: (int(r["catches"]), int(r["last"]), int(r["alive"]))
           for r in recovery if r["case"] == "G57"}
    check((g57["TH"], g57["R"]), ((9, 832, 0), (2, 384, 0)), "G57 recovery")


def verify_search():
    original = records("g04/speed/advance.csv")
    fresh = records("g04/fresh/windows.csv")
    for group, branch, ate, span, start, counts, widths in [
        (original, "branch", "ate64", "span64", 0, (42, 62, 58), (2.14, 2.75)),
        (fresh, "window", "ate", "span", 64, (45, 62, 59), (2.23, 3.20)),
    ]:
        cases = sorted(f"G{i:02d}" for i in range(start, start + 64))
        for idx, name in enumerate(("keep", "drop", "keep_fallback")):
            rows = [r for r in group if r[branch] == name]
            check(sorted(r["case"] for r in rows), cases, f"{name} paired starts")
            check(sum(int(r[ate]) for r in rows), counts[idx], f"{name} fed within 64")
            if idx < 2:
                check(round(mean(float(r[span]) for r in rows), 2), widths[idx], f"{name} width")
    g04 = {r["branch"]: r for r in original if r["case"] == "G04"}
    for arm, delay, distance in [("keep", 72, 14.41), ("drop", 35, 9.79)]:
        row = g04[arm]
        check((int(row["delay88"]), round(float(row["path_to_catch"]), 2), row["source"]),
              (delay, distance, "prey-0"), f"G04 {arm}")
    check(g04["keep"]["prey_y"], g04["drop"]["prey_y"], "G04 prey position")


if __name__ == "__main__":
    verify_files()
    verify_pilot()
    verify_geometry()
    verify_search()
    print("Verified the supplement, paired counts and selected O48, G57 and G04 outcomes.")
