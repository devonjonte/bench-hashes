//! Optional Win64 diagnostics. One bulk query per accepted load reading;
//! no process handles, paths, command lines or changes to load accounting.
use super::ranking::{describe_busiest, took_most};
use std::collections::HashMap;

// Creation tick is an opaque identity discriminator for recycled PIDs.
type Snapshot = HashMap<(u32, u64), (String, u64)>;

pub(super) struct History {
    // A final partial window can join the previous window, so keep both starts.
    starts: [Option<(u64, Snapshot)>; 2],
}

impl History {
    pub(super) const fn new() -> Self {
        Self { starts: [None, None] }
    }

    #[cfg(all(windows, target_pointer_width = "64"))]
    pub(super) fn record(&mut self, end: u64, busy_start: Option<u64>) -> String {
        static ENABLED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        if !ENABLED.get_or_init(|| std::env::var_os("CLOCKS_BUSY_PROCESSES").as_deref() == Some(std::ffi::OsStr::new("1"))) {
            return String::new();
        }
        self.update(end, busy_start, snapshot())
    }

    fn update(&mut self, end: u64, busy_start: Option<u64>, current: Option<Snapshot>) -> String {
        let mut text = String::new();
        if let (Some(start), Some(now)) = (busy_start, &current) {
            if let Some((_, was)) = self.starts.iter().flatten().find(|(at, _)| *at == start) {
                text = describe_busiest(&took_most(was, now), end - start, 10_000_000);
            }
        }
        self.starts[1] = self.starts[0].take();
        self.starts[0] = current.map(|s| (end, s));
        text
    }
}

#[cfg(all(windows, target_pointer_width = "64"))]
fn snapshot() -> Option<Snapshot> {
    #[link(name = "ntdll")]
    unsafe extern "system" {
        fn NtQuerySystemInformation(class: u32, buf: *mut core::ffi::c_void, bytes: u32, written: *mut u32) -> i32;
    }
    const SYSTEM_PROCESS_INFORMATION: u32 = 5;
    const LENGTH_MISMATCH: u32 = 0xc0000004;
    let mut size = 512 * 1024u32;
    for _ in 0..3 {
        if size > 16 * 1024 * 1024 {
            break;
        }
        let mut words = vec![0u64; (size as usize).div_ceil(8)];
        let mut written = 0;
        // Sound: `words` provides at least `size` writable, aligned bytes and `written` is live.
        let status = unsafe { NtQuerySystemInformation(SYSTEM_PROCESS_INFORMATION, words.as_mut_ptr().cast(), size, &mut written) };
        if status as u32 == LENGTH_MISMATCH {
            size = written.checked_add(65536)?;
            continue;
        }
        if status != 0 || written > size {
            return None;
        }
        // Sound: the initialized buffer is live, immutable and covers `written` bytes.
        let bytes = unsafe { std::slice::from_raw_parts(words.as_ptr().cast::<u8>(), written as usize) };
        return parse(bytes, std::process::id());
    }
    None
}

// Win64 SYSTEM_PROCESS_INFORMATION prefix. Treat UNICODE_STRING.Buffer as
// an offset into this snapshot only; never dereference a returned pointer.
fn parse(buf: &[u8], me: u32) -> Option<Snapshot> {
    let mut times = Snapshot::new();
    let mut parents = HashMap::new();
    let mut rest = buf;
    loop {
        let next = u32::from_le_bytes(rest.get(..4)?.try_into().ok()?) as usize;
        let entry = rest.get(..if next == 0 { rest.len() } else { next })?;
        let word = |i: usize| Some(u64::from_le_bytes(entry.get(i..i + 8)?.try_into().ok()?));
        let pid = u32::try_from(word(80)?).ok()?;
        parents.insert(pid, u32::try_from(word(88)?).ok()?);
        let len = usize::from(u16::from_le_bytes(entry.get(56..58)?.try_into().ok()?));
        if pid != 0 && len != 0 {
            let start = usize::try_from(word(64)?).ok()?.checked_sub(buf.as_ptr() as usize)?;
            let name = buf.get(start..start.checked_add(len)?)?;
            let (wide, tail) = name.as_chunks::<2>();
            if !tail.is_empty() {
                return None;
            }
            let units = wide.iter().copied().map(u16::from_le_bytes);
            let label: String = char::decode_utf16(units).map(|c| c.unwrap_or('?')).map(|c| if c.is_ascii_graphic() { c } else { '_' }).take(64).collect();
            let ticks = word(40)?.checked_add(word(48)?)?;
            times.insert((pid, word(32)?), (format!("{label}[{pid}]"), ticks));
        }
        if next == 0 {
            break;
        }
        rest = rest.get(next..)?;
    }
    times.retain(|&(mut pid, _), _| {
        for _ in 0..=parents.len() {
            if pid == me {
                return false;
            }
            match parents.get(&pid) {
                Some(&p) if p != 0 && p != pid => pid = p,
                _ => break,
            }
        }
        true
    });
    Some(times)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[cfg(all(windows, target_pointer_width = "64"))]
    mod machine {
        #[test]
        fn live_snapshot_omits_our_process() {
            let times = super::snapshot().expect("read Win64 process times");
            assert!(!times.is_empty());
            assert!(times.keys().all(|&(pid, _)| pid != 0 && pid != std::process::id()));
        }
    }

    #[test]
    fn excludes_idle_and_benchmark_tree_and_bounds_names() {
        let mut buf = [0u8; 5 * 104];
        let base = buf.as_ptr() as u64;
        for (i, (pid, parent)) in [(0u64, 0u64), (1, 0), (2, 1), (3, 2), (4, 0)].into_iter().enumerate() {
            let b = &mut buf[i * 104..];
            b[0] = if i == 4 { 0 } else { 104 };
            b[40] = 3;
            b[48] = 7;
            b[56] = 4;
            b[64..72].copy_from_slice(&(base + (104 * i + 96) as u64).to_le_bytes());
            b[80..88].copy_from_slice(&pid.to_le_bytes());
            b[88..96].copy_from_slice(&parent.to_le_bytes());
            b[96] = b'a';
            b[98] = b'\n';
        }
        assert_eq!(parse(&buf, 1).unwrap(), HashMap::from([((4, 0), ("a_[4]".into(), 10))]));
        assert!(parse(&buf[..515], 1).is_none());
        buf[0] = 8;
        assert!(parse(&buf, 1).is_none());
    }

    #[test]
    fn attributes_delta_over_joined_tail_and_ignores_reused_pids_and_gaps() {
        let mut h = History::new();
        let sample = |t, born| Some(HashMap::from([((4, born), ("A[4]".into(), t))]));
        assert_eq!(h.update(0, None, sample(90, 1)), "");
        assert_eq!(h.update(1_000_000_000, None, sample(100, 1)), "");
        assert_eq!(h.update(1_500_000_000, Some(0), sample(18_000_090, 1)), "A[4] 1.20 CPUs");
        assert_eq!(h.update(2_500_000_000, Some(1_500_000_000), sample(30_000_000, 2)), "");
        h.update(3_500_000_000, None, None);
        assert_eq!(h.update(4_500_000_000, Some(3_500_000_000), sample(50_000_000, 2)), "");
    }
}
