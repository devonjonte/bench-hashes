#!/usr/bin/env python3
"""Unit tests for tools/release_gate.py."""

from __future__ import annotations

import contextlib
import io
import math
import tempfile
import unittest
from pathlib import Path

import release_gate as rg

HEADER = (
    "# bench-hashes samples v10\n"
    "# bench-hashes version: test\n"
    "# cpu type: {cpu}\n"
    "# load: {load}\n"
    "{pin_line}"
    "# power: mains power\n"
    "contender\tscenario\tuse_case\tpoint\tunit\tns/units\tstart ms\tcpu ns\tenergy nJ\tcore counts\tcpu\n"
)


def make_tsv(
    cpu: str,
    rows: list[tuple[str, str, str, str, int, int | None]],
    *,
    load: str = "quiet: 0.00",
    pin: str = "",
    adaptive_tier: int | None = None,
) -> str:
    pin_line = f"# measuring thread: {pin}\n" if pin else ""
    tier_line = f"# adaptive tier: {adaptive_tier}\n" if adaptive_tier is not None else ""
    out = [HEADER.format(cpu=cpu, load=load, pin_line=pin_line + tier_line)]
    for contender, scen, uc, pt, ns, cyc in rows:
        core = f"1000:{cyc}:16000:0:0:0:0:0:0:0,1000:{cyc}:16000:0:0:0:0:0:0:0" if cyc is not None else "-"
        out.append(f"{contender}\t{scen}\t{uc}\t{pt}\tB\t{ns}/64,{ns}/64\t0,1\t-\t-\t{core}\t0,0\n")
    return "".join(out)


def write_pair(
    directory: Path,
    pair_idx: int,
    old_text: str,
    new_text: str,
) -> tuple[Path, Path]:
    """Write one pair using real alternating `regress --keep` numbering `(2k+1, 2k+2)`."""
    if pair_idx % 2 == 0:
        old_id, new_id = 2 * pair_idx + 1, 2 * pair_idx + 2
    else:
        old_id, new_id = 2 * pair_idx + 2, 2 * pair_idx + 1
    op = directory / f"run-{old_id:03d}-old.tsv"
    np = directory / f"run-{new_id:03d}-new.tsv"
    op.write_text(old_text, encoding="utf-8")
    np.write_text(new_text, encoding="utf-8")
    return op, np


