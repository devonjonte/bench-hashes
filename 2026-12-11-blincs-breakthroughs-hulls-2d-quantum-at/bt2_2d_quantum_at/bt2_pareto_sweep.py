#!/usr/bin/env python3
"""
Breakthrough 2.3: 64-Core 2D Planar Surface-Code Pareto AT-Volume Sweep & Self-Consistent
Full-Attack Cost Analyzer (BLAKE3f [4 adders x b=0,16,32,64] vs. AES-128 [1-blk & 2-blk]).
"""
import concurrent.futures, json, math, os, subprocess, time

ROUTER = os.path.expanduser("~/arx-sat-bin/bt2_2d_router")
NET_DIR = os.path.expanduser("~/breakthroughs/bt2_2d_quantum_at/netlists")
OUT_DIR = os.path.expanduser("~/breakthroughs/bt2_2d_quantum_at")

# Exact Gidney-Fowler (2019, Quantum 3:135) & Litinski (2019, Quantum 3:128) CCZ Factory Specs
FACTORIES = {
    "p1e-3_L3": {"p_phys": 1e-3, "phys_qubits": 650_000, "cycles": 320, "p_out": 1e-42, "p_th": 1e-2},
    "p1e-3_L2": {"p_phys": 1e-3, "phys_qubits": 130_000, "cycles": 170, "p_out": 1e-18, "p_th": 1e-2},
    "p1e-4_L2": {"p_phys": 1e-4, "phys_qubits":  55_000, "cycles": 110, "p_out": 1e-36, "p_th": 1e-2},
}


def run_sim(job):
    net_file, style, w_ch, n_ports, tau_fac = job
    path = os.path.join(NET_DIR, net_file)
    out = subprocess.check_output([ROUTER, path, style, str(w_ch), str(n_ports), str(tau_fac)], text=True)
    rec = json.loads(out.strip())
    rec["net_file"] = net_file
    return rec


def solve_full_grover_2d(rec: dict, N_bits: int, wall_sec: float = None,
                         maxdepth_tocks: float = None, fac_key: str = "p1e-3_L3",
                         cycle_sec: float = 1e-6, blocks: int = 1):
    fac = FACTORIES[fac_key]
    A_comp = rec["area_compute"] * blocks
    T_or = rec["total_tocks"]
    F_tot = rec["n_ports"] * blocks
    ccz_or = rec["ccz_routed"] * blocks

    d = 55
    for _ in range(8):
        tock_sec = d * cycle_sec
        if wall_sec is not None:
            D_tocks = wall_sec / tock_sec
        elif maxdepth_tocks is not None:
            D_tocks = maxdepth_tocks
        else:
            D_tocks = float("inf")

        if math.isinf(D_tocks):
            r = math.floor((math.pi / 8.0) * (2.0 ** (N_bits / 2.0)))
            W = 1.0
            actual_tocks = r * T_or
        else:
            r = max(1.0, math.floor(D_tocks / T_or))
            angle = (2.0 * r + 1.0) * (2.0 ** (-N_bits / 2.0))
            p1 = math.sin(min(math.pi / 2.0, angle)) ** 2
            W = max(1.0, math.ceil(math.log(2.0) / (-math.log1p(-min(p1, 0.999999999)))))
            actual_tocks = r * T_or

        V_comp_tt = W * A_comp * actual_tocks
        ratio = fac["p_phys"] / fac["p_th"]
        need_exp = math.log(0.1 / V_comp_tt) / math.log(ratio)
        d_new = max(15, int(math.ceil(2.0 * need_exp - 1.0)))
        if d_new % 2 == 0:
            d_new += 1
        if d_new == d:
            break
        d = d_new

    tock_sec = d * cycle_sec
    phys_per_tile = 2 * d * d
    A_comp_phys = A_comp * phys_per_tile
    A_fac_phys = F_tot * fac["phys_qubits"]
    A_machine_phys = A_comp_phys + A_fac_phys
    A_tot_phys = W * A_machine_phys
    T_wall_actual = actual_tocks * tock_sec
    AT_phys_qsec = A_tot_phys * T_wall_actual
    A_machine_tiles = A_comp + (A_fac_phys / phys_per_tile)
    AT_tile_tocks = W * A_machine_tiles * actual_tocks

    return {
        "d": d, "r_log2": round(math.log2(r), 3), "W_log2": round(math.log2(W), 3),
        "A_comp_tiles": A_comp, "A_fac_tiles": round(A_fac_phys / phys_per_tile, 1),
        "A_mach_tiles": round(A_machine_tiles, 1),
        "T_or_tocks": T_or, "CCZ_tot_log2": round(math.log2(W * r * ccz_or), 2),
        "phys_qubits_log2": round(math.log2(A_tot_phys), 2),
        "wall_yr": round(T_wall_actual / (365.25 * 86400.0), 3),
        "AT_tile_tocks_log2": round(math.log2(AT_tile_tocks), 2),
        "AT_phys_qsec_log2": round(math.log2(AT_phys_qsec), 2),
        "fac_area_frac": round(A_fac_phys / A_machine_phys, 3),
    }


