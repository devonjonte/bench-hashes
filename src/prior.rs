//! Per-host historical variance priors (`# bench-hashes variance-prior v1`)
//! pooled from archived paired runs (`run-*-old.tsv` / `run-*-new.tsv`) on
//! the same CPU, feeding [`clocks::summary::discoveries_with_priors`].

use crate::*;
use clocks::summary::VariancePrior;
use std::collections::BTreeMap;
use std::fmt::Write as _;
use std::path::{Path, PathBuf};

pub(crate) const PRIOR_VERSION: &str = "# bench-hashes variance-prior v1";
pub(crate) const PRIOR_COLUMNS: &str = "cell\tdf\tlog_var\tlog_sd";

/// Parsed per-host variance prior table.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct VariancePriorFile {
    pub(crate) cpu_type: String,
    pub(crate) pooled_pairs: usize,
    pub(crate) pooled_runs: usize,
    pub(crate) entries: BTreeMap<String, VariancePrior>,
}

impl VariancePriorFile {
    pub(crate) fn format_tsv(&self) -> String {
        let mut out = String::new();
        writeln!(out, "{PRIOR_VERSION}").unwrap();
        writeln!(out, "# cpu type: {}", self.cpu_type).unwrap();
        writeln!(
            out,
            "# pooled: {} pairs across {} paired runs",
            self.pooled_pairs, self.pooled_runs
        )
        .unwrap();
        writeln!(out, "{PRIOR_COLUMNS}").unwrap();
        for (cell, prior) in &self.entries {
            writeln!(
                out,
                "{cell}\t{}\t{:.12e}\t{:.6}",
                prior.df,
                prior.log_var,
                prior.log_var.sqrt()
            )
            .unwrap();
        }
        out
    }

    pub(crate) fn parse(text: &str, path: &str) -> Self {
        let mut lines = text.lines();
        assert_eq!(
            lines.next(),
            Some(PRIOR_VERSION),
            "{path}: variance prior file must begin with {PRIOR_VERSION:?}"
        );
        let mut cpu_type: Option<String> = None;
        let mut pooled_pairs = 0usize;
        let mut pooled_runs = 0usize;
        let mut columns = false;
        let mut entries = BTreeMap::new();
        for line in lines {
            if line.is_empty() {
                continue;
            }
            if let Some(rest) = line.strip_prefix("# ") {
                assert!(!columns, "{path}: header line after column row: {line}");
                if let Some(cpu) = rest.strip_prefix("cpu type: ") {
                    let cpu = cpu.trim().to_owned();
                    assert!(!cpu.is_empty(), "{path}: empty `# cpu type:` header");
                    assert!(
                        cpu_type.replace(cpu).is_none(),
                        "{path}: duplicate `# cpu type:` header"
                    );
                } else if let Some(pooled) = rest.strip_prefix("pooled: ") {
                    let words: Vec<&str> = pooled.split_whitespace().collect();
                    assert!(
                        words.len() == 6
                            && words[1] == "pairs"
                            && words[2] == "across"
                            && words[4] == "paired"
                            && words[5] == "runs",
                        "{path}: malformed `# pooled:` header: {line}"
                    );
                    pooled_pairs = words[0].parse().unwrap_or_else(|_| {
                        panic!("{path}: invalid pooled pair count in `{line}`")
                    });
                    pooled_runs = words[3]
                        .parse()
                        .unwrap_or_else(|_| panic!("{path}: invalid pooled run count in `{line}`"));
                } else {
                    panic!("{path}: unknown header line: {line}");
                }
                continue;
            }
            if line.starts_with('#') {
                panic!("{path}: malformed header line: {line}");
            }
            if !columns {
                assert_eq!(
                    line, PRIOR_COLUMNS,
                    "{path}: expected column row {PRIOR_COLUMNS:?}"
                );
                columns = true;
                continue;
            }
            let fields: Vec<&str> = line.split('\t').collect();
            assert_eq!(
                fields.len(),
                4,
                "{path}: expected 4 tab-separated fields: {line}"
            );
            let cell = fields[0].to_owned();
            assert!(
                cell.split('|').count() == 4 && cell.split('|').all(|part| !part.is_empty()),
                "{path}: malformed cell key {cell:?}"
            );
            let df: usize = fields[1]
                .parse()
                .ok()
                .filter(|&d| d > 0)
                .unwrap_or_else(|| {
                    panic!("{path}: invalid positive df for {cell}: {:?}", fields[1])
                });
            let log_var: f64 = fields[2]
                .parse()
                .ok()
                .filter(|v: &f64| v.is_finite() && *v >= 0.0)
                .unwrap_or_else(|| {
                    panic!(
                        "{path}: invalid non-negative log_var for {cell}: {:?}",
                        fields[2]
                    )
                });
            let log_sd: f64 = fields[3]
                .parse()
                .ok()
                .filter(|v: &f64| v.is_finite() && *v >= 0.0)
                .unwrap_or_else(|| {
                    panic!(
                        "{path}: invalid non-negative log_sd for {cell}: {:?}",
                        fields[3]
                    )
                });
            assert!(
                (log_sd - log_var.sqrt()).abs() <= 1e-5,
                "{path}: log_sd ({log_sd}) does not match sqrt(log_var) ({}) for {cell}",
                log_var.sqrt()
            );
            assert!(
                entries
                    .insert(cell.clone(), VariancePrior { log_var, df })
                    .is_none(),
                "{path}: duplicate cell {cell} in variance prior"
            );
        }
        assert!(columns, "{path}: missing column row {PRIOR_COLUMNS:?}");
        let cpu_type = cpu_type
            .filter(|c| !c.is_empty())
            .unwrap_or_else(|| panic!("{path}: missing `# cpu type:` header"));
        Self {
            cpu_type,
            pooled_pairs,
            pooled_runs,
            entries,
        }
    }

