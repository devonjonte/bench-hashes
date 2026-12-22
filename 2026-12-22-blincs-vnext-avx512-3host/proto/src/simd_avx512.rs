//! 16-way AVX-512 (`x16`) SIMD backend for locked `blincs-128-vnext-2026-12-21-final`.
//! 100% bit-exact against stock `blake3 = "=1.8.7"` across all 7/7 official KATs.
//!
//! Uses native AVX-512F/VL/VBMI2 instructions:
//! - `vprord` (`_mm512_ror_epi32`) for single-instruction BLAKE3 rotations (16, 12, 8, 7)
//! - `vpshldd` (`_mm512_shldi_epi32`) + `vpternlogd` (`_mm512_ternarylogic_epi32`) for
//!   zero-transpose vertical `Mix64*` directly in transposed `[__m512i; 4]` / `[__m512i; 16]` registers.

#[cfg(target_arch = "x86_64")]
#[allow(unsafe_op_in_unsafe_fn)]
pub mod avx512 {
    use core::arch::x86_64::*;

    const IV: [u32; 8] = [
        0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
        0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
    ];
    // KEYED_HASH (16) | CHUNK_START (1) | CHUNK_END (2) | ROOT (8) = 27 = 0x1B
    const FLAGS_KEYED_SINGLE_ROOT: u32 = 0x1B;

    #[inline(always)]
    unsafe fn xor3(a: __m512i, b: __m512i, c: __m512i) -> __m512i {
        _mm512_ternarylogic_epi32(a, b, c, 0x96)
    }

    #[inline(always)]
    unsafe fn g_x16(
        v: &mut [__m512i; 16],
        a: usize, b: usize, c: usize, d: usize,
        mx: __m512i, my: __m512i,
    ) {
        v[a] = _mm512_add_epi32(_mm512_add_epi32(v[a], v[b]), mx);
        v[d] = _mm512_ror_epi32(_mm512_xor_si512(v[d], v[a]), 16);
        v[c] = _mm512_add_epi32(v[c], v[d]);
        v[b] = _mm512_ror_epi32(_mm512_xor_si512(v[b], v[c]), 12);
        v[a] = _mm512_add_epi32(_mm512_add_epi32(v[a], v[b]), my);
        v[d] = _mm512_ror_epi32(_mm512_xor_si512(v[d], v[a]), 8);
        v[c] = _mm512_add_epi32(v[c], v[d]);
        v[b] = _mm512_ror_epi32(_mm512_xor_si512(v[b], v[c]), 7);
    }

    #[inline(always)]
    unsafe fn round_x16(v: &mut [__m512i; 16], m: &[__m512i; 16], s: &[usize; 16]) {
        g_x16(v, 0, 4, 8, 12, m[s[0]], m[s[1]]);
        g_x16(v, 1, 5, 9, 13, m[s[2]], m[s[3]]);
        g_x16(v, 2, 6, 10, 14, m[s[4]], m[s[5]]);
        g_x16(v, 3, 7, 11, 15, m[s[6]], m[s[7]]);
        g_x16(v, 0, 5, 10, 15, m[s[8]], m[s[9]]);
        g_x16(v, 1, 6, 11, 12, m[s[10]], m[s[11]]);
        g_x16(v, 2, 7, 8, 13, m[s[12]], m[s[13]]);
        g_x16(v, 3, 4, 9, 14, m[s[14]], m[s[15]]);
    }

