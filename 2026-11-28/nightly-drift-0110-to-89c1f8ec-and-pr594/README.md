# Pre-0.12.0 4-host bare-metal Linux cumulative drift (`0.11.0` -> `89c1f8ec` -> PR #594 `e7645eb3`)

## Question
1. Does `BLAKE3` `next` (`89c1f8ec2af5fcd2ad09bb338f8e2138304643b8`, 17 landings past `17ccf2c8f5bb`) carry any cumulative regression against `0.11.0` (`e1966b498bc769db3d51451a4ddc8188a19ed593`) across all four bare-metal x86-64 hosts?
2. Does [BLAKE3 PR #594](https://github.com/servil-software-factory/BLAKE3/pull/594) (`e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b`, over `45a23f074c045ba970b00cd1a96d568fee8f7138`) resolve the isolated `ManyMessages|1` slowdown and the 4-host `+1.2%..+1.5%` 64 B instruction growth cleanly?

## Commits
- `bench-hashes`: `3f119a507807078649d8700112994fce24666868` (`drift-0110-to-89c1f8ec`) and `523e5c96126cf9cc2767e50095bf9e2abbf27abf` (probes and PR #594 runs)
- `BLAKE3` `0.11.0`: `e1966b498bc769db3d51451a4ddc8188a19ed593`
- `BLAKE3` `next` (drift): `89c1f8ec2af5fcd2ad09bb338f8e2138304643b8`
- `BLAKE3` `next` (PR #594 base): `45a23f074c045ba970b00cd1a96d568fee8f7138`
- `BLAKE3` PR #594 head: `e7645eb3f985ac3a6a96471d8a403cf0fd5cad5b`

## Findings and verdict
1. **Cumulative drift `0.11.0 -> 89c1f8ec`:**
   - `x86-epyc-9255`, `x86-icelake`, `x86-avx2` passed `exit 0` with large `ManyLongMessages|16` speedups (`-59.9%`/`-59.5%` EPYC, `-14.6%`/`-13.5%` Ice Lake; `-55.1%`/`-54.8%` on 9700X).
   - `x86-9700x` flagged `blake3-servil-st|solo|ManyMessages|1` at **`+10.6%` slower** (64 pairs, cycles `+7.9%`, insns `+1.1%`), and `x86-epyc-9255` showed `+4.7%` geomean / `+12.0%` median slower on the same cell, alongside `+1.2%..+1.5%` instruction growth on `Continuous*64 B` across all four hosts.
   - Disassembly isolated two causes: `0097c93f5`'s `input[(blocks - 1) * BLOCK_LEN..].try_into().expect(...)` in `src/ffi_chunk_root.rs::chunk_root()` bloated `hash_serial_on` from `0x103` to `0x132` bytes, and `src/many.rs::hash_many_on()` routed `outputs.len() == 1` through out-of-line `hash_long_or_single`.
2. **PR #594 (`e7645eb3f985`) — resolved with net speedups across all four architectures:**
   - `x86-9700x` full `cells` (`45a23f07 -> e7645eb3`): **`exit 0`**, `ManyMessages|1` **`-14.6%` faster** (64p, insns `-5.8%`, cache misses `-14.7%`), all 9 moved cells negative (`-6.7%..-0.6%`). 32p probe vs `0.11.0`: `ManyMessages|1` **`-18.9%` faster**, `OneMessage|64 B` `-0.38%`, `Continuous*64 B` within `+0.21%` insns.
   - `x86-epyc-9255` 32p probe (`probe-epyc-outline-vs-many1`): **`exit 0`**, `ManyMessages|1` **`-16.9%` faster** vs `89c1` (`-11.3%` vs `0.11.0`), `OneMessage|64 B` `-3.8%` vs `89c1` (`-0.36%` vs `0.11.0`), `Continuous*64 B` `-1.05%..-1.23%` insns. (Full `45a23f07 -> e7645eb3` cleared all ST cells; 4p stage 1 only tripped EPYC's bimodal `BriefIdleOneMessage|{2,3} MiB` CCX mode at `0.071 ns/B`, matching `0.11.0` and `89c1`.)
   - `x86-icelake` full cumulative (`0.11.0 -> e7645eb3`): **`exit 0`**, `ManyLongMessages|16` **`-14.5%` faster**, `BriefIdleManyMessages|1` **`-5.4%` faster** (64p, insns `-4.9%`), `ManyMessages|1` **`-5.2%` faster** (64p, insns `-4.9%`).
   - `x86-avx2` full cumulative (`0.11.0 -> e7645eb3`): **`exit 0`**, `ManyMessages|1` **`-7.1%` faster** (64p, cycles `-3.9%`, insns `-4.6%`, cache misses `-10.4%`).

## Where posted
- `servil-software-factory/bench-hashes#241`
- `servil-software-factory/BLAKE3#594`