class ReleaseGateTests(unittest.TestCase):
    def test_manifest_validation_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gate.toml"
            for bad in (
                'version = 2\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\n',
                'version = 1\nrelease = ""\nrequired_hosts = ["h1"]\n',
                'version = 1\nrelease = "0.21.0"\nrequired_hosts = []\n',
                'version = 1\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\nextra = 1\n',
                'version = 1\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\n[[allow]]\nhost = "h1"\ncell = "c"\nmax_ratio = 1.0\nreason = "bad"\n',
                'version = 1\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\n[[allow]]\nhost = "h1"\ncell = "c"\nmax_ratio = 1.2\nreason = "  "\n',
                'version = 1\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\n[[allow]]\nhost = "unknown"\ncell = "c"\nmax_ratio = 1.2\nreason = "ok"\n',
            ):
                p.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError, msg=bad):
                    rg.parse_manifest(p)

    def test_gate_blocks_missing_host_busy_load_overcap_and_stage2_never_clears_stage1_slower(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest_p = root / "gate.toml"
            manifest_p.write_text(
                'version = 1\n'
                'release = "0.21.0"\n'
                'required_hosts = ["h1", "h2"]\n'
                '[[allow]]\n'
                'host = "h1"\n'
                'cell = "blake3-servil-st|solo|OneMessage|100 B"\n'
                'max_ratio = 1.20\n'
                'reason = "accepted STLF trade-off"\n',
                encoding="utf-8",
            )
            manifest = rg.parse_manifest(manifest_p)

            # Build h1 with one +15% slower cell (within 1.20 cap) and one level cell.
            h1 = root / "h1"
            h1.mkdir()
            for k in range(4):
                write_pair(
                    h1,
                    k,
                    make_tsv("CPU-1", [
                        ("blake3-servil-st", "solo", "OneMessage", "100 B", 1000, None),
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                    ]),
                    make_tsv("CPU-1", [
                        ("blake3-servil-st", "solo", "OneMessage", "100 B", 1150, None),
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                    ]),
                )

            # Missing h2 -> BLOCKED!
            ok, lines = rg.evaluate_gate(manifest, {"h1": h1})
            self.assertFalse(ok)
            self.assertTrue(any("missing required host" in ln for ln in lines))

            # Add clean h2 -> PASS (h1's +15% is approved <= 1.20).
            h2 = root / "h2"
            h2.mkdir()
            for k in range(4):
                txt = make_tsv("CPU-2", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)])
                write_pair(h2, k, txt, txt)
            ok, lines = rg.evaluate_gate(manifest, {"h1": h1, "h2": h2})
            self.assertTrue(ok, "\n".join(lines))
            self.assertTrue(any("APPROVED:" in ln for ln in lines))

            # Busy run on h2 -> BLOCKED!
            (h2 / "run-002-new.tsv").write_text(
                make_tsv("CPU-2", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)], load="busy: 2.0 CPUs"),
                encoding="utf-8",
            )
            ok, lines = rg.evaluate_gate(manifest, {"h1": h1, "h2": h2})
            self.assertFalse(ok)
            self.assertTrue(any("non-quiet load" in ln for ln in lines))

            # Restore h2 quiet, push h1's 100 B cell over 1.20 cap (+25%) -> BLOCKED!
            (h2 / "run-002-new.tsv").write_text(
                make_tsv("CPU-2", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)]),
                encoding="utf-8",
            )
            for k in range(4):
                write_pair(
                    h1,
                    k,
                    make_tsv("CPU-1", [
                        ("blake3-servil-st", "solo", "OneMessage", "100 B", 1000, None),
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                    ]),
                    make_tsv("CPU-1", [
                        ("blake3-servil-st", "solo", "OneMessage", "100 B", 1250, None),
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                    ]),
                )
            ok, lines = rg.evaluate_gate(manifest, {"h1": h1, "h2": h2})
            self.assertFalse(ok)
            self.assertTrue(any("exceeds cap x1.200" in ln for ln in lines))

            # Fail-closed Stage 1 / Stage 2 contract: a Stage 2 run on 100 B that reads level
            # MUST NOT silently clear a cell already confirmed `slower` in Stage 1!
            s2 = h1 / "second"
            s2.mkdir()
            for k in range(4):
                txt = make_tsv("CPU-1", [("blake3-servil-st", "solo", "OneMessage", "100 B", 1000, None)])
                write_pair(s2, k, txt, txt)
            ok, lines = rg.evaluate_gate(manifest, {"h1": h1, "h2": h2})
            self.assertFalse(ok, "Stage 2 must not clear a Stage-1 confirmed slower cell")
            self.assertTrue(any("exceeds cap x1.200" in ln for ln in lines))

            # Stage 2 DOES promote a Stage-1 level suspect to `slower` -> BLOCKED!
            s2_h2 = h2 / "second"
            s2_h2.mkdir()
            for k in range(4):
                write_pair(
                    s2_h2,
                    k,
                    make_tsv("CPU-2", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)]),
                    make_tsv("CPU-2", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1180, None)]),
                )
            ok, lines = rg.evaluate_gate(manifest, {"h1": h1, "h2": h2})
            self.assertFalse(ok)
            self.assertTrue(any("`h2`" in ln and "BLOCKED" in ln for ln in lines))

    def test_gate_fails_closed_on_missing_cell_mismatched_ids_incomplete_second_and_dup_rows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest_p = root / "gate.toml"
            manifest_p.write_text('version = 1\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\n', encoding="utf-8")
            manifest = rg.parse_manifest(manifest_p)

            # 1. Cell missing from one run file -> BLOCKED (no silent cell exclusion!).
            miss = root / "miss"
            miss.mkdir()
            for k in range(4):
                rows_new = [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)]
                if k < 3:
                    rows_new.append(("blake3-servil-st", "solo", "OneMessage", "100 B", 1500, None))
                write_pair(
                    miss,
                    k,
                    make_tsv("CPU-1", [
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                        ("blake3-servil-st", "solo", "OneMessage", "100 B", 1000, None),
                    ]),
                    make_tsv("CPU-1", rows_new),
                )
            ok, lines = rg.evaluate_gate(manifest, {"h1": miss})
            self.assertFalse(ok)
            self.assertTrue(any("cell set differs" in ln for ln in lines), "\n".join(lines))

            # 2. Mismatched run-ID pair slots (equal count: old 1,3,5 vs new 2,6,8) -> BLOCKED!
            bad_ids = root / "bad-ids"
            bad_ids.mkdir()
            txt = make_tsv("CPU-1", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)])
            for old_id, new_id in ((1, 2), (3, 6), (5, 8)):
                (bad_ids / f"run-{old_id:03d}-old.tsv").write_text(txt, encoding="utf-8")
                (bad_ids / f"run-{new_id:03d}-new.tsv").write_text(txt, encoding="utf-8")
            ok, lines = rg.evaluate_gate(manifest, {"h1": bad_ids})
            self.assertFalse(ok)
            self.assertTrue(any("mismatched old/new run pair slots" in ln for ln in lines), "\n".join(lines))

            # 3. Empty or new-only `second/` directory -> BLOCKED!
            clean = root / "clean"
            clean.mkdir()
            for k in range(4):
                write_pair(clean, k, txt, txt)
            empty_s2 = clean / "second"
            empty_s2.mkdir()
            ok, lines = rg.evaluate_gate(manifest, {"h1": clean})
            self.assertFalse(ok, "empty second/ directory must block")
            (empty_s2 / "run-002-new.tsv").write_text(txt, encoding="utf-8")
            ok, lines = rg.evaluate_gate(manifest, {"h1": clean})
            self.assertFalse(ok, "new-only second/ directory must block")

            # 4. Duplicate sample row in a TSV fails closed!
            dup_p = root / "dup.tsv"
            dup_p.write_text(
                make_tsv("CPU-1", [
                    ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                    ("blake3-servil-st", "solo", "OneMessage", "64 B", 2000, None),
                ]),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                rg.parse_samples_tsv(dup_p)

    def test_eb_conservative_guard_matches_rust_on_noisy_day(self):
        # 10 distinct quiet cells + 1 noisy A/A cell (mean ~+10.4%, SD ~4.4%, t ~= 4.58 at n = 4).
        # Under df = 3, p ~= 0.0195 > BH 0.05/11 = 0.00455 -> level.
        # Both pure limma AND anti-conservative (var, d0 + df_obs) would falsely flag `slower`.
        pairs = {
            f"c|s|u|{i}": [(1000.0, 1005.0 + i), (1000.0, 995.0 - i), (1000.0, 1002.0 + i), (1000.0, 998.0 - i)]
            for i in range(10)
        }
        pairs["c|s|u|noisy"] = [(1000.0, 1045.0), (1000.0, 1085.0), (1000.0, 1125.0), (1000.0, 1165.0)]
        self.assertEqual(rg.judge_pairs(pairs)["c|s|u|noisy"][0], "level")
        for prior_var in (0.01 * 0.01, 0.0):
            prior = rg.PriorFile(cpu_type="T", entries={"c|s|u|noisy": rg.VariancePrior(log_var=prior_var, df=20)})
            verdicts = rg.judge_pairs(pairs, prior=prior)
            self.assertEqual(verdicts["c|s|u|noisy"][0], "level")

    def test_screen_cycles_immunity_wall_detrending_and_fail_closed_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base_rows = [
                ("blake3-servil-st", "solo", "IdleOneMessage", f"{sz} B", 1000, 15000)
                for sz in (32, 64, 128, 256, 1536)
            ]
            cand_rows = [
                ("blake3-servil-st", "solo", "IdleOneMessage", f"{sz} B", 1210, 15020 if sz != 256 else 18750)
                for sz in (32, 64, 128, 256, 1536)
            ]
            bp = root / "base.tsv"
            cp = root / "cand.tsv"
            bp.write_text(make_tsv("EPYC 9255", base_rows), encoding="utf-8")
            cp.write_text(make_tsv("EPYC 9255", cand_rows, pin="pinned to CPU 0"), encoding="utf-8")

            warnings, suspects = rg.screen_against_baseline(rg.parse_samples_tsv(bp), rg.parse_samples_tsv(cp))
            self.assertEqual(len(warnings), 1)
            self.assertIn("pinning differs", warnings[0])
            self.assertEqual([s.cell for s in suspects], ["blake3-servil-st|solo|IdleOneMessage|256 B"])
            self.assertEqual(suspects[0].metric, "cycles")
            self.assertAlmostEqual(suspects[0].detrended_ratio, 1.25, places=2)

            # No hardware cycles: detrend positive shift only, never flip faster group into suspect.
            base_nc = [("blake3-servil-st", "solo", "IdleOneMessage", f"{sz} B", 1000, None) for sz in (32, 64, 128, 256, 512)]
            cand_nc = [
                ("blake3-servil-st", "solo", "IdleOneMessage", f"{sz} B", 1200 if sz != 128 else 1500, None)
                for sz in (32, 64, 128, 256, 512)
            ]
            bp.write_text(make_tsv("Apple M6", base_nc), encoding="utf-8")
            cp.write_text(make_tsv("Apple M6", cand_nc), encoding="utf-8")
            _, suspects_nc = rg.screen_against_baseline(rg.parse_samples_tsv(bp), rg.parse_samples_tsv(cp))
            self.assertEqual([s.cell for s in suspects_nc], ["blake3-servil-st|solo|IdleOneMessage|128 B"])

            cand_fast = [
                ("blake3-servil-st", "solo", "IdleOneMessage", f"{sz} B", 750 if sz != 128 else 880, None)
                for sz in (32, 64, 128, 256, 512)
            ]
            cp.write_text(make_tsv("Apple M6", cand_fast), encoding="utf-8")
            _, suspects_fast = rg.screen_against_baseline(rg.parse_samples_tsv(bp), rg.parse_samples_tsv(cp))
            self.assertEqual(suspects_fast, [])

            # Disjoint cells / missing target contender / invalid thresholds fail closed.
            disjoint = [("sha256", "solo", "OneMessage", "64 B", 1000, None)]
            cp.write_text(make_tsv("Apple M6", disjoint), encoding="utf-8")
            with self.assertRaises(ValueError):
                rg.screen_against_baseline(rg.parse_samples_tsv(bp), rg.parse_samples_tsv(cp))
            cp.write_text(make_tsv("Apple M6", cand_nc), encoding="utf-8")
            for kwargs in (
                {"margin": float("nan")},
                {"margin": 0.0},
                {"z_threshold": float("inf")},
                {"top": 0},
            ):
                with self.assertRaises(ValueError, msg=str(kwargs)):
                    rg.screen_against_baseline(rg.parse_samples_tsv(bp), rg.parse_samples_tsv(cp), **kwargs)

    def test_cli_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest_p = root / "gate.toml"
            manifest_p.write_text('version = 1\nrelease = "0.21.0"\nrequired_hosts = ["h1"]\n', encoding="utf-8")
            h1 = root / "h1"
            h1.mkdir()
            txt = make_tsv("CPU-1", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)])
            for k in range(4):
                write_pair(h1, k, txt, txt)

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_pass = rg.main(["gate", "--manifest", str(manifest_p), "--run", f"h1={h1}"])
            self.assertEqual(rc_pass, 0)
            self.assertIn("PASS", buf.getvalue())

            # Unapproved regression -> exit 1
            for k in range(4):
                write_pair(
                    h1,
                    k,
                    txt,
                    make_tsv("CPU-1", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1250, None)]),
                )
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_block = rg.main(["gate", "--manifest", str(manifest_p), "--run", f"h1={h1}"])
            self.assertEqual(rc_block, 1)
            self.assertIn("BLOCKED", buf.getvalue())

            # Bad screen args -> exit 2
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc_bad = rg.main([
                    "screen",
                    "--baseline",
                    str(h1 / "run-001-old.tsv"),
                    "--candidate",
                    str(h1 / "run-002-new.tsv"),
                    "--top",
                    "0",
                ])
            self.assertEqual(rc_bad, 2)
            self.assertIn("top must be a positive integer", err.getvalue())

    def test_adaptive_tier_valid_and_fail_closed_corruption(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = rg.GateManifest(release="v0.22.0", required_hosts=["h1"], allows=[])

            # 1. Valid adaptive tier-16 run: 4 base pairs on 2 cells + 12 extra pairs on the noisy cell
            #    catches a +20% noisy regression cleanly inside the same BH family.
            h1 = root / "h1-slower"
            h1.mkdir()
            noisy_mults = [1.08, 1.21, 1.14, 1.38] * 4
            for p in range(4):
                write_pair(
                    h1,
                    p,
                    make_tsv("EPYC", [
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                        ("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None),
                    ]),
                    make_tsv("EPYC", [
                        ("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None),
                        ("blake3-servil-mt", "solo", "ContinuousBatches", "1024", int(1000 * noisy_mults[p]), None),
                    ]),
                )
            for p in range(4, 16):
                write_pair(
                    h1,
                    p,
                    make_tsv(
                        "EPYC",
                        [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)],
                        adaptive_tier=16,
                    ),
                    make_tsv(
                        "EPYC",
                        [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", int(1000 * noisy_mults[p]), None)],
                        adaptive_tier=16,
                    ),
                )
            passed, lines = rg.evaluate_gate(manifest, {"h1": h1})
            self.assertFalse(passed)
            self.assertIn("ContinuousBatches|1024", "\n".join(lines))

            # 2. Incomplete adaptive tier (only 10 total pairs for `# adaptive tier: 16`) -> BLOCKED.
            h2 = root / "h2-incomplete"
            h2.mkdir()
            for p in range(4):
                write_pair(
                    h2,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                )
            for p in range(4, 10):
                write_pair(
                    h2,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                )
            with self.assertRaisesRegex(ValueError, "expected exact 16"):
                rg.load_paired_stage(h2, None)

            # 2b. Excess pairs (`got = 17 > tier = 16`) -> BLOCKED.
            h2b = root / "h2b-excess"
            h2b.mkdir()
            for p in range(4):
                write_pair(
                    h2b,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                )
            for p in range(4, 17):
                write_pair(
                    h2b,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                )
            with self.assertRaisesRegex(ValueError, "expected exact 16"):
                rg.load_paired_stage(h2b, None)

            # 2c. Unsupported `# adaptive tier: 12` header -> BLOCKED.
            h2c = root / "h2c-bad-tier"
            h2c.mkdir()
            for p in range(4):
                write_pair(
                    h2c,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                )
            write_pair(
                h2c,
                4,
                make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=12),
                make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=12),
            )
            with self.assertRaisesRegex(ValueError, "must be one of"):
                rg.load_paired_stage(h2c, None)

            # 2d. Dropped tier-32 against active prior (prior says SD=0.14 -> 32 pairs, stage only ran 16) -> BLOCKED.
            prior_32 = rg.PriorFile(
                cpu_type="EPYC",
                entries={
                    "blake3-servil-mt|solo|ContinuousBatches|1024": rg.VariancePrior(log_var=0.14 * 0.14, df=20),
                },
            )
            with self.assertRaisesRegex(ValueError, "below prior target 32"):
                rg.load_paired_stage(h1, prior_32)

            # 3. Mismatched `# adaptive tier:` between old and new -> BLOCKED.
            h3 = root / "h3-mismatch"
            h3.mkdir()
            for p in range(4):
                write_pair(
                    h3,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
                )
            write_pair(
                h3,
                4,
                make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)]),
            )
            with self.assertRaisesRegex(ValueError, "mismatched `# adaptive tier:`"):
                rg.load_paired_stage(h3, None)

            # 4. Adaptive tier containing cell absent from base pairs -> BLOCKED.
            h4 = root / "h4-unknown-cell"
            h4.mkdir()
            for p in range(4):
                write_pair(
                    h4,
                    p,
                    make_tsv("EPYC", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)]),
                    make_tsv("EPYC", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, None)]),
                )
            for p in range(4, 16):
                write_pair(
                    h4,
                    p,
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                    make_tsv("EPYC", [("blake3-servil-mt", "solo", "ContinuousBatches", "1024", 1000, None)], adaptive_tier=16),
                )
            with self.assertRaisesRegex(ValueError, "absent from base pairs"):
                rg.load_paired_stage(h4, None)

            # 5. Boolean (`version = true`) and float (`version = 1.0`) manifest versions rejected;
            #    duplicate `# cpu type:` / `# load:` rejected.
            for bad_ver in ("true", "1.0"):
                bad_manifest = root / f"bad-ver-{bad_ver}.toml"
                bad_manifest.write_text(f'version = {bad_ver}\nrelease = "v1"\nrequired_hosts = ["h1"]\n', encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "version must be 1"):
                    rg.parse_manifest(bad_manifest)

            dup_hdr = root / "dup-hdr.tsv"
            dup_hdr.write_text(
                "# bench-hashes samples v10\n"
                "# cpu type: EPYC\n"
                "# cpu type: EPYC\n"
                "# load: quiet: 0.00\n"
                "contender\tscenario\tuse_case\tpoint\tunit\tns/units\tstart ms\tcpu ns\tenergy nJ\tcore counts\tcpu\n"
                "blake3-servil-st\tsolo\tOneMessage\t64 B\tB\t100/64\t0\t-\t-\t-\t0\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate `# cpu type:`"):
                rg.parse_samples_tsv(dup_hdr)

    def test_judge_pairs_distinguishes_equal_series_with_different_priors(self) -> None:
        target = [(1000.0, 1130.0), (1000.0, 1180.0), (1000.0, 1220.0), (1000.0, 1275.0)]
        pairs = {"a": list(target), "b": list(target)}
        for i in range(500):
            base = 1000.0 + i
            pairs[f"lvl-{i:03d}"] = [
                (base, base * 1.01),
                (base, base * 0.99),
                (base, base * 1.005),
                (base, base * 0.995),
            ]
        prior = rg.PriorFile(cpu_type="EPYC", entries={"b": rg.VariancePrior(log_var=0.055 * 0.055, df=20)})
        out = rg.judge_pairs(pairs, prior=prior)
        self.assertEqual(out["a"][0], "level")
        self.assertEqual(out["b"][0], "slower")

    def test_mixed_n_bh_with_active_priors_matches_rust_parity(self) -> None:
        # 498 quiet 4-pair cells + 1 marginal 4-pair cell (+18%, ~5.5% SD) + 1 noisy 16-pair cell (+20%, ~12% SD)
        # all judged together in one combined M=500 BH family with active priors.
        pairs: dict[str, list[tuple[float, float]]] = {}
        priors: dict[str, rg.VariancePrior] = {}
        for i in range(498):
            base = 1000.0 + i
            key = f"lvl-{i:03d}"
            pairs[key] = [(base, base * 1.01), (base, base * 0.99), (base, base * 1.005), (base, base * 0.995)]
            priors[key] = rg.VariancePrior(log_var=0.015 * 0.015, df=20)
        pairs["marginal-4"] = [(1000.0, 1110.0), (1000.0, 1160.0), (1000.0, 1200.0), (1000.0, 1255.0)]
        priors["marginal-4"] = rg.VariancePrior(log_var=0.055 * 0.055, df=20)
        noisy_4 = [(1000.0, 1080.0), (1000.0, 1210.0), (1000.0, 1140.0), (1000.0, 1380.0)]
        pairs["noisy-16"] = noisy_4 * 4
        priors["noisy-16"] = rg.VariancePrior(log_var=0.12 * 0.12, df=20)

        out = rg.judge_pairs(pairs, prior=rg.PriorFile(cpu_type="EPYC", entries=priors))
        self.assertEqual(out["marginal-4"][0], "slower")
        self.assertEqual(out["noisy-16"][0], "slower")
        for i in range(498):
            self.assertEqual(out[f"lvl-{i:03d}"][0], "level")

    def test_screen_uses_two_run_log_ratio_sd_without_sqrt2_inflation(self) -> None:
        # Prior paired SD = 0.08 (log_var = 0.0064). Observed +18% shift => log(1.18) = 0.1655.
        # Under exact two-run SD (0.08): z = 0.1655 / 0.08 = 2.07 < 2.5 => NOT flagged.
        # Under the erroneous sqrt(log_var / 2) = 0.0566: z = 2.93 >= 2.5 => would falsely flag!
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base_p = root / "base.tsv"
            cand_p = root / "cand.tsv"
            base_p.write_text(make_tsv("EPYC", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1000, 1000)]), encoding="utf-8")
            cand_p.write_text(make_tsv("EPYC", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1180, 1180)]), encoding="utf-8")
            prior = rg.PriorFile(
                cpu_type="EPYC",
                entries={"blake3-servil-st|solo|OneMessage|64 B": rg.VariancePrior(log_var=0.08 * 0.08, df=20)},
            )
            _, suspects = rg.screen_against_baseline(rg.parse_samples_tsv(base_p), rg.parse_samples_tsv(cand_p), prior=prior)
            self.assertEqual(suspects, [])

            # A +25% shift => log(1.25) = 0.2231; z = 0.2231 / 0.08 = 2.79 >= 2.5 => flagged with sd_single == 0.08.
            cand_hi = root / "cand_hi.tsv"
            cand_hi.write_text(make_tsv("EPYC", [("blake3-servil-st", "solo", "OneMessage", "64 B", 1250, 1250)]), encoding="utf-8")
            _, suspects_hi = rg.screen_against_baseline(rg.parse_samples_tsv(base_p), rg.parse_samples_tsv(cand_hi), prior=prior)
            self.assertEqual(len(suspects_hi), 1)
            self.assertAlmostEqual(suspects_hi[0].sd_single, 0.08, places=6)


if __name__ == "__main__":
    unittest.main()
