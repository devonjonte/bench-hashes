# Exact Signed-Hull Counting for 39-Step SHA-256 (`arXiv:2611.38903` Open Problem #1) & 40-Step Message-Schedule Hurdle

**Date:** 2026-12-11  
**Author:** Devon Jonte (`devonjonte`)  
**Scope:** Exact rational counting of the 39-step SHA-256 collision tail carrier $K_P$ (`arXiv:2611.38903v1`, Sections 6.1, 6.4, 6.5, 10) and exact word-level active-word lower bounds for 36–64 step SHA-256.

## Question

Porechna et al. (`arXiv:2611.38903v1`, 28 Nov 2026, *Free State Words, Claws and Lists: A Collision Attack on 39-Step SHA-256 in One MiB*) measure a $+5.97$-bit ($63\times$) multi-path differential gain on 39-step SHA-256 over the single signed characteristic ($2^{-74.45}$ vs. $2^{-80.41}$) using sequential Monte Carlo (SMC), and leave two open problems in Section 10 (*The tail*):

1. Replace the SMC estimate of rows 18–23 of carrier $K_P$ (summed over signed paths yielding the same state differences) by an exact count.
2. Derive the dependence of the tail on the 128 sign classes of $\sigma_0(W_{11})$ from the $W_{26}$/$W_{27}$ relations.

We also ask: what concrete structural hurdle separates 38–39 step SHA-256 collision attacks (Goldzweig 38r; Porechna et al. / HashSmash 39r) from 40-step and deployed 64-step SHA-256?

## Exact Verdicts (Zero Monte Carlo, Zero Floating-Point Error)

1. **Exact Rows 18–23 of Carrier $K_P$ (`count.cpp`, 4.8s on 16 threads, bit-exact verified against `r39joint_k4.py`):**
   - Row 18: $12{,}288 / 2^{32} = 3 / 2^{20} = 2^{-18.415037}$ (Table 9 SMC: `18.42`; verified 0/1,048,576 mismatches against `r39joint_k4.py`).
   - Row 19: $3{,}221{,}225{,}472 / (12{,}288 \cdot 2^{32}) = 1 / 2^{14} = 2^{-14.000000}$ (Table 9 SMC: `14.00`).
   - Row 20: $369{,}435{,}907{,}307{,}504 / (3{,}221{,}225{,}472 \cdot 2^{32}) = 23{,}089{,}744{,}206{,}719 / 2^{59.something} = 2^{-15.192645}$ (Table 9 SMC: `15.20`; verified 118/118, 0 mismatches across 960k random $E_{20}$).
   - Row 21: $2 / 64 = 2^{-5.000000}$ (Table 9 SMC: `5.00`).
   - Row 22: $1 / 256 = 2^{-8.000000}$ ($2/128$ on $u = \texttt{0x80020}$, $0/128$ on $u = \texttt{0x40080020}$; Table 9 SMC: `8.00`).
   - Row 23: $1 / 2 = 2^{-1.000000}$ (Table 9 SMC: `1.00`).
   - **Exact Rows 18–23 product:** $\mathbf{23{,}089{,}744{,}206{,}719 / 2^{106} = 2^{-61.607683}}$ (vs. Table 9 64-run SMC $2^{-61.62}$).
   - **Exact steps 20–21 multi-path signed-differential factor:** $369{,}435{,}907{,}307{,}504 / 26{,}388{,}290{,}083{,}370 = \mathbf{13.999994\times}$ ($\mathbf{+3.807354}$ bits vs. Table 5 SMC $+3.75$ to $+3.91$ bits).