    pub(crate) fn read(path: &Path) -> Self {
        let display = path.display().to_string();
        let text = fs::read_to_string(path)
            .unwrap_or_else(|e| panic!("cannot read variance prior {display}: {e}"));
        Self::parse(&text, &display)
    }

    pub(crate) fn verify_cpu(&self, observed_cpu: &str, path: &Path) {
        assert_eq!(
            self.cpu_type,
            observed_cpu,
            "variance prior {} is for CPU {:?}, not {:?}",
            path.display(),
            self.cpu_type,
            observed_cpu
        );
    }

    pub(crate) fn lookup_for(&self, keys: &[String]) -> Vec<Option<VariancePrior>> {
        keys.iter().map(|k| self.entries.get(k).copied()).collect()
    }
}

pub(crate) fn header_cpu_type(file: &SamplesFile) -> Option<&str> {
    file.headers
        .iter()
        .find(|(k, _)| k == "cpu type")
        .map(|(_, v)| v.as_str())
}

/// Recursively discover directories containing paired `run-*-old.tsv` and
/// `run-*-new.tsv` files, skipping `retried/` diagnostic directories.
fn collect_paired_dirs(root: &Path, out: &mut Vec<PathBuf>) {
    let entries = match fs::read_dir(root) {
        Ok(e) => e,
        Err(e) => panic!("cannot read {}: {e}", root.display()),
    };
    let mut has_old = false;
    let mut has_new = false;
    let mut subdirs = Vec::new();
    for entry in entries.flatten() {
        let path = entry.path();
        let name = entry.file_name();
        let name_str = name.to_string_lossy();
        if path.is_dir() {
            if name_str != "retried" && !name_str.starts_with('.') {
                subdirs.push(path);
            }
        } else if name_str.starts_with("run-") && name_str.ends_with("-old.tsv") {
            has_old = true;
        } else if name_str.starts_with("run-") && name_str.ends_with("-new.tsv") {
            has_new = true;
        }
    }
    if has_old && has_new {
        out.push(root.to_path_buf());
    }
    subdirs.sort();
    for sub in subdirs {
        collect_paired_dirs(&sub, out);
    }
}

