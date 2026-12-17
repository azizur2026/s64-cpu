#!/usr/bin/env python3
# Filename: run_evidence.py
# Owner: Md. Azizur Rahman
# Created on: Not recorded
# Last modified: 2026-12-17
# S64 CPU Version & Revision: v0.07 — Version 0, Revision 07
# Status: Verification Tool
# License: AGPL-3.0-or-later
# Contact: contact@samara.com.bd
#
# S64 v0.07 evidence runner — rev 6.
# Status: Verified against the v0.07 reference test suite (428 vectors).

import json, hashlib, sys, datetime
from pathlib import Path
from s64_sim import Machine, Reg, SR, Region, step, validate_initial_state

def load_initial(v):
    m = Machine()
    init = v.get("initial", {})
    m.pc = init.get("pc", 0)
    sr = init.get("sr", {})
    m.sr = SR(S=sr.get("S",0), C=sr.get("C",0), V=sr.get("V",0), P=sr.get("P",0))
    m.fault_code = init.get("fault_code", 0)
    m.state = init.get("state", "running")
    for code_str, r in init.get("gprs", {}).items():
        m.gprs[int(code_str)] = Reg(mode=r["mode"], trits=list(r["trits"]))
    for addr_str, mem in init.get("memory", {}).items():
        trits = mem["trits"] if isinstance(mem, dict) else mem
        m.memory[int(addr_str)] = list(trits)
    for reg in init.get("regions", []):
        m.regions.append(Region(base=reg["base"], length=reg["length"], mode=reg["mode"], perms=reg["perms"]))
    return m

def snapshot(m):
    return {
        "state": m.state, "pc": m.pc, "fault_code": m.fault_code,
        "sr": {"S": m.sr.S, "C": m.sr.C, "V": m.sr.V, "P": m.sr.P},
        "gprs": {str(k): {"mode": r.mode, "trits": list(r.trits)} for k, r in sorted(m.gprs.items())},
        "memory": {str(k): list(v) for k, v in sorted(m.memory.items())},
    }

def exp_sr_or(expected, initial, key):
    if "sr" in expected and key in expected["sr"]:
        return expected["sr"][key]
    if "sr" in initial and key in initial["sr"]:
        return initial["sr"][key]
    return 0

def expected_snapshot(initial, expected):
    init_gprs = {}
    for code in range(1, 16):
        init_gprs[str(code)] = {"mode": "A", "trits": [0]*64}
    for code_str, r in initial.get("gprs", {}).items():
        init_gprs[code_str] = {"mode": r["mode"], "trits": list(r["trits"])}
    init_mem = {}
    for addr_str, mem in initial.get("memory", {}).items():
        trits = mem["trits"] if isinstance(mem, dict) else mem
        init_mem[addr_str] = list(trits)
    exp = {
        "state": expected.get("state", initial.get("state", "running")),
        "pc": expected.get("pc", initial.get("pc", 0)),
        "fault_code": expected.get("fault_code", initial.get("fault_code", 0)),
        "sr": {
            "S": exp_sr_or(expected, initial, "S"),
            "C": exp_sr_or(expected, initial, "C"),
            "V": exp_sr_or(expected, initial, "V"),
            "P": exp_sr_or(expected, initial, "P"),
        },
        "gprs": {k: dict(v) for k, v in init_gprs.items()},
        "memory": {k: list(v) for k, v in init_mem.items()},
    }
    for code_str, r in expected.get("gprs", {}).items():
        exp["gprs"][code_str] = {"mode": r["mode"], "trits": list(r["trits"])}
    for addr_str, entry in expected.get("memory", {}).items():
        trits = entry["trits"] if isinstance(entry, dict) else entry
        exp["memory"][addr_str] = list(trits)
    return exp

