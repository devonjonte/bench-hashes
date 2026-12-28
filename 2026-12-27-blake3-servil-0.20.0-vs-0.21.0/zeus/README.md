# `zeus` (Windows 11, AMD Ryzen 9 3900X): BLAKE3-Servil 0.20.0 vs 0.21.0 + fresh 0.21.0 (`--all`)

- **Host:** `zeus` — `AMD Ryzen 9 3900X 12-Core Processor` (`windows11-26100`, 24 CPUs, `x86_64-pc-windows-msvc`), mains power, `AMD Ryzen High Performance` power plan, post-cleanup (`zeus-audit-2026-12-28`).
- **Commits:**
  - Old side: `BLAKE3` `b11ce5e5f98016088c3c23edce871816207e6ec9` (`v0.20.0`), `bench-hashes` `b843681c6d55` (`e5d040f4` + cherry-pick `af9f5aaa` Windows relinking).
  - New side: `BLAKE3` `77d512d3331694007312f0e87c3eaecec7ee993d` (`v0.21.0`), `bench-hashes` `a1c33eabe7a4`.
- **Paired check (`kept/`, 3 completely quiet pairs — `0.06–0.08 CPUs` avg, 0 busy windows):**
  - 575 judged cells: **12 faster** (including `shared-os ContinuousKeyedMessages|64 B` `-85.4%` / `x0.146`, `ContinuousMessages`/`LentMessages 32..128 B` `-26%..-8%`, `OneMessage|3839 B` `-13.7%`), **1 slower** (`solo ContinuousBatches|1024`, `+25.0%` / `x1.250`).
- **Fresh `v0.21.0` full `--all` record (`v021-record/`):** all 14 contenders including Commonware (`blake3-commonware-{st,mt}`, `sha256-commonware`, `sha3-256-commonware`), `0.05 CPUs` average load (3 brief Windows background windows out of 1,197 at `699–702 s`, max `1.22 CPUs`).
- **Published map:** `https://devonjonte.github.io/bench-hashes/beside/0.20.0-0.21.0/`
