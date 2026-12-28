#!/usr/bin/env python3
"""Nightly cumulative-drift check (last stable release -> next) for Linux hosts.

Extends bench-hashes #241 from Mac to bare-metal Linux measurement hosts:
resolves the exact benchmark (`bench_sha`), base (`main`), and target (`next`)
40-character commits once before submission, keys deduplication on the full
experiment (all three commits, `--cells` scope, and `--layouts`), skips only
answered verdicts (exit 0 or 1; abstentions stay evidence without blocking a
re-run), and labels/renders the deciding stage (`kept-drift/second/` when stage
2 ran, else stage 1).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_FORK_URL = "https://github.com/servil-software-factory/BLAKE3.git"
DEFAULT_BENCH_URL = "https://github.com/servil-software-factory/bench-hashes.git"
DEFAULT_HOSTS = ("x86-9700x", "x86-epyc-9255", "x86-icelake", "x86-avx2")
WINDOWS_HOSTS = ("zeus",)
DEFAULT_WIN_TURN_LOCK = r"C:\srv\bench\bench-turn.ps1"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
EXIT_RE = re.compile(r"^- Verdict: .*?\(exit `(\d+)`\)\s*$", re.MULTILINE)


def ps_quote(value: str) -> str:
    """Single-quoted PowerShell string literal (no variable or expression expansion)."""
    return "'" + value.replace("'", "''") + "'"


def validate_sha(value: str, label: str) -> str:
    value = value.strip()
    if not HEX40.match(value):
        raise ValueError(f"{label} must be a 40-char lowercase hex commit SHA, got {value!r}")
    return value


def parse_ls_remote(output: str, ref: str) -> str:
    for line in output.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == ref:
            return validate_sha(parts[0], ref)
    raise RuntimeError(f"ref {ref!r} not found in git ls-remote output")


def resolve_ref(repo: str, ref: str) -> str:
    if HEX40.match(ref.strip()):
        return validate_sha(ref, ref)
    full_ref = ref if ref.startswith("refs/") else f"refs/heads/{ref}"
    out = subprocess.check_output(["git", "ls-remote", repo, full_ref], text=True)
    return parse_ls_remote(out, full_ref)


def resolve_commits(
    repo: str,
    base_ref: str = "refs/heads/main",
    target_ref: str = "refs/heads/next",
) -> tuple[str, str]:
    out = subprocess.check_output(
        ["git", "ls-remote", repo, base_ref, target_ref],
        text=True,
    )
    return parse_ls_remote(out, base_ref), parse_ls_remote(out, target_ref)


def experiment_key(
    *,
    bench_sha: str,
    base_sha: str,
    target_sha: str,
    cells: str = "all",
    layouts: int | None = None,
    old_bench_sha: str | None = None,
) -> str:
    """Canonical experiment identifier covering all pinned SHAs and scope."""
    bench = validate_sha(bench_sha, "bench_sha")
    base = validate_sha(base_sha, "base_sha")
    target = validate_sha(target_sha, "target_sha")
    if layouts is not None and layouts < 3:
        raise ValueError(f"layouts must be >= 3, got {layouts}")
    lay = "default" if layouts is None else str(layouts)
    key = f"bench={bench}|base={base}|target={target}|cells={cells}|layouts={lay}"
    if old_bench_sha is not None:
        old_bench = validate_sha(old_bench_sha, "old_bench_sha")
        key += f"|old_bench={old_bench}"
    return key


def run_name(
    base_sha: str,
    target_sha: str,
    *,
    bench_sha: str,
    cells: str = "all",
    layouts: int | None = None,
    old_bench_sha: str | None = None,
    prefix: str = "drift",
) -> str:
    base = validate_sha(base_sha, "base_sha")
    target = validate_sha(target_sha, "target_sha")
    key = experiment_key(
        bench_sha=bench_sha,
        base_sha=base,
        target_sha=target,
        cells=cells,
        layouts=layouts,
        old_bench_sha=old_bench_sha,
    )
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:8]
    return f"{prefix}-{base[:8]}-{target[:8]}-{digest}"


def summary_is_answered(summary_text: str, expected_key: str) -> bool:
    """True only when summary.md matches `expected_key` AND reached exit 0 or 1."""
    if f"- Experiment: `{expected_key}`" not in summary_text:
        return False
    m = EXIT_RE.search(summary_text)
    if not m:
        return False
    return int(m.group(1)) in (0, 1)


def already_ran(
    inbox_dir: Path,
    host: str,
    base_sha: str,
    target_sha: str,
    *,
    bench_sha: str,
    cells: str = "all",
    layouts: int | None = None,
    old_bench_sha: str | None = None,
) -> bool:
    """True when an answered (exit 0/1) summary for this exact experiment exists."""
    key = experiment_key(
        bench_sha=bench_sha,
        base_sha=base_sha,
        target_sha=target_sha,
        cells=cells,
        layouts=layouts,
        old_bench_sha=old_bench_sha,
    )
    name = run_name(
        base_sha,
        target_sha,
        bench_sha=bench_sha,
        cells=cells,
        layouts=layouts,
        old_bench_sha=old_bench_sha,
    )
    summary = inbox_dir / host / name / "summary.md"
    if not summary.is_file():
        return False
    return summary_is_answered(summary.read_text(encoding="utf-8"), key)


def render_host_script(
    *,
    bench_url: str,
    bench_sha: str,
    fork_url: str,
    base_sha: str,
    target_sha: str,
    cells: str = "all",
    layouts: int | None = None,
    old_bench_sha: str | None = None,
) -> str:
    bench = validate_sha(bench_sha, "bench_sha")
    base = validate_sha(base_sha, "base_sha")
    target = validate_sha(target_sha, "target_sha")
    old_bench = validate_sha(old_bench_sha, "old_bench_sha") if old_bench_sha is not None else None
    key = experiment_key(
        bench_sha=bench,
        base_sha=base,
        target_sha=target,
        cells=cells,
        layouts=layouts,
        old_bench_sha=old_bench,
    )
    extra_layouts = f" --layouts {layouts}" if layouts is not None else ""
    extra_old_bench = f" --old-bench {old_bench}" if old_bench is not None else ""
    fetch_bench_refs = f"{bench} {old_bench}" if old_bench is not None else bench
    layouts_label = "default" if layouts is None else str(layouts)
    q_bench_url = shlex.quote(bench_url)
    q_fork_url = shlex.quote(fork_url)
    q_cells = shlex.quote(cells)
    return f"""#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.cargo/bin:$PATH"

