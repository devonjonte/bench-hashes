#!/usr/bin/env python3
"""Fail-closed release gate and apples-to-apples historical baseline screener for bench-hashes.

Two subcommands:

1. `gate`: Evaluates paired runs across all required Tier-1 machines against a
   TOML trade-off manifest (`version = 1`). Fails closed (exit 1) if any
   required host is missing/busy/<3 pairs or if any SLOWER cell (Stage 1 or
   Stage 2, with optional conservative EB variance priors) lacks an explicit
   `[[allow]]` rule covering its observed ratio with a non-empty reason.

2. `screen`: Compares a single candidate samples TSV against a historical
   baseline TSV on the same CPU in < 0.1 s, using hardware cycles (when
   present on both sides) alongside group-median-detrended wall time so
   clock/pinning offsets cannot masquerade as regressions. Outputs a ranked
   suspect list and a `--cells` selector to feed into targeted paired checks.
"""

from __future__ import annotations

import argparse
import dataclasses
import math
import statistics
import sys
import tomllib
from pathlib import Path

PRIOR_VERSION = "# bench-hashes variance-prior v1"
PRIOR_COLUMNS = "cell\tdf\tlog_var\tlog_sd"
PRIOR_MIN_DF = 6
PRIOR_MAX_DF = 20
DEFAULT_Q = 0.05
DEFAULT_MARGIN = 0.05
ADAPTIVE_MED_SD = 0.05
ADAPTIVE_HIGH_SD = 0.10
ADAPTIVE_MED_PAIRS = 16
ADAPTIVE_HIGH_PAIRS = 32
ADAPTIVE_TIERS = (ADAPTIVE_MED_PAIRS, ADAPTIVE_HIGH_PAIRS)


def adaptive_target_pairs(pr: VariancePrior | None, base_pairs: int) -> int:
    """Deterministic a priori pair count matching `src/regress.rs::adaptive_target_pairs`."""
    if pr is None or pr.df < PRIOR_MIN_DF or not math.isfinite(pr.log_var) or pr.log_var <= 0.0:
        return base_pairs
    sd = math.sqrt(pr.log_var)
    if sd > ADAPTIVE_HIGH_SD:
        return max(base_pairs, ADAPTIVE_HIGH_PAIRS)
    if sd > ADAPTIVE_MED_SD:
        return max(base_pairs, ADAPTIVE_MED_PAIRS)
    return base_pairs


@dataclasses.dataclass(frozen=True)
class VariancePrior:
    log_var: float
    df: int


@dataclasses.dataclass(frozen=True)
class PriorFile:
    cpu_type: str
    entries: dict[str, VariancePrior]


@dataclasses.dataclass(frozen=True)
class SampleRun:
    path: Path
    cpu_type: str
    load: str
    measuring_thread: str
    wall: dict[str, float]
    cycles: dict[str, float]
    adaptive_tier: int | None = None


@dataclasses.dataclass(frozen=True)
class AllowRule:
    host: str
    cell: str
    max_ratio: float
    reason: str


@dataclasses.dataclass(frozen=True)
class GateManifest:
    release: str
    required_hosts: list[str]
    allows: list[AllowRule]


def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (tiny if abs(d) < tiny else d)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (
            m * (b - m) * x / ((qam + m2) * (a + m2)),
            -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2)),
        ):
            d = 1.0 + aa * d
            d = 1.0 / (tiny if abs(d) < tiny else d)
            c = 1.0 + aa / c
            c = tiny if abs(c) < tiny else c
            h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return h


