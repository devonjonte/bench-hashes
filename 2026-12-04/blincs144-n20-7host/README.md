# 2026-12-04: 7-Host BLINCS-144 (PID = 0x57, N = 20 SIMD Kernels) vs BLINCS-128 & Peers

- **Question:** What is the end-to-end single-core performance of Signet BLINCS-144 (`PID = 0x57`, `N = 20`, 144-bit) across all 7 measurement machines after landing all five `N = 20` SIMD kernels in `servil-software-factory/BLAKE3` PRs #618 (`19e85c2766c9e72f7c1b0a8a745ad658bf867cb1`) and #619 (`bc7fa8f8e7a9d8476821a68ad45804d1e05c76d1`)?
- **Commits:**
  - `servil-software-factory/BLAKE3` (`next`): `bc7fa8f8e7a9d8476821a68ad45804d1e05c76d1`
  - `devonjonte/signet` (`blincs144-pid57-n20`): `500b9a669ee92b106d01f473c8db25f98ca25667`
  - `devonjonte/signet` (`bench/blincs128-blake3-n20`): `916ac81001abb13d9b3664abb6dafe19625f83c6`
  - `devonjonte/bench-sigs` (`main`): `6d70288` (measurement binary `8b37585b6dc50136101862f0c60fd0e9d9f05f82`)
- **Command:** 4 alternating fresh-process layouts per host, `--when-quiet --batches 8 --batch-ms 120 --idle-batches 12 --layout-pad $((r * 64))`, for `signet` and `signet144` (merged with `2026-12-03-opt` peer baselines for `slh_dsa_sha2_128s`, `mldsa44`, `mldsa44_vg`, `faest_em_128s`).
- **Verdict:**
  - vs `blake3-servil-core 0.14.0` baseline (`e2c494f9865b`): KeyGen `-37.1%..-65.2%` faster (`1.59x..2.88x`), Sign 64 B `-45.0%..-74.1%` faster (`1.82x..3.86x`), Verify 64 B `-31.4%..-51.6%` faster (`1.46x..2.07x`).
  - vs BLINCS-128 (`PID = 0x56`, `w = 64`) on the same `bc7fa8f8` build: BLINCS-144 (`w = 32`) is faster on every operation across all 7 machines (`-23.2%..-27.4%` KeyGen, `-9.3%..-18.3%` Sign 64 B, `-15.3%..-24.8%` Verify 64 B) and ranks #1 fastest at 16 MiB Sign on all 6 bare-metal machines and #1 at 1 MiB Verify on all 7 machines.
- **Posted:** `https://devonjonte.github.io/bench-sigs/`, `servil-software-factory/BLAKE3#619`, `devonjonte/signet:blincs144-pid57-n20`.