WORK="$HOME/work"
BENCH="$WORK/bench-drift"
FORK="$WORK/lib-drift"
mkdir -p "$WORK"

if [ ! -d "$BENCH/.git" ]; then
  git clone {q_bench_url} "$BENCH"
fi
git -C "$BENCH" fetch --quiet origin {fetch_bench_refs}
git -C "$BENCH" checkout --quiet --force --detach {bench}
git -C "$BENCH" clean -fdq
ACTUAL_BENCH="$(git -C "$BENCH" rev-parse HEAD)"
if [ "$ACTUAL_BENCH" != "{bench}" ]; then
  echo "nightly-drift: expected bench {bench}, got $ACTUAL_BENCH" >&2
  exit 1
fi

if [ ! -d "$FORK/.git" ]; then
  git clone {q_fork_url} "$FORK"
fi
git -C "$FORK" fetch --quiet origin {base} {target}
git -C "$FORK" checkout --quiet --force --detach {target}
git -C "$FORK" clean -fdq
ACTUAL_TARGET="$(git -C "$FORK" rev-parse HEAD)"
if [ "$ACTUAL_TARGET" != "{target}" ]; then
  echo "nightly-drift: expected target {target}, got $ACTUAL_TARGET" >&2
  exit 1
fi

echo "nightly-drift: host=$(hostname) bench={bench} base={base} target={target}"

(cd "$BENCH" && cargo build --release --locked --quiet)
EXE="$BENCH/target/release/bench-hashes"
KEEP="$PWD/kept-drift"
rm -rf "$KEEP"

set +e
(cd "$BENCH" && "$EXE" check --fork "$FORK" --against {base} --new {target}{extra_old_bench} --cells {q_cells}{extra_layouts} --when-quiet --keep "$KEEP")
RC=$?
set -e

case "$RC" in
  0) VERDICT="no regression" ;;
  1) VERDICT="REGRESSION" ;;
  2) VERDICT="abstained (busy or unobserved load)" ;;
  *) VERDICT="stopped (exit $RC)" ;;
