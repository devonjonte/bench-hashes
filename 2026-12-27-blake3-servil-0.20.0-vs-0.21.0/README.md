# BLAKE3-Servil 0.20.0 vs 0.21.0 — 6-Machine Paired Layout Comparison

- **Question:** Full `bench-hashes` graph comparison of `BLAKE3-Servil 0.20.0` (`b11ce5e5f98016088c3c23edce871816207e6ec9`) against `BLAKE3-Servil 0.21.0` (`77d512d3331694007312f0e87c3eaecec7ee993d`) across all 6 dedicated native timing machines, plotted together on interactive `beside` maps and overview page.
- **Commits:**
  - Old library: `b11ce5e5f98016088c3c23edce871816207e6ec9` (`v0.20.0+blake3-fe0acd928abee9e8997d74321e5a7ed944fb6a87e2ded43b677803d089d38ac1`)
  - New library: `77d512d3331694007312f0e87c3eaecec7ee993d` (`v0.21.0+b3-dg304fyxd2cy674sqs220z42ga22cmmm6j7gcz2tp0hqtzrppdp1`; Apple M4 uses `c35cea76659254c1a44a978ba2ccab8e6daec154` from Dec 26 quiet run while `77d512d3` finishes)
  - Old bench (`--old-bench`): `e5d040f430e47416ae8bb25924860956daa6c86f`
  - New bench: `af9f5aaa329ee8bb15a503ccb1e0061fa8d206f0` (`beside` rendering with PR #349 `4dcc90f0`)
- **Command:** `bench-hashes check --fork BLAKE3 --against b11ce5e5... --old-bench e5d040f4... --cells all --when-quiet --keep kept` (4 alternating fresh link layouts per side on quiet dedicated native hardware, mains power).
- **Published live interactive maps:** https://devonjonte.github.io/bench-hashes/beside/0.20.0-0.21.0/
- **Verdicts (4-pair alternating layouts):**
  - `x86-epyc-9255`: 115 cells faster, 6 cells slower (`100 B` `+14.9%..+15.9%`, `shared-two-caches|LentMessages|4 MiB` `+6.8%`).
  - `x86-9700x`: 104 cells faster, 10 cells slower (`128 B` `+38.5%`, `100 B` `+15.1%..+16.1%`, `32 B` BriefIdle/Idle MT `+6.3%..+9.1%`, `4 KiB` MT `+8.3%`, `64 B` LentIncremental MT `+5.2%`).
  - `x86-avx2`: 34 cells faster, 3 cells slower (`32 B` BriefIdle MT `+11.5%`, `256 KiB`/`1 MiB` ContinuousMessages shared-one-cache MT `+5.3%..+5.7%`).
  - `x86-icelake`: 9 cells faster (`ContinuousKeyedMessages|64 B` `-90.8%..-92.7%`, `4 KiB` `-61.0%..-64.0%`, `32 B` `-8.7%`), 5 cells slower (`100 B` Idle MT `+23.3%`, `mixed files (partial tails)` MT `+7.5%`, `128 B`/`100 B` BriefIdle `+5.4%..+5.7%`, `IdleManyMessages|32` MT `+5.4%`).
  - `mac-m6-timing`: 11 cells faster (`ContinuousKeyedMessages|64 B` `-93.4%`, `ManyMessages|3/4/6/8` `-47%..-70%`), 2 cells slower (`BriefIdleManyMessages|8` `+24.8%..+25.6%`).
  - `mac-m4-timing`: 21 cells faster (`ManyMessages|3/4/6/8` `-52%..-67%`, `ContinuousKeyedMessages|64 B` `-92.9%`, pipeline lifecycle `-41.5%`), 3 cells slower (`BriefIdleManyMessages|8/12` `+20.6%..+37.7%`).
