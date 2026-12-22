//! High-level 16-way AVX-512 (`x16`) KeyGen, Sign, Verify, & SubtreeCache engine
//! for locked `blincs-128-vnext-2026-12-21-final`. 100% bit-exact with scalar `lib.rs`!

#[cfg(target_arch = "x86_64")]
#[allow(unsafe_op_in_unsafe_fn)]
pub mod avx512_ops {
    use core::arch::x86_64::*;
    use crate::*;
    use crate::simd_avx512::avx512::*;

    #[inline(always)]
    unsafe fn thash_1x_fast(key: &[u8; 32], blk: &[u8; 64], tweak: u64) -> [u8; 32] {
        blake3_compress_1x(key, &mix64_star(blk), tweak)
    }

    #[inline(always)]
    unsafe fn hash_pair_fast(pk_seed: &[u8; 32], left: &[u8; 16], right: &[u8; 16], tw: u64) -> [u8; 16] {
        blake3_compress_1x(pk_seed, &mix64_star_2child(left, right), tw)[0..16].try_into().unwrap()
    }

    #[inline(always)]
    unsafe fn verify_ht_path_fast(
        pk_seed: &[u8; 32], mut node: [u8; 16], layer: u64, tree_idx: u64, h: u32, mut leaf: u64, path: &[[u8; 16]],
    ) -> [u8; 16] {
        let mut hp = (1u64 << h) + leaf;
        for sib in path {
            let parent_hp = hp >> 1;
            let ph = (tree_idx << h) | parent_hp;
            node = if (leaf & 1) == 0 {
                hash_pair_fast(pk_seed, &node, sib, tw_ht_node(layer, ph))
            } else {
                hash_pair_fast(pk_seed, sib, &node, tw_ht_node(layer, ph))
            };
            hp = parent_hp;
            leaf >>= 1;
        }
        node
    }

    /// Zero-lookup-table, zero-heap, u64-only CNS WOTS-MT unranking (`C(64,23) < 2^57` fits u64!).
    #[inline]
    fn wots_mt_digits_fast(msg16: &[u8; 16]) -> [u8; L_WOTS] {
        #[inline(always)]
        fn choose_u64(n: usize, k: usize) -> u64 {
            if k > n { return 0; }
            let k = k.min(n - k);
            let mut r = 1u64;
            for i in 1..=k { r = (r * (n - k + i) as u64) / (i as u64); }
            r
        }
        let lo = u64::from_le_bytes(msg16[0..8].try_into().unwrap());
        let hi = u64::from_le_bytes(msg16[8..16].try_into().unwrap());
        let slices = [
            lo & ((1u64 << 57) - 1),
            ((lo >> 57) | (hi << 7)) & ((1u64 << 35) - 1),
            (hi >> 28) & ((1u64 << 24) - 1),
            (hi >> 52) & ((1u64 << 12) - 1),
        ];
        let mut rem_pos = [0usize; L_WOTS];
        for i in 0..L_WOTS { rem_pos[i] = i; }
        let mut rem_len = L_WOTS;
        let mut digits = [4u8; L_WOTS];
        let mut chosen = [0usize; 24];
        for d in 0..4 {
            let k = WOTS_COUNTS[d];
            let mut r = slices[d];
            let mut top = rem_len;
            for idx_out in 0..k {
                let rem = k - idx_out;
                let mut x = top - 1;
                let mut c = choose_u64(x, rem);
                while c > r {
                    c = (c * (x - rem) as u64) / (x as u64);
                    x -= 1;
                }
                r -= c;
                chosen[idx_out] = x;
                top = x;
            }
            for i in 0..k {
                let idx = chosen[i];
                digits[rem_pos[idx]] = d as u8;
                rem_pos.copy_within((idx + 1)..rem_len, idx);
                rem_len -= 1;
            }
        }
        digits
    }

    #[inline(always)]
    unsafe fn fold_4ary_16_fast<F: Fn(u64) -> u64>(pk_seed: &[u8; 32], items: &[[u8; 16]; 16], tw_fn: F) -> [u8; 16] {
        let mut lvl4 = [[0u8; 16]; 4];
        for k in 0..4 {
            let mut blk = [0u8; 64];
            for j in 0..4 { blk[16 * j..16 * j + 16].copy_from_slice(&items[4 * k + j]); }
            lvl4[k] = thash_1x_fast(pk_seed, &blk, tw_fn(k as u64))[0..16].try_into().unwrap();
        }
        let mut blk = [0u8; 64];
        for j in 0..4 { blk[16 * j..16 * j + 16].copy_from_slice(&lvl4[j]); }
        thash_1x_fast(pk_seed, &blk, tw_fn(4))[0..16].try_into().unwrap()
    }

    #[inline(always)]
    fn key_words(key: &[u8; 32]) -> [u32; 8] {
        let mut out = [0u32; 8];
        for i in 0..8 {
            out[i] = u32::from_le_bytes(key[4 * i..4 * i + 4].try_into().unwrap());
        }
        out
    }

    #[inline(always)]
    unsafe fn tw_lohi(tweaks: &[u64; 16]) -> (__m512i, __m512i) {
        let mut lo = [0i32; 16];
        let mut hi = [0i32; 16];
        for i in 0..16 {
            lo[i] = (tweaks[i] & 0xFFFF_FFFF) as u32 as i32;
            hi[i] = (tweaks[i] >> 32) as u32 as i32;
        }
        (_mm512_loadu_si512(lo.as_ptr() as *const _), _mm512_loadu_si512(hi.as_ptr() as *const _))
    }