esac

if ls "$KEEP"/second/run-*-old.tsv >/dev/null 2>&1 && ls "$KEEP"/second/run-*-new.tsv >/dev/null 2>&1; then
  DECIDING_STAGE="stage 2 (kept-drift/second)"
  HAS_STAGE2=1
else
  DECIDING_STAGE="stage 1 (kept-drift)"
  HAS_STAGE2=0
fi

{{
  echo "# Nightly drift check: {base[:12]} -> {target[:12]}"
  echo ""
  echo "- Host: $(hostname)"
  echo "- Experiment: \\`{key}\\`"
  echo "- bench-hashes: \\`{bench}\\`"
  echo "- BLAKE3-Servil base: \\`{base}\\`"
  echo "- BLAKE3-Servil target: \\`{target}\\`"
  echo "- Scope: \\`--cells {cells}\\` (layouts: {layouts_label})"
  echo "- Deciding stage: $DECIDING_STAGE"
  echo "- Verdict: **$VERDICT** (exit \\`$RC\\`)"
  echo ""
  if [ "$HAS_STAGE2" -eq 1 ]; then
    echo "## Stage 2 (deciding, kept-drift/second)"
    echo ""
    "$EXE" compare --markdown "$KEEP"/second/run-*-old.tsv -- "$KEEP"/second/run-*-new.tsv
    echo ""
    echo "## Stage 1 (initial screen, kept-drift)"
    echo ""
  fi
  if ls "$KEEP"/run-*-old.tsv >/dev/null 2>&1 && ls "$KEEP"/run-*-new.tsv >/dev/null 2>&1; then
    "$EXE" compare --markdown "$KEEP"/run-*-old.tsv -- "$KEEP"/run-*-new.tsv
  fi
}} > summary.md

echo "nightly-drift: stage=$DECIDING_STAGE verdict=$VERDICT (exit $RC)"
exit "$RC"
"""


def render_windows_script(
    *,
    bench_url: str,
    bench_sha: str,
    fork_url: str,
    base_sha: str,
    target_sha: str,
    cells: str = "all",
    layouts: int | None = None,
    old_bench_sha: str | None = None,
    turn_lock: str = DEFAULT_WIN_TURN_LOCK,
) -> str:
    """Render a self-contained PowerShell drift-check script for Windows hosts (e.g. zeus)."""
    bench = validate_sha(bench_sha, "bench_sha")
    base = validate_sha(base_sha, "base_sha")
    target = validate_sha(target_sha, "target_sha")
    old_bench = validate_sha(old_bench_sha, "old_bench_sha") if old_bench_sha is not None else None
    key = experiment_key(
        bench_sha=bench,
        base_sha=base,
        target_sha=target,
        cells=cells,
        layouts=layouts,
        old_bench_sha=old_bench,
    )
    layouts_label = "default" if layouts is None else str(layouts)
    q_bench_url = ps_quote(bench_url)
    q_fork_url = ps_quote(fork_url)
    q_cells = ps_quote(cells)
    q_turn_lock = ps_quote(turn_lock)
    q_key = ps_quote(key)
    fetch_bench_args = f"'{bench}' '{old_bench}'" if old_bench is not None else f"'{bench}'"
    check_args = [
        "'check'",
        "'--fork'",
        "$Fork",
        "'--against'",
        f"'{base}'",
        "'--new'",
        f"'{target}'",
    ]
    if old_bench is not None:
        check_args.extend(["'--old-bench'", f"'{old_bench}'"])
    check_args.extend(["'--cells'", q_cells])
    if layouts is not None:
        check_args.extend(["'--layouts'", f"'{layouts}'"])
    check_args.extend(["'--when-quiet'", "'--keep'", "$Keep"])
    check_args_ps = ", ".join(check_args)
    return f"""$ErrorActionPreference = 'Stop'
$Work = Join-Path $HOME 'work'
$Bench = Join-Path $Work 'bench-drift'
$Fork = Join-Path $Work 'lib-drift'
$TurnLock = {q_turn_lock}