def main():
    jobs = []
    for nf in ["BLAKE3f_gidney18_b0.net", "BLAKE3f_gidney18_b16.net",
               "BLAKE3f_gidney18_b32.net", "BLAKE3f_gidney18_b64.net"]:
        for style in ["linear_word", "bitslice_ring", "sa_opt"]:
            jobs.append((nf, style, 1, 8, 6))
    for style in ["byte_local", "sa_opt"]:
        jobs.append(("AES128_JNRV20_BP12.net", style, 1, 8, 6))

    pareto_nets = [
        ("BLAKE3f_gidney18_b0.net",        "bitslice_ring"),
        ("BLAKE3f_gidney18_b16.net",       "bitslice_ring"),
        ("BLAKE3f_gidney18_b32.net",       "bitslice_ring"),
        ("BLAKE3f_gidney18_b64.net",       "bitslice_ring"),
        ("BLAKE3f_cuccaro04_b16.net",      "bitslice_ring"),
        ("BLAKE3f_draper_cla_b0.net",      "bitslice_ring"),
        ("BLAKE3f_draper_cla_b16.net",     "bitslice_ring"),
        ("BLAKE3f_draper_cla_b64.net",     "bitslice_ring"),
        ("BLAKE3f_csa_cla_pebbled_b16.net","bitslice_ring"),
        ("BLAKE3f_csa_cla_pebbled_b64.net","bitslice_ring"),
        ("AES128_JNRV20_BP12.net",         "byte_local"),
    ]
    for nf, style in pareto_nets:
        for w_ch in [1, 2]:
            for F in [2, 4, 8, 16, 32, 64]:
                jobs.append((nf, style, w_ch, F, 5))
            jobs.append((nf, style, w_ch, 64, 0))
        if ("AES128" in nf) or ("draper_cla_b16" in nf) or ("gidney18_b64" in nf):
            for F in [8, 16, 32, 64]:
                jobs.append((nf, style, 3, F, 5))

    jobs = sorted(set(jobs))
    print(f"=== LAUNCHING {len(jobs)} EXACT 2D LATTICE-SURGERY SIMULATIONS ON 48 CORES ===", flush=True)
    t0 = time.monotonic()
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=48) as ex:
        futs = [ex.submit(run_sim, j) for j in jobs]
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())
            done += 1
            if done % 25 == 0 or done == len(jobs):
                print(f"  completed {done}/{len(jobs)} ({time.monotonic()-t0:.1f}s)", flush=True)

    with open(os.path.join(OUT_DIR, "bt2_2d_pareto_raw.json"), "w") as f:
        json.dump(results, f, indent=2)

    by_net = {}
    for r in results:
        if r["tau_fac"] == 5:
            by_net.setdefault(r["net_file"], []).append(r)

    print("\n=== TABLE 1: LAYOUT COMPARISON (w_ch=1, F=8, tau=6) ===")
    for r in sorted([x for x in results if x["tau_fac"] == 6], key=lambda x: (x["net_file"], x["layout"])):
        print(f"  {r['net_file']:32s} {r['layout']:14s} | A={r['area_compute']:5d} | T={r['total_tocks']:6d} (dag={r['ideal_dag_depth']:5d}) | r_stall={r['tocks_route_stall']:5d} f_stall={r['tocks_fac_stall']:5d} | hops={r['avg_hops']:5.1f} msg_hops={r['hops_msg']:7d}")

    print("\n=== TABLE 2: PARETO-OPTIMAL 2D PLANAR GROVER AT-VOLUME (1-YEAR WALL CLOCK, p=1e-3 L3 CCZ FACTORIES) ===")
    summary_rows = []
    for nf in sorted(by_net.keys()):
        blocks_list = [1, 2] if "AES128" in nf else [1]
        for blk in blocks_list:
            best_1yr = best_md40 = best_ser = None
            for r in by_net[nf]:
                g1 = solve_full_grover_2d(r, 128, wall_sec=365.25 * 86400.0, fac_key="p1e-3_L3", blocks=blk)
                gm = solve_full_grover_2d(r, 128, maxdepth_tocks=2.0**40, fac_key="p1e-3_L3", blocks=blk)
                gs = solve_full_grover_2d(r, 128, wall_sec=None, maxdepth_tocks=None, fac_key="p1e-3_L3", blocks=blk)
                if best_1yr is None or g1["AT_phys_qsec_log2"] < best_1yr[1]["AT_phys_qsec_log2"]:
                    best_1yr = (r, g1)
                if best_md40 is None or gm["AT_phys_qsec_log2"] < best_md40[1]["AT_phys_qsec_log2"]:
                    best_md40 = (r, gm)
                if best_ser is None or gs["AT_phys_qsec_log2"] < best_ser[1]["AT_phys_qsec_log2"]:
                    best_ser = (r, gs)
            r, g = best_1yr
            lbl = f"{nf.replace('.net','')}" + (f" (r={blk}blk)" if "AES128" in nf else "")
            print(f"  {lbl:34s} | opt(w={r['w_ch']},F={r['n_ports']:2d}) | T_or={r['total_tocks']:6d} | A_m={g['A_mach_tiles']:7.0f}t (fac={100*g['fac_area_frac']:4.1f}%) | d={g['d']:2d} | Q_phys=2^{g['phys_qubits_log2']:5.2f} | 1yr AT=2^{g['AT_phys_qsec_log2']:6.2f} q-s | MD40 AT=2^{best_md40[1]['AT_phys_qsec_log2']:6.2f} | Ser AT=2^{best_ser[1]['AT_phys_qsec_log2']:5.2f}")
            summary_rows.append({"label": lbl, "opt_1yr_cfg": r, "grover_1yr": g,
                                 "grover_md40": best_md40[1], "grover_serial": best_ser[1]})

    print("\n=== TABLE 3: ISOLATING BLAKE3 MSG_PERM (sigma) 2D WIRE-CROSSING PENALTY (tau=0 pure routing, w_ch=1) ===")
    for nf in ["BLAKE3f_gidney18_b0.net", "BLAKE3f_gidney18_b16.net",
               "BLAKE3f_gidney18_b32.net", "BLAKE3f_gidney18_b64.net",
               "BLAKE3f_draper_cla_b0.net", "BLAKE3f_draper_cla_b16.net", "BLAKE3f_draper_cla_b64.net",
               "AES128_JNRV20_BP12.net"]:
        r = next(x for x in results if x["net_file"] == nf and x["w_ch"] == 1 and x["tau_fac"] == 0)
        oh = r["total_tocks"] / r["ideal_dag_depth"]
        tot_hops = max(1.0, r["avg_hops"] * r["total_tocks"] * r["avg_par"])
        print(f"  {nf:32s} | A={r['area_compute']:5d} | dag={r['ideal_dag_depth']:5d} -> 2D_tocks={r['total_tocks']:6d} (stretch={oh:.3f}x) | avg_hops={r['avg_hops']:5.1f} | msg_hops={100.0*r['hops_msg']/tot_hops:4.1f}% | A*T={r['area_compute']*r['total_tocks']/1e6:6.1f}M")

    print("\n=== TABLE 4: 2D PLANAR BHT/CNS QUANTUM COLLISION vs. GROVER ON 128-BIT NODES (DJB 2009 IN 2D SURFACE CODES!) ===")
    r_b3 = next(x["opt_1yr_cfg"] for x in summary_rows if x["label"] == "BLAKE3f_gidney18_b16")
    A_b3, T_b3 = r_b3["area_compute"], r_b3["total_tocks"]
    for m in [0, 16, 24, 32, 42.67]:
        M = 2.0 ** m
        q_steps = (2.0 ** m) + (2.0 ** (64.0 - m / 2.0))
        a_qram = 128.0 * M if m > 0 else 0.0
        t_lookup = math.sqrt(a_qram) if m > 0 else 0.0
        a_tot = A_b3 + a_qram
        t_tot = q_steps * (T_b3 + t_lookup)
        at_tt = a_tot * t_tot
        print(f"  BHT 2D-QRAM M=2^{m:5.2f} | queries=2^{math.log2(q_steps):5.2f} | A_tiles=2^{math.log2(a_tot):5.2f} | T_tocks=2^{math.log2(t_tot):5.2f} | 2D AT=2^{math.log2(at_tt):6.2f} tile-tocks")

    with open(os.path.join(OUT_DIR, "bt2_2d_pareto_summary.json"), "w") as f:
        json.dump(summary_rows, f, indent=2)
    print(f"\n=== SAVED FULL PARETO SUMMARY ({len(results)} 2D sims in {time.monotonic()-t0:.1f}s) ===", flush=True)


if __name__ == "__main__":
    main()
