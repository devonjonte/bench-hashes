//! Shared Win32 kernel32 FFI helpers for `clocks` (one source of truth for
//! QPC, `FILETIME`, `GetProcessTimes`, and `Query*CycleTime`).

use core::ffi::c_void;
use std::sync::OnceLock;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn QueryPerformanceFrequency(lp_frequency: *mut i64) -> i32;
    fn QueryPerformanceCounter(lp_performance_count: *mut i64) -> i32;
    pub(crate) fn GetCurrentProcess() -> *mut c_void;
    fn GetCurrentThread() -> *mut c_void;
    pub(crate) fn GetProcessTimes(
        h_process: *mut c_void,
        lp_creation: *mut [u32; 2],
        lp_exit: *mut [u32; 2],
        lp_kernel: *mut [u32; 2],
        lp_user: *mut [u32; 2],
    ) -> i32;
    pub(crate) fn QueryProcessCycleTime(h_process: *mut c_void, cycle_time: *mut u64) -> i32;
    fn QueryThreadCycleTime(h_thread: *mut c_void, cycle_time: *mut u64) -> i32;
}

/// Raw monotonic wall clock via `QueryPerformanceCounter` +
/// `QueryPerformanceFrequency` (10 MHz invariant TSC on modern Windows x64,
/// immune to NTP wall-clock jumps, matching zooko/measure-clocks3).
#[inline(always)]
pub(crate) fn qpc_ns() -> u64 {
    static FREQ: OnceLock<u64> = OnceLock::new();
    let freq = *FREQ.get_or_init(|| {
        let mut f: i64 = 0;
        // Sound: `f` is live writable stack storage.
        let ok = unsafe { QueryPerformanceFrequency(&mut f) };
        assert!(ok != 0 && f > 0, "QueryPerformanceFrequency failed");
        f as u64
    });
    let mut ticks: i64 = 0;
    // Sound: `ticks` is live writable stack storage.
    let ok = unsafe { QueryPerformanceCounter(&mut ticks) };
    assert!(ok != 0 && ticks >= 0, "QueryPerformanceCounter failed");
    u64::try_from(u128::from(ticks as u64) * 1_000_000_000 / u128::from(freq)).expect("QPC nanoseconds fit in u64")
}

/// Decode a Windows `FILETIME` (`[dwLowDateTime, dwHighDateTime]`) as raw
/// 100 ns ticks without scaling (safe for cumulative multi-CPU counters like
/// `GetSystemTimes` even after decades of uptime on high-core servers).
#[inline]
pub(crate) fn filetime_ticks(ft: [u32; 2]) -> u64 {
    (u64::from(ft[1]) << 32) | u64::from(ft[0])
}

/// Convert a Windows `FILETIME` (`[dwLowDateTime, dwHighDateTime]`, 100 ns ticks)
/// representing a single-process elapsed duration into nanoseconds.
#[inline]
pub(crate) fn filetime_to_ns(ft: [u32; 2]) -> u64 {
    filetime_ticks(ft).saturating_mul(100)
}

/// Whether this x86-64 CPU advertises hardware Invariant TSC (`CPUID
/// 0x8000_0007.EDX` bit 8), guaranteeing that Windows `Query*CycleTime` ticks
/// at a constant nominal frequency independent of turbo boost or throttling.
pub(crate) fn has_invariant_tsc() -> bool {
    #[cfg(target_arch = "x86_64")]
    {
        let max_ext = core::arch::x86_64::__cpuid(0x8000_0000).eax;
        max_ext >= 0x8000_0007 && (core::arch::x86_64::__cpuid(0x8000_0007).edx & (1 << 8)) != 0
    }
    #[cfg(not(target_arch = "x86_64"))]
    {
        false
    }
}

/// Convert Windows `QueryThreadCycleTime` / `QueryProcessCycleTime` ticks to
/// nanoseconds when hardware Invariant TSC guarantees a constant cycle-time
/// rate independent of turbo boost or power states; returns `None` otherwise
/// so callers fall back to `GetProcessTimes`.
///
/// Calibration runs multiple short trials against `QueryPerformanceCounter`
/// and takes the minimum `dt / dc` ratio so scheduler preemption during one
/// trial cannot bias the ratio.
pub(crate) fn cycles_to_ns(cycles: u64) -> Option<u64> {
    if !has_invariant_tsc() {
        return None;
    }
    static CAL: OnceLock<(u64, u64)> = OnceLock::new();
    let (cal_cyc, cal_ns) = *CAL.get_or_init(|| {
        let read_cyc = || {
            let mut c: u64 = 0;
            // Sound: `c` is live writable stack storage.
            assert_ne!(unsafe { QueryThreadCycleTime(GetCurrentThread(), &mut c) }, 0, "QueryThreadCycleTime");
            c
        };
        let mut best: Option<(u64, u64)> = None;
        let mut x = 1u64;
        for _ in 0..7 {
            let t0 = qpc_ns();
            let c0 = read_cyc();
            while qpc_ns().saturating_sub(t0) < 3_000_000 {
                x = std::hint::black_box(x.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1));
            }
            let c1 = read_cyc();
            let t1 = qpc_ns();
            let dc = c1.saturating_sub(c0);
            let dt = t1.saturating_sub(t0);
            if dc > 0 && dt > 0 {
                let better = match best {
                    None => true,
                    Some((best_dc, best_dt)) => u128::from(dt) * u128::from(best_dc) < u128::from(best_dt) * u128::from(dc),
                };
                if better {
                    best = Some((dc, dt));
                }
            }
        }
        std::hint::black_box(x);
        best.expect("Windows cycle calibration produced zero delta")
    });
    Some(u64::try_from(u128::from(cycles) * u128::from(cal_ns) / u128::from(cal_cyc)).expect("process CPU ns fits in u64"))
}

/// `[user_ns, kernel_ns]` for an open process handle via `GetProcessTimes`.
pub(crate) fn handle_times_ns(handle: *mut c_void) -> Option<[u64; 2]> {
    if handle.is_null() {
        return None;
    }
    let (mut creation, mut exit, mut kernel, mut user) = ([0u32; 2], [0u32; 2], [0u32; 2], [0u32; 2]);
    // Sound: `handle` is an open process handle and all out-pointers target live stack storage.
    let ok = unsafe { GetProcessTimes(handle, &mut creation, &mut exit, &mut kernel, &mut user) };
    (ok != 0).then(|| [filetime_to_ns(user), filetime_to_ns(kernel)])
}

/// Sub-nanosecond total CPU time for an open process handle via
/// `QueryProcessCycleTime` on hardware Invariant-TSC CPUs (`None` otherwise).
pub(crate) fn handle_cycle_cpu_ns(handle: *mut c_void) -> Option<u64> {
    if handle.is_null() || !has_invariant_tsc() {
        return None;
    }
    let mut cycles: u64 = 0;
    // Sound: `handle` is an open process handle and `cycles` is live writable stack storage.
    let ok = unsafe { QueryProcessCycleTime(handle, &mut cycles) };
    (ok != 0).then(|| cycles_to_ns(cycles)).flatten()
}
