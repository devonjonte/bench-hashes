# BLINCS-160-0x5A (`PID = 0x5A`) 5-Host Linux Baseline (`blake3-servil-core = "=0.15.0"`)

- **Question:** Establish real single-core hardware baselines (wall time, core cycles, instructions, IPC, MHz) for the new `BLINCS-160-0x5A` (`BLINCS-BLAKE3-q40-192-hc16-7-7-7-7-14`, `13,232 B` signature, `48 B` VK, `1,918` exact Verify compressions) implementation in Signet against crates.io `blake3-servil-core = "=0.15.0"`.
- **Commits:**
  - `devonjonte/signet` (`blincs160-pid5a`): measured at `a27215d4382c79b2d0ac560f710d1f439f399b95` (identical runtime code in PR #10 head `30f8fe4c1d2e129d28a073e5efa41ea4e374b51c`)
  - `blake3-servil-core`: crates.io `0.15.0+17c33b53947bc29db51a058ec5f9ff304021626b`
  - Normative spec: `servil-software-factory/blincs-paper@da138238f16a3cb86f36064a1f14cbfc25ff57d0` (`BLINCS160_SPEC.tex`)
- **Command:** 3 independent fresh-process runs of `cargo build --release --manifest-path bench/Cargo.toml && ./bench/target/release/signet-bench` per quiet host via `bin/bench-submit`.
- **Verdict (medians of 3 runs):**
  - `x86-9700x` (Zen 5 AVX-512, bare metal): KeyGen `124.29 ms`, Sign 64 B `8.46 ms`, Verify 64 B `27.2 us` (`148.8k cyc`), Verify 1 MiB `87.8 us` (`11.9 GB/s`), Sign 16 MiB `11.44 ms`
  - `x86-epyc-9255` (Zen 5 AVX-512, bare metal): KeyGen `155.76 ms`, Sign 64 B `10.66 ms`, Verify 64 B `34.3 us` (`148.5k cyc`), Verify 1 MiB `109.1 us`, Sign 16 MiB `14.28 ms`
  - `x86-icelake` (Ice Lake AVX-512, bare metal): KeyGen `412.81 ms`, Sign 64 B `24.05 ms`, Verify 64 B `74.5 us` (`148.6k cyc`), Verify 1 MiB `334.7 us`, Sign 16 MiB `36.87 ms`
  - `x86-avx2` (Zen 3 AVX2, bare metal): KeyGen `299.29 ms`, Sign 64 B `16.52 ms`, Verify 64 B `49.6 us` (`192.1k cyc`), Verify 1 MiB `260.9 us`, Sign 16 MiB `26.74 ms`
  - `arm-vm` (AmpereOne VM, no cycles): KeyGen `747.99 ms`, Sign 64 B `37.90 ms`, Verify 64 B `107.4 us`, Verify 1 MiB `796.5 us`, Sign 16 MiB `75.43 ms`
  - Key finding: `PRF_PAIR` `16->48 B` XOF is scalar and `CHAIN_STEP` `40->24 B` loops in Rust on `0.15.0`; adding native `N = 24` fused SIMD kernels in `blake3-servil-core` targets ~`3x-4x` faster KeyGen and Sign.
- **Posted:** `servil-software-factory/signet#10` (`BENCHMARKS.md` and PR #10 description).