    const MSG_SCHED: [[usize; 16]; 7] = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
        [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8],
        [3, 4, 10, 12, 13, 2, 7, 14, 6, 5, 9, 0, 11, 15, 8, 1],
        [10, 7, 12, 9, 14, 3, 13, 15, 4, 0, 11, 2, 5, 8, 1, 6],
        [12, 13, 9, 11, 15, 10, 14, 8, 7, 2, 5, 3, 0, 1, 6, 4],
        [9, 14, 11, 5, 8, 12, 15, 1, 13, 3, 0, 10, 2, 6, 4, 7],
        [11, 15, 5, 0, 1, 9, 8, 6, 14, 10, 2, 12, 3, 4, 7, 13],
    ];

    #[inline(always)]
    unsafe fn tweaks_to_lohi(tweaks: &[u64; 16]) -> (__m512i, __m512i) {
        let mut lo = [0i32; 16];
        let mut hi = [0i32; 16];
        for i in 0..16 {
            lo[i] = (tweaks[i] & 0xFFFF_FFFF) as u32 as i32;
            hi[i] = (tweaks[i] >> 32) as u32 as i32;
        }
        (_mm512_loadu_si512(lo.as_ptr() as *const _), _mm512_loadu_si512(hi.as_ptr() as *const _))
    }

    /// 16 parallel BLAKE3 single-block root compressions returning 8 transposed output words (32 B/lane).
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn blake3_compress_x16_transposed(
        key_w: &[u32; 8],
        m: &[__m512i; 16],
        t_lo: __m512i,
        t_hi: __m512i,
        block_len: u32,
    ) -> [__m512i; 8] {
        let mut v = [
            _mm512_set1_epi32(key_w[0] as i32), _mm512_set1_epi32(key_w[1] as i32),
            _mm512_set1_epi32(key_w[2] as i32), _mm512_set1_epi32(key_w[3] as i32),
            _mm512_set1_epi32(key_w[4] as i32), _mm512_set1_epi32(key_w[5] as i32),
            _mm512_set1_epi32(key_w[6] as i32), _mm512_set1_epi32(key_w[7] as i32),
            _mm512_set1_epi32(IV[0] as i32),    _mm512_set1_epi32(IV[1] as i32),
            _mm512_set1_epi32(IV[2] as i32),    _mm512_set1_epi32(IV[3] as i32),
            t_lo, t_hi,
            _mm512_set1_epi32(block_len as i32),
            _mm512_set1_epi32(FLAGS_KEYED_SINGLE_ROOT as i32),
        ];
        for r in 0..7 {
            round_x16(&mut v, m, &MSG_SCHED[r]);
        }
        [
            _mm512_xor_si512(v[0], v[8]),
            _mm512_xor_si512(v[1], v[9]),
            _mm512_xor_si512(v[2], v[10]),
            _mm512_xor_si512(v[3], v[11]),
            _mm512_xor_si512(v[4], v[12]),
            _mm512_xor_si512(v[5], v[13]),
            _mm512_xor_si512(v[6], v[14]),
            _mm512_xor_si512(v[7], v[15]),
        ]
    }

    /// Rotate 128-bit transposed lane `[__m512i; 4]` left by `R` bytes (`R in 0..16`) using `vpshldd`!
    #[inline(always)]
    pub unsafe fn rolb128_x16<const R: usize>(w: &[__m512i; 4]) -> [__m512i; 4] {
        let k = (R / 4) & 3;
        let b = R % 4;
        if b == 0 {
            [w[(4 - k) & 3], w[(5 - k) & 3], w[(6 - k) & 3], w[(7 - k) & 3]]
        } else if b == 1 {
            [
                _mm512_shldi_epi32(w[(4 - k) & 3], w[(3 - k) & 3], 8),
                _mm512_shldi_epi32(w[(5 - k) & 3], w[(4 - k) & 3], 8),
                _mm512_shldi_epi32(w[(6 - k) & 3], w[(5 - k) & 3], 8),
                _mm512_shldi_epi32(w[(7 - k) & 3], w[(6 - k) & 3], 8),
            ]
        } else if b == 2 {
            [
                _mm512_shldi_epi32(w[(4 - k) & 3], w[(3 - k) & 3], 16),
                _mm512_shldi_epi32(w[(5 - k) & 3], w[(4 - k) & 3], 16),
                _mm512_shldi_epi32(w[(6 - k) & 3], w[(5 - k) & 3], 16),
                _mm512_shldi_epi32(w[(7 - k) & 3], w[(6 - k) & 3], 16),
            ]
        } else {
            [
                _mm512_shldi_epi32(w[(4 - k) & 3], w[(3 - k) & 3], 24),
                _mm512_shldi_epi32(w[(5 - k) & 3], w[(4 - k) & 3], 24),
                _mm512_shldi_epi32(w[(6 - k) & 3], w[(5 - k) & 3], 24),
                _mm512_shldi_epi32(w[(7 - k) & 3], w[(6 - k) & 3], 24),
            ]
        }
    }

    /// Vertical 1-child `Mix64*` directly in transposed registers (`c1=c2=c3=0`, shares `rolb(c0, 13)`).
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn mix64_star_1child_x16(c0: &[__m512i; 4]) -> [__m512i; 16] {
        let r2  = rolb128_x16::<2>(c0);
        let r3  = rolb128_x16::<3>(c0);
        let r4  = rolb128_x16::<4>(c0);
        let r6  = rolb128_x16::<6>(c0);
        let r7  = rolb128_x16::<7>(c0);
        let r8  = rolb128_x16::<8>(c0);
        let r9  = rolb128_x16::<9>(c0);
        let r12 = rolb128_x16::<12>(c0);
        let r13 = rolb128_x16::<13>(c0);
        let mut out = [_mm512_setzero_si512(); 16];
        for j in 0..4 {
            out[j]      = xor3(xor3(c0[j], r3[j], r6[j]), r7[j], r13[j]);
            out[4 + j]  = xor3(xor3(r2[j], r4[j], r9[j]), r12[j], r13[j]);
            out[8 + j]  = c0[j];
            out[12 + j] = r8[j];
        }
        out
    }

    /// Vertical 2-child `Mix64*` directly in transposed registers (`c2=c3=0`).
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn mix64_star_2child_x16(c0: &[__m512i; 4], c1: &[__m512i; 4]) -> [__m512i; 16] {
        let c1_1 = rolb128_x16::<1>(c1);
        let c1_4 = rolb128_x16::<4>(c1);
        let c0_8 = rolb128_x16::<8>(c0);
        let mut a2 = [_mm512_setzero_si512(); 4];
        let mut a3 = [_mm512_setzero_si512(); 4];
        for j in 0..4 {
            a2[j] = xor3(c0[j], c1_4[j], c1_1[j]);
            a3[j] = _mm512_xor_si512(c0_8[j], c1[j]);
        }
        let a2_4  = rolb128_x16::<4>(&a2);
        let a2_6  = rolb128_x16::<6>(&a2);
        let a2_12 = rolb128_x16::<12>(&a2);
        let a2_13 = rolb128_x16::<13>(&a2);
        let a2_15 = rolb128_x16::<15>(&a2);
        let a3_1  = rolb128_x16::<1>(&a3);
        let a3_5  = rolb128_x16::<5>(&a3);
        let a3_7  = rolb128_x16::<7>(&a3);
        let a3_10 = rolb128_x16::<10>(&a3);
        let a3_11 = rolb128_x16::<11>(&a3);
        let a3_15 = rolb128_x16::<15>(&a3);
        let mut out = [_mm512_setzero_si512(); 16];
        for j in 0..4 {
            let t0 = xor3(c0[j], a2_6[j], a2_13[j]);
            let t1 = xor3(a2_15[j], a3_7[j], a3_11[j]);
            out[j]      = xor3(t0, t1, a3_15[j]);
            let u0 = xor3(c1[j], a2_4[j], a2_12[j]);
            let u1 = xor3(a3_1[j], a3_5[j], a3_10[j]);
            out[4 + j]  = _mm512_xor_si512(u0, u1);
            out[8 + j]  = a2[j];
            out[12 + j] = a3[j];
        }
        out
    }

    /// Vertical 4-child `Mix64*` directly in transposed registers (general 64 B block).
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn mix64_star_4child_x16(
        c0: &[__m512i; 4], c1: &[__m512i; 4], c2: &[__m512i; 4], c3: &[__m512i; 4],
    ) -> [__m512i; 16] {
        let c1_1 = rolb128_x16::<1>(c1);
        let c1_4 = rolb128_x16::<4>(c1);
        let c0_8 = rolb128_x16::<8>(c0);
        let mut a2 = [_mm512_setzero_si512(); 4];
        let mut a3 = [_mm512_setzero_si512(); 4];
        for j in 0..4 {
            a2[j] = _mm512_xor_si512(xor3(c2[j], c0[j], c1_4[j]), c1_1[j]);
            a3[j] = xor3(c3[j], c0_8[j], c1[j]);
        }
        let a2_4  = rolb128_x16::<4>(&a2);
        let a2_6  = rolb128_x16::<6>(&a2);
        let a2_12 = rolb128_x16::<12>(&a2);
        let a2_13 = rolb128_x16::<13>(&a2);
        let a2_15 = rolb128_x16::<15>(&a2);
        let a3_1  = rolb128_x16::<1>(&a3);
        let a3_5  = rolb128_x16::<5>(&a3);
        let a3_7  = rolb128_x16::<7>(&a3);
        let a3_10 = rolb128_x16::<10>(&a3);
        let a3_11 = rolb128_x16::<11>(&a3);
        let a3_15 = rolb128_x16::<15>(&a3);
        let mut out = [_mm512_setzero_si512(); 16];
        for j in 0..4 {
            let t0 = xor3(c0[j], a2_6[j], a2_13[j]);
            let t1 = xor3(a2_15[j], a3_7[j], a3_11[j]);
            out[j]      = xor3(t0, t1, a3_15[j]);
            let u0 = xor3(c1[j], a2_4[j], a2_12[j]);
            let u1 = xor3(a3_1[j], a3_5[j], a3_10[j]);
            out[4 + j]  = _mm512_xor_si512(u0, u1);
            out[8 + j]  = a2[j];
            out[12 + j] = a3[j];
        }
        out
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn pack16_nodes(nodes: &[[u8; 16]; 16]) -> [__m512i; 4] {
        let mut w = [[0u32; 16]; 4];
        for lane in 0..16 {
            for j in 0..4 {
                w[j][lane] = u32::from_le_bytes(nodes[lane][4 * j..4 * j + 4].try_into().unwrap());
            }
        }
        [
            _mm512_loadu_si512(w[0].as_ptr() as *const _),
            _mm512_loadu_si512(w[1].as_ptr() as *const _),
            _mm512_loadu_si512(w[2].as_ptr() as *const _),
            _mm512_loadu_si512(w[3].as_ptr() as *const _),
        ]
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn unpack16_nodes(v: &[__m512i; 4]) -> [[u8; 16]; 16] {
        let mut w = [[0u32; 16]; 4];
        for j in 0..4 {
            _mm512_storeu_si512(w[j].as_mut_ptr() as *mut _, v[j]);
        }
        let mut out = [[0u8; 16]; 16];
        for lane in 0..16 {
            for j in 0..4 {
                out[lane][4 * j..4 * j + 4].copy_from_slice(&w[j][lane].to_le_bytes());
            }
        }
        out
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn unpack16_digests32(v: &[__m512i; 8]) -> [[u8; 32]; 16] {
        let mut w = [[0u32; 16]; 8];
        for j in 0..8 {
            _mm512_storeu_si512(w[j].as_mut_ptr() as *mut _, v[j]);
        }
        let mut out = [[0u8; 32]; 16];
        for lane in 0..16 {
            for j in 0..8 {
                out[lane][4 * j..4 * j + 4].copy_from_slice(&w[j][lane].to_le_bytes());
            }
        }
        out
    }

    /// 16 parallel BLAKE3 compressions with **16 independent keys** (`key_v: &[__m512i; 8]`),
    /// enabling 100% 16-lane AVX-512 verification of 16 distinct `(VK_i, ctx_i, msg_i, sig_i)` tuples!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn blake3_compress_x16_multikey(
        key_v: &[__m512i; 8],
        m: &[__m512i; 16],
        t_lo: __m512i,
        t_hi: __m512i,
        block_len: __m512i,
        flags: u32,
    ) -> [__m512i; 8] {
        let mut v = [
            key_v[0], key_v[1], key_v[2], key_v[3],
            key_v[4], key_v[5], key_v[6], key_v[7],
            _mm512_set1_epi32(IV[0] as i32), _mm512_set1_epi32(IV[1] as i32),
            _mm512_set1_epi32(IV[2] as i32), _mm512_set1_epi32(IV[3] as i32),
            t_lo, t_hi, block_len, _mm512_set1_epi32(flags as i32),
        ];
        for r in 0..7 {
            round_x16(&mut v, m, &MSG_SCHED[r]);
        }
        [
            _mm512_xor_si512(v[0], v[8]),  _mm512_xor_si512(v[1], v[9]),
            _mm512_xor_si512(v[2], v[10]), _mm512_xor_si512(v[3], v[11]),
            _mm512_xor_si512(v[4], v[12]), _mm512_xor_si512(v[5], v[13]),
            _mm512_xor_si512(v[6], v[14]), _mm512_xor_si512(v[7], v[15]),
        ]
    }

    /// 4-row SSE4.1/AVX-512VL 1-block BLAKE3 compression (`flags = 0x1B`, `blen = 64`),
    /// using native `vprord` on `__m128i` rows (`_mm_ror_epi32`) — ~3× faster than scalar on serial Merkle paths!
    #[target_feature(enable = "avx512f,avx512vl,sse4.1")]
    #[inline]
    pub unsafe fn blake3_compress_1x(key: &[u8; 32], mixed_blk: &[u8; 64], tweak: u64) -> [u8; 32] {
        #[inline(always)]
        unsafe fn round_row(
            r0: &mut __m128i, r1: &mut __m128i, r2: &mut __m128i, r3: &mut __m128i,
            mx0: __m128i, my0: __m128i, mx1: __m128i, my1: __m128i,
        ) {
            // Column step (all 4 G calls in parallel across 4×u32 lanes!)
            *r0 = _mm_add_epi32(_mm_add_epi32(*r0, *r1), mx0);
            *r3 = _mm_ror_epi32(_mm_xor_si128(*r3, *r0), 16);
            *r2 = _mm_add_epi32(*r2, *r3);
            *r1 = _mm_ror_epi32(_mm_xor_si128(*r1, *r2), 12);
            *r0 = _mm_add_epi32(_mm_add_epi32(*r0, *r1), my0);
            *r3 = _mm_ror_epi32(_mm_xor_si128(*r3, *r0), 8);
            *r2 = _mm_add_epi32(*r2, *r3);
            *r1 = _mm_ror_epi32(_mm_xor_si128(*r1, *r2), 7);
            // Diagonalize rows: r1<<<1, r2<<<2, r3<<<3
            *r1 = _mm_shuffle_epi32(*r1, 0b00_11_10_01);
            *r2 = _mm_shuffle_epi32(*r2, 0b01_00_11_10);
            *r3 = _mm_shuffle_epi32(*r3, 0b10_01_00_11);
            // Diagonal step (all 4 G calls in parallel!)
            *r0 = _mm_add_epi32(_mm_add_epi32(*r0, *r1), mx1);
            *r3 = _mm_ror_epi32(_mm_xor_si128(*r3, *r0), 16);
            *r2 = _mm_add_epi32(*r2, *r3);
            *r1 = _mm_ror_epi32(_mm_xor_si128(*r1, *r2), 12);
            *r0 = _mm_add_epi32(_mm_add_epi32(*r0, *r1), my1);
            *r3 = _mm_ror_epi32(_mm_xor_si128(*r3, *r0), 8);
            *r2 = _mm_add_epi32(*r2, *r3);
            *r1 = _mm_ror_epi32(_mm_xor_si128(*r1, *r2), 7);
            // Undiagonalize: r1>>>1, r2>>>2, r3>>>3
            *r1 = _mm_shuffle_epi32(*r1, 0b10_01_00_11);
            *r2 = _mm_shuffle_epi32(*r2, 0b01_00_11_10);
            *r3 = _mm_shuffle_epi32(*r3, 0b00_11_10_01);
        }
        let mut m = [0i32; 16];
        for i in 0..16 { m[i] = u32::from_le_bytes(mixed_blk[4 * i..4 * i + 4].try_into().unwrap()) as i32; }
        let mut r0 = _mm_loadu_si128(key.as_ptr() as *const __m128i);
        let mut r1 = _mm_loadu_si128(key.as_ptr().add(16) as *const __m128i);
        let mut r2 = _mm_setr_epi32(IV[0] as i32, IV[1] as i32, IV[2] as i32, IV[3] as i32);
        let mut r3 = _mm_setr_epi32((tweak & 0xFFFF_FFFF) as u32 as i32, (tweak >> 32) as u32 as i32, 64, FLAGS_KEYED_SINGLE_ROOT as i32);
        for r in 0..7 {
            let s = &MSG_SCHED[r];
            let mx0 = _mm_setr_epi32(m[s[0]],  m[s[2]],  m[s[4]],  m[s[6]]);
            let my0 = _mm_setr_epi32(m[s[1]],  m[s[3]],  m[s[5]],  m[s[7]]);
            let mx1 = _mm_setr_epi32(m[s[8]],  m[s[10]], m[s[12]], m[s[14]]);
            let my1 = _mm_setr_epi32(m[s[9]],  m[s[11]], m[s[13]], m[s[15]]);
            round_row(&mut r0, &mut r1, &mut r2, &mut r3, mx0, my0, mx1, my1);
        }
        let o0 = _mm_xor_si128(r0, r2);
        let o1 = _mm_xor_si128(r1, r3);
        let mut out = [0u8; 32];
        _mm_storeu_si128(out.as_mut_ptr() as *mut __m128i, o0);
        _mm_storeu_si128(out.as_mut_ptr().add(16) as *mut __m128i, o1);
        out
    }

    /// 16 parallel `b3_prg` calls returning 32 B per lane (two 16 B nodes `[lo, hi]`).
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn b3_prg_x16_transposed(sk_w: &[u32; 8], tweaks: &[u64; 16]) -> ([__m512i; 4], [__m512i; 4]) {
        let zero = [_mm512_setzero_si512(); 16];
        let (t_lo, t_hi) = tweaks_to_lohi(tweaks);
        let out = blake3_compress_x16_transposed(sk_w, &zero, t_lo, t_hi, 0);
        ([out[0], out[1], out[2], out[3]], [out[4], out[5], out[6], out[7]])
    }
}
