# BLINCS-128-0x5F 7-Host Benchmark Archive (2026-12-06)

- **Question:** Single-core KeyGen, Sign, Verify (64 B..16 MiB + 5 ms cold idle), and wire-size comparison of QA-verified `BLINCS-128-0x5F` (`BLINCS-BLAKE3-q1e10-128-hc8-f16a10-soa-t3-7-7-7-14`, `PID = 0x5F`, `6,480 B` sig / `6,512 B` wire) against 8 modern post-quantum signature baselines across all 7 fleet hosts.
- **Commits:**
  - `devonjonte/signet:exp/blincs-q10a` @ `47c9441156d764e82123427fde9300c7021ee90c` (`b3_tar=a5bde46baa88e88ab73ad8faf4e6ac18161df2dfe1467663a2bbe28e1264bf0d`)
  - `devonjonte/BLAKE3:exp/m6-hybrid-polish` @ `287de469e1ae27004d75c415f60a004b21a4253d` (`b3_tar=42ef38f840f7cefdddfa3a306dcb6572eab96741e4a64b7cfa48f9daabf33e76`, minimal `BLAKE3#635` + `#636`, net `-1,228 LOC` vs `next`, zero BLINCS-specific verify asm)
  - `devonjonte/bench-sigs:main` @ `6bfc07036e138daf2dbe51a431e681fcf8957633`
- **Command:** 4 rotated rounds × 8 batches × 120 ms + 12 idle batches (`--when-quiet`, `--layout-pad 0,64,128,192`, 448 rows per host for `signet`) across `apple-m6`, `apple-m4`, `x86-9700x`, `x86-epyc-9255`, `x86-icelake`, `x86-avx2`, and `arm-vm`.
- **Verdict / Published:** Live at https://devonjonte.github.io/bench-sigs/ and https://devonjonte.github.io/bench-sigs/bench-sigs-report.pdf.