/// Parse a `run-<N>-old.tsv` or `run-<N>-new.tsv` filename into `(run_num, is_old)`,
/// returning `None` for unrelated filenames and panicking on malformed `run-*-{old,new}.tsv`.
fn parse_run_filename(name: &str, dir: &Path) -> Option<(usize, bool)> {
    let (mid, is_old) = if let Some(rest) = name
        .strip_prefix("run-")
        .and_then(|s| s.strip_suffix("-old.tsv"))
    {
        (rest, true)
    } else if let Some(rest) = name
        .strip_prefix("run-")
        .and_then(|s| s.strip_suffix("-new.tsv"))
    {
        (rest, false)
    } else {
        return None;
    };
    let num: usize = mid
        .parse()
        .ok()
        .filter(|&n| n >= 1 && mid.bytes().all(|b| b.is_ascii_digit()))
        .unwrap_or_else(|| panic!("{}: malformed run filename {name:?}", dir.display()));
    Some((num, is_old))
}

/// Match `run-<N>-old.tsv` and `run-<N>-new.tsv` files in `dir` strictly by pair slot
/// `(N - 1) / 2` (matching `bench-hashes regress --keep`'s sequential alternating numbering
/// `(2k+1, 2k+2)`), failing closed on duplicate slots, same-ID collisions, or unmatched IDs.
fn match_pair_files(dir: &Path) -> Vec<(PathBuf, PathBuf)> {
    let mut olds: BTreeMap<usize, (usize, PathBuf)> = BTreeMap::new();
    let mut news: BTreeMap<usize, (usize, PathBuf)> = BTreeMap::new();
    for entry in fs::read_dir(dir)
        .unwrap_or_else(|e| panic!("cannot read {}: {e}", dir.display()))
        .flatten()
    {
        let path = entry.path();
        if path.is_dir() {
            continue;
        }
        let name = entry.file_name().to_string_lossy().into_owned();
        let Some((num, is_old)) = parse_run_filename(&name, dir) else {
            continue;
        };
        let slot = (num - 1) / 2;
        let map = if is_old { &mut olds } else { &mut news };
        assert!(
            map.insert(slot, (num, path)).is_none(),
            "{}: duplicate {} run in pair slot {} ({name})",
            dir.display(),
            if is_old { "old" } else { "new" },
            slot + 1
        );
    }
    let old_slots: Vec<usize> = olds.keys().copied().collect();
    let new_slots: Vec<usize> = news.keys().copied().collect();
    assert_eq!(
        old_slots,
        new_slots,
        "{}: mismatched old/new run pair slots (old={old_slots:?}, new={new_slots:?})",
        dir.display()
    );
    let mut matched = Vec::with_capacity(olds.len());
    for (slot, (old_num, old_path)) in olds {
        let (new_num, new_path) = news.remove(&slot).unwrap();
        assert_ne!(
            old_num,
            new_num,
            "{}: old and new share run number {old_num} in pair slot {}",
            dir.display(),
            slot + 1
        );
        matched.push((old_path, new_path));
    }
    matched
}

