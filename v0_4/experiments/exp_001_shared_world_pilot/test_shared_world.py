from v0_4.experiments.exp_001_shared_world_pilot.run import checks, cfg, sample_case, run_world

def test_focused_checks(): assert checks()["B_C_occlusion"] == "passed"
def test_deterministic_world():
    case=sample_case(cfg(),0)
    assert run_world(case,"C",32) == run_world(case,"C",32)
def test_single_consumption():
    record=run_world(sample_case(cfg(),0),"C",64)
    claims=[x for r in record["records"] for x in r["claims"]]
    assert len(claims) == len(set((i, r["step"]) for i,r in enumerate(record["records"]) for _ in r["claims"]))