function Invoke-Step {{
    param([Parameter(Mandatory)][string]$FilePath, [string[]]$ArgumentList)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = $null
    try {{
        & $FilePath @ArgumentList
        $code = $LASTEXITCODE
    }} finally {{
        $ErrorActionPreference = $prev
    }}
    if ($null -eq $code) {{
        [Console]::Error.WriteLine("nightly-drift: $FilePath did not set an exit code")
        exit 3
    }}
    if ($code -ne 0) {{
        exit $code
    }}
}}

function Invoke-Capture {{
    param([Parameter(Mandatory)][string]$FilePath, [string[]]$ArgumentList)
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = $null
    try {{
        $out = @(& $FilePath @ArgumentList)
        $code = $LASTEXITCODE
    }} finally {{
        $ErrorActionPreference = $prev
    }}
    if ($null -eq $code) {{
        [Console]::Error.WriteLine("nightly-drift: $FilePath did not set an exit code")
        exit 3
    }}
    if ($code -ne 0) {{
        exit $code
    }}
    return $out
}}

if (-not (Test-Path -LiteralPath $TurnLock -PathType Leaf)) {{
    [Console]::Error.WriteLine("nightly-drift: missing turn lock $TurnLock")
    exit 3
}}
New-Item -ItemType Directory -Force -Path $Work | Out-Null

if (-not (Test-Path (Join-Path $Bench '.git'))) {{
    Invoke-Step 'git' @('clone', {q_bench_url}, $Bench)
}}
Invoke-Step 'git' @('-C', $Bench, 'fetch', '--quiet', 'origin', {fetch_bench_args.replace(' ', ', ')})
Invoke-Step 'git' @('-C', $Bench, 'checkout', '--quiet', '--force', '--detach', '{bench}')
Invoke-Step 'git' @('-C', $Bench, 'clean', '-fdq')
$ActualBench = ((Invoke-Capture 'git' @('-C', $Bench, 'rev-parse', 'HEAD')) -join "`n").Trim()
if ($ActualBench -ne '{bench}') {{
    [Console]::Error.WriteLine("nightly-drift: expected bench {bench}, got $ActualBench")
    exit 3
}}

if (-not (Test-Path (Join-Path $Fork '.git'))) {{
    Invoke-Step 'git' @('clone', {q_fork_url}, $Fork)
}}
Invoke-Step 'git' @('-C', $Fork, 'fetch', '--quiet', 'origin', '{base}', '{target}')
Invoke-Step 'git' @('-C', $Fork, 'checkout', '--quiet', '--force', '--detach', '{target}')
Invoke-Step 'git' @('-C', $Fork, 'clean', '-fdq')
$ActualTarget = ((Invoke-Capture 'git' @('-C', $Fork, 'rev-parse', 'HEAD')) -join "`n").Trim()
if ($ActualTarget -ne '{target}') {{
    [Console]::Error.WriteLine("nightly-drift: expected target {target}, got $ActualTarget")
    exit 3
}}

Write-Output "nightly-drift: host=$env:COMPUTERNAME bench={bench} base={base} target={target}"

Push-Location $Bench
try {{
    Invoke-Step 'cargo' @('build', '--release', '--locked', '--quiet')
}} finally {{
    Pop-Location
}}

$Exe = Join-Path $Bench 'target\\release\\bench-hashes.exe'
$Keep = Join-Path (Get-Location) 'kept-drift'
if (Test-Path $Keep) {{ Remove-Item -Recurse -Force $Keep }}

$CheckArgs = @({check_args_ps})
$errBefore = $Error.Count
$turnFailed = $false
$ok = $false
$rc = $null
Push-Location $Bench
try {{
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = $null
    & $TurnLock $Exe @CheckArgs
    $ok = $?
    $rc = $LASTEXITCODE
}} catch {{
    [Console]::Error.WriteLine("nightly-drift: turn lock threw: $_")
    $turnFailed = $true
}} finally {{
    $ErrorActionPreference = 'Stop'
    Pop-Location
}}
if ($turnFailed -or $null -eq $rc -or ((-not $ok -or $Error.Count -gt $errBefore) -and $rc -eq 0)) {{
    [Console]::Error.WriteLine("nightly-drift: turn lock failed without a non-zero native exit code")
    exit 3
}}

$Verdict = switch ($rc) {{
    0 {{ 'no regression' }}
    1 {{ 'REGRESSION' }}
    2 {{ 'abstained (busy or unobserved load)' }}
    default {{ "stopped (exit $rc)" }}
}}

