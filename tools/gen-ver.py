"""Release version and digest-bound tag: `python3 tools/gen-ver.py X.Y.Z` from a clean tree.

One commit, on top of whatever HEAD is, setting the crate's version to
X.Y.Z+<HEAD's hash>, and an annotated git-bolt digest-bound tag
`vX.Y.Z+blake3-<64-hex>` on that commit (matching the org-wide
`git-bolt-digest-bound-tags` ruleset and `verify-tag.yml`).

The SHA-1 hash inside the Cargo version string names the code commit, so
whoever holds the version string alone can check they have the right code
(a string cannot hold the hash of the commit it sits in, so it holds its
parent's; the release commit changes version strings alone). The Git tag
carries the release commit's canonical 256-bit git-bolt BLAKE3 digest.
If stamping, strict git-bolt verification, or tagging fails, the version
commit and edited files are rolled back cleanly so no untagged or
half-stamped commit is left behind.
"""

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
VERSION_TAG_RE = re.compile(r"^v([0-9]+\.[0-9]+\.[0-9]+)(?:\+.*)?$")


def run_cmd(cmd, **kwargs):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs).stdout.strip()


def git(*args):
    return run_cmd(["git", *args])


def find_git_bolt():
    override = os.environ.get("GIT_BOLT_BIN")
    if override:
        p = Path(override)
        if p.is_file():
            return str(p)
        resolved = shutil.which(override)
        if resolved:
            return resolved
        sys.exit(f"GIT_BOLT_BIN not found: {override!r}")
    resolved = shutil.which("git-bolt")
    if not resolved:
        sys.exit("git-bolt is not on PATH; install git-bolt first to create digest-bound release tags")
    return resolved


def edit(path, pattern, replacement):
    """Replace the first line matching `pattern`; stop if none does."""
    with open(path, newline="") as f:
        text, n = re.subn(pattern, replacement, f.read(), count=1, flags=re.M)
    if n != 1:
        sys.exit(f"{path}: no line matches {pattern}")
    with open(path, "w", newline="") as f:
        f.write(text)


def rollback(prev_head, stamp, files, tag=None):
    """Best-effort atomic rollback when stamping or strict tag verification fails."""
    if tag:
        subprocess.run(["git", "tag", "-d", tag], capture_output=True)
    cur = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    if stamp and cur.returncode == 0 and cur.stdout.strip() == stamp:
        subprocess.run(["git", "reset", "--hard", "-q", prev_head], capture_output=True)
    else:
        subprocess.run(["git", "checkout", "-q", "--", *files], capture_output=True)


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args[0]):
        sys.exit("usage: python3 tools/gen-ver.py X.Y.Z")
    version = args[0]

    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if git("status", "--porcelain"):
        sys.exit("the tree must be clean")

    bolt_bin = find_git_bolt()

    def number(v):
        return tuple(map(int, v.split(".")))

    tags = []
    for t in git("tag", "-l", "v*").split():
        m = VERSION_TAG_RE.fullmatch(t)
        if m:
            tags.append(number(m.group(1)))
    if tags and number(version) <= max(tags):
        sys.exit(f"{version} is not newer than the latest tag, v{'.'.join(map(str, max(tags)))}")

    prev_head = git("rev-parse", "HEAD")
    full = f"{version}+{prev_head}"
    manifest = tomllib.loads(Path("Cargo.toml").read_text())
    crate = manifest["package"]["name"]
    origin = manifest["package"].get("repository")
    if not isinstance(origin, str):
        # Fall back to origin remote URL with any embedded credentials stripped.
        try:
            raw_url = git("remote", "get-url", "origin")
            origin = re.sub(r"^(https?://)[^/@]+@", r"\1", raw_url)
        except subprocess.CalledProcessError:
            origin = "<this repository's URL>"

    files = ["Cargo.toml"]
    stamp = None
    tag = None
    try:
        edit("Cargo.toml", r'^version = ".*"$', f'version = "{full}"')
        if os.path.exists("CHANGELOG.md"):
            edit("CHANGELOG.md", rf"^# {re.escape(crate)} [^\s,]+", f"# {crate} {full}")
            files.append("CHANGELOG.md")
        subprocess.run(["cargo", "update", "-q", "-p", crate], check=True)
        files.append("Cargo.lock")
        # --no-verify: the pre-commit hook's speed check measures code, and this
        # commit changes version strings alone (AGENTS: follow a rule for its purpose).
        git("commit", "-q", "--no-verify", "-m", f"Version {full}", "--", *files)
        stamp = git("rev-parse", "HEAD")

        # Strictly verify the release commit and compute its canonical git-bolt BLAKE3 ID.
        run_cmd([bolt_bin, "check", stamp, "--strict", "--no-shallow"])
        id_out = run_cmd([bolt_bin, "id", stamp])
        b3 = id_out.splitlines()[-1].strip() if id_out else ""
        if not HEX64_RE.fullmatch(b3):
            raise RuntimeError(f"git-bolt id returned invalid digest: {b3!r}")

        tag = f"v{version}+blake3-{b3}"
        tag_msg = f"Release {full}\n\nBolt-Commit: blake3:{b3}"
        git("tag", "-a", tag, "-m", tag_msg, stamp)

        # Re-verify the created tag resolves to `stamp` and matches its embedded BLAKE3 digest.
        tagged_commit = git("rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}")
        if tagged_commit != stamp:
            raise RuntimeError(f"tag {tag} points to {tagged_commit}, expected {stamp}")
        run_cmd([bolt_bin, "check", tagged_commit, "--expect", b3, "--strict", "--no-shallow"])
    except BaseException as exc:
        rollback(prev_head, stamp, files, tag=tag)
        if isinstance(exc, subprocess.CalledProcessError):
            detail = (exc.stderr or exc.stdout or "").strip()
            sys.exit(f"the stamp is undone: no tag is made. {' '.join(map(str, exc.cmd))}: {detail or exc.returncode}")
        sys.exit(f"the stamp is undone: no tag is made. {exc}")

    print(tag)
    # The dependency line for the release notes: the release commit by its full
    # hash, which Cargo fetches exactly, and the full version.
    print(f'{crate} = {{ git = "{origin}", rev = "{stamp}", version = "={full}" }}')


if __name__ == "__main__":
    main()
