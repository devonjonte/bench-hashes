# BLINCS White-Box Breakthroughs 1 & 2 Archive (2026-12-11)

Reproducibility bundle for the two scientific breakthroughs executed on `x86-workhorse` (64 cores, 754 GiB RAM) in response to three isolated fresh-context Daniel J. Bernstein reviews of `BLINCS_WHITEBOX.tex` (`v2.2`, PR #119 @ `e51e378`).

## Contents
- `djb_reviews/` — 3 isolated fresh-context DJB reviews (`openai/gpt-5.4`, `anthropic/claude-opus-4.6`, `google/gemini-3.1-pro-preview`).
- `bt1_arx_hulls/` — **Breakthrough 1:**
  - `allsat_hull.cpp`: Incremental C++ CaDiCaL shell-by-shell exact projected-AllSAT hull enumerator (freezing projection, weight, and shell variables).
  - `bt1_hull_enum.py`, `bt1_folded_hulls.py`, `bt1_real_hull_check.py`: Full-state vs. folded-output differential & linear hull enumeration, Z3 exact 32-bit bit-vector coupled-carry ghost-trail audit, and 32-thread real-`BLAKE3f` C verification (`N = 2^28`).
  - `bt1_real_c_suite.c`, `bt1_pnb_n28_composition.log`, `bt1_real_c_suite.log`: $N = 2^{28}$ 3.0-round PNB replication, direct end-to-end $\varepsilon_{\text{joint}}$ vs. $\varepsilon_d \cdot \varepsilon_a$ composition validation, and Simon/Rotational-XOR periodicity sweep (`HR = 1..6`).
  - `bt1_quad_deep_drat.py`, `bt1_quad_deep_drat.log`: Direct-wire `0xA` (`QuadFold`) deeper DRAT sweep.
- `bt2_2d_quantum_at/` — **Breakthrough 2:**
  - `bt2_rev_ir.py`, `bt2_blake3_rev.py`, `bt2_aes128_rev.py`, `bt2_export_netlists.py`: Bit-exact gate-level verified reversible circuits (16/16 `BLAKE3f` oracles across `Gidney18`, `Cuccaro04`, true Fig. 2 `DraperCLA`, `PebbledCSA+CLA` × `b in {0,16,32,64}`; plus NIST FIPS 197 verified `AES-128` with 256/256 verified Canright/BP12 depth-4 S-box).
  - `bt2_2d_router.cpp`: Cycle-by-cycle 2D planar rotated surface-code vertex-disjoint Steiner-tree lattice-surgery router, simulated-annealing floorplanner, and perimeter Gidney–Fowler CCZ factory co-scheduler.
  - `bt2_pareto_sweep.py`, `bt2_sensitivity_and_qarx.py`, `bt2_*.{json,log}`: 400 exact 2D lattice-surgery simulations across layouts, routing widths, factory counts, and physical error rates (`p = 10^-3` L3 and `p = 10^-4` L2), plus unified Quantum ARX (Q-DL, Quantum PNB), 2D BHT QRAM, QRAM-free CNS collisions, and HRS16 multi-target tweaked-Grover AT-volume analysis.
- `SHA256SUMS` and `BLAKE3SUMS` — Dual cryptographic digests pinning every file in this folder.

## Verification
```bash
sha256sum -c SHA256SUMS
b3sum -c BLAKE3SUMS
```