def _incomplete_beta(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_two_sided(t: float, df: float) -> float:
    if df <= 0.0:
        return 1.0
    return _incomplete_beta(0.5 * df, 0.5, df / (df + t * t))


def parse_samples_tsv(path: Path) -> SampleRun:
    """Parse a v10 bench-hashes samples TSV into wall ns/unit and cycles/unit means."""
    cpu_type = ""
    load = ""
    measuring_thread = ""
    adaptive_tier: int | None = None
    wall: dict[str, float] = {}
    cycles: dict[str, float] = {}
    with path.open(encoding="utf-8") as fh:
        first = fh.readline().rstrip("\r\n")
        if first != "# bench-hashes samples v10":
            raise ValueError(f"{path}: expected v10 samples header, got {first!r}")
        for raw in fh:
            line = raw.rstrip("\r\n")
            if not line:
                continue
            if line.startswith("# "):
                if ":" in line:
                    k, v = line[2:].split(":", 1)
                    k = k.strip()
                    v = v.strip()
                    if k == "cpu type":
                        if not v:
                            raise ValueError(f"{path}: empty `# cpu type:` header")
                        if cpu_type:
                            raise ValueError(f"{path}: duplicate `# cpu type:` header")
                        cpu_type = v
                    elif k == "load":
                        if not v:
                            raise ValueError(f"{path}: empty `# load:` header")
                        if load:
                            raise ValueError(f"{path}: duplicate `# load:` header")
                        load = v
                    elif k == "measuring thread":
                        measuring_thread = v
                    elif k == "adaptive tier":
                        if adaptive_tier is not None:
                            raise ValueError(f"{path}: duplicate `# adaptive tier:` header")
                        if not v.isascii() or not v.isdigit():
                            raise ValueError(f"{path}: invalid `# adaptive tier:` value {v!r}")
                        tier = int(v)
                        if tier not in ADAPTIVE_TIERS:
                            raise ValueError(
                                f"{path}: `# adaptive tier:` must be one of {ADAPTIVE_TIERS}, got {tier}"
                            )
                        adaptive_tier = tier
                continue
            if line.startswith("#") or line.startswith("contender\t"):
                continue
            fields = line.split("\t")
            if len(fields) != 11:
                raise ValueError(f"{path}: expected 11 fields, got {len(fields)}")
            key = "|".join(fields[:4])
            if key in wall:
                raise ValueError(f"{path}: duplicate sample row for {key}")
            num = 0
            den = 0
            for tok in fields[5].split(","):
                a, b = tok.split("/", 1)
                num += int(a)
                den += int(b)
            if num <= 0 or den <= 0:
                raise ValueError(f"{path}: non-positive sample totals for {key}")
            wall[key] = num / den
            if fields[9] != "-":
                cyc_total = 0
                for tok in fields[9].split(","):
                    parts = tok.split(":")
                    if len(parts) == 10:
                        cyc_total += int(parts[1]) + int(parts[6])
                if cyc_total > 0:
                    cycles[key] = cyc_total / den
    if not cpu_type:
        raise ValueError(f"{path}: missing `# cpu type:` header")
    return SampleRun(
        path=path,
        cpu_type=cpu_type,
        load=load,
        measuring_thread=measuring_thread,
        wall=wall,
        cycles=cycles,
        adaptive_tier=adaptive_tier,
    )


def parse_prior_tsv(path: Path) -> PriorFile:
    """Parse a `# bench-hashes variance-prior v1` TSV produced by `bench-hashes prior`."""
    cpu_type = ""
    columns = False
    entries: dict[str, VariancePrior] = {}
    with path.open(encoding="utf-8") as fh:
        first = fh.readline().rstrip("\r\n")
        if first != PRIOR_VERSION:
            raise ValueError(f"{path}: expected {PRIOR_VERSION!r}, got {first!r}")
        for raw in fh:
            line = raw.rstrip("\r\n")
            if not line:
                continue
            if line.startswith("# "):
                if columns:
                    raise ValueError(f"{path}: header after column row")
                if line.startswith("# cpu type: "):
                    val = line[len("# cpu type: "):].strip()
                    if not val:
                        raise ValueError(f"{path}: empty `# cpu type:` header")
                    if cpu_type:
                        raise ValueError(f"{path}: duplicate `# cpu type:` header")
                    cpu_type = val
                continue
            if line.startswith("#"):
                raise ValueError(f"{path}: malformed header line {line!r}")
            if not columns:
                if line != PRIOR_COLUMNS:
                    raise ValueError(f"{path}: expected column header {PRIOR_COLUMNS!r}")
                columns = True
                continue
            parts = line.split("\t")
            if len(parts) != 4:
                raise ValueError(f"{path}: expected 4 columns, got {len(parts)}")
            cell = parts[0]
            cell_parts = cell.split("|")
            if len(cell_parts) != 4 or any(not p for p in cell_parts):
                raise ValueError(f"{path}: malformed cell key {cell!r}")
            df = int(parts[1])
            log_var = float(parts[2])
            log_sd = float(parts[3])
            if df <= 0 or not math.isfinite(log_var) or log_var < 0.0:
                raise ValueError(f"{path}: invalid prior row for {cell}")
            if not math.isfinite(log_sd) or log_sd < 0.0 or abs(log_sd - math.sqrt(log_var)) > 1e-5:
                raise ValueError(f"{path}: inconsistent log_sd for {cell}")
            if cell in entries:
                raise ValueError(f"{path}: duplicate cell {cell}")
            entries[cell] = VariancePrior(log_var=log_var, df=df)
    if not columns or not cpu_type:
        raise ValueError(f"{path}: incomplete variance prior file")
    return PriorFile(cpu_type=cpu_type, entries=entries)


def parse_manifest(path: Path) -> GateManifest:
    """Strictly parse a `release-gate.toml` trade-off manifest."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    allowed_top = {"version", "release", "required_hosts", "allow"}
    extra_top = set(data) - allowed_top
    if extra_top:
        raise ValueError(f"{path}: unknown top-level keys: {sorted(extra_top)}")
    version = data.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version != 1:
        raise ValueError(f"{path}: manifest version must be 1, got {version!r}")
    release = data.get("release")
    if not isinstance(release, str) or not release.strip():
        raise ValueError(f"{path}: `release` must be a non-empty string")
    req = data.get("required_hosts")
    if (
        not isinstance(req, list)
        or not req
        or not all(isinstance(h, str) and h.strip() for h in req)
        or len(set(req)) != len(req)
    ):
        raise ValueError(f"{path}: `required_hosts` must be a non-empty list of unique host names")

    allows: list[AllowRule] = []
    seen_rules: set[tuple[str, str]] = set()
    for idx, raw in enumerate(data.get("allow", [])):
        if not isinstance(raw, dict):
            raise ValueError(f"{path}: allow[{idx}] must be a table")
        extra = set(raw) - {"host", "cell", "max_ratio", "reason"}
        if extra:
            raise ValueError(f"{path}: allow[{idx}] has unknown keys: {sorted(extra)}")
        host = raw.get("host")
        cell = raw.get("cell")
        max_ratio = raw.get("max_ratio")
        reason = raw.get("reason")
        if not isinstance(host, str) or not host.strip():
            raise ValueError(f"{path}: allow[{idx}].host must be a non-empty string")
        if host != "*" and host not in req:
            raise ValueError(f"{path}: allow[{idx}].host {host!r} is not in required_hosts")
        if not isinstance(cell, str) or not cell.strip():
            raise ValueError(f"{path}: allow[{idx}].cell must be a non-empty string")
        if (
            isinstance(max_ratio, bool)
            or not isinstance(max_ratio, (int, float))
            or not math.isfinite(max_ratio)
            or float(max_ratio) <= 1.0
        ):
            raise ValueError(f"{path}: allow[{idx}].max_ratio must be finite and > 1.0")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"{path}: allow[{idx}].reason must be non-empty")
        key = (host, cell)
        if key in seen_rules:
            raise ValueError(f"{path}: duplicate allow rule for ({host!r}, {cell!r})")
        seen_rules.add(key)
        allows.append(AllowRule(host=host, cell=cell, max_ratio=float(max_ratio), reason=reason.strip()))
    return GateManifest(release=release.strip(), required_hosts=list(req), allows=allows)


def judge_pairs(
    pairs_by_cell: dict[str, list[tuple[float, float]]],
    prior: PriorFile | None = None,
    q: float = DEFAULT_Q,
    margin: float = DEFAULT_MARGIN,
) -> dict[str, tuple[str, float]]:
    """Judge paired (old, new) means via BH-FDR + conservative eb_cap20 moderation.

    Deduplicates identical measurement series (matching `judge_once` for owned/lent
    twins) so FDR counts each distinct measurement once.
    """
    keys = sorted(pairs_by_cell)
    if not keys:
        return {}
    unique_series: list[tuple[tuple[float, float], ...]] = []
    unique_priors: list[VariancePrior | None] = []
    series_idx: dict[tuple[tuple[tuple[float, float], ...], VariancePrior | None], int] = {}
    key_to_uid: list[int] = []
    for k in keys:
        seq = tuple(pairs_by_cell[k])
        if len(seq) < 3:
            raise ValueError(f"{k}: need at least 3 pairs, got {len(seq)}")
        pr = prior.entries.get(k) if prior is not None else None
        dedup_key = (seq, pr)
        uid = series_idx.get(dedup_key)
        if uid is None:
            uid = len(unique_series)
            series_idx[dedup_key] = uid
            unique_series.append(seq)
            unique_priors.append(pr)
        key_to_uid.append(uid)

    tested: list[tuple[float, float]] = []
    for seq, pr in zip(unique_series, unique_priors):
        diffs = [math.log(new / old) for old, new in seq]
        n = len(diffs)
        mu = sum(diffs) / n
        df_obs = n - 1.0
        var = sum((x - mu) ** 2 for x in diffs) / df_obs
        if pr is not None and pr.df >= PRIOR_MIN_DF and pr.log_var > 0.0 and pr.log_var >= var:
            d0 = float(min(pr.df, PRIOR_MAX_DF))
            eff_var = (d0 * pr.log_var + df_obs * var) / (d0 + df_obs)
            eff_df = d0 + df_obs
        else:
            eff_var = var
            eff_df = df_obs
        if eff_var == 0.0:
            p = 1.0 if mu == 0.0 else 0.0
        else:
            p = t_two_sided(mu / math.sqrt(eff_var / n), eff_df)
        tested.append((p, math.exp(mu)))

    m = len(tested)
    order = sorted(range(m), key=lambda i: tested[i][0])
    passed = 0
    for rank, idx in enumerate(order, 1):
        if tested[idx][0] <= q * rank / m:
            passed = rank
    verdicts = ["level"] * m
    for idx in order[:passed]:
        ratio = tested[idx][1]
        if ratio > 1.0 + margin:
            verdicts[idx] = "slower"
        elif ratio < 1.0 - margin:
            verdicts[idx] = "faster"
    return {k: (verdicts[uid], tested[uid][1]) for k, uid in zip(keys, key_to_uid)}


def _acceptable_load(load: str) -> bool:
    return load.startswith("quiet") or load.startswith("not measured")


def _parse_run_filename(path: Path) -> tuple[int, bool] | None:
    """Parse `run-<N>-old.tsv` / `run-<N>-new.tsv` into `(run_num, is_old)`."""
    name = path.name
    if name.startswith("run-") and name.endswith("-old.tsv"):
        mid, is_old = name[len("run-") : -len("-old.tsv")], True
    elif name.startswith("run-") and name.endswith("-new.tsv"):
        mid, is_old = name[len("run-") : -len("-new.tsv")], False
    else:
        return None
    if not mid or not mid.isascii() or not mid.isdigit():
        raise ValueError(f"{path.parent}: malformed run filename {name!r}")
    num = int(mid)
    if num < 1:
        raise ValueError(f"{path.parent}: run number must be >= 1 in {name!r}")
    return num, is_old


def _match_pair_files(stage_dir: Path) -> list[tuple[Path, Path]]:
    """Match `run-<N>-old.tsv` and `run-<N>-new.tsv` strictly by pair slot `(N - 1) // 2`."""
    if not stage_dir.is_dir():
        raise ValueError(f"{stage_dir}: stage path is not a directory")
    olds: dict[int, tuple[int, Path]] = {}
    news: dict[int, tuple[int, Path]] = {}
    for entry in sorted(stage_dir.iterdir()):
        if entry.is_dir():
            continue
        parsed = _parse_run_filename(entry)
        if parsed is None:
            continue
        num, is_old = parsed
        slot = (num - 1) // 2
        bucket = olds if is_old else news
        if slot in bucket:
            side = "old" if is_old else "new"
            raise ValueError(f"{stage_dir}: duplicate {side} run in pair slot {slot + 1} ({entry.name})")
        bucket[slot] = (num, entry)
    if set(olds) != set(news):
        raise ValueError(
            f"{stage_dir}: mismatched old/new run pair slots "
            f"(old={sorted(olds)}, new={sorted(news)})"
        )
    if len(olds) < 3:
        raise ValueError(f"{stage_dir}: need >= 3 matched old/new pairs (got {len(olds)})")
    matched: list[tuple[Path, Path]] = []
    for slot in sorted(olds):
        old_num, old_p = olds[slot]
        new_num, new_p = news[slot]
        if old_num == new_num:
            raise ValueError(f"{stage_dir}: old and new share run number {old_num} in pair slot {slot + 1}")
        matched.append((old_p, new_p))
    return matched


def load_paired_stage(stage_dir: Path, prior: PriorFile | None) -> tuple[str, dict[str, tuple[str, float]]]:
    """Read and judge one stage directory (`run-*-old.tsv` + `run-*-new.tsv`).

    Fails closed on mismatched run-ID pair slots, non-quiet load, CPU mismatches,
    any cell missing from a base pair, or malformed adaptive extra-pair tiers
    (`# adaptive tier: <T>`).
    """
    matched = _match_pair_files(stage_dir)
    cpu: str | None = None
    base_cells: set[str] | None = None
    base_pair_count = 0
    tier_cells: dict[int, set[str]] = {}
    pairs_by_cell: dict[str, list[tuple[float, float]]] = {}
    for old_p, new_p in matched:
        old_run = parse_samples_tsv(old_p)
        new_run = parse_samples_tsv(new_p)
        if old_run.adaptive_tier != new_run.adaptive_tier:
            raise ValueError(
                f"{stage_dir}: mismatched `# adaptive tier:` between "
                f"{old_p.name} ({old_run.adaptive_tier!r}) and {new_p.name} ({new_run.adaptive_tier!r})"
            )
        tier = old_run.adaptive_tier
        for run in (old_run, new_run):
            if not _acceptable_load(run.load):
                raise ValueError(f"{run.path}: non-quiet load {run.load!r}")
            if cpu is None:
                cpu = run.cpu_type
            elif cpu != run.cpu_type:
                raise ValueError(f"{run.path}: CPU mismatch ({cpu!r} vs {run.cpu_type!r})")
            if not run.wall:
                raise ValueError(f"{run.path}: contains 0 sample rows")
        old_cells = set(old_run.wall)
        new_cells = set(new_run.wall)
        if old_cells != new_cells:
            missing = sorted(old_cells - new_cells)
            extra = sorted(new_cells - old_cells)
            raise ValueError(
                f"{new_run.path}: cell set differs from paired {old_p.name} "
                f"(missing={missing[:5]}, extra={extra[:5]})"
            )
        if tier is None:
            base_pair_count += 1
            if base_cells is None:
                base_cells = old_cells
            elif old_cells != base_cells:
                missing = sorted(base_cells - old_cells)
                extra = sorted(old_cells - base_cells)
                raise ValueError(
                    f"{old_run.path}: base cell set differs from earlier runs "
                    f"(missing={missing[:5]}, extra={extra[:5]})"
                )
        else:
            if tier not in tier_cells:
                tier_cells[tier] = old_cells
            elif old_cells != tier_cells[tier]:
                missing = sorted(tier_cells[tier] - old_cells)
                extra = sorted(old_cells - tier_cells[tier])
                raise ValueError(
                    f"{old_run.path}: adaptive tier {tier} cell set differs from earlier tier runs "
                    f"(missing={missing[:5]}, extra={extra[:5]})"
                )
        for cell in old_cells:
            pairs_by_cell.setdefault(cell, []).append((old_run.wall[cell], new_run.wall[cell]))
    if base_pair_count < 3 or base_cells is None:
        raise ValueError(f"{stage_dir}: need >= 3 base old/new pairs (got {base_pair_count})")
    for tier, cells in sorted(tier_cells.items()):
        if tier <= base_pair_count:
            raise ValueError(
                f"{stage_dir}: adaptive tier {tier} does not exceed base pair count {base_pair_count}"
            )
        extra = sorted(cells - base_cells)
        if extra:
            raise ValueError(
                f"{stage_dir}: adaptive tier {tier} contains cells absent from base pairs ({extra[:5]})"
            )
    if ADAPTIVE_MED_PAIRS in tier_cells and ADAPTIVE_HIGH_PAIRS in tier_cells:
        not_nested = sorted(tier_cells[ADAPTIVE_HIGH_PAIRS] - tier_cells[ADAPTIVE_MED_PAIRS])
        if not_nested:
            raise ValueError(
                f"{stage_dir}: adaptive tier {ADAPTIVE_HIGH_PAIRS} contains cells absent from tier "
                f"{ADAPTIVE_MED_PAIRS} ({not_nested[:5]})"
            )
    for cell in sorted(base_cells):
        expected = max((t for t, cs in tier_cells.items() if cell in cs), default=base_pair_count)
        got = len(pairs_by_cell[cell])
        if got != expected:
            raise ValueError(
                f"{stage_dir}: cell {cell} has {got} pairs (expected exact {expected})"
            )
    assert cpu is not None
    if prior is not None:
        if prior.cpu_type != cpu:
            raise ValueError(f"variance prior CPU {prior.cpu_type!r} does not match {stage_dir} CPU {cpu!r}")
        if tier_cells:
            for cell in sorted(base_cells):
                needed = adaptive_target_pairs(prior.entries.get(cell), base_pair_count)
                got = len(pairs_by_cell[cell])
                if got < needed:
                    raise ValueError(
                        f"{stage_dir}: adaptive cell {cell} has {got} pairs, below prior target {needed}"
                    )
    return cpu, judge_pairs(pairs_by_cell, prior=prior)


def evaluate_gate(
    manifest: GateManifest,
    host_dirs: dict[str, Path],
    host_priors: dict[str, PriorFile] | None = None,
) -> tuple[bool, list[str]]:
    """Run the fail-closed release gate. Returns `(passed, report_lines)`."""
    host_priors = host_priors or {}
    lines: list[str] = [f"# Release Gate: {manifest.release}", ""]
    passed = True
    used_rules: set[tuple[str, str]] = set()
    rule_lookup = {(r.host, r.cell): r for r in manifest.allows}

    for host in manifest.required_hosts:
        if host not in host_dirs:
            passed = False
            lines.append(f"- **BLOCKED** `{host}`: missing required host run directory")
            continue
        stage1_dir = host_dirs[host]
        prior = host_priors.get(host)
        try:
            cpu, verdicts = load_paired_stage(stage1_dir, prior)
            stage2_dir = stage1_dir / "second"
            if stage2_dir.exists() or stage2_dir.is_symlink():
                cpu2, v2 = load_paired_stage(stage2_dir, prior)
                if cpu2 != cpu:
                    raise ValueError(f"{stage2_dir}: CPU mismatch ({cpu!r} vs {cpu2!r})")
                # Fail-closed adjudication: Stage 2 confirms Stage-1 level suspects and
                # never clears a cell already confirmed `slower` in Stage 1.
                for cell, (verdict2, ratio2) in v2.items():
                    prev = verdicts.get(cell)
                    if prev is not None and prev[0] == "slower":
                        if verdict2 == "slower":
                            verdicts[cell] = ("slower", max(prev[1], ratio2))
                    else:
                        verdicts[cell] = (verdict2, ratio2)
        except ValueError as err:
            passed = False
            lines.append(f"- **BLOCKED** `{host}`: {err}")
            continue

        slower = sorted((cell, ratio) for cell, (v, ratio) in verdicts.items() if v == "slower")
        blocked_cells: list[str] = []
        approved_cells: list[str] = []
        for cell, ratio in slower:
            rule = rule_lookup.get((host, cell)) or rule_lookup.get(("*", cell))
            if rule is None:
                passed = False
                blocked_cells.append(f"`{cell}` (x{ratio:.3f}, no `[[allow]]` rule)")
            elif ratio > rule.max_ratio:
                passed = False
                used_rules.add((rule.host, rule.cell))
                blocked_cells.append(
                    f"`{cell}` (x{ratio:.3f} exceeds cap x{rule.max_ratio:.3f}: {rule.reason})"
                )
            else:
                used_rules.add((rule.host, rule.cell))
                approved_cells.append(
                    f"`{cell}` (x{ratio:.3f} <= x{rule.max_ratio:.3f}: {rule.reason})"
                )

        if blocked_cells:
            lines.append(f"- **BLOCKED** `{host}` ({cpu}, {len(verdicts)} cells): {len(blocked_cells)} unapproved slowdown(s)")
            for b in blocked_cells:
                lines.append(f"  - BLOCKED: {b}")
        else:
            status = f"{len(approved_cells)} approved trade-off(s)" if approved_cells else "0 slower cells"
            lines.append(f"- **PASS** `{host}` ({cpu}, {len(verdicts)} cells): {status}")
        for a in approved_cells:
            lines.append(f"  - APPROVED: {a}")

    stale = [r for r in manifest.allows if (r.host, r.cell) not in used_rules]
    if stale:
        lines.append("")
        lines.append(f"Note: {len(stale)} manifest allow rule(s) were not triggered in this check.")

    lines.append("")
    lines.append(f"**Gate verdict: {'PASS' if passed else 'BLOCKED'}**")
    return passed, lines


@dataclasses.dataclass(frozen=True)
class ScreenSuspect:
    cell: str
    metric: str
    raw_ratio: float
    detrended_ratio: float
    z_score: float
    sd_single: float


def screen_against_baseline(
    baseline: SampleRun,
    candidate: SampleRun,
    prior: PriorFile | None = None,
    *,
    contender_prefix: str = "blake3-servil",
    margin: float = DEFAULT_MARGIN,
    z_threshold: float = 2.5,
    top: int = 12,
) -> tuple[list[str], list[ScreenSuspect]]:
    """Screen one candidate TSV against a historical baseline TSV on the same CPU.

    Uses hardware cycles directly when both runs carry cycle counts (immune to
    clock-state differences such as pinned CPU 0 vs unpinned turbo cores), and
    falls back to group-median-detrended wall time otherwise.
    """
    if not math.isfinite(margin) or margin <= 0.0:
        raise ValueError(f"margin must be finite and > 0, got {margin!r}")
    if not math.isfinite(z_threshold) or z_threshold <= 0.0:
        raise ValueError(f"z_threshold must be finite and > 0, got {z_threshold!r}")
    if isinstance(top, bool) or top <= 0:
        raise ValueError(f"top must be a positive integer, got {top!r}")
    if baseline.cpu_type != candidate.cpu_type:
        raise ValueError(
            f"CPU mismatch: baseline is {baseline.cpu_type!r}, candidate is {candidate.cpu_type!r}"
        )
    if prior is not None and prior.cpu_type != candidate.cpu_type:
        raise ValueError(
            f"prior CPU {prior.cpu_type!r} does not match candidate CPU {candidate.cpu_type!r}"
        )
    warnings: list[str] = []
    if baseline.measuring_thread != candidate.measuring_thread:
        warnings.append(
            f"pinning differs between baseline ({baseline.measuring_thread or 'unpinned'!r}) "
            f"and candidate ({candidate.measuring_thread or 'unpinned'!r}); "
            "using cycles where available and group-median-detrended wall otherwise"
        )

    common = sorted(
        k for k in (set(baseline.wall) & set(candidate.wall)) if k.startswith(contender_prefix)
    )
    if not common:
        raise ValueError(
            f"no common cells starting with {contender_prefix!r} between "
            f"{baseline.path} and {candidate.path}"
        )
    # Compute per-(contender, use_case) median log wall ratio to detrend uniform clock shifts.
    by_group: dict[tuple[str, str], list[float]] = {}
    for k in common:
        parts = k.split("|")
        by_group.setdefault((parts[0], parts[2]), []).append(
            math.log(candidate.wall[k] / baseline.wall[k])
        )
    group_med = {g: statistics.median(vals) for g, vals in by_group.items()}

    suspects: list[ScreenSuspect] = []
    for k in common:
        parts = k.split("|")
        # Hardware cycles are spin-wait-free on single-threaded solo cells; on
        # multithreaded (-mt) or shared scenarios the calling thread spins while
        # waiting for workers, so use group-median-detrended wall time there.
        use_cycles = (
            parts[1] == "solo"
            and not parts[0].endswith("-mt")
            and k in baseline.cycles
            and k in candidate.cycles
        )
        if use_cycles:
            raw_log = math.log(candidate.cycles[k] / baseline.cycles[k])
            detrended_log = raw_log
            metric = "cycles"
        else:
            raw_log = math.log(candidate.wall[k] / baseline.wall[k])
            # Only subtract positive uniform group shifts (e.g. lower clock state);
            # a group that got genuinely faster must never flip a faster cell into a suspect.
            detrended_log = raw_log - max(0.0, group_med[(parts[0], parts[2])])
            metric = "wall-detrended"
        pr = prior.entries.get(k) if prior is not None else None
        if pr is not None and pr.df >= PRIOR_MIN_DF:
            sd_single = max(math.sqrt(pr.log_var), 0.01)
        else:
            sd_single = 0.05
        z = detrended_log / sd_single
        if raw_log >= math.log(1.0 + margin) and detrended_log >= math.log(1.0 + margin) and z >= z_threshold:
            suspects.append(
                ScreenSuspect(
                    cell=k,
                    metric=metric,
                    raw_ratio=math.exp(raw_log),
                    detrended_ratio=math.exp(detrended_log),
                    z_score=z,
                    sd_single=sd_single,
                )
            )
    suspects.sort(key=lambda s: (-s.z_score, -s.detrended_ratio, s.cell))
    return warnings, suspects[:top]


def _parse_kv(items: list[str], flag: str) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"{flag}: expected HOST=PATH, got {item!r}")
        host, path = item.split("=", 1)
        host = host.strip()
        if not host or not path.strip():
            raise ValueError(f"{flag}: expected HOST=PATH, got {item!r}")
        if host in out:
            raise ValueError(f"{flag}: duplicate host {host!r}")
        out[host] = Path(path)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gate = sub.add_parser("gate", help="fail-closed multi-host release gate")
    p_gate.add_argument("--manifest", required=True, type=Path, help="TOML release-gate manifest")
    p_gate.add_argument(
        "--run",
        action="append",
        required=True,
        help="HOST=KEPT_DIR pair (repeatable, one per required host)",
    )
    p_gate.add_argument(
        "--prior",
        action="append",
        default=[],
        help="optional HOST=PRIOR_TSV conservative EB variance prior",
    )

    p_screen = sub.add_parser("screen", help="apples-to-apples historical baseline screener")
    p_screen.add_argument("--baseline", required=True, type=Path, help="historical baseline TSV")
    p_screen.add_argument("--candidate", required=True, type=Path, help="new candidate TSV")
    p_screen.add_argument("--prior", type=Path, default=None, help="optional host variance prior TSV")
    p_screen.add_argument("--top", type=int, default=12, help="max suspects to report (default: 12)")
    p_screen.add_argument("--z-threshold", type=float, default=2.5, help="minimum z-score (default: 2.5)")
    p_screen.add_argument("--margin", type=float, default=0.05, help="minimum slowdown margin (default: 0.05)")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "gate":
            manifest = parse_manifest(args.manifest)
            host_dirs = _parse_kv(args.run, "--run")
            prior_paths = _parse_kv(args.prior, "--prior")
            host_priors = {h: parse_prior_tsv(p) for h, p in prior_paths.items()}
            ok, report = evaluate_gate(manifest, host_dirs, host_priors)
            print("\n".join(report))
            return 0 if ok else 1

        baseline = parse_samples_tsv(args.baseline)
        candidate = parse_samples_tsv(args.candidate)
        prior = parse_prior_tsv(args.prior) if args.prior is not None else None
        warnings, suspects = screen_against_baseline(
            baseline,
            candidate,
            prior=prior,
            margin=args.margin,
            z_threshold=args.z_threshold,
            top=args.top,
        )
    except (ValueError, OSError) as err:
        print(f"release-gate error: {err}", file=sys.stderr)
        return 2
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    if not suspects:
        print("screen: 0 suspects above threshold (no targeted paired verification needed)")
        return 0
    print(f"screen: {len(suspects)} suspect(s) for targeted paired verification:")
    for s in suspects:
        print(
            f"  z={s.z_score:5.1f}  x{s.detrended_ratio:.3f} (raw x{s.raw_ratio:.3f}, "
            f"{s.metric}, sd={100*s.sd_single:.1f}%)  {s.cell}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
