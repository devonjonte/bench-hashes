#!/usr/bin/env python3
"""Offline unit tests for tools/gen-ver.py digest-bound tag creation and rollback."""

import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN_VER = ROOT / "tools" / "gen-ver.py"


def make_exe(path: Path, body: str) -> None:
    path.write_text(body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


class GenVerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="bench-hashes-gen-ver-"))
        self.repo = self.tmp / "repo"
        self.bin = self.tmp / "bin"
        (self.repo / "tools").mkdir(parents=True)
        self.bin.mkdir()

        shutil.copy2(GEN_VER, self.repo / "tools" / "gen-ver.py")
        (self.repo / "Cargo.toml").write_text(
            '[package]\nname = "bench-hashes"\nversion = "0.24.0+dev"\n'
            'repository = "https://github.com/servil-software-factory/bench-hashes"\n'
        )
        (self.repo / "Cargo.lock").write_text('version = 4\n[[package]]\nname = "bench-hashes"\nversion = "0.24.0+dev"\n')
        (self.repo / "CHANGELOG.md").write_text("# bench-hashes 0.24.0+dev\n\n- Notes.\n")

        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test User")
        self.git("config", "user.email", "test@example.org")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "initial")

        # Offline cargo stub: updates version in Cargo.lock without touching crates.io.
        make_exe(
            self.bin / "cargo",
            f"""#!{sys.executable}
import re, pathlib, sys
ver = re.search(r'^version = "([^"]+)"$', pathlib.Path("Cargo.toml").read_text(), re.M).group(1)
lock = pathlib.Path("Cargo.lock").read_text()
pathlib.Path("Cargo.lock").write_text(re.sub(r'^version = "[^"]+"$', f'version = "{{ver}}"', lock, count=1, flags=re.M))
""",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _git_env(self) -> dict:
        env = os.environ.copy()
        env["GIT_CONFIG_GLOBAL"] = "NUL" if os.name == "nt" else "/dev/null"
        env["GIT_CONFIG_NOSYSTEM"] = "1"
        return env

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=self.repo,
            env=self._git_env(),
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def write_bolt_stub(self, *, fail_check: bool = False, bad_id: bool = False) -> Path:
        stub = self.bin / "git-bolt"
        make_exe(
            stub,
            f"""#!{sys.executable}
import hashlib, subprocess, sys
args = sys.argv[1:]
def digest(rev):
    sha = subprocess.run(["git", "rev-parse", "--verify", rev + "^{{commit}}"], check=True, capture_output=True, text=True).stdout.strip()
    return hashlib.sha256(sha.encode()).hexdigest()

if args and args[0] == "check":
    if {fail_check!r}:
        sys.exit("simulated strict check failure")
    if "--strict" not in args or "--no-shallow" not in args:
        sys.exit("missing --strict --no-shallow")
    rev = args[1]
    got = digest(rev)
    if "--expect" in args:
        exp = args[args.index("--expect") + 1]
        if exp != got:
            sys.exit(f"expected {{exp}}, got {{got}}")
    sys.exit(0)
if args and args[0] == "id":
    if {bad_id!r}:
        print("not-a-64-hex-digest")
        sys.exit(0)
    print(digest(args[1]))
    sys.exit(0)
sys.exit(f"unexpected args: {{args}}")
""",
        )
        return stub

    def run_gen_ver(self, *args: str, bolt_bin: Path | None = None, path_override: str | None = None) -> subprocess.CompletedProcess:
        env = self._git_env()
        env["PATH"] = f"{self.bin}:{path_override or env.get('PATH', '')}"
        if bolt_bin is not None:
            env["GIT_BOLT_BIN"] = str(bolt_bin)
        else:
            env.pop("GIT_BOLT_BIN", None)
        return subprocess.run(
            [sys.executable, str(self.repo / "tools" / "gen-ver.py"), *args],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
        )

    def test_creates_annotated_digest_bound_tag_and_checks_monotonicity(self) -> None:
        bolt = self.write_bolt_stub()
        # Seed a legacy SHA-1 release tag to verify monotonic check handles both formats.
        self.git("tag", f"v0.24.0+{self.git('rev-parse', 'HEAD')}")
        self.git("tag", "vpreview-non-release")

        # Reject older or equal version.
        r_old = self.run_gen_ver("0.24.0", bolt_bin=bolt)
        self.assertNotEqual(r_old.returncode, 0)
        self.assertIn("not newer", r_old.stderr)

        prev = self.git("rev-parse", "HEAD")
        res = self.run_gen_ver("0.25.0", bolt_bin=bolt)
        self.assertEqual(res.returncode, 0, res.stderr)

        stamp = self.git("rev-parse", "HEAD")
        self.assertEqual(self.git("rev-parse", "HEAD^"), prev)
        expected_b3 = hashlib.sha256(stamp.encode()).hexdigest()
        expected_tag = f"v0.25.0+blake3-{expected_b3}"

        lines = res.stdout.strip().splitlines()
        self.assertEqual(lines[0], expected_tag)
        self.assertIn(f'rev = "{stamp}"', lines[1])
        self.assertIn(f'version = "=0.25.0+{prev}"', lines[1])
        self.assertIn("https://github.com/servil-software-factory/bench-hashes", lines[1])

        # Tag must be annotated and carry Bolt-Commit trailer pointing at `stamp`.
        self.assertEqual(self.git("cat-file", "-t", f"refs/tags/{expected_tag}"), "tag")
        self.assertEqual(self.git("rev-parse", f"refs/tags/{expected_tag}^{{commit}}"), stamp)
        tag_body = self.git("tag", "-l", "--format=%(contents)", expected_tag)
        self.assertIn(f"Bolt-Commit: blake3:{expected_b3}", tag_body)

        # Monotonicity check also parses the new +blake3-<64-hex> tag.
        r_dup = self.run_gen_ver("0.25.0", bolt_bin=bolt)
        self.assertNotEqual(r_dup.returncode, 0)
        self.assertIn("not newer", r_dup.stderr)

    def test_rolls_back_atomically_when_git_bolt_strict_check_fails(self) -> None:
        bolt = self.write_bolt_stub(fail_check=True)
        prev = self.git("rev-parse", "HEAD")
        res = self.run_gen_ver("0.25.0", bolt_bin=bolt)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("the stamp is undone", res.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), prev)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("tag", "-l"), "")

    def test_rolls_back_atomically_on_malformed_git_bolt_id(self) -> None:
        bolt = self.write_bolt_stub(bad_id=True)
        prev = self.git("rev-parse", "HEAD")
        res = self.run_gen_ver("0.25.0", bolt_bin=bolt)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("invalid digest", res.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), prev)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("tag", "-l"), "")

    def test_fails_closed_when_git_bolt_missing(self) -> None:
        prev = self.git("rev-parse", "HEAD")
        res = self.run_gen_ver("0.25.0", bolt_bin=self.tmp / "nonexistent-git-bolt")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not found", res.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), prev)
        self.assertEqual(self.git("status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