/// Pool within-run between-layout log-ratio variance across one or more
/// archived paired-run directories for a single CPU model.
pub(crate) fn pool_paired_dirs(roots: &[PathBuf]) -> VariancePriorFile {
    let mut seen_canon = std::collections::BTreeSet::new();
    let mut dirs = Vec::new();
    for root in roots {
        let mut found = Vec::new();
        collect_paired_dirs(root, &mut found);
        for dir in found {
            let canon = fs::canonicalize(&dir)
                .unwrap_or_else(|e| panic!("cannot canonicalize {}: {e}", dir.display()));
            assert!(
                seen_canon.insert(canon.clone()),
                "prior: duplicate or overlapping paired directory {}",
                canon.display()
            );
            dirs.push(canon);
        }
    }
    dirs.sort();
    assert!(
        !dirs.is_empty(),
        "prior: found no paired run directories (run-*-old.tsv + run-*-new.tsv) under the given paths"
    );

    let mut cpu_type: Option<String> = None;
    let mut ss: BTreeMap<String, f64> = BTreeMap::new();
    let mut df: BTreeMap<String, usize> = BTreeMap::new();
    let mut pooled_pairs = 0usize;
    let mut pooled_runs = 0usize;

    for dir in &dirs {
        let pairs = match_pair_files(dir);
        if pairs.len() < 3 {
            continue;
        }

        let mut per_cell: BTreeMap<String, Vec<f64>> = BTreeMap::new();
        let mut valid_pairs = 0usize;
        for (old_path, new_path) in &pairs {
            let old_file = read_samples(old_path.to_str().unwrap());
            let new_file = read_samples(new_path.to_str().unwrap());
            // Skip runs recorded under busy or unavailable load; accept quiet runs
            // and platforms whose load is explicitly `"not measured"` (macOS / Windows).
            let acceptable_load =
                |load: &str| load.starts_with("quiet") || load.starts_with("not measured");
            if !acceptable_load(&old_file.load) || !acceptable_load(&new_file.load) {
                continue;
            }
            for (path, file) in [(old_path, &old_file), (new_path, &new_file)] {
                let cpu = header_cpu_type(file)
                    .unwrap_or_else(|| panic!("{}: missing `# cpu type:` header", path.display()));
                match &cpu_type {
                    None => cpu_type = Some(cpu.to_owned()),
                    Some(prev) => assert_eq!(
                        prev,
                        cpu,
                        "prior: cannot mix different CPUs ({prev:?} vs {cpu:?} in {})",
                        path.display()
                    ),
                }
            }
            let new_map: BTreeMap<String, u128> = cell_means(new_file)
                .into_iter()
                .map(|c| (c.key, c.wall))
                .collect();
            for old_cell in cell_means(old_file) {
                let Some(&new_wall) = new_map.get(&old_cell.key) else {
                    continue;
                };
                if old_cell.wall > 0 && new_wall > 0 {
                    let log_ratio = (new_wall as f64).ln() - (old_cell.wall as f64).ln();
                    per_cell.entry(old_cell.key).or_default().push(log_ratio);
                }
            }
            valid_pairs += 1;
        }
        if valid_pairs < 3 {
            continue;
        }
        pooled_runs += 1;
        pooled_pairs += valid_pairs;
        for (cell, diffs) in per_cell {
            let n = diffs.len();
            if n < 3 {
                continue;
            }
            let mu = diffs.iter().sum::<f64>() / n as f64;
            let s = diffs.iter().map(|d| (d - mu) * (d - mu)).sum::<f64>();
            *ss.entry(cell.clone()).or_insert(0.0) += s;
            *df.entry(cell).or_insert(0) += n - 1;
        }
    }

    let cpu_type = cpu_type.expect("prior: no quiet paired runs with >= 3 pairs found");
    assert!(
        pooled_runs > 0 && !df.is_empty(),
        "prior: no cells with >= 3 quiet pairs found across qualifying runs"
    );
    let entries = df
        .into_iter()
        .map(|(cell, d)| {
            let log_var = ss[&cell] / d as f64;
            (cell, VariancePrior { log_var, df: d })
        })
        .collect();
    VariancePriorFile {
        cpu_type,
        pooled_pairs,
        pooled_runs,
        entries,
    }
}

