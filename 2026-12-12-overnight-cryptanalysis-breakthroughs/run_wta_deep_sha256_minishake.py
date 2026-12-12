#!/usr/bin/env python3
import concurrent.futures, json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import exp2_sha256_hulls as e2
import exp3_sha3_keccak_hulls as e3
import exp5_sha2_sha3_fast as e5

def safe_run(fn, *args):
    try: return fn(*args)
    except Exception as ex: return {"error": str(ex), "args": args}

def main():
    with concurrent.futures.ProcessPoolExecutor(max_workers=6) as ex:
        futs = {
            "sha256_5s": ex.submit(safe_run, e5.run_sha256_twin, 5, 16, 6),
            "sha256_6s": ex.submit(safe_run, e5.run_sha256_twin, 6, 18, 6),
            "sha256_7s": ex.submit(safe_run, e5.run_sha256_twin, 7, 20, 4),
            "sha256_8s": ex.submit(safe_run, e5.run_sha256_twin, 8, 22, 4),
            "mini800_2r": ex.submit(safe_run, e5.run_keccak_twin, 2, 32, 12, 6),
            "mini800_3r": ex.submit(safe_run, e5.run_keccak_twin, 3, 32, 18, 4),
        }
        res = {k: f.result() for k, f in futs.items()}
    sha_ok = [v for k, v in res.items() if k.startswith("sha256") and "error" not in v]
    kec_ok = [v for k, v in res.items() if k.startswith("mini800") and "error" not in v]
    c_sha = e2.verify_sha256_in_c(sha_ok) if sha_ok else {}
    c_kec = e3.verify_keccak_in_c(kec_ok) if kec_ok else {}
    out = {"results": res, "c_sha": c_sha, "c_kec": c_kec}
    with open("/home/devon/overnight_bt/wta_sha256_minishake_deep.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\n=== SILICON VERIFICATION RESULTS ===")
    for k, v in res.items():
        if "error" in v: print(f"  {k}: {v['error']}")
    print("SHA-256 C verify:", json.dumps(c_sha, indent=2))
    print("MiniSHAKE128 (Keccak-p[800]) C verify:", json.dumps(c_kec, indent=2))

if __name__ == "__main__":
    main()