$Stage2Dir = Join-Path $Keep 'second'
$Stage2Old = @()
$Stage2New = @()
if (Test-Path -LiteralPath $Stage2Dir -PathType Container) {{
    $Stage2Old = @(Get-ChildItem -LiteralPath $Stage2Dir -Filter 'run-*-old.tsv' | Sort-Object Name | ForEach-Object {{ $_.FullName }})
    $Stage2New = @(Get-ChildItem -LiteralPath $Stage2Dir -Filter 'run-*-new.tsv' | Sort-Object Name | ForEach-Object {{ $_.FullName }})
}}
$HasStage2 = ($Stage2Old.Count -gt 0 -and $Stage2New.Count -gt 0)
$DecidingStage = if ($HasStage2) {{ 'stage 2 (kept-drift/second)' }} else {{ 'stage 1 (kept-drift)' }}

$Lines = [System.Collections.Generic.List[string]]::new()
$Lines.Add('# Nightly drift check: {base[:12]} -> {target[:12]}')
$Lines.Add('')
$Lines.Add("- Host: $env:COMPUTERNAME")
$Lines.Add("- Experiment: ``" + {q_key} + "``")
$Lines.Add('- bench-hashes: `{bench}`')
$Lines.Add('- BLAKE3-Servil base: `{base}`')
$Lines.Add('- BLAKE3-Servil target: `{target}`')
$Lines.Add("- Scope: ``--cells " + {q_cells} + "`` (layouts: {layouts_label})")
$Lines.Add("- Deciding stage: $DecidingStage")
$Lines.Add("- Verdict: **$Verdict** (exit ``$rc``)")
$Lines.Add('')
if ($HasStage2) {{
    $Lines.Add('## Stage 2 (deciding, kept-drift/second)')
    $Lines.Add('')
    $Lines.AddRange([string[]]@(Invoke-Capture $Exe (@('compare', '--markdown') + $Stage2Old + @('--') + $Stage2New)))
    $Lines.Add('')
    $Lines.Add('## Stage 1 (initial screen, kept-drift)')
    $Lines.Add('')
}}
$Stage1Old = @()
$Stage1New = @()
if (Test-Path -LiteralPath $Keep -PathType Container) {{
    $Stage1Old = @(Get-ChildItem -LiteralPath $Keep -Filter 'run-*-old.tsv' | Sort-Object Name | ForEach-Object {{ $_.FullName }})
    $Stage1New = @(Get-ChildItem -LiteralPath $Keep -Filter 'run-*-new.tsv' | Sort-Object Name | ForEach-Object {{ $_.FullName }})
}}
if ($Stage1Old.Count -gt 0 -and $Stage1New.Count -gt 0) {{
    $Lines.AddRange([string[]]@(Invoke-Capture $Exe (@('compare', '--markdown') + $Stage1Old + @('--') + $Stage1New)))
}}
[System.IO.File]::WriteAllLines((Join-Path (Get-Location) 'summary.md'), $Lines, (New-Object System.Text.UTF8Encoding($false)))
Write-Output "nightly-drift: stage=$DecidingStage verdict=$Verdict (exit $rc)"
exit $rc
"""


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fork-url", default=DEFAULT_FORK_URL)
    p.add_argument("--bench-url", default=DEFAULT_BENCH_URL)
    p.add_argument("--bench-ref", default="refs/heads/next")
    p.add_argument("--bench-sha", help="explicit 40-char bench-hashes commit SHA")
    p.add_argument("--old-bench-sha", help="optional 40-char bench-hashes commit SHA for --old-bench")
    p.add_argument("--base-ref", default="refs/heads/main")
    p.add_argument("--target-ref", default="refs/heads/next")
    p.add_argument("--base-sha", help="explicit 40-char base commit SHA")
    p.add_argument("--target-sha", help="explicit 40-char target commit SHA")
    p.add_argument("--cells", default="all", help="scope passed to check --cells (default: all)")
    p.add_argument("--layouts", type=int, default=None, help="optional --layouts override (>= 3)")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--print-script", action="store_true", help="print generated Linux run.sh to stdout")
    mode.add_argument(
        "--print-windows-script",
        action="store_true",
        help="print generated Windows PowerShell run.ps1 (for zeus / bench-turn.ps1) to stdout",
    )
    mode.add_argument(
        "--submit",
        help="comma-separated measurement hosts to submit via bench-submit (or 'default')",
    )
    p.add_argument(
        "--win-turn-lock",
        default=DEFAULT_WIN_TURN_LOCK,
        help="path to Windows turn-lock wrapper (default: C:\\srv\\bench\\bench-turn.ps1)",
    )
    p.add_argument(
        "--bench-submit",
        default=os.path.expanduser("~/bin/bench-submit"),
        help="path to bench-submit helper",
    )
    p.add_argument(
        "--inbox",
        default=os.path.expanduser("~/bench-hashes-validation/inbox"),
        help="inbox directory used to skip already-answered experiment runs",
    )
    p.add_argument("--force", action="store_true", help="submit even if this experiment already answered")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    bench_sha = (
        validate_sha(args.bench_sha, "--bench-sha")
        if args.bench_sha is not None
        else resolve_ref(args.bench_url, args.bench_ref)
    )
    old_bench_sha = (
        validate_sha(args.old_bench_sha, "--old-bench-sha")
        if args.old_bench_sha is not None
        else None
    )
    if args.base_sha is not None and args.target_sha is not None:
        base_sha = validate_sha(args.base_sha, "--base-sha")
        target_sha = validate_sha(args.target_sha, "--target-sha")
    else:
        resolved_base, resolved_target = resolve_commits(
            args.fork_url, args.base_ref, args.target_ref
        )
        base_sha = (
            validate_sha(args.base_sha, "--base-sha")
            if args.base_sha is not None
            else resolved_base
        )
        target_sha = (
            validate_sha(args.target_sha, "--target-sha")
            if args.target_sha is not None
            else resolved_target
        )

    if base_sha == target_sha and not args.force:
        print(f"nightly-drift: base and target match ({base_sha[:12]}); nothing to measure")
        return 0

    if args.print_windows_script:
        sys.stdout.write(
            render_windows_script(
                bench_url=args.bench_url,
                bench_sha=bench_sha,
                fork_url=args.fork_url,
                base_sha=base_sha,
                target_sha=target_sha,
                cells=args.cells,
                layouts=args.layouts,
                old_bench_sha=old_bench_sha,
                turn_lock=args.win_turn_lock,
            )
        )
        return 0

    script = render_host_script(
        bench_url=args.bench_url,
        bench_sha=bench_sha,
        fork_url=args.fork_url,
        base_sha=base_sha,
        target_sha=target_sha,
        cells=args.cells,
        layouts=args.layouts,
        old_bench_sha=old_bench_sha,
    )
    if args.print_script or not args.submit:
        sys.stdout.write(script)
        return 0

    hosts = (
        list(DEFAULT_HOSTS)
        if args.submit == "default"
        else [h.strip() for h in args.submit.split(",") if h.strip()]
    )
    if not hosts:
        raise ValueError("--submit requires at least one host")
    win_hosts = [h for h in hosts if h in WINDOWS_HOSTS]
    if win_hosts:
        raise ValueError(
            f"Windows host(s) {', '.join(repr(h) for h in win_hosts)} use PowerShell + "
            f"{DEFAULT_WIN_TURN_LOCK}; use --print-windows-script to generate run.ps1"
        )
    name = run_name(
        base_sha,
        target_sha,
        bench_sha=bench_sha,
        cells=args.cells,
        layouts=args.layouts,
        old_bench_sha=old_bench_sha,
    )
    inbox = Path(args.inbox)
    with tempfile.NamedTemporaryFile("w", prefix="nightly-drift-", suffix=".sh", delete=False) as f:
        f.write(script)
        script_path = f.name
    try:
        for host in hosts:
            if not args.force and already_ran(
                inbox,
                host,
                base_sha,
                target_sha,
                bench_sha=bench_sha,
                cells=args.cells,
                layouts=args.layouts,
                old_bench_sha=old_bench_sha,
            ):
                print(f"nightly-drift: skip {host}:{name} (already answered in {inbox / host / name})")
                continue
            subprocess.run([args.bench_submit, host, name, script_path], check=True)
    finally:
        os.unlink(script_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