def compare_full(actual, expected):
    mism = []
    if actual["state"] != expected["state"]:
        mism.append(f"state {actual['state']} != {expected['state']}")
    if actual["pc"] != expected["pc"]:
        mism.append(f"pc {actual['pc']} != {expected['pc']}")
    if actual["fault_code"] != expected["fault_code"]:
        mism.append(f"fault_code {actual['fault_code']} != {expected['fault_code']}")
    for k in ("S","C","V","P"):
        if actual["sr"][k] != expected["sr"][k]:
            mism.append(f"sr.{k} {actual['sr'][k]} != {expected['sr'][k]}")
    all_gpr_keys = set(actual["gprs"].keys()) | set(expected["gprs"].keys())
    for k in sorted(all_gpr_keys, key=lambda s: int(s)):
        a = actual["gprs"].get(k)
        e = expected["gprs"].get(k)
        if a is None:
            a = {"mode": "A", "trits": [0]*64}
        if e is None:
            if a["mode"] != "A" or a["trits"] != [0]*64:
                mism.append(f"gpr R{k} present unexpectedly")
            continue
        if a["mode"] != e["mode"]:
            mism.append(f"gpr R{k} mode {a['mode']} != {e['mode']}")
        if a["trits"] != e["trits"]:
            mism.append(f"gpr R{k} trits mismatch")
    all_mem_keys = set(actual["memory"].keys()) | set(expected["memory"].keys())
    for k in sorted(all_mem_keys, key=lambda s: int(s)):
        a = actual["memory"].get(k)
        e = expected["memory"].get(k)
        if a != e:
            mism.append(f"memory {k} mismatch")
    return mism

def run_vector(v):
    m = load_initial(v)
    prog = v["program"]
    try:
        validate_initial_state(m, len(prog))
    except ValueError as exc:
        if v.get("expect_initial_reject"):
            return {"id": v["id"], "spec_ref": v.get("spec_ref",""), "passed": True,
                    "mismatches": [], "steps": 0, "final": snapshot(m)}
        return {"id": v["id"], "spec_ref": v.get("spec_ref",""), "passed": False,
                "mismatches": ["initial state rejected: %s" % exc], "steps": 0,
                "final": snapshot(m)}
    steps = 0
    for _ in range(1000):
        if m.state != "running": break
        step(m, prog)
        steps += 1
        if steps >= 1000:
            return {"id": v["id"], "spec_ref": v.get("spec_ref",""), "passed": False,
                    "mismatches": ["step limit exceeded (possible infinite loop)"],
                    "steps": steps, "final": snapshot(m)}
    actual = snapshot(m)
    exp = expected_snapshot(v.get("initial", {}), v.get("expected", {}))
    mism = compare_full(actual, exp)
    return {"id": v["id"], "spec_ref": v.get("spec_ref",""), "passed": len(mism)==0,
            "mismatches": mism, "steps": steps, "final": actual, "expected_snapshot": exp}

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    vec_path = Path(sys.argv[1] if len(sys.argv) > 1 else "golden_vectors.json")
    vectors = json.loads(vec_path.read_text())["vectors"]
    out_dir = Path("evidence"); out_dir.mkdir(exist_ok=True)
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    results = []
    for v in vectors:
        results.append(run_vector(v))
    log = {"timestamp_utc": timestamp, "vector_file": str(vec_path), "results": results}
    log_path = out_dir / f"run_{timestamp}.json"
    log_path.write_text(json.dumps(log, indent=2))
    lines = []
    lines.append(f"vector_file: {vec_path}")
    lines.append(f"timestamp_utc: {timestamp}")
    for r in results:
        lines.append(f"{'PASS' if r['passed'] else 'FAIL'} {r['id']} ({r['spec_ref']}) steps={r['steps']}")
        for mm in r["mismatches"]:
            lines.append(f"    MISMATCH: {mm}")
    txt_path = out_dir / f"run_{timestamp}.log"
    txt_path.write_text("\n".join(lines) + "\n")
    sums_path = Path("SHA256SUMS")
    files = ["s64_sim.py", "run_evidence.py", str(vec_path), str(log_path), str(txt_path)]
    with open(sums_path, "w") as f:
        for p in files:
            if Path(p).exists():
                f.write(f"{sha256_of(p)}  {p}\n")
    print("\n".join(lines))
    print(f"\nEvidence written: {log_path}, {txt_path}, {sums_path}")
    failed = sum(1 for r in results if not r["passed"])
    if failed:
        print(f"\n{failed} vector(s) failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