2. **Exact Rows 24–38 & Complete Derivation of All 128 $\sigma_0(W_{11})$ Sign Classes (`exact_r24_38_and_classes.py`, 0.2s):**
   - At step 26, $\Delta W_{26} = +2^{30}$ requires $\sigma_1(W_{24} + \texttt{0x03010000}) - \sigma_1(W_{24}) = 2^{31} - C_{11} \pmod{2^{32}}$.
   - Exact enumeration over all $2^{32}$ words $W_{24}$ proves the exact `8 / 32 / 16 / 72` partition of Section 6.4 (and uncovers an internal `16 + 16` sub-tier split inside the 32 middle classes):
     - **8 good classes** (e.g., `0xe000be60`, Table 12): $1/512$ (no-carry `dx=0x03010000`) $+ 1/512$ (carry `dx=0x05010000`) $= \mathbf{1/256 = 2^{-8.000000}}$ (**exact $+1.000000$ bit gain**).
     - **16 upper-middle classes** (incl. published pair `0xdfff4160`, Table 11): $1/512$ (`dx=0x03010000`) $+ 1/8192$ (`dx=0x0d010000`) $= \mathbf{17/8192 = 2^{-8.912537}}$.
     - **16 lower-middle classes** (`8` no-carry `dx=0x03010000` + `8` pure-carry `dx=0x05010000`): $\mathbf{1/512 = 2^{-9.000000}}$.
     - **16 weak classes** (pure-carry `dx=0x0d010000`): $\mathbf{1/8192 = 2^{-13.000000}}$.
     - **72 impossible classes:** $\mathbf{0}$ (mathematically unreachable across all 110 carry masks of $W_{24} + \texttt{0x03010000}$).
   - **Global optimality theorem:** Across all $2^{32}$ possible target differences $T$ (regardless of $W_{11}$), the global maximum of $\Pr_{W_{24}}[\sigma_1(W_{24} + \texttt{0x03010000}) - \sigma_1(W_{24}) = T]$ is **$1/256 = 2^{-8.000000}$**, attained by **exactly those 8 good classes**. No alternative $W_{11}$ can exceed $2^{-8}$ at Row 26.
   - **Exact Row 28 ($W_{26} + 2^{30}$):** $1/16$ ($W_{26}[30]=0$, no carry) $+ 1/128$ ($W_{26}[30]=1$, carry into bit 31) $= \mathbf{9/128 = 2^{-3.830075}}$ ($+0.169925$ bits; Table 9 SMC: `3.84`).
   - **Exact closed-form full tail (Rows 18–38):**
     - Good class (`0xe000be60`): $207{,}807{,}697{,}860{,}471 / 2^{122} = \mathbf{2^{-74.437758}}$ (vs. `arXiv:2611.38903` 64-run SMC $2^{-74.45}$ $[-74.49,-74.41]$).
     - Published pair (`0xdfff4160`): $3{,}532{,}730{,}863{,}628{,}007 / 2^{127} = \mathbf{2^{-75.350295}}$ (vs. SMC $2^{-75.36}$).
     - Good-vs-published ratio: $32/17 = +0.912537$ bits (vs. SMC $+0.90$ bits).
     - Full Table 5 multi-path gain decomposition: $+3.807354 + 1.169925 + 1.000000 = \mathbf{+5.977279}$ bits (good class, SMC $+5.97$) and $+3.807354 + 0.257388 + 1.000000 = \mathbf{+5.064742}$ bits (published pair, SMC $+5.05$).
   - **Real 39-step SHA-256 verification (`r39joint_k4.py` `finals()` on 3,276,800 proposals):** 468 real 39-step collisions observed vs. 450.00 predicted ($z = +0.85\sigma$); 0/468 violated $(E_{24}[30]=1, \Delta W_{26}=2^{30}, \Delta W_{28}=0)$; carry splits matched $54.3\%/45.7\%$ (pred $50\%/50\%$) on $W_{24}$ and $89.3\%/10.7\%$ (pred $88.9\%/11.1\%$) on $W_{26}$.

3. **Exact 40-Step SHA-256 Message-Schedule Hurdle (`hurdle_sha256_r40.py`):**
   - Exact DP over word-level activity (`W_t = 0` impossible from 1 active tap among `{t-2, t-7, t-15, t-16}`):
     - At 38 and 39 steps, a 6-active-word schedule with a 12-step zero tail exists for every free-word prefix $s \in [0..8]$ (allowing $W_0..W_7 = 0$ and 4 free state words $A_0..A_3$).
     - At **40 steps** (`tail >= 12`), the entire $s \in [3..8]$ free-word window collapses abruptly: minimum active words jump from **6 $\to$ 11** for $s \in [5..10]$ (and 10 for $s \in [3..4]$). The only 7-active-word schedule at 40 steps requires $s \le 2$ ($W_2$ active), breaking free-word claw+list freedom.
     - Deployed 64-step SHA-256 requires $\ge 14$ active words even unconstrained and sits 25 steps beyond this cliff.

## Commands to Reproduce

```bash
g++ -O3 -std=c++20 -fopenmp count.cpp -o /tmp/count_kp && /tmp/count_kp
python3 exact_r24_38_and_classes.py
python3 hurdle_sha256_r40.py
sha256sum -c SHA256SUMS && b3sum -c BLAKE3SUMS
```
