# Benchmark & SUPERCOP Integration + Hygiene Plan (Approved by Zooko, Dec 17, 2026)

## Standing Directives
1. **Aeneas pause + delete-on-break (Zooko, Dec 17):**
   - Stop expanding Aeneas + probe-shim proofs (unpushed `blake3-fv-arm-pairs` removed).
   - Keep landed proofs green as-is; **next time an Aeneas-based proof breaks due to a code change, delete the broken proof instead of repairing it.**
   - Binary-verification architecture posted in **[BLAKE3 #748](https://github.com/servil-software-factory/BLAKE3/issues/748)** and assigned to `@jasonhadler25` (cross-linked on [BLAKE3 #733](https://github.com/servil-software-factory/BLAKE3/issues/733#issuecomment-7810873398)).
2. **No releases.** Keep BLINCS, SLINCSf, defensive board, and private SHA1DC audit held.
3. **Zooko approved all 3 cleanup items below (`"Yes!"`) — execute cleanly with full SSF QA.**

## Live Repo State (checked Dec 17, 2026)
- **`servil-software-factory/BLAKE3`:** `origin/next` = `75af60bb0de5` (`docs: remove unchecked volatile counts/0.16.0 SVG and cite Crash-Only Software paper`, right on top of our landed `#745` `6f548917`).
  - Open PR: **[BLAKE3 #747](https://github.com/servil-software-factory/BLAKE3/pull/747)** (`/home/agent/blake3-fv-local-ux`, `candidate/fv-local-run-ux` @ `c357dee3`, assigned `jasonhadler25`, `ensure_aeneas` `git-bolt` error message + README note; needs rebase onto `75af60bb` once Jason reviews, or let Jason say if he wants it).
- **`servil-software-factory/bench-hashes`:**
  - `origin/next` = `db59aef1` (GitHub Pages serves `next`! `Cargo.toml` already pins `BLAKE3` `3094a39af681f1f2de1f02090132260d87761eea` = `0.20.0`, while `benchmark-results/` on `next` still holds stale `0.12.0` runs from `2026-11-29`!).
  - `origin/main` = `d4c88a44` (`0.24.0`, Nov 20, stale `0.9.0+dev` runs from `2026-11-16`).
  - Open PR: **[bench-hashes #331](https://github.com/servil-software-factory/bench-hashes/pull/331)** (`@johnservil`, `benchmark-results/latest/<cpu>/` aliases) — already reviewed & approved by us (`6393835151`); check if merged before touching `BLAKE3/README.md` URLs or `bench-hashes/src/overview.rs`!
- **`servil-software-factory/bench-sigs`:** `origin/main` = `1eeb276c` (`2026-12-16-uov`, fail-closed `sync_perf_views.py --check` in CI, live `metrics.json` consumed by `blincs-paper`).
- **`servil-software-factory/.github`:** `origin/main` (recent PR #50 by `@johnservil`).
- **`servil-software-factory/servil-software-factory.github.io`:** `origin/main` (recent PR #2 by `@johnservil`).
- **Running jobs:** ZERO local or fleet jobs running right now!

## Verified Primary-Source Facts
- **Verified SHA-256 of `supercop-20261018.tar.xz`** (from `x86-epyc-9255:~/supercop-20261018.tar.xz`):
  `9a44c3e619632d140cbad436f5cebbea5f2b8d6efe752946c3e367c4c2ac8288`
- **Why `supercop_export.py --verify` exited 3 on this local i7 sandbox:** `prctl(PR_SET_SECCOMP, SECCOMP_MODE_STRICT)` returned `EPERM` inside the container sandbox (`return 3` at `tools/supercop_export.py:1692,1793`). On bare-metal Linux (`x86-epyc-9255`, `arm-vm`) and GitHub `ubuntu-24.04` / `ubuntu-24.04-arm` runners, `SECCOMP_MODE_STRICT` succeeds (16/16 pass).
- **`BLAKE3/.github/workflows/ci.yml`** uses `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` (already pinned in `.bolt/pins.lock`) and runs `ubuntu-24.04`, `ubuntu-24.04-arm`, and `macos-15`.
- **`BLAKE3/tools/runner/runner.py:153`:** `BENCH_SIGS_URL = "https://github.com/devonjonte/bench-sigs.git"`, `BENCH_SIGS_REPOS = {BENCH_SIGS_URL, BENCH_SIGS_URL.removesuffix(".git")}`. Update default to `https://github.com/servil-software-factory/bench-sigs.git` (optionally also keep `devonjonte/bench-sigs` in `BENCH_SIGS_REPOS` or update `test_bench_sigs_job.py` cleanly so both work or canonical org repo is used; check `runner.bench_sigs` uses `job.get("repo", BENCH_SIGS_URL)`!).

## Approved 3-Part Execution Plan

### Track 1 — `BLAKE3` CI & Benchmark/SUPERCOP Hygiene PR (one commit on `next` `75af60bb`)
1. **`.github/workflows/ci.yml`:** Add a fast **`SUPERCOP C99+ASM export hygiene`** job on `ubuntu-24.04`, `ubuntu-24.04-arm`, and `macos-15` (reuse pinned `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` and check `git bolt verify`!) running:
   - `python3 -W default -m unittest -v tools/test_supercop_export.py`
   - `python3 tools/supercop_export.py --verify` (with `--cc clang` on macOS, default `gcc` on Linux)
   - Tarball freshness check: assert `supercop/blake3-servil-supercop-*.tar.gz` matches `tools/supercop_export.py` output for its pinned commit (or `git diff --quiet <rev> -- c/` so `c/*.S` can never drift silently from the committed tarball!).
2. **`supercop/check.sh`:** Pin `SUPERCOP_SHA256=9a44c3e619632d140cbad436f5cebbea5f2b8d6efe752946c3e367c4c2ac8288` for `20261018` (download to file, verify SHA-256 via `sha256sum`/`shasum -a 256` BEFORE `tar -xJ`; refuse unpinned versions unless `SUPERCOP_SHA256` env var is supplied).
3. **`README.md`:**
   - Add a short **"Independent eBACS / SUPERCOP comparison"** paragraph linking [`supercop/README.md`](supercop/README.md).
   - If [bench-hashes #331](https://github.com/servil-software-factory/bench-hashes/pull/331) has merged onto `bench-hashes` `next`, switch `README.md:20–25` to `benchmark-results/latest/<cpu>/bench-hashes.map.html`; otherwise open that 6-line follow-up right after `#331` lands so zero links break.
4. **`tools/runner/runner.py` + `tools/runner/test_bench_sigs_job.py`:** Switch `BENCH_SIGS_URL` default to `https://github.com/servil-software-factory/bench-sigs.git` (allow `servil-software-factory/bench-sigs` + `devonjonte/bench-sigs` in `BENCH_SIGS_REPOS` so existing fork test jobs don't break, and pass `job.get("repo", BENCH_SIGS_URL)` to `run.sync`!).
5. Gate cleanly with `tools/land.py` (touches no `src/` files → 6 gates: CI, `check-builds`, `cargo-causal`, `arm-vm`, `mac-m6-build`, `long proofs` unchanged — plus verify `tools/supercop_export.py --verify` on `x86-epyc-9255` & `arm-vm`!). Open PR assigned to `jasonhadler25` (or `johnservil`).

### Track 2 — SSF Manual (`.github`) + Org Pages Index (`servil-software-factory.github.io`)
1. **PR on `servil-software-factory/.github` (`manual/01-philosophy.md`):**
   - Add a crisp paragraph in the benchmarking/efficiency section distinguishing:
     - **Internal realistic-workload benchmarks** (`bench-hashes`, `bench-sigs`) — quiet dedicated native fleet hardware, alternating fresh link layouts, A/B regression gating (`cells`), published interactive maps (`latest/<cpu>/`, live `metrics.json`).
     - **External standard-harness interoperability (`SUPERCOP / eBACS`)** — pure C99 + proved-assembly export hygiene verified in CI (`--verify`, `SECCOMP_MODE_STRICT`, zero IFUNC/constructors/namespace collisions), full native `./do-part` run on quiet fleet hardware at release time (never noisy CI VMs), and submission to upstream eBACS (`bench.cr.yp.to`).
   - Also update `signet` → `blincs` in `manual/01-philosophy.md:79`.
   - Stamp with `git-bolt`, run `python3 -m unittest discover -s tools` in `.github`, open PR assigned to `johnservil`.
2. **PR on `servil-software-factory/servil-software-factory.github.io` (`tools/build_index.py`):**
   - Add `bench-sigs` (`"Post-Quantum Signature Benchmarks"`, kind `"Benchmarks"`, extra `"Download PDF"` → `"/bench-sigs/bench-sigs-report.pdf"`) and `blincs-paper` (`"BLINCS Specification & Proofs"`, kind `"Paper & Portal"`) to `CURATED`.
   - Test `python3 tools/build_index.py`, stamp with `git-bolt`, open PR assigned to `johnservil`.

### Track 3 — `bench-hashes` Freshness & Duplicate-Column Cleanup (`servil-software-factory/bench-hashes`)
1. Check whether [bench-hashes #331](https://github.com/servil-software-factory/bench-hashes/pull/331) has merged (check target branch of `#331`: `next` vs `main`!).
2. **Kick off fresh native `bench-hashes` runs on our quiet fleet** (against `bench-hashes` `next` `db59aef1`, which already pins `BLAKE3-Servil 0.20.0` `3094a39a`!):
   - `x86-epyc-9255`, `x86-icelake`, `x86-avx2` via `/home/agent/bin/bench-submit` (check exact job format!)
   - `mac-m6-timing` via `/home/agent/mac-runner` (`"type": "benchmark"` + `"type": "b3sum"` — check existing job JSONs in `/home/agent/mac-runner/jobs/` first!)
3. **Deduplicate multi-kernel columns on `index.html` (`src/overview.rs`):**
   - Read `bench-hashes/src/overview.rs` (`results_dirs`, `rows`, `html`) carefully — when multiple `benchmark-results/<cpu>.<os_kernel>/` directories exist for the same `<cpu>` prefix (e.g. `linux70038generic`, `linux70042generic`, `linux70043generic`), select the **newest** run per `<cpu>` (same validated `# timestamp:` + dir-name tie-breaker logic as `#331`'s `latest_files()`!) for the `index.html` overview table (keeping historical directories intact on disk as archived maps, or check whether `overview.rs` has tests expecting all dirs — check `src/overview.rs` tests first!).
   - Commit the refreshed `0.20.0` `benchmark-results/` + regenerated `index.html` + `latest/` aliases cleanly on `bench-hashes` `next`, verify `cargo nextest run --release`, open PR assigned to `johnservil`!

---

# Progress, December 17 (after the second compaction) — read this part first

## Track 1 · BLAKE3 #749 (https://github.com/servil-software-factory/BLAKE3/pull/749)
- Branch `candidate/bench-supercop-hygiene`, worktree `/home/agent/blake3-bench-supercop`, one commit `03a6b84b3686f071c1624def48d835144cc8b0c2` on next `75af60bb`.
- John reviewed v1 (`13e4847d`): GCC `-Werror=array-bounds` in exported `hash.c`, and `check.sh` relative TARBALL. Both fixed in `03a6b84b`.
- Gates recorded on `03a6b84b`: check-builds, causal (run on x86-workhorse: the local sandbox refuses SECCOMP_MODE_STRICT, so `land.py gate` fails causal HERE with exit status 3; that is the sandbox), tests aarch64, tests arm64. CI was 25/27, the Lean API proofs job still running. No `src/` change, so no cells/review gate; `long proofs` is not required (land.py did not list it).
- NEXT: when `python3 tools/land.py status 03a6b84b…` shows CI green, comment to John (he said he lands it), assign `johnservil`. PR is currently assigned to me.

## Track 2 · both open, need John
- `.github` #51 https://github.com/servil-software-factory/.github/pull/51 (fork branch `devonjonte:manual/benchmark-layers-supercop`, clone `/home/agent/ssf-dot-github`).
- Pages #3 https://github.com/servil-software-factory/servil-software-factory.github.io/pull/3 (clone `/home/agent/ssf-pages`).
- My token is pull-only on both: the assignee PATCH returned 200 and assigned nobody (read back: `[]`). Tell Zooko; the bodies name @johnservil.

## Track 3 · bench-hashes
- #331 LANDED by John: next = `26e5172660dfd30fc27e2bbc86f551c8bd7b84b3`. I reviewed its second commit after the fact (comment 7814388517): stays; one finding (three hyphens in the SVG comment), fixed in my commit `554760c0`.
- #332 https://github.com/servil-software-factory/bench-hashes/pull/332 `0121d429f2298bba95fb98ceae8eb3ca4179e325` (on OLD next db59aef1; worktree `/home/agent/bench-hashes-contenders`): b3sum-contenders needs no registry source for one layout. Assigned johnservil. THE M6 b3sum RECORD NAMES THIS COMMIT as its bench commit, so it must land as is (rebase changes the hash: if it must be rebased, rerun the M6 b3sum job, 5 minutes).
- Records PR (not yet opened): worktree `/home/agent/bench-hashes-refresh`, branch `candidate/devon-refresh-0200` on `26e51726`. Commit 1 `554760c0` (chart fix). Uncommitted: `src/overview.rs` (`machine_key`, `machine_dirs`: one row a machine; test `a_machine_has_one_row_and_it_is_the_record_its_latest_map_opens`), `FROZEN.md` entry, and the assembled records.
- Records: BLAKE3-Servil 0.20.0 (tag commit `b11ce5e5`), bench-hashes `db59aef1`, b3sum 0.17.0 (`d97d55c3`).
  - Procedure (from `inbox/x86-epyc-9255/release-0110-b9aefc11/run.sh`): library `--all`; b3sum with `LAYOUTS=4`; `crowd`. My first x86 b3sum runs used one layout: DO NOT publish `refresh-0200-v2`'s b3sum files; its library files are right.
  - x86 library: `inbox/<host>/refresh-0200-v2-20261217T162609Z/`; x86 b3sum+crowd: `inbox/<host>/refresh-0200-b3sum-l4-20261217T170655Z/`. Delivered: epyc-9255, 9700x (both). Pending at the time of writing: x86-avx2 l4, x86-icelake l4 (icelake v2 library delivered 17:11).
  - Mac jobs (all `ok`, mains power): library `20261217T162417Z-devon-benchmark-0200-{m6,m4}`, b3sum `20261217T170525Z-devon-b3sum-0170-m6-rerun` and `20261217T162417Z-devon-b3sum-0170-m4`, crowd `20261217T170732Z-devon-crowd-0200-{m6,m4}`.
  - `assemble.sh DEST LIB B3SUM CROWD` (this folder) builds a machine's folder: copies, `<runner-home>`, `bench-hashes map`, both digest lists. Needs `target/debug/bench-hashes` in the worktree (`cargo build --locked`, 25 s). A local redraw of a host-drawn map is byte-identical (checked on the 9700X).
  - Assembled so far: EPYC 9255 (`…linux70043generic`), Ryzen 9700X (`…linux70043generic`), Apple M6, Apple M4 (READMEs rewritten to run IDs, sums redone).
  - TO DO: assemble `AMDEPYC744324CoreProcessor.linux70042generic` (x86-avx2) and `IntelRXeonRGold6330CPU200GHz.linux70043generic` (x86-icelake) when their l4 runs arrive; then `./target/debug/bench-hashes overview index.html benchmark-results` (redraws index.html and `latest/`); `cargo test --locked` (whole suite, under run-bounded.py); commit (records + overview + FROZEN), `git-bolt check`, push, PR to `next` assigned johnservil; archive the raw runs on the `data` branch of devonjonte/bench-hashes with a README (question, commits, commands, where posted); then switch `BLAKE3/README.md` map links to `latest/<cpu>/` (follow-up PR) and re-sync its chart.
  - The i7-12700K gets no new record (no benchmarking on this machine): its row stays an earlier benchmark.

## Other events
- Jason closed blincs #40, #44–#49 unmerged (formal-verification extension called off; BLAKE3 #748). Read from the API: all closed, not merged. Jason's reply on #748 asks my view on two things: Isla traces as the Arm64 semantics outright, and what plays that role on x86-64. NOT YET ANSWERED.
- BLAKE3 #747 still open, needs a rebase onto `75af60bb` and Jason's review.

---

# State at 17:55 UTC, December 17 — newest; supersedes the section above where they differ

- BLAKE3 #749 LANDED (`next` = `03a6b84b`). BLAKE3 #748 closed (not planned): formal verification is stopped entirely.
- BLAKE3 #750 (`candidate/readme-latest-maps`, `1970cb2a`, worktree `/home/agent/blake3-bench-supercop`): README links through `latest/<cpu>/`; Markdown only; I land it (`python3 tools/land.py land 1970cb2a…`) once its PR checks are green, then delete the branch and the worktree.
- bench-hashes #332 rebased: `236d12fd3d674bff0e0a5f27c3791fe0331f26fc` on next `26e51726`. After it lands: queue the M6 `b3sum` job with `bench_commit` = the commit ON NEXT (job JSON as `mac-runner/jobs/20261217T170525Z-devon-b3sum-0170-m6-rerun.json`), then `assemble.sh` the M6 folder with that run, README row, redraw `index.html`/`latest/`, small PR.
- bench-hashes #333 (`candidate/devon-refresh-0200`, `32991c58372fa2f7ebc13e130679d28fa9274581`, three commits on `26e51726`): chart hyphen fix `bba2c80c`, overview one row a machine `3e22ecd3`, records. M6 keeps its November b3sum run in this PR. `cargo nextest run --locked`: 248 passed (plain `cargo test` fails here by design: the repo requires nextest).
- Raw runs archived: `devonjonte/bench-hashes` `data` branch, `2026-12-17-records-0200/`, commit `6f365ba7`.
- `.github` #51 and Pages #3 open, unassigned (pull-only token).
- BLAKE3 #747 not yet rebased.
- Worktrees to remove when their PRs land: `/home/agent/bench-hashes-contenders`, `/home/agent/bench-hashes-refresh` (has a 147 MB debug build), `/home/agent/blake3-bench-supercop`, `/home/agent/ssf-dot-github`, `/home/agent/ssf-pages`, `/home/agent/blake3-fv-local-ux` (#747).
- 18:10 UTC: BLAKE3 #750 LANDED by me (`next` = `1970cb2a638fb4d0ea39741aca29e4306a4fd73c`), its branch and worktree removed. BLAKE3 #747 closed unlanded (branch kept). Open and waiting on John: .github #51, Pages #3, bench-hashes #332, bench-hashes #333. Nothing is running on this machine, the fleet, or the Macs.
- 18:40 UTC: John held #333 on "Zooko approved it" in FROZEN.md (Zooko did not recognise it). Removed; #333 is now `bba2c80c`, `ed37f7e0`, `0613203dcfe461fea449975639924d6865bece57`; reply 7816078227; assigned johnservil. John's review otherwise approves the code and records; CI was 19/19 on the previous head.
- 18:40 UTC: ZOOKO ASKED (in session): move the i7-12700K's 0.10.0 record to an "archive" where a sleuth can still find it, and stop showing it as comparable or side by side with current benchmarks. PLAN (my decision, at his request; follow-up PR stacked on #333, NOT added to #333): the overview's grid and door hold only machines whose newest record is of the newest measured BLAKE3-Servil release; every other results folder (an earlier release's record, a record this bench-hashes cannot read, a machine's earlier-kernel folders) goes in one plain "Earlier records" list under them: machine, date, release, link to its own map; no bars, not selectable into the grid. No folder moves, so no URL breaks. Consequences to tell: the Windows Ryzen 9 3900X record reads `0.19.0+dev` and would move to the list until John reruns it; the EPYC 9275F (machine released) and the i7 stay there for good.
- 19:20 UTC: "Earlier records" built on branch `candidate/devon-earlier-records` (worktree `/home/agent/bench-hashes-refresh`, on #333's head `0613203d`; UNCOMMITTED at the time of writing): `compared()` splits rows (newest release, readable, machine's newest folder) from earlier ones; `earlier_records()`/`earlier_line()` draw the list; `records()` takes the earlier rows too; `shown()` simplified; `rows()` returns every folder with `stale` set on superseded ones; `refresh()` calls `rows()`; stale branches removed from the grid; CSS in `src/overview.html`; FROZEN entry; `index.html` redrawn: 6 machines compared, 16 earlier records. Overview tests pass (29); the full nextest was running. NEXT: read `logs/nextest-earlier.stderr.txt` Summary, commit, `git-bolt check`, push, PR to `next` (stacked on #333) assigned johnservil, quoting Zooko's question; tell John the Windows 3900X record (`0.19.0+dev`) is listed as earlier until retaken against the 0.20.0 tag, and that the pin (`3094a39a`, reads 0.19.0+dev) should move to the 0.20.0 tag commit `b11ce5e5` so a user's own run lands in the grid.
- 19:45 UTC: bench-hashes #334 OPEN (https://github.com/servil-software-factory/bench-hashes/pull/334): `candidate/devon-earlier-records` `efab22a4616b21ad259727ba0085442cc38afcdb`, one commit on #333's `0613203d`; 248 nextest passed; rendered and read (`bench-hashes-validation/earliershot.mjs`). Assigned johnservil. If #333 or #332 lands first and next moves, rebase this branch (`git rebase origin/next`), redraw `index.html` (`cargo build --locked && ./target/debug/bench-hashes overview index.html benchmark-results`), rerun `cargo nextest run --locked overview`, force-push. Nothing is running anywhere.
- 19:25 UTC: bench-hashes #333 LANDED by me (`0613203d`), #332 LANDED by me (`a31f4fd6491fb2d41eea7bf0fdeb7a535f00ebcf`; next = that). #334 fixed for John's `+dev` finding and renamed "other records": head `944d9b50ce5e01533b5c71b5991a9cd9e65624c8`, one commit on next; reply 7817838508; assigned johnservil.
- M6 b3sum job on the landed commit RUNNING: `mac-runner` job `20261217T190932Z-devon-b3sum-0170-m6-landed` (claimed 19:09:48). When its `verdict.json` says ok: branch from next (or from #334's head if it has not landed: both redraw index.html), `sh …/assemble.sh benchmark-results/AppleM6.darwin27 <M6 library run dir> <this run's dir> <M6 crowd run dir>` (library `20261217T162417Z-devon-benchmark-0200-m6.*`, crowd `20261217T170732Z-devon-crowd-0200-m6.*`, all under `/home/agent/mac-runner/results/…/benchmark-results/AppleM6.darwin27`), README row for b3sum back to this job and drop the "follows #332" sentence, sums, `overview index.html benchmark-results`, tests, PR to John; add the run to the data branch folder.
- Then: the pin PR (Cargo.toml `rev` 3094a39a → `b11ce5e5f98016088c3c23edce871816207e6ec9`, Cargo.lock, FROZEN "The pin is BLAKE3-Servil 0.20.0"), John agreed it is right as its own PR.
- 20:05 UTC: three bench-hashes PRs open in one stack on next `a31f4fd6`, all in worktree `/home/agent/bench-hashes-refresh`, all assigned johnservil: #334 `candidate/devon-earlier-records` `944d9b50ce5e01533b5c71b5991a9cd9e65624c8`; #335 `candidate/devon-m6-b3sum-0170` `e8a0808c7495a6b7d52bc2fce1a976b28219e630` (on #334); #336 `candidate/devon-pin-0200` `c090bf4fe5dbf022407ee6f459a36ade95f225e9` (on #335). LAND IN ORDER by `git push origin <sha>:refs/heads/next` once John approves that exact sha and its checks are green (read both from the API first). If an earlier PR changes, rebase the later ones, redraw `index.html` in #335 (`./target/debug/bench-hashes overview index.html benchmark-results` after `cargo build --locked`), rerun `cargo nextest run --locked overview`.
- After #336 lands, John may retake the Windows Ryzen 9 3900X record at the 0.20.0 tag (his machine, zeus); until then it is listed among the other records.
- Landed-branch cleanup done for #332/#333; data branch has the M6 landed-commit run (`3939ec3`).
- 20:40 UTC: #334, #335, #336 LANDED by me in one fast-forward (bench-hashes next = `c090bf4fe5dbf022407ee6f459a36ade95f225e9`), each approved by John at its exact head with 19 checks green. Read back from the published site: "All 6 machines measured", "16 other records", the M6 b3sum chart of 19:10:53, the i7 map still answers 200. Branches deleted; `/home/agent/bench-hashes-refresh` kept as a detached checkout of next without its build. OPEN: .github #51 and Pages #3 (John). Nothing running. At the next BLAKE3 release, `tools/sync_readme_charts.py` will want the README chart re-synced from the new EPYC 9255 record.