pub(crate) fn command(arguments: &[String]) {
    let usage = "usage: bench-hashes prior [--out FILE] DIR...";
    let mut out_path: Option<PathBuf> = None;
    let mut dirs: Vec<PathBuf> = Vec::new();
    let mut it = arguments.iter();
    while let Some(arg) = it.next() {
        match arg.as_str() {
            "--out" => {
                let path = it
                    .next()
                    .unwrap_or_else(|| panic!("--out needs a path\n{usage}"));
                out_path = Some(PathBuf::from(path));
            }
            other if other.starts_with("--") => panic!("unknown option {other}\n{usage}"),
            dir => dirs.push(PathBuf::from(dir)),
        }
    }
    assert!(!dirs.is_empty(), "{usage}");
    let prior = pool_paired_dirs(&dirs);
    let text = prior.format_tsv();
    if let Some(path) = out_path {
        if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
            fs::create_dir_all(parent)
                .unwrap_or_else(|e| panic!("cannot create {}: {e}", parent.display()));
        }
        fs::write(&path, &text).unwrap_or_else(|e| panic!("cannot write {}: {e}", path.display()));
        eprintln!(
            "prior: wrote {} cells ({} pairs across {} runs, CPU {:?}) to {}",
            prior.entries.len(),
            prior.pooled_pairs,
            prior.pooled_runs,
            prior.cpu_type,
            path.display()
        );
    } else {
        print!("{text}");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_tsv(cpu: &str, load: &str, ns_a: u64, ns_b: u64) -> String {
        format!(
            "{SAMPLES_VERSION}\n\
             # bench-hashes version: test\n\
             # cpu type: {cpu}\n\
             # load: {load}\n\
             # power: mains power\n\
             {SAMPLES_COLUMNS}\n\
             blake3-servil-st\tsolo\tOneMessage\t64 B\tB\t{ns_a}/64,{ns_a}/64\t0,1\t-\t-\t-\t0,0\n\
             blake3-servil-mt\tsolo\tOneMessage\t64 B\tB\t{ns_b}/64,{ns_b}/64\t0,1\t-\t-\t-\t0,0\n"
        )
    }

    #[test]
    fn variance_prior_roundtrip_and_cpu_guard() {
        let mut entries = BTreeMap::new();
        entries.insert(
            "blake3-servil-mt|solo|OneMessage|64 B".to_owned(),
            VariancePrior {
                log_var: 0.04,
                df: 18,
            },
        );
        let file = VariancePriorFile {
            cpu_type: "AMD Ryzen 7 9700X 8-Core Processor".to_owned(),
            pooled_pairs: 20,
            pooled_runs: 5,
            entries,
        };
        let text = file.format_tsv();
        let parsed = VariancePriorFile::parse(&text, "test.tsv");
        assert_eq!(parsed.cpu_type, file.cpu_type);
        assert_eq!(parsed.pooled_pairs, 20);
        assert_eq!(parsed.pooled_runs, 5);
        assert_eq!(parsed.entries.len(), 1);
        let p = parsed.entries["blake3-servil-mt|solo|OneMessage|64 B"];
        assert_eq!(p.df, 18);
        assert!((p.log_var - 0.04).abs() < 1e-12);
        parsed.verify_cpu("AMD Ryzen 7 9700X 8-Core Processor", Path::new("test.tsv"));

        let err = std::panic::catch_unwind(|| {
            parsed.verify_cpu("Intel Xeon", Path::new("test.tsv"));
        });
        assert!(err.is_err(), "CPU mismatch must fail closed");
    }

    #[test]
    fn pool_paired_dirs_computes_exact_pooled_variance_and_skips_retried_and_busy() {
        let tmp = std::env::temp_dir().join(format!(
            "bench-hashes-prior-test-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let run1 = tmp.join("run1").join("kept");
        let retried = run1.join("retried");
        fs::create_dir_all(&retried).unwrap();
        // 4 quiet pairs using real alternating regress run numbering: (1,2), (4,3), (5,6), (8,7).
        let b_new = [900u64, 1000, 1100, 1200];
        for (i, &nb) in b_new.iter().enumerate() {
            let (old_id, new_id) = if i % 2 == 0 {
                (2 * i + 1, 2 * i + 2)
            } else {
                (2 * i + 2, 2 * i + 1)
            };
            fs::write(
                run1.join(format!("run-{old_id:03}-old.tsv")),
                sample_tsv("TestCPU", "quiet: 0.00", 1000, 1000),
            )
            .unwrap();
            fs::write(
                run1.join(format!("run-{new_id:03}-new.tsv")),
                sample_tsv("TestCPU", "quiet: 0.00", 1000, nb),
            )
            .unwrap();
        }
        // Put bogus retried files inside retried/ — must be ignored.
        for i in 0..3 {
            fs::write(
                retried.join(format!("run-{:03}-old.tsv", 2 * i + 1)),
                sample_tsv("OtherCPU", "quiet: 0.00", 1000, 1000),
            )
            .unwrap();
            fs::write(
                retried.join(format!("run-{:03}-new.tsv", 2 * i + 2)),
                sample_tsv("OtherCPU", "quiet: 0.00", 999999, 999999),
            )
            .unwrap();
        }
        // Second run with 3 busy pairs — must be skipped.
        let run2 = tmp.join("run2").join("kept");
        fs::create_dir_all(&run2).unwrap();
        for i in 0..3 {
            fs::write(
                run2.join(format!("run-{:03}-old.tsv", 2 * i + 1)),
                sample_tsv("TestCPU", "busy: 2.00 CPUs", 1000, 1000),
            )
            .unwrap();
            fs::write(
                run2.join(format!("run-{:03}-new.tsv", 2 * i + 2)),
                sample_tsv("TestCPU", "busy: 2.00 CPUs", 5000, 5000),
            )
            .unwrap();
        }

        // Passing only the all-busy run must fail closed (0 qualifying runs).
        assert!(
            std::panic::catch_unwind(|| pool_paired_dirs(std::slice::from_ref(&run2))).is_err(),
            "0 qualifying runs must fail closed"
        );
        // Passing duplicate/overlapping roots pointing at the same paired dir must fail closed.
        assert!(
            std::panic::catch_unwind(|| pool_paired_dirs(&[tmp.clone(), run1.clone()])).is_err(),
            "duplicate/aliased input directories must fail closed"
        );

        let pooled = pool_paired_dirs(&[tmp.clone()]);
        assert_eq!(pooled.cpu_type, "TestCPU");
        assert_eq!(pooled.pooled_runs, 1);
        assert_eq!(pooled.pooled_pairs, 4);
        let pa = pooled.entries["blake3-servil-st|solo|OneMessage|64 B"];
        assert_eq!(pa.df, 3);
        assert!(pa.log_var.abs() < 1e-12);
        let pb = pooled.entries["blake3-servil-mt|solo|OneMessage|64 B"];
        assert_eq!(pb.df, 3);
        let ds: Vec<f64> = b_new.iter().map(|&v| (v as f64 / 1000.0).ln()).collect();
        let mu = ds.iter().sum::<f64>() / 4.0;
        let expected_var = ds.iter().map(|d| (d - mu) * (d - mu)).sum::<f64>() / 3.0;
        assert!((pb.log_var - expected_var).abs() < 1e-12);

        // Mismatched run-ID pair slots (equal counts, wrong slots: old 1,3,5 vs new 2,6,8) must fail closed.
        let bad_ids = tmp.join("bad-ids");
        fs::create_dir_all(&bad_ids).unwrap();
        for (old_id, new_id) in [(1usize, 2usize), (3, 6), (5, 8)] {
            fs::write(
                bad_ids.join(format!("run-{old_id:03}-old.tsv")),
                sample_tsv("TestCPU", "quiet: 0.00", 1000, 1000),
            )
            .unwrap();
            fs::write(
                bad_ids.join(format!("run-{new_id:03}-new.tsv")),
                sample_tsv("TestCPU", "quiet: 0.00", 1000, 1000),
            )
            .unwrap();
        }
        assert!(
            std::panic::catch_unwind(|| pool_paired_dirs(std::slice::from_ref(&bad_ids))).is_err(),
            "mismatched run-ID pair slots must fail closed"
        );
        let _ = fs::remove_dir_all(&bad_ids);

        // Mixing two different CPUs across quiet runs must panic fail-closed.
        let run3 = tmp.join("run3").join("kept");
        fs::create_dir_all(&run3).unwrap();
        for i in 0..3 {
            fs::write(
                run3.join(format!("run-{:03}-old.tsv", 2 * i + 1)),
                sample_tsv("DifferentCPU", "quiet: 0.00", 1000, 1000),
            )
            .unwrap();
            fs::write(
                run3.join(format!("run-{:03}-new.tsv", 2 * i + 2)),
                sample_tsv("DifferentCPU", "quiet: 0.00", 1000, 1000),
            )
            .unwrap();
        }
        let mixed = std::panic::catch_unwind(|| pool_paired_dirs(&[tmp.clone()]));
        assert!(mixed.is_err(), "pooling mixed CPUs must fail closed");

        // Strict prior TSV validation: inconsistent log_sd, duplicate cpu type, and malformed cell fail closed.
        for bad_tsv in [
            format!("{PRIOR_VERSION}\n# cpu type: A\n# cpu type: A\n{PRIOR_COLUMNS}\n"),
            format!(
                "{PRIOR_VERSION}\n# cpu type: A\n{PRIOR_COLUMNS}\nbadcell\t6\t0.01\t0.100000\n"
            ),
            format!(
                "{PRIOR_VERSION}\n# cpu type: A\n{PRIOR_COLUMNS}\na|b|c|d\t6\t0.01\t0.999999\n"
            ),
        ] {
            assert!(
                std::panic::catch_unwind(|| VariancePriorFile::parse(&bad_tsv, "bad.tsv")).is_err(),
                "malformed prior TSV must fail closed: {bad_tsv:?}"
            );
        }
        let _ = fs::remove_dir_all(&tmp);
    }
}
