# 7-Host Optimized BLINCS-128-0x58 & BLINCS-144-0x59 vs Latest Bonsai PR #14/#15 & PQ Signature Schemes (2026-12-04)

## Question
How do optimized `BLINCS-128-0x58` and `BLINCS-144-0x59` (Signet-side compact reachable-band DP + zero-copy ping-pong + pure-Rust `blake3-servil-core` 1-block & L1I-safe small-batch dispatch) compare across 7 machines (Apple M6, Apple M4, Ryzen 7 9700X, EPYC 9255, Xeon Gold 6330, 2× EPYC 7443, AmpereOne VM) and ARM Cortex-M4F/M55 against latest optimized **Bonsai** (`valargroup/bonsai` PR #14/#15 `db950b5293`, Regular & Custody), `SLH-DSA-128s`, `SLH-DSA-128f`, `FN-DSA-512`, `ML-DSA-44` (`mldsa-native` & `pyca/verified-garbage`), and `FAEST-EM-128s`?

## Exact Commits & BLAKE3 Source Archive Hashes (`git archive --format=tar <commit> | b3sum`)
See `PROVENANCE.json`, `BLAKE3SUMS`, and `SHA256SUMS` in this folder.
- `bench-sigs`: `devonjonte/bench-sigs` @ `b7316736e101e0efb255eade8114105a27132dda`
- `BLINCS-128-0x58`: `devonjonte/signet` (`blincs-pid58`) @ `982d657311fdea47a0cd66d46df1190901cbbe8d` (`b3_tar = 4b8c13e9175b3114e8dbd0f1a43a4d87213578567daf88ccce1da95632c44181`)
- `BLINCS-144-0x59`: `devonjonte/signet` (`blincs144-pid59`) @ `892618b9369cee3013bb19c0b5e6520e2fc5acfe` (`b3_tar = 2b8da66570f6778f22565d886f15df636380522e5b326459e7f331c4cb0df4de`)
- `blake3-servil-core`: `devonjonte/BLAKE3` (`opt/hc16-verify-dispatch-and-1block`) @ `5fd97bca50d1de53824ae62e1ea7034d5b43d44a` (`b3_tar = 8bf3ce3dfe6e017fc522ef7c1fe8a1ed9b4f18df69f0876054f1b8e2ab9451c6`; patched as `0.15.0` at `0ec8ca177f7718c2e1dc22e3719433fec313aa8c`)
- `Bonsai` (Regular & Custody): `valargroup/bonsai` (`PR #14/#15`) @ `db950b52933c726dc52ad6c4ae324eba922e8c7d` (`b3_tar = 94b4d0075f7757a353bd46c43ce3d9aead3b65dbb76b1b3ab55fc3ba9facc52a`)

## Verdict
- Pure-Rust `blake3-servil-core` dispatch + 1-block scalar fast path improves `BLINCS-128-0x58` / `BLINCS-144-0x59` Verify 64 B by `-7.0%..-8.4%` on Zen 5 (`9700X`: `12.85 / 14.44 µs`, `EPYC 9255`: `16.01 / 18.18 µs`) and `-0.4%..-0.5%` on Ice Lake with zero regressions on Zen 3 or ARM64.
- Bonsai PR #14/#15 speeds up Bonsai by `-20.6%..-24.5%` on Zen 5 and `-3.9%..-11.8%` on Apple Silicon; `BLINCS-128-0x58` remains `2.3x-6.3x` faster than Bonsai Regular on Sign 64 B, `1.5x-4.9x` faster on Verify 64 B, `1.6x-13.4x` faster on Verify 1 MiB, and `1,100 B` smaller on the wire (`6,752 B` vs `7,852 B`).

## Posted
- Interactive map: https://devonjonte.github.io/bench-sigs/
- Printable PDF report: https://devonjonte.github.io/bench-sigs/bench-sigs-report.pdf
- Issue discussion: https://github.com/servil-software-factory/signet/issues/7
