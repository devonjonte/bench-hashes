# BLINCS-128 (`rev 2026-12-10-r2`) Deep White-Box & Whole-System Cryptanalysis Archive

- **Specification under audit:** `SLINCS-128[BLAKE3]` / `BLINCS-128` rev `2026-12-10-r2` (`servil-software-factory/blincs-paper @ e32ad0f`, `blincs_v2_kat.json` SHA-256 `f2a8d7e4235166fdfaa677e485e45e3ab5ed11b23de1ea829a4465437a5d6cb3`), contrasted against `rev 2026-12-10-r1` (`ffdc55c`) 64-byte Quad XOF.
- **Measurement host:** 64-thread AMD Threadripper 7975WX (`x86-workhorse`), jobs `blincs-r2-breakthrough-v8-20261210` & `blincs-r2-v8b-boost-20261210`.
- **Published paper:** `BLINCS_WHITEBOX.{tex,pdf}` (`devonjonte/blincs-paper:feat/paper-blincs-whitebox`).

## Key Verified Results

1. **First ChaCha-Style Multi-Bit DL + PNB Key-Recovery Attack on `BLAKE3f(m=0)` 64-Byte XOF (`r1`) vs. Structural Immunity of `r2` 32-Byte Folded Dual PRF (`exp_v8_pnb_out.txt`, `exp_v8b_live_demo_out.txt`):**
   - Built-in canonical `r2` (`f2a8d7e4`) `0x4`/`0x8` 32-byte KAT self-test: **PASS**.
   - **Zero-key `HR=4` (2.0-round) public-output distinguisher on `r1` 64-byte `(y,z)`** via XOR-feedforward key cancellation (`v12[15]`, 4-bit `d_pre[0]`): **`|cor| = 8.83e-3` (`2^-6.82`), `z = 289.34σ`** at `N = 2^30` (`HR=5`: `0.19σ` noise).
   - **Exact joint-correlation PNB key recovery on `r1` 64-byte `0x8`:**
     - `HR=5` (2.5 rounds): `n_PNB = 196`, `m_sig = 60`, joint `eps_a = 0.05213` (`z = 106.77σ`), **`Time = 2^83.43`, `Data = 2^23.43`**.
     - `HR=6` (3.0 rounds, `HR_mid=4->6`): `n_PNB = 116`, `m_sig = 140`, joint `eps_a = 0.00355` (`z = 7.27σ`), **`Time = 2^177.12`, `Data = 2^37.10`** (`78.9` bits below `2^256`); lower-data `HR_mid=3->6`: `Time = 2^229.51`, `Data = 2^26.47`.
     - `HR=7` (3.5 rounds): only `11` PNBs survive (`Time = 2^274.6 > 2^256`) due to BLAKE3's dual-lane key entanglement (`s[j]=w[j]^k[j]` and `s[j+8]=z[j]^k[j]`).
   - **Live end-to-end key recovery on `HR=5` `r1` 64-byte `0x8`:** across 5 random 256-bit keys with **177 unknown PNB bits fixed to 0**, **3/5 ranked `#1 / 16,384` and 5/5 ranked top-3 (`z = 8.56–21.45σ`)** purely from 65,536 public `(y,z)` pairs.
   - **Hardened `r2` 32-byte folded `0x4`/`0x8` (`N = 2^30`):** even on magic bit `v12[15]`, `HR=3` shows only `7.50σ` (`2.29e-4`) and **`HR=4, 5` are pure noise (`z <= 3.67`)** across all 5 regimes; pre-fold fiber size `|F(y)| >= 2^256` reduces backward PNB and splice-and-cut MITM reach to **identically 0 half-rounds** across all 14 domains of `r2`.

2. **First `drat-trim`-Certified Full-7-Round (`HR=14`) Single-Trail Bounds & `0xA WOTS_QUAD` Collision-Differential Bounds (`exp_v8_drat_out.txt`, `exp_v8b_boost_out.txt`):**
   - Exact `HR=3` optima (DRAT): `D_free(3, m=0) = 12` (`drat=ee222d96f79c`), `W_free(3, m=0) = 6` (`3e54f0dd3e77`), `W_free(3, mAny) = 7` (`d7d30be15862`).
   - `HR=4` & folded output bounds (DRAT): `D_free(4, m=0) >= 19` (`0cc25835207d`), `W_free(4, mAny) >= 15` (`3bc09063acb6`), `W_outFold(2, m=0) >= 12` (`606690736c86`), `W_outFold(2, mAny) >= 13` (`65357fa2b940`).
   - **Full-7-round (`HR=14`) super-additive theorems (Markov single-trail):**
     - Linear (all `b > 0` domains): `W_14 >= 3*15 + 13 = 58` (`cor^2 <= 2^-116`; `C_1`: `>= 59`, `cor^2 <= 2^-118`; `W_free(4, mAny)` first SAT only at `b = 36`).
     - Differential (`0x4`/`0x8`, `m = 0`): `D_14 >= 37 + 3*19 = 94` bits (`p_trail <= 2^-94`; `D_free(4, m=0)` first SAT only at `b = 44`).
   - `0xA WOTS_QUAD` (`v[c]=0` 512 free wire bits) collision differential (DRAT): `HR=2 >= 5` (`9c45aa6332c5`, SAT@6), `HR=3 >= 13` (`07f013fda74f`, SAT@32), `HR=4 >= 13` (`e510930d9253`).
   - Exact `r2` slide & RX: `0x4` slide `2^-424`, `0x8` slide `2^-426`, cross-domain `2^-396`; RX `62–68` bits across all 12 domains `0x1`–`0xC`.

3. **Whole-System `BLINCS-128` (`r2`) Mathematical Audit (`exp_v8_whole_system_out.txt`):**
   - **`WOTS-MT` vs. FIPS 205 `WOTS+` Grafting-Tree Fault Hardening (`N = 10,000`):** 1 fault (`r=2`) gives `WOTS-MT` median `2^-50.97` / mean `2^-47.29` / max `2^-40.11` vs `WOTS+` median `2^-27.92` / mean `2^-20.72` / max `2^-10.60` (**`+23.06` b median, `+26.57` b mean [`99M x`], `+29.51` b worst-case [`770M x`] harder**; extreme `(0x00..00, 0xFF..FF)`: `WOTS+ 2^-4.40` vs `WOTS-MT 2^-42.35`).
   - **Multi-user `U=10^15` constant-tweak `t*` key recovery:** `2^46.81` users reveal raw `z_{63,0}` -> `2^209.19` classical / `2^104.59` quantum with 256-bit `sk_seed` (proving 256-bit `sk_seed` mandatory; 128-bit `sk_seed` collapses to `81.19` b classical / `40.59` b quantum).
   - **`B3Keyed(K_msg, M)` multi-chunk `t=0` `PARENT`-node `eTCR` tight bound:** `2^{256-k}` classical / `2^{(256-k)/2}` quantum (`2^202` / `2^101` at max `2^64-1` B).
   - **Quantum multi-user FORS Grover (`MAXDEPTH=2^40`, 2-call varying `M*`):** `q_s=10^9` -> `Q=2^66.52`, `2^123.65` T-gates; `q_s=10^11` (`100x` overrun) -> `Q=2^34.78`, `2^60.16` T-gates (`5,500` parallel machines).