    /// Compute 16 full WOTS public-key leaves in parallel (`positions[0..16]`), 100% AVX-512 utilization!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn wots_pk_leaves_x16(
        sk_seed: &[u8; 32], pk_seed: &[u8; 32], layer: u64, positions: &[u64; 16],
    ) -> [[u8; 16]; 16] {
        let sk_w = key_words(sk_seed);
        let pk_w = key_words(pk_seed);
        let mut tips = [[_mm512_setzero_si512(); 4]; L_WOTS];
        let mut tw = [0u64; 16];
        for grp in 0..(L_WOTS / 2) {
            for i in 0..16 { tw[i] = tw_wots_prg(layer, positions[i], grp as u64); }
            let (mut n0, mut n1) = b3_prg_x16_transposed(&sk_w, &tw);
            let c0 = (2 * grp) as u64;
            let c1 = c0 + 1;
            for s in 0..(WOTS_W as u64 - 1) {
                for i in 0..16 { tw[i] = tw_wots_step(layer, positions[i], c0, s); }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_1child_x16(&n0);
                let h = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
                n0 = [h[0], h[1], h[2], h[3]];

                for i in 0..16 { tw[i] = tw_wots_step(layer, positions[i], c1, s); }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_1child_x16(&n1);
                let h = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
                n1 = [h[0], h[1], h[2], h[3]];
            }
            tips[2 * grp] = n0;
            tips[2 * grp + 1] = n1;
        }
        // 4-ary fold 64 -> 16 -> 4 -> 1 across all 16 leaves in parallel!
        let mut lvl16 = [[_mm512_setzero_si512(); 4]; 16];
        for k in 0..16 {
            for i in 0..16 { tw[i] = tw_wots_fold(layer, positions[i], k as u64); }
            let (tlo, thi) = tw_lohi(&tw);
            let m = mix64_star_4child_x16(&tips[4 * k], &tips[4 * k + 1], &tips[4 * k + 2], &tips[4 * k + 3]);
            let h = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
            lvl16[k] = [h[0], h[1], h[2], h[3]];
        }
        let mut lvl4 = [[_mm512_setzero_si512(); 4]; 4];
        for k in 0..4 {
            for i in 0..16 { tw[i] = tw_wots_fold(layer, positions[i], (16 + k) as u64); }
            let (tlo, thi) = tw_lohi(&tw);
            let m = mix64_star_4child_x16(&lvl16[4 * k], &lvl16[4 * k + 1], &lvl16[4 * k + 2], &lvl16[4 * k + 3]);
            let h = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
            lvl4[k] = [h[0], h[1], h[2], h[3]];
        }
        for i in 0..16 { tw[i] = tw_wots_fold(layer, positions[i], 20); }
        let (tlo, thi) = tw_lohi(&tw);
        let m = mix64_star_4child_x16(&lvl4[0], &lvl4[1], &lvl4[2], &lvl4[3]);
        let h = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
        unpack16_nodes(&[h[0], h[1], h[2], h[3]])
    }

    /// Build Merkle subtree (`h >= 4` uses 16-way leaves + 16-way internal hashing!).
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn build_ht_tree_x16(
        sk_seed: &[u8; 32], pk_seed: &[u8; 32], layer: u64, tree_idx: u64, h: u32, h_min: u32,
    ) -> PartialCutTree {
        assert!(h_min <= h);
        let pk_w = key_words(pk_seed);
        let cut_h = h - h_min;
        let n_chunks = 1usize << cut_h;
        let mut nodes = vec![[0u8; 16]; 1usize << (cut_h + 1)];
        let total_leaves = 1usize << h;
        if h_min == 0 && total_leaves >= 16 {
            for base in (0..total_leaves).step_by(16) {
                let mut pos = [0u64; 16];
                for i in 0..16 { pos[i] = (tree_idx << h) | ((base + i) as u64); }
                let leaves = wots_pk_leaves_x16(sk_seed, pk_seed, layer, &pos);
                for i in 0..16 { nodes[n_chunks + base + i] = leaves[i]; }
            }
        } else {
            for chunk in 0..n_chunks {
                let base_leaf = (chunk as u64) << h_min;
                nodes[n_chunks + chunk] = build_ht_chunk_root_x16(sk_seed, pk_seed, layer, tree_idx, h, base_leaf, h_min);
            }
        }
        // Hash upper heap levels in 16-way SIMD batches down to level 4, then scalar top 15 nodes!
        let mut lv_start = n_chunks >> 1;
        while lv_start >= 16 {
            let mut l_arr = [[0u8; 16]; 16];
            let mut r_arr = [[0u8; 16]; 16];
            let mut tw = [0u64; 16];
            for off in (0..lv_start).step_by(16) {
                for i in 0..16 {
                    let hp = lv_start + off + i;
                    l_arr[i] = nodes[2 * hp];
                    r_arr[i] = nodes[2 * hp + 1];
                    tw[i] = tw_ht_node(layer, (tree_idx << h) | (hp as u64));
                }
                let lv = pack16_nodes(&l_arr);
                let rv = pack16_nodes(&r_arr);
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_2child_x16(&lv, &rv);
                let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
                let out = unpack16_nodes(&[hh[0], hh[1], hh[2], hh[3]]);
                for i in 0..16 { nodes[lv_start + off + i] = out[i]; }
            }
            lv_start >>= 1;
        }
        for hp in (1..lv_start.max(1) * 2).rev() {
            if hp >= n_chunks { continue; }
            let ph = (tree_idx << h) | (hp as u64);
            nodes[hp] = hash_pair(pk_seed, &nodes[2 * hp], &nodes[2 * hp + 1], tw_ht_node(layer, ph));
        }
        PartialCutTree { h, h_min, layer, tree_idx, nodes }
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn build_ht_chunk_root_x16(
        sk_seed: &[u8; 32], pk_seed: &[u8; 32], layer: u64, tree_idx: u64, h: u32, base_leaf: u64, chunk_h: u32,
    ) -> [u8; 16] {
        let n = 1usize << chunk_h;
        let pk_w = key_words(pk_seed);
        let mut cur = vec![[0u8; 16]; n];
        if n >= 16 {
            for off in (0..n).step_by(16) {
                let mut pos = [0u64; 16];
                for i in 0..16 { pos[i] = (tree_idx << h) | (base_leaf + (off + i) as u64); }
                let leaves = wots_pk_leaves_x16(sk_seed, pk_seed, layer, &pos);
                cur[off..off + 16].copy_from_slice(&leaves);
            }
        } else {
            // Compute <= 8 leaves via 16-lane batch (padding unused lanes with pos[0])
            let mut pos = [(tree_idx << h) | base_leaf; 16];
            for i in 0..n { pos[i] = (tree_idx << h) | (base_leaf + i as u64); }
            let leaves = wots_pk_leaves_x16(sk_seed, pk_seed, layer, &pos);
            cur[..n].copy_from_slice(&leaves[..n]);
        }
        let mut lv_shift = 0u32;
        while cur.len() > 1 {
            let pairs = cur.len() / 2;
            let mut next = vec![[0u8; 16]; pairs];
            let lv_base = (1u64 << (h - 1 - lv_shift)) + (base_leaf >> (lv_shift + 1));
            if pairs >= 16 {
                let mut l_arr = [[0u8; 16]; 16];
                let mut r_arr = [[0u8; 16]; 16];
                let mut tw = [0u64; 16];
                for off in (0..pairs).step_by(16) {
                    for i in 0..16 {
                        l_arr[i] = cur[2 * (off + i)];
                        r_arr[i] = cur[2 * (off + i) + 1];
                        tw[i] = tw_ht_node(layer, (tree_idx << h) | (lv_base + (off + i) as u64));
                    }
                    let (lv, rv) = (pack16_nodes(&l_arr), pack16_nodes(&r_arr));
                    let (tlo, thi) = tw_lohi(&tw);
                    let m = mix64_star_2child_x16(&lv, &rv);
                    let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
                    next[off..off + 16].copy_from_slice(&unpack16_nodes(&[hh[0], hh[1], hh[2], hh[3]]));
                }
            } else {
                for k in 0..pairs {
                    let ph = (tree_idx << h) | (lv_base + k as u64);
                    next[k] = hash_pair(pk_seed, &cur[2 * k], &cur[2 * k + 1], tw_ht_node(layer, ph));
                }
            }
            cur = next;
            lv_shift += 1;
        }
        cur[0]
    }

    /// Extract full `h`-node auth path from `PartialCutTree` using 16-way AVX-512 on the bottom `2^h_min` chunk!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn auth_path_x16(
        tree: &PartialCutTree, sk_seed: &[u8; 32], pk_seed: &[u8; 32], leaf: u64,
    ) -> Vec<[u8; 16]> {
        let mut path = Vec::with_capacity(tree.h as usize);
        if tree.h_min > 0 {
            let pk_w = key_words(pk_seed);
            let chunk = leaf >> tree.h_min;
            let base_leaf = chunk << tree.h_min;
            let n = 1usize << tree.h_min;
            let mut cur = vec![[0u8; 16]; n];
            if n >= 16 {
                for off in (0..n).step_by(16) {
                    let mut pos = [0u64; 16];
                    for i in 0..16 { pos[i] = (tree.tree_idx << tree.h) | (base_leaf + (off + i) as u64); }
                    cur[off..off + 16].copy_from_slice(&wots_pk_leaves_x16(sk_seed, pk_seed, tree.layer, &pos));
                }
            } else {
                let mut pos = [(tree.tree_idx << tree.h) | base_leaf; 16];
                for i in 0..n { pos[i] = (tree.tree_idx << tree.h) | (base_leaf + i as u64); }
                cur[..n].copy_from_slice(&wots_pk_leaves_x16(sk_seed, pk_seed, tree.layer, &pos)[..n]);
            }
            let mut idx_in = (leaf & ((1u64 << tree.h_min) - 1)) as usize;
            for lv in 0..tree.h_min {
                path.push(cur[idx_in ^ 1]);
                let pairs = cur.len() / 2;
                let mut next = vec![[0u8; 16]; pairs];
                let lv_base = (1u64 << (tree.h - 1 - lv)) + (base_leaf >> (lv + 1));
                if pairs >= 16 {
                    let mut l_arr = [[0u8; 16]; 16];
                    let mut r_arr = [[0u8; 16]; 16];
                    let mut tw = [0u64; 16];
                    for off in (0..pairs).step_by(16) {
                        for i in 0..16 {
                            l_arr[i] = cur[2 * (off + i)];
                            r_arr[i] = cur[2 * (off + i) + 1];
                            tw[i] = tw_ht_node(tree.layer, (tree.tree_idx << tree.h) | (lv_base + (off + i) as u64));
                        }
                        let (lvv, rvv) = (pack16_nodes(&l_arr), pack16_nodes(&r_arr));
                        let (tlo, thi) = tw_lohi(&tw);
                        let m = mix64_star_2child_x16(&lvv, &rvv);
                        let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
                        next[off..off + 16].copy_from_slice(&unpack16_nodes(&[hh[0], hh[1], hh[2], hh[3]]));
                    }
                } else {
                    for k in 0..pairs {
                        let ph = (tree.tree_idx << tree.h) | (lv_base + k as u64);
                        next[k] = hash_pair(pk_seed, &cur[2 * k], &cur[2 * k + 1], tw_ht_node(tree.layer, ph));
                    }
                }
                cur = next;
                idx_in >>= 1;
            }
        }
        let mut hp = (1usize << (tree.h - tree.h_min)) + ((leaf >> tree.h_min) as usize);
        for _ in tree.h_min..tree.h {
            path.push(tree.nodes[hp ^ 1]);
            hp >>= 1;
        }
        path
    }

    /// Sign ALL 16 FORS trees simultaneously in ONE 16-lane AVX-512 SIMD vector (100% utilization)!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn fors_sign_all16_x16(
        sk_seed: &[u8; 32], pk_seed: &[u8; 32], a: u32, j: u64, fidx: &[usize; K_FORS],
    ) -> ([[u8; 16]; K_FORS], Vec<[[u8; 16]; K_FORS]>, [[u8; 16]; K_FORS]) {
        let sk_w = key_words(sk_seed);
        let pk_w = key_words(pk_seed);
        let n = 1usize << a;
        let mut sk_targets = [[0u8; 16]; K_FORS];
        // Store transposed leaf vectors: cur[idx] holds 16 lanes (one per FORS tree i in 0..16)!
        let mut cur = vec![[_mm512_setzero_si512(); 4]; n];
        let mut tw = [0u64; 16];
        for grp in 0..(n / 2) {
            for i in 0..16 { tw[i] = tw_fors_prg(a, j, i as u64, grp as u64); }
            let (s0, s1) = b3_prg_x16_transposed(&sk_w, &tw);
            let idx0 = 2 * grp;
            let idx1 = idx0 + 1;
            // Extract target SK leaf for any tree whose fidx[i] matches idx0 or idx1
            if fidx.iter().any(|&t| t == idx0) {
                let u0 = unpack16_nodes(&s0);
                for i in 0..16 { if fidx[i] == idx0 { sk_targets[i] = u0[i]; } }
            }
            if fidx.iter().any(|&t| t == idx1) {
                let u1 = unpack16_nodes(&s1);
                for i in 0..16 { if fidx[i] == idx1 { sk_targets[i] = u1[i]; } }
            }
            for i in 0..16 { tw[i] = tw_fors_leaf(a, j, i as u64, idx0 as u64); }
            let (tlo, thi) = tw_lohi(&tw);
            let h0 = blake3_compress_x16_transposed(&pk_w, &mix64_star_1child_x16(&s0), tlo, thi, 64);
            cur[idx0] = [h0[0], h0[1], h0[2], h0[3]];

            for i in 0..16 { tw[i] = tw_fors_leaf(a, j, i as u64, idx1 as u64); }
            let (tlo, thi) = tw_lohi(&tw);
            let h1 = blake3_compress_x16_transposed(&pk_w, &mix64_star_1child_x16(&s1), tlo, thi, 64);
            cur[idx1] = [h1[0], h1[1], h1[2], h1[3]];
        }
        // Extract auth paths & hash internal levels 100% vertically across all 16 trees!
        let mut paths = vec![[[0u8; 16]; K_FORS]; a as usize];
        let mut idxs = *fidx;
        let mut lv_base = 1u64 << (a - 1);
        for lv in 0..(a as usize) {
            // Pull sibling for each tree i at cur[idxs[i] ^ 1]
            let mut unpacked_cache: Vec<Option<[[u8; 16]; 16]>> = vec![None; cur.len()];
            for i in 0..16 {
                let sib = idxs[i] ^ 1;
                if unpacked_cache[sib].is_none() {
                    unpacked_cache[sib] = Some(unpack16_nodes(&cur[sib]));
                }
                paths[lv][i] = unpacked_cache[sib].unwrap()[i];
                idxs[i] >>= 1;
            }
            let pairs = cur.len() / 2;
            let mut next = vec![[_mm512_setzero_si512(); 4]; pairs];
            for k in 0..pairs {
                for i in 0..16 { tw[i] = tw_fors_node(a, j, i as u64, lv_base + k as u64); }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_2child_x16(&cur[2 * k], &cur[2 * k + 1]);
                let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
                next[k] = [hh[0], hh[1], hh[2], hh[3]];
            }
            cur = next;
            lv_base >>= 1;
        }
        let roots = unpack16_nodes(&cur[0]);
        (sk_targets, paths, roots)
    }

    /// Verify ALL 16 FORS auth paths simultaneously in ONE 16-lane AVX-512 SIMD vector (`1 + a` calls total)!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn fors_verify_all16_x16(
        pk_seed: &[u8; 32], a: u32, j: u64, fidx: &[usize; K_FORS],
        sk_leaves: &[[u8; 16]; K_FORS], sib_levels: &[[[u8; 16]; K_FORS]],
    ) -> [[u8; 16]; K_FORS] {
        let pk_w = key_words(pk_seed);
        let sk_v = pack16_nodes(sk_leaves);
        let mut tw = [0u64; 16];
        for i in 0..16 { tw[i] = tw_fors_leaf(a, j, i as u64, fidx[i] as u64); }
        let (tlo, thi) = tw_lohi(&tw);
        let hh = blake3_compress_x16_transposed(&pk_w, &mix64_star_1child_x16(&sk_v), tlo, thi, 64);
        let mut node = [hh[0], hh[1], hh[2], hh[3]];

        let mut hp = [0u64; 16];
        let mut idx = [0usize; 16];
        for i in 0..16 {
            hp[i] = (1u64 << a) + fidx[i] as u64;
            idx[i] = fidx[i];
        }
        for lv in 0..(a as usize) {
            let sib_v = pack16_nodes(&sib_levels[lv]);
            // Select (left, right) per lane based on `idx[i] & 1` via AVX-512 mask blend!
            let mut odd_mask: u16 = 0;
            for i in 0..16 {
                if (idx[i] & 1) != 0 { odd_mask |= 1u16 << i; }
                hp[i] >>= 1;
                idx[i] >>= 1;
                tw[i] = tw_fors_node(a, j, i as u64, hp[i]);
            }
            let mut left = [_mm512_setzero_si512(); 4];
            let mut right = [_mm512_setzero_si512(); 4];
            for w in 0..4 {
                left[w]  = _mm512_mask_blend_epi32(odd_mask, node[w], sib_v[w]);
                right[w] = _mm512_mask_blend_epi32(odd_mask, sib_v[w], node[w]);
            }
            let (tlo, thi) = tw_lohi(&tw);
            let m = mix64_star_2child_x16(&left, &right);
            let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
            node = [hh[0], hh[1], hh[2], hh[3]];
        }
        unpack16_nodes(&node)
    }

    /// 16-way AVX-512 WOTS signing (`64` chains batched by step budget, zero wasted steps)!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn wots_sign_x16(
        sk_seed: &[u8; 32], pk_seed: &[u8; 32], msg16: &[u8; 16], layer: u64, pos: u64,
    ) -> [[u8; 16]; L_WOTS] {
        let sk_w = key_words(sk_seed);
        let pk_w = key_words(pk_seed);
        let v = wots_mt_digits_fast(msg16);
        let mut nodes = [[0u8; 16]; L_WOTS];
        // 32 PRG groups = exactly 2 x16 batches!
        for b in 0..2 {
            let mut tw = [0u64; 16];
            for i in 0..16 { tw[i] = tw_wots_prg(layer, pos, (b * 16 + i) as u64); }
            let (lo, hi) = b3_prg_x16_transposed(&sk_w, &tw);
            let u0 = unpack16_nodes(&lo);
            let u1 = unpack16_nodes(&hi);
            for i in 0..16 {
                nodes[2 * (b * 16 + i)] = u0[i];
                nodes[2 * (b * 16 + i) + 1] = u1[i];
            }
        }
        // Run 4 rounds across all active chains (max 64 -> 4 batches, then <= 41 -> 3, <= 29 -> 2, <= 23 -> 2)!
        for s in 0..(WOTS_W as u8 - 1) {
            let mut active = [0usize; L_WOTS];
            let mut na = 0usize;
            for c in 0..L_WOTS {
                let target_steps = (WOTS_W as u8 - 1) - v[c];
                if s < target_steps { active[na] = c; na += 1; }
            }
            for off in (0..na).step_by(16) {
                let cnt = (na - off).min(16);
                let mut inp = [[0u8; 16]; 16];
                let mut tw = [0u64; 16];
                for i in 0..cnt {
                    let c = active[off + i];
                    inp[i] = nodes[c];
                    tw[i] = tw_wots_step(layer, pos, c as u64, s as u64);
                }
                let nv = pack16_nodes(&inp);
                let (tlo, thi) = tw_lohi(&tw);
                let hh = blake3_compress_x16_transposed(&pk_w, &mix64_star_1child_x16(&nv), tlo, thi, 64);
                let out = unpack16_nodes(&[hh[0], hh[1], hh[2], hh[3]]);
                for i in 0..cnt { nodes[active[off + i]] = out[i]; }
            }
        }
        nodes
    }

    /// 16-way AVX-512 WOTS verification (`89` total remaining steps across 64 chains + 16-way 4-ary fold)!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn wots_pk_from_sig_x16(
        pk_seed: &[u8; 32], msg16: &[u8; 16], sig: &[[u8; 16]; L_WOTS], layer: u64, pos: u64,
    ) -> [u8; 16] {
        let pk_w = key_words(pk_seed);
        let v = wots_mt_digits_fast(msg16);
        let mut nodes = *sig;
        let mut cur_s = [0u8; L_WOTS];
        for c in 0..L_WOTS { cur_s[c] = (WOTS_W as u8 - 1) - v[c]; }
        // Advance all chains with remaining steps in 16-way batches!
        loop {
            let mut active = [0usize; L_WOTS];
            let mut na = 0usize;
            for c in 0..L_WOTS {
                if cur_s[c] < (WOTS_W as u8 - 1) { active[na] = c; na += 1; }
            }
            if na == 0 { break; }
            for off in (0..na).step_by(16) {
                let cnt = (na - off).min(16);
                let mut inp = [[0u8; 16]; 16];
                let mut tw = [0u64; 16];
                for i in 0..cnt {
                    let c = active[off + i];
                    inp[i] = nodes[c];
                    tw[i] = tw_wots_step(layer, pos, c as u64, cur_s[c] as u64);
                    cur_s[c] += 1;
                }
                let nv = pack16_nodes(&inp);
                let (tlo, thi) = tw_lohi(&tw);
                let hh = blake3_compress_x16_transposed(&pk_w, &mix64_star_1child_x16(&nv), tlo, thi, 64);
                let out = unpack16_nodes(&[hh[0], hh[1], hh[2], hh[3]]);
                for i in 0..cnt { nodes[active[off + i]] = out[i]; }
            }
        }
        // 4-ary fold level 1 (64 -> 16) in ONE x16 SIMD call, then level 2+3 (16 -> 4 -> 1) in 5 scalar calls!
        let mut c0 = [[0u8; 16]; 16];
        let mut c1 = [[0u8; 16]; 16];
        let mut c2 = [[0u8; 16]; 16];
        let mut c3 = [[0u8; 16]; 16];
        let mut tw = [0u64; 16];
        for k in 0..16 {
            c0[k] = nodes[4 * k];
            c1[k] = nodes[4 * k + 1];
            c2[k] = nodes[4 * k + 2];
            c3[k] = nodes[4 * k + 3];
            tw[k] = tw_wots_fold(layer, pos, k as u64);
        }
        let (tlo, thi) = tw_lohi(&tw);
        let m = mix64_star_4child_x16(&pack16_nodes(&c0), &pack16_nodes(&c1), &pack16_nodes(&c2), &pack16_nodes(&c3));
        let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
        let lvl16 = unpack16_nodes(&[hh[0], hh[1], hh[2], hh[3]]);
        let mut lvl4 = [[0u8; 16]; 4];
        for k in 0..4 {
            let mut blk = [0u8; 64];
            for j in 0..4 { blk[16 * j..16 * j + 16].copy_from_slice(&lvl16[4 * k + j]); }
            lvl4[k] = thash_1x_fast(pk_seed, &blk, tw_wots_fold(layer, pos, (16 + k) as u64))[0..16].try_into().unwrap();
        }
        let mut blk = [0u8; 64];
        for j in 0..4 { blk[16 * j..16 * j + 16].copy_from_slice(&lvl4[j]); }
        thash_1x_fast(pk_seed, &blk, tw_wots_fold(layer, pos, 20))[0..16].try_into().unwrap()
    }

    /// 16-way AVX-512 `R_slot` grinding with exact 7-XOR vertical `Mix64*` delta (`a2` invariant!)
    /// AND 2-instruction SIMD epoch prefilter (`_mm512_cmpeq_epi32_mask`) — ZERO unpacking on 99.95% of batches!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn grind_r_slot_x16(
        pk_seed: &[u8; 32], d_msg: &[u8; 32], r_msg: &[u8; 28], r0: u32,
        shape: &VkShape, active_epoch: u64, used_bitmap: &mut [u64],
    ) -> Result<(u32, [usize; K_FORS], u64), &'static str> {
        let pk_w = key_words(pk_seed);
        let mut x_base = [0u8; 64];
        x_base[0..32].copy_from_slice(d_msg);
        x_base[32..60].copy_from_slice(r_msg);
        let mix_base = mix64_star(&x_base);
        let mut base_v = [_mm512_setzero_si512(); 16];
        for w in 0..16 {
            let val = u32::from_le_bytes(mix_base[4 * w..4 * w + 4].try_into().unwrap());
            base_v[w] = _mm512_set1_epi32(val as i32);
        }
        let tw_x = tw_ctrl(DOM_X, 0);
        let tlo = _mm512_set1_epi32((tw_x & 0xFFFF_FFFF) as u32 as i32);
        let thi = _mm512_set1_epi32((tw_x >> 32) as u32 as i32);
        let h0 = shape.heights[0];
        let ep_bit_start = (K_FORS as u32) * shape.a + h0;
        let ep_bits = shape.total_h() - h0;
        let ep_w0 = (ep_bit_start / 32) as usize;
        let ep_sh = ep_bit_start % 32;
        let fast_single_word = shape.d > 1 && ep_bits > 0 && (ep_sh + ep_bits <= 32);
        let ep_mask_v = _mm512_set1_epi32((((1u64 << ep_bits) - 1) as u32) as i32);
        let target_ep_v = _mm512_set1_epi32((active_epoch as u32) as i32);
        let z = _mm512_setzero_si512();

        let mut ctr: u64 = 0;
        while ctr < (u32::MAX as u64) {
            let mut rs = [0u32; 16];
            for i in 0..16 { rs[i] = r0 ^ ((ctr as u32).wrapping_add(i as u32)); }
            let d3 = _mm512_loadu_si512(rs.as_ptr() as *const _);
            let d_vec = [z, z, z, d3];
            let r1  = rolb128_x16::<1>(&d_vec);
            let r5  = rolb128_x16::<5>(&d_vec);
            let r7  = rolb128_x16::<7>(&d_vec);
            let r10 = rolb128_x16::<10>(&d_vec);
            let r11 = rolb128_x16::<11>(&d_vec);
            let r15 = rolb128_x16::<15>(&d_vec);
            let mut m = base_v;
            for j in 0..4 {
                m[j]     = _mm512_xor_si512(base_v[j], _mm512_ternarylogic_epi32(r7[j], r11[j], r15[j], 0x96));
                m[4 + j] = _mm512_xor_si512(base_v[4 + j], _mm512_ternarylogic_epi32(r1[j], r5[j], r10[j], 0x96));
            }
            m[15] = _mm512_xor_si512(base_v[15], d3);
            let hh = blake3_compress_x16_transposed(&pk_w, &m, tlo, thi, 64);
            let hit_mask: u16 = if fast_single_word {
                let shifted = _mm512_srl_epi32(hh[ep_w0], _mm_cvtsi32_si128(ep_sh as i32));
                _mm512_cmpeq_epi32_mask(_mm512_and_si512(shifted, ep_mask_v), target_ep_v)
            } else {
                0xFFFF
            };
            if hit_mask != 0 {
                let xs = unpack16_digests32(&hh);
                let mut mk = hit_mask;
                while mk != 0 {
                    let i = mk.trailing_zeros() as usize;
                    mk &= mk - 1;
                    let (fi, cand_j) = unpack_x(&xs[i], shape);
                    let ep = if shape.d == 1 { 0 } else { cand_j >> h0 };
                    if ep == active_epoch {
                        let slot = (cand_j & ((1u64 << h0) - 1)) as usize;
                        let w = slot / 64;
                        let b = 1u64 << (slot % 64);
                        if (used_bitmap[w] & b) == 0 {
                            used_bitmap[w] |= b;
                            return Ok((rs[i], fi, cand_j));
                        }
                    }
                }
            }
            ctr += 16;
        }
        Err("epoch exhausted")
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn keygen_x16(
        master_seed: &[u8; 32], shape: VkShape, device_id: u32, top_h_min: u32,
    ) -> Result<SigningKey, &'static str> {
        shape.validate()?;
        if device_id >= (1 << 24) { return Err("device_id must be < 2^24"); }
        let (pk_seed, sk_seed, sk_prf) = derive_shape_keys(master_seed, shape);
        let top_layer = (shape.d - 1) as u64;
        let top_h = shape.heights[shape.d - 1];
        let top_tree = build_ht_tree_x16(&sk_seed, &pk_seed, top_layer, 0, top_h, top_h_min.min(top_h));
        let vk = VerifyingKey { pk_seed, root: top_tree.root(), shape };
        Ok(SigningKey { sk_seed, sk_prf, vk, top_tree, device_id, sig_count: 0, epoch_cache: None })
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn init_epoch_cache_x16(sk: &mut SigningKey, epoch: u64, bottom_h_min: u32) {
        let h0 = sk.vk.shape.heights[0];
        let bottom_tree = build_ht_tree_x16(&sk.sk_seed, &sk.vk.pk_seed, 0, epoch, h0, bottom_h_min.min(h0));
        let words = ((1usize << h0) + 63) / 64;
        sk.epoch_cache = Some(EpochCache { active_epoch: epoch, bottom_tree, used_bitmap: vec![0u64; words] });
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn sign_x16(
        sk: &mut SigningKey, ctx: &[u8], msg: &[u8], opt_rand: &[u8; 32],
    ) -> Result<Vec<u8>, &'static str> {
        let ctx_pref = ctx_frame_prefix(ctx)?;
        let count_for_sig = if sk.device_id == 0 {
            0u64
        } else {
            if sk.sig_count >= (1u64 << 40) - 1 { return Err("audit counter exhausted (2^40 - 1)"); }
            sk.sig_count += 1;
            sk.sig_count
        };
        let meta8 = (((sk.device_id as u64) << 40) | count_for_sig).to_le_bytes();
        let mut in_blk = [0u8; 64]; in_blk[0..32].copy_from_slice(opt_rand);
        let k_in = thash_block(&sk.sk_prf, &in_blk, tw_ctrl(DOM_SALT_IN, 0));
        let d_salt = keyed_hash_parts(&k_in, &[&meta8, &ctx_pref, msg]);
        let mut out_blk = [0u8; 64];
        out_blk[0..32].copy_from_slice(&d_salt); out_blk[32..64].copy_from_slice(opt_rand);
        let salt_raw = thash_block(&sk.sk_prf, &out_blk, tw_ctrl(DOM_SALT_OUT, 0));

        let mut r = [0u8; 32];
        let r0 = u32::from_le_bytes(salt_raw[28..32].try_into().unwrap());
        if sk.device_id != 0 {
            let twk = sk.audit_key();
            let mut mask_in = [0u8; 64]; mask_in[0..20].copy_from_slice(&salt_raw[0..20]);
            let mask = thash_block(&twk.0, &mask_in, tw_ctrl(DOM_KDF, 3));
            r[0..20].copy_from_slice(&salt_raw[0..20]);
            for i in 0..8 { r[20 + i] = meta8[i] ^ mask[i]; }
        } else {
            r[0..28].copy_from_slice(&salt_raw[0..28]);
        }

        let mut kmsg_blk = [0u8; 64];
        kmsg_blk[0..28].copy_from_slice(&r[0..28]);
        kmsg_blk[28..32].copy_from_slice(&sk.vk.shape.pack_u32().to_le_bytes());
        kmsg_blk[32..48].copy_from_slice(&sk.vk.root);
        let k_msg = thash_block(&sk.vk.pk_seed, &kmsg_blk, tw_ctrl(DOM_KMSG, 0));
        let d_msg = keyed_hash_parts(&k_msg, &[&ctx_pref, msg]);

        let shape = sk.vk.shape;
        let (fidx, j) = if let Some(ec) = sk.epoch_cache.as_mut() {
            let r_msg: [u8; 28] = r[0..28].try_into().unwrap();
            let (r_slot, fi, cand_j) = grind_r_slot_x16(
                &sk.vk.pk_seed, &d_msg, &r_msg, r0, &shape, ec.active_epoch, &mut ec.used_bitmap,
            )?;
            r[28..32].copy_from_slice(&r_slot.to_le_bytes());
            (fi, cand_j)
        } else {
            r[28..32].copy_from_slice(&r0.to_le_bytes());
            let mut x_blk = [0u8; 64];
            x_blk[0..32].copy_from_slice(&d_msg); x_blk[32..64].copy_from_slice(&r);
            unpack_x(&thash_block(&sk.vk.pk_seed, &x_blk, tw_ctrl(DOM_X, 0)), &shape)
        };

        let mut sig = Vec::with_capacity(shape.exact_sig_bytes());
        sig.extend_from_slice(&r);
        let (sk_targets, fors_paths, fors_roots) = fors_sign_all16_x16(&sk.sk_seed, &sk.vk.pk_seed, shape.a, j, &fidx);
        for i in 0..K_FORS {
            sig.extend_from_slice(&sk_targets[i]);
            for lv in 0..(shape.a as usize) { sig.extend_from_slice(&fors_paths[lv][i]); }
        }
        let mut cur_root = fold_4ary_16_fast(&sk.vk.pk_seed, &fors_roots, |st| tw_fors_fold(j, st));
        let mut rem_j = j;
        for l in 0..shape.d {
            let hl = shape.heights[l];
            let leaf = rem_j & ((1u64 << hl) - 1);
            let tree_idx = rem_j >> hl;
            let wots_s = wots_sign_x16(&sk.sk_seed, &sk.vk.pk_seed, &cur_root, l as u64, rem_j);
            for w in &wots_s { sig.extend_from_slice(w); }
            let path = if l == shape.d - 1 {
                auth_path_x16(&sk.top_tree, &sk.sk_seed, &sk.vk.pk_seed, leaf)
            } else if l == 0 && sk.epoch_cache.as_ref().is_some_and(|e| e.active_epoch == tree_idx) {
                auth_path_x16(&sk.epoch_cache.as_ref().unwrap().bottom_tree, &sk.sk_seed, &sk.vk.pk_seed, leaf)
            } else {
                let tmp = build_ht_tree_x16(&sk.sk_seed, &sk.vk.pk_seed, l as u64, tree_idx, hl, 0);
                auth_path_x16(&tmp, &sk.sk_seed, &sk.vk.pk_seed, leaf)
            };
            for p in &path { sig.extend_from_slice(p); }
            let leaf_pk = wots_pk_from_sig_x16(&sk.vk.pk_seed, &cur_root, &wots_s, l as u64, rem_j);
            cur_root = verify_ht_path_fast(&sk.vk.pk_seed, leaf_pk, l as u64, tree_idx, hl, leaf, &path);
            rem_j = tree_idx;
        }
        debug_assert_eq!(cur_root, sk.vk.root);
        Ok(sig)
    }

    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn verify_x16(vk: &VerifyingKey, ctx: &[u8], msg: &[u8], sig: &[u8]) -> bool {
        if vk.shape.validate().is_err() { return false; }
        if ctx.len() > 255 { return false; }
        if sig.len() != vk.shape.exact_sig_bytes() { return false; }
        let r: [u8; 32] = sig[0..32].try_into().unwrap();
        let mut kmsg_blk = [0u8; 64];
        kmsg_blk[0..28].copy_from_slice(&r[0..28]);
        kmsg_blk[28..32].copy_from_slice(&vk.shape.pack_u32().to_le_bytes());
        kmsg_blk[32..48].copy_from_slice(&vk.root);
        let k_msg = thash_1x_fast(&vk.pk_seed, &kmsg_blk, tw_ctrl(DOM_KMSG, 0));
        let hdr = [0x00u8, ctx.len() as u8];
        let d_msg = keyed_hash_parts(&k_msg, &[&hdr, ctx, msg]);
        let mut x_blk = [0u8; 64];
        x_blk[0..32].copy_from_slice(&d_msg); x_blk[32..64].copy_from_slice(&r);
        let (fidx, j) = unpack_x(&thash_1x_fast(&vk.pk_seed, &x_blk, tw_ctrl(DOM_X, 0)), &vk.shape);

        let mut off = 32usize;
        let a = vk.shape.a as usize;
        let mut sk_leaves = [[0u8; 16]; K_FORS];
        let mut sib_levels = [[[0u8; 16]; K_FORS]; 13];
        for i in 0..K_FORS {
            sk_leaves[i] = sig[off..off + 16].try_into().unwrap();
            off += 16;
            for lv in 0..a {
                sib_levels[lv][i] = sig[off..off + 16].try_into().unwrap();
                off += 16;
            }
        }
        let fors_roots = fors_verify_all16_x16(&vk.pk_seed, vk.shape.a, j, &fidx, &sk_leaves, &sib_levels[..a]);
        let mut cur_root = fold_4ary_16_fast(&vk.pk_seed, &fors_roots, |st| tw_fors_fold(j, st));
        let mut rem_j = j;
        let mut path_buf = [[0u8; 16]; 40];
        for l in 0..vk.shape.d {
            let hl = vk.shape.heights[l] as usize;
            let leaf = rem_j & ((1u64 << hl) - 1);
            let tree_idx = rem_j >> hl;
            let mut wots_s = [[0u8; 16]; L_WOTS];
            for c in 0..L_WOTS {
                wots_s[c] = sig[off..off + 16].try_into().unwrap();
                off += 16;
            }
            for lv in 0..hl {
                path_buf[lv] = sig[off..off + 16].try_into().unwrap();
                off += 16;
            }
            let leaf_pk = wots_pk_from_sig_x16(&vk.pk_seed, &cur_root, &wots_s, l as u64, rem_j);
            cur_root = verify_ht_path_fast(&vk.pk_seed, leaf_pk, l as u64, tree_idx, hl as u32, leaf, &path_buf[..hl]);
            rem_j = tree_idx;
        }
        off == sig.len() && cur_root == vk.root
    }

    /// 16-Signature Independent Multi-Key Batch Verifier (`16` distinct `(VK_i, ctx_i, msg_i, sig_i)` of shared shape!):
    /// Runs EVERY SINGLE ONE of the 402/560 compressions (FORS, WOTS, AND all 30 serial Merkle steps!) at
    /// **100.0% 16-lane AVX-512 utilization** — ideal for Zcash / blockchain block validation!
    #[target_feature(enable = "avx512f,avx512vl,avx512bw,avx512vbmi2")]
    pub unsafe fn verify_batch16_x16(
        vks: &[&VerifyingKey; 16],
        ctxs: &[&[u8]; 16],
        msgs: &[&[u8]; 16],
        sigs: &[&[u8]; 16],
    ) -> [bool; 16] {
        let shape = vks[0].shape;
        let mut ok = [true; 16];
        if shape.validate().is_err() { return [false; 16]; }
        let exp_len = shape.exact_sig_bytes();
        for i in 0..16 {
            if vks[i].shape != shape || ctxs[i].len() > 255 || sigs[i].len() != exp_len {
                ok[i] = false;
            }
        }
        // Pack 16 independent `pk_seed` keys into 8 transposed `__m512i` registers!
        let mut kw = [[0u32; 16]; 8];
        for lane in 0..16 {
            for w in 0..8 {
                kw[w][lane] = u32::from_le_bytes(vks[lane].pk_seed[4 * w..4 * w + 4].try_into().unwrap());
            }
        }
        let key_v = [
            _mm512_loadu_si512(kw[0].as_ptr() as *const _), _mm512_loadu_si512(kw[1].as_ptr() as *const _),
            _mm512_loadu_si512(kw[2].as_ptr() as *const _), _mm512_loadu_si512(kw[3].as_ptr() as *const _),
            _mm512_loadu_si512(kw[4].as_ptr() as *const _), _mm512_loadu_si512(kw[5].as_ptr() as *const _),
            _mm512_loadu_si512(kw[6].as_ptr() as *const _), _mm512_loadu_si512(kw[7].as_ptr() as *const _),
        ];
        let blen64 = _mm512_set1_epi32(64);

        // 1. Compute H_MSG (K_msg, D_msg, X) per lane -> extract (fidx[16][16], j[16])!
        let mut fidx = [[0usize; K_FORS]; 16];
        let mut js = [0u64; 16];
        for lane in 0..16 {
            if !ok[lane] { continue; }
            let r: [u8; 32] = sigs[lane][0..32].try_into().unwrap();
            let mut kmsg_blk = [0u8; 64];
            kmsg_blk[0..28].copy_from_slice(&r[0..28]);
            kmsg_blk[28..32].copy_from_slice(&shape.pack_u32().to_le_bytes());
            kmsg_blk[32..48].copy_from_slice(&vks[lane].root);
            let k_msg = thash_1x_fast(&vks[lane].pk_seed, &kmsg_blk, tw_ctrl(DOM_KMSG, 0));
            let hdr = [0x00u8, ctxs[lane].len() as u8];
            let d_msg = keyed_hash_parts(&k_msg, &[&hdr, ctxs[lane], msgs[lane]]);
            let mut x_blk = [0u8; 64];
            x_blk[0..32].copy_from_slice(&d_msg); x_blk[32..64].copy_from_slice(&r);
            let (fi, j) = unpack_x(&thash_1x_fast(&vks[lane].pk_seed, &x_blk, tw_ctrl(DOM_X, 0)), &shape);
            fidx[lane] = fi;
            js[lane] = j;
        }

        // 2. Verify ALL 16 FORS trees across ALL 16 signatures in parallel (lane = signature)!
        let a = shape.a as usize;
        let mut fors_roots = [[_mm512_setzero_si512(); 4]; K_FORS];
        for tree_i in 0..K_FORS {
            let tree_off = 32 + tree_i * (1 + a) * 16;
            let mut sk_arr = [[0u8; 16]; 16];
            let mut tw = [0u64; 16];
            let mut hp = [0u64; 16];
            let mut idx = [0usize; 16];
            for lane in 0..16 {
                if ok[lane] { sk_arr[lane] = sigs[lane][tree_off..tree_off + 16].try_into().unwrap(); }
                idx[lane] = fidx[lane][tree_i];
                hp[lane] = (1u64 << a) + idx[lane] as u64;
                tw[lane] = tw_fors_leaf(shape.a, js[lane], tree_i as u64, idx[lane] as u64);
            }
            let (tlo, thi) = tw_lohi(&tw);
            let m = mix64_star_1child_x16(&pack16_nodes(&sk_arr));
            let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
            let mut node = [hh[0], hh[1], hh[2], hh[3]];
            for lv in 0..a {
                let sib_off = tree_off + (1 + lv) * 16;
                let mut sib_arr = [[0u8; 16]; 16];
                let mut odd_mask: u16 = 0;
                for lane in 0..16 {
                    if ok[lane] { sib_arr[lane] = sigs[lane][sib_off..sib_off + 16].try_into().unwrap(); }
                    if (idx[lane] & 1) != 0 { odd_mask |= 1u16 << lane; }
                    hp[lane] >>= 1; idx[lane] >>= 1;
                    tw[lane] = tw_fors_node(shape.a, js[lane], tree_i as u64, hp[lane]);
                }
                let sib_v = pack16_nodes(&sib_arr);
                let mut left = [_mm512_setzero_si512(); 4];
                let mut right = [_mm512_setzero_si512(); 4];
                for w in 0..4 {
                    left[w]  = _mm512_mask_blend_epi32(odd_mask, node[w], sib_v[w]);
                    right[w] = _mm512_mask_blend_epi32(odd_mask, sib_v[w], node[w]);
                }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_2child_x16(&left, &right);
                let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
                node = [hh[0], hh[1], hh[2], hh[3]];
            }
            fors_roots[tree_i] = node;
        }
        // 4-ary FORS fold (16 -> 4 -> 1) across all 16 signatures in 5 x16 calls!
        let mut flvl4 = [[_mm512_setzero_si512(); 4]; 4];
        let mut tw = [0u64; 16];
        for k in 0..4 {
            for lane in 0..16 { tw[lane] = tw_fors_fold(js[lane], k as u64); }
            let (tlo, thi) = tw_lohi(&tw);
            let m = mix64_star_4child_x16(&fors_roots[4*k], &fors_roots[4*k+1], &fors_roots[4*k+2], &fors_roots[4*k+3]);
            let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
            flvl4[k] = [hh[0], hh[1], hh[2], hh[3]];
        }
        for lane in 0..16 { tw[lane] = tw_fors_fold(js[lane], 4); }
        let (tlo, thi) = tw_lohi(&tw);
        let m = mix64_star_4child_x16(&flvl4[0], &flvl4[1], &flvl4[2], &flvl4[3]);
        let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
        let mut cur_root = [hh[0], hh[1], hh[2], hh[3]];

        // 3. Hypertree layers 0..d: WOTS-MT (grouped by exact fixed step buckets!) + 16-way Merkle auth paths!
        let mut off = 32 + K_FORS * (1 + a) * 16;
        let mut rem_j = js;
        for l in 0..shape.d {
            let hl = shape.heights[l] as usize;
            let roots_u = unpack16_nodes(&cur_root);
            // Bucket each signature's 64 chains by exact remaining step count `v in 0..=4`!
            // Remember: EVERY signature has the EXACT SAME bucket counts (23, 14, 12, 9, 6)!!
            // So for every bucket `b in 1..=4` and slot `q in 0..WOTS_COUNTS[b]`, ALL 16 lanes run EXACTLY `b` steps!!
            let mut chains_by_bucket = [[[0usize; 23]; 5]; 16];
            for lane in 0..16 {
                let v = wots_mt_digits_fast(&roots_u[lane]);
                let mut pos_in = [0usize; 5];
                for c in 0..L_WOTS {
                    let b = v[c] as usize;
                    chains_by_bucket[lane][b][pos_in[b]] = c;
                    pos_in[b] += 1;
                }
            }
            let mut tips_raw = [[[0u8; 16]; L_WOTS]; 16];
            // Bucket 0 (23 chains, 0 steps): copy directly!
            for lane in 0..16 {
                if !ok[lane] { continue; }
                for q in 0..WOTS_COUNTS[0] {
                    let c = chains_by_bucket[lane][0][q];
                    let co = off + c * 16;
                    tips_raw[lane][c] = sigs[lane][co..co + 16].try_into().unwrap();
                }
            }
            // Buckets 1..=4: 100.0% ZERO-WASTE 16-lane AVX-512 (exact fixed-type WOTS-MT superpower!!)!
            for b in 1..=4 {
                let start_s = (WOTS_W - 1 - b) as u64;
                for q in 0..WOTS_COUNTS[b] {
                    let mut inp = [[0u8; 16]; 16];
                    let mut c_idx = [0usize; 16];
                    for lane in 0..16 {
                        let c = chains_by_bucket[lane][b][q];
                        c_idx[lane] = c;
                        if ok[lane] {
                            let co = off + c * 16;
                            inp[lane] = sigs[lane][co..co + 16].try_into().unwrap();
                        }
                    }
                    let mut nv = pack16_nodes(&inp);
                    for step in 0..b {
                        let s = start_s + step as u64;
                        for lane in 0..16 { tw[lane] = tw_wots_step(l as u64, rem_j[lane], c_idx[lane] as u64, s); }
                        let (tlo, thi) = tw_lohi(&tw);
                        let hh = blake3_compress_x16_multikey(&key_v, &mix64_star_1child_x16(&nv), tlo, thi, blen64, 0x1B);
                        nv = [hh[0], hh[1], hh[2], hh[3]];
                    }
                    let done = unpack16_nodes(&nv);
                    for lane in 0..16 { tips_raw[lane][c_idx[lane]] = done[lane]; }
                }
            }
            off += L_WOTS * 16;

            // 4-ary WOTS fold (64 -> 16 -> 4 -> 1) across all 16 signatures in 21 x16 calls!
            let mut lvl16 = [[_mm512_setzero_si512(); 4]; 16];
            for k in 0..16 {
                let mut c0 = [[0u8; 16]; 16]; let mut c1 = [[0u8; 16]; 16];
                let mut c2 = [[0u8; 16]; 16]; let mut c3 = [[0u8; 16]; 16];
                for lane in 0..16 {
                    c0[lane] = tips_raw[lane][4*k];     c1[lane] = tips_raw[lane][4*k + 1];
                    c2[lane] = tips_raw[lane][4*k + 2]; c3[lane] = tips_raw[lane][4*k + 3];
                    tw[lane] = tw_wots_fold(l as u64, rem_j[lane], k as u64);
                }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_4child_x16(&pack16_nodes(&c0), &pack16_nodes(&c1), &pack16_nodes(&c2), &pack16_nodes(&c3));
                let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
                lvl16[k] = [hh[0], hh[1], hh[2], hh[3]];
            }
            let mut lvl4 = [[_mm512_setzero_si512(); 4]; 4];
            for k in 0..4 {
                for lane in 0..16 { tw[lane] = tw_wots_fold(l as u64, rem_j[lane], (16 + k) as u64); }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_4child_x16(&lvl16[4*k], &lvl16[4*k+1], &lvl16[4*k+2], &lvl16[4*k+3]);
                let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
                lvl4[k] = [hh[0], hh[1], hh[2], hh[3]];
            }
            for lane in 0..16 { tw[lane] = tw_wots_fold(l as u64, rem_j[lane], 20); }
            let (tlo, thi) = tw_lohi(&tw);
            let m = mix64_star_4child_x16(&lvl4[0], &lvl4[1], &lvl4[2], &lvl4[3]);
            let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
            let mut node = [hh[0], hh[1], hh[2], hh[3]];

            // 16-way Merkle auth path (100% full-lane AVX-512 even on serial Merkle chains!!)!
            let mut leaf = [0u64; 16];
            let mut tree_idx = [0u64; 16];
            let mut hp = [0u64; 16];
            for lane in 0..16 {
                leaf[lane] = rem_j[lane] & ((1u64 << hl) - 1);
                tree_idx[lane] = rem_j[lane] >> hl;
                hp[lane] = (1u64 << hl) + leaf[lane];
            }
            for lv in 0..hl {
                let sib_off = off + lv * 16;
                let mut sib_arr = [[0u8; 16]; 16];
                let mut odd_mask: u16 = 0;
                for lane in 0..16 {
                    if ok[lane] { sib_arr[lane] = sigs[lane][sib_off..sib_off + 16].try_into().unwrap(); }
                    if (leaf[lane] & 1) != 0 { odd_mask |= 1u16 << lane; }
                    hp[lane] >>= 1; leaf[lane] >>= 1;
                    tw[lane] = tw_ht_node(l as u64, (tree_idx[lane] << hl) | hp[lane]);
                }
                let sib_v = pack16_nodes(&sib_arr);
                let mut left = [_mm512_setzero_si512(); 4];
                let mut right = [_mm512_setzero_si512(); 4];
                for w in 0..4 {
                    left[w]  = _mm512_mask_blend_epi32(odd_mask, node[w], sib_v[w]);
                    right[w] = _mm512_mask_blend_epi32(odd_mask, sib_v[w], node[w]);
                }
                let (tlo, thi) = tw_lohi(&tw);
                let m = mix64_star_2child_x16(&left, &right);
                let hh = blake3_compress_x16_multikey(&key_v, &m, tlo, thi, blen64, 0x1B);
                node = [hh[0], hh[1], hh[2], hh[3]];
            }
            off += hl * 16;
            cur_root = node;
            rem_j = tree_idx;
        }
        let final_roots = unpack16_nodes(&cur_root);
        for lane in 0..16 {
            ok[lane] = ok[lane] && (final_roots[lane] == vks[lane].root);
        }
        ok
    }
}
