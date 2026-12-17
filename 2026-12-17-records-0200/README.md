# Records of BLAKE3-Servil 0.20.0 and b3sum 0.17.0, December 17, 2026

**Question.** What do the published maps and overview show for the current
release? Until today they held BLAKE3-Servil 0.12.0 and earlier for the
machines still measured.

**Commits.** BLAKE3-Servil `b11ce5e5f98016088c3c23edce871816207e6ec9` (the
0.20.0 tag commit), b3sum `d97d55c38cb2381fb5345dcad4eab75b28d8f279` (the
0.17.0 tag commit), bench-hashes `db59aef1001584d75bd53eddffcc211f3c6b6ff7`.

**Commands.** As the 0.11.0 records were taken
(`release-0110-b9aefc11/run.sh`): a library run (`--all`), a b3sum run, a
crowd run.

- `x86/<host>/library-and-one-layout-b3sum/`: `scripts/run-x86-refresh.sh`
  through `bench-submit`. Its library files are the published ones. Its
  b3sum files timed one link layout a build and are kept here only: the
  published procedure times four.
- `x86/<host>/b3sum-four-layouts-and-crowd/`:
  `scripts/run-x86-b3sum-crowd.sh` (`LAYOUTS=4`, then `crowd`). Published.
- `mac/`: the mac-runner jobs and their result folders. Published: the
  `benchmark` and `crowd` jobs of both Macs and the M4's `b3sum` job. The
  M6's first `b3sum` job stopped in `tools/b3sum-contenders.py` before
  timing (bench-hashes #332); its rerun measured with bench-hashes
  `0121d429`, a commit that did not land, and is kept here only. With
  the fix on `next` (`a31f4fd6`), job
  `20261217T190932Z-devon-b3sum-0170-m6-landed` ran against that commit:
  published.
- `scripts/assemble.sh` built each published folder from its three runs.

**Verdict.** All runs read quiet. Six machines have 0.20.0 records: the AMD
EPYC 9255, Ryzen 7 9700X and EPYC 7443, the Intel Xeon Gold 6330, the
Apple M6 and the Apple M4.

**Posted.** https://github.com/servil-software-factory/bench-hashes/pull/333 (landed, `0613203d`); the M6's b3sum record in the pull request that follows it.
