//! Clean reference prototype of the locked SLINCS-128[BLAKE3] (BLINCS vNext) architecture:
//! - Two uniform primitives (`thash_block`, `keyed_hash`) + `Mix64*` (zero `Double`, zero `pass` bit)
//! - Self-describing 4-byte `VK` shape (`d-1 | a-8 | h0..h3 | secCode`), ONE frozen `verify()`
//! - `[57:56]` 2-bit-prefix `t < 2^58` tweaks (`H <= 40`, stock `blake3::OutputReader::set_position(64*t)`)
//! - 3-call `Hedged-NMAC + Mix64*` (`0x3`/`0x2`), 3-step CR-free `H_MSG` (`0xC`/`0x1`, 1 call/try `R_slot`)
//! - Read-only `AuditKey` (`AK`) inside `20 B nonce || 8 B masked(device_id || count) || 4 B R_slot`

#[cfg(target_arch = "x86_64")]
pub mod simd_avx512;
#[cfg(target_arch = "x86_64")]
pub mod fast_x16;

pub const N_BYTES: usize = 16;
pub const K_FORS: usize = 16;
pub const L_WOTS: usize = 64;
pub const WOTS_W: usize = 5;
pub const WOTS_COUNTS: [usize; 5] = [23, 14, 12, 9, 6]; // sum = 64, sum(d_i) = 89

// --- 1. Mix64* (16 XORs, byte-aligned reversed Feistel, GL(2) unit-det Step 2) ---

#[inline]
fn rotl128(v: u128, bits: u32) -> u128 {
    v.rotate_left(bits)
}

#[inline]
pub fn mix64_star(blk: &[u8; 64]) -> [u8; 64] {
    let c0 = u128::from_le_bytes(blk[0..16].try_into().unwrap());
    let c1 = u128::from_le_bytes(blk[16..32].try_into().unwrap());
    let c2 = u128::from_le_bytes(blk[32..48].try_into().unwrap());
    let c3 = u128::from_le_bytes(blk[48..64].try_into().unwrap());
    let a2 = c2 ^ c0 ^ rotl128(c1, 32) ^ rotl128(c1, 8);
    let a3 = c3 ^ rotl128(c0, 64) ^ c1;
    let a0 = c0
        ^ rotl128(a2, 48) ^ rotl128(a2, 104) ^ rotl128(a2, 120)
        ^ rotl128(a3, 56) ^ rotl128(a3, 88) ^ rotl128(a3, 120);
    let a1 = c1
        ^ rotl128(a2, 32) ^ rotl128(a2, 96)
        ^ rotl128(a3, 8) ^ rotl128(a3, 40) ^ rotl128(a3, 80);
    let mut out = [0u8; 64];
    out[0..16].copy_from_slice(&a0.to_le_bytes());
    out[16..32].copy_from_slice(&a1.to_le_bytes());
    out[32..48].copy_from_slice(&a2.to_le_bytes());
    out[48..64].copy_from_slice(&a3.to_le_bytes());
    out
}

/// Specialized 1-child `Mix64*` (16 B input, `c1=c2=c3=0`): only 8 XORs (shares `rol(c0, 13)`).
#[inline]
pub fn mix64_star_1child(c0: &[u8; 16]) -> [u8; 64] {
    let x = u128::from_le_bytes(*c0);
    let t13 = rotl128(x, 104);
    let a0 = x ^ rotl128(x, 24) ^ rotl128(x, 48) ^ rotl128(x, 56) ^ t13;
    let a1 = rotl128(x, 16) ^ rotl128(x, 32) ^ rotl128(x, 72) ^ rotl128(x, 96) ^ t13;
    let a3 = rotl128(x, 64);
    let mut out = [0u8; 64];
    out[0..16].copy_from_slice(&a0.to_le_bytes());
    out[16..32].copy_from_slice(&a1.to_le_bytes());
    out[32..48].copy_from_slice(&x.to_le_bytes());
    out[48..64].copy_from_slice(&a3.to_le_bytes());
    out
}

/// Specialized 2-child `Mix64*` (32 B input, `c2=c3=0`): 14 XORs.
#[inline]
pub fn mix64_star_2child(c0: &[u8; 16], c1: &[u8; 16]) -> [u8; 64] {
    let x0 = u128::from_le_bytes(*c0);
    let x1 = u128::from_le_bytes(*c1);
    let a2 = x0 ^ rotl128(x1, 32) ^ rotl128(x1, 8);
    let a3 = rotl128(x0, 64) ^ x1;
    let a0 = x0
        ^ rotl128(a2, 48) ^ rotl128(a2, 104) ^ rotl128(a2, 120)
        ^ rotl128(a3, 56) ^ rotl128(a3, 88) ^ rotl128(a3, 120);
    let a1 = x1
        ^ rotl128(a2, 32) ^ rotl128(a2, 96)
        ^ rotl128(a3, 8) ^ rotl128(a3, 40) ^ rotl128(a3, 80);
    let mut out = [0u8; 64];
    out[0..16].copy_from_slice(&a0.to_le_bytes());
    out[16..32].copy_from_slice(&a1.to_le_bytes());
    out[32..48].copy_from_slice(&a2.to_le_bytes());
    out[48..64].copy_from_slice(&a3.to_le_bytes());
    out
}

/// Incremental `R_slot` update for `Mix64*(D || R_msg || r_slot)` from `base = Mix64*(D || R_msg || 0_4)`.
/// `a2` is invariant across all `R_slot` tries; only `a0, a1, a3` update via 7 XORs.
#[inline]
pub fn mix64_star_rslot_update(base: &[u8; 64], r_slot: u32) -> [u8; 64] {
    let d = (r_slot as u128) << 96;
    let b0 = u128::from_le_bytes(base[0..16].try_into().unwrap());
    let b1 = u128::from_le_bytes(base[16..32].try_into().unwrap());
    let b3 = u128::from_le_bytes(base[48..64].try_into().unwrap());
    let mut out = *base;
    let a0 = b0 ^ rotl128(d, 56) ^ rotl128(d, 88) ^ rotl128(d, 120);
    let a1 = b1 ^ rotl128(d, 8) ^ rotl128(d, 40) ^ rotl128(d, 80);
    let a3 = b3 ^ d;
    out[0..16].copy_from_slice(&a0.to_le_bytes());
    out[16..32].copy_from_slice(&a1.to_le_bytes());
    out[48..64].copy_from_slice(&a3.to_le_bytes());
    out
}

#[inline]
pub fn mix64_star_inv(blk: &[u8; 64]) -> [u8; 64] {
    let a0 = u128::from_le_bytes(blk[0..16].try_into().unwrap());
    let a1 = u128::from_le_bytes(blk[16..32].try_into().unwrap());
    let a2 = u128::from_le_bytes(blk[32..48].try_into().unwrap());
    let a3 = u128::from_le_bytes(blk[48..64].try_into().unwrap());
    let c0 = a0
        ^ rotl128(a2, 48) ^ rotl128(a2, 104) ^ rotl128(a2, 120)
        ^ rotl128(a3, 56) ^ rotl128(a3, 88) ^ rotl128(a3, 120);
    let c1 = a1
        ^ rotl128(a2, 32) ^ rotl128(a2, 96)
        ^ rotl128(a3, 8) ^ rotl128(a3, 40) ^ rotl128(a3, 80);
    let c2 = a2 ^ c0 ^ rotl128(c1, 32) ^ rotl128(c1, 8);
    let c3 = a3 ^ rotl128(c0, 64) ^ c1;
    let mut out = [0u8; 64];
    out[0..16].copy_from_slice(&c0.to_le_bytes());
    out[16..32].copy_from_slice(&c1.to_le_bytes());
    out[32..48].copy_from_slice(&c2.to_le_bytes());
    out[48..64].copy_from_slice(&c3.to_le_bytes());
    out
}

// --- 2. Two Uniform BLAKE3 Primitives (Stock `blake3` Crate, `t < 2^58`) ---

#[inline]
pub fn b3_prg(key: &[u8; 32], tweak: u64) -> [u8; 32] {
    debug_assert!(tweak < (1u64 << 58));
    let mut r = blake3::Hasher::new_keyed(key).finalize_xof();
    r.set_position(tweak * 64);
    let mut out = [0u8; 32];
    r.fill(&mut out);
    out
}

#[inline]
pub fn thash_block(key: &[u8; 32], blk: &[u8; 64], tweak: u64) -> [u8; 32] {
    debug_assert!(tweak < (1u64 << 58));
    let mixed = mix64_star(blk);
    let mut h = blake3::Hasher::new_keyed(key);
    h.update(&mixed);
    let mut r = h.finalize_xof();
    r.set_position(tweak * 64);
    let mut out = [0u8; 32];
    r.fill(&mut out);
    out
}

#[inline]
pub fn keyed_hash_parts(key: &[u8; 32], parts: &[&[u8]]) -> [u8; 32] {
    let mut h = blake3::Hasher::new_keyed(key);
    for p in parts {
        h.update(p);
    }
    *h.finalize().as_bytes()
}

// --- 3. `[57:56]` 2-Bit-Prefix `t < 2^58` Tweak Encodings (Zero `pass` Bit!) ---

#[inline] pub(crate) fn tw_wots_step(l: u64, pos: u64, c: u64, s: u64) -> u64 { (1 << 54) + (0 << 51) + (l << 49) + (pos << 9) + (c << 2) + s }
#[inline] pub(crate) fn tw_wots_prg(l: u64, pos: u64, grp: u64) -> u64 { (1 << 54) + (1 << 51) + (l << 49) + (pos << 7) + grp }
#[inline] pub(crate) fn tw_wots_fold(l: u64, pos: u64, st: u64) -> u64 { (1 << 54) + (2 << 51) + (l << 49) + (pos << 6) + st }
#[inline] pub(crate) fn tw_fors_fold(j: u64, st: u64) -> u64 { (1 << 54) + (3 << 51) + (j << 4) + st }
#[inline] pub(crate) fn tw_ht_node(l: u64, pos_heap: u64) -> u64 { (1 << 54) + (4 << 51) + (l << 40) + pos_heap }
#[inline] pub(crate) fn tw_ctrl(dom: u64, tag: u64) -> u64 { (1 << 54) + (5 << 51) + (dom << 47) + tag }
#[inline] pub(crate) fn tw_fors_prg(a: u32, j: u64, i: u64, grp: u64) -> u64 { (1 << 56) + (((j << 4) | i) << a) + grp }
#[inline] pub(crate) fn tw_fors_leaf(a: u32, j: u64, i: u64, idx: u64) -> u64 { (2 << 56) + (((j << 4) | i) << a) + idx }
#[inline] pub(crate) fn tw_fors_node(a: u32, j: u64, i: u64, hp: u64) -> u64 { (3 << 56) + (((j << 4) | i) << a) + hp }

pub(crate) const DOM_X: u64 = 0x1;
pub(crate) const DOM_SALT_OUT: u64 = 0x2;
pub(crate) const DOM_SALT_IN: u64 = 0x3;
pub(crate) const DOM_KMSG: u64 = 0xC;
pub(crate) const DOM_KDF: u64 = 0xE; // tag 0=SK_PRF, 1=PK_SEED, 2=AK, 3=AK_MASK

// --- 4. Self-Describing 4-Byte `VK` Shape (`d-1 | a-8 | h0..h3 | secCode`) ---

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct VkShape {
    pub d: usize,
    pub a: u32,
    pub heights: [u32; 4],
    pub sec_code: u8, // 0 = SLINCS-128
}

impl VkShape {
    pub fn new_128(a: u32, hs: &[u32]) -> Result<Self, &'static str> {
        if hs.is_empty() || hs.len() > 4 { return Err("d must be 1..=4"); }
        let mut heights = [0u32; 4];
        for (i, &h) in hs.iter().enumerate() { heights[i] = h; }
        let s = Self { d: hs.len(), a, heights, sec_code: 0 };
        s.validate()?;
        Ok(s)
    }
    pub fn total_h(&self) -> u32 { self.heights.iter().sum() }
    pub fn validate(&self) -> Result<(), &'static str> {
        if self.sec_code != 0 { return Err("only SLINCS-128 implemented in proto"); }
        if self.d < 1 || self.d > 4 { return Err("bad d"); }
        if self.a < 8 || self.a > 13 { return Err("bad a"); }
        for l in 0..4 {
            if l < self.d && (self.heights[l] < 1 || self.heights[l] > 40) { return Err("bad h_l"); }
            if l >= self.d && self.heights[l] != 0 { return Err("nonzero unused h_l"); }
        }
        let h = self.total_h();
        if h < 8 || h > 40 { return Err("H must be 8..=40"); }
        if h + (K_FORS as u32) * self.a > 256 { return Err("X 256-bit overflow"); }
        if h + 4 + self.a > 56 { return Err("tweak 56-bit FORS overflow"); }
        Ok(())
    }
    pub fn pack_u32(&self) -> u32 {
        ((self.d as u32 - 1) & 3)
            | (((self.a - 8) & 7) << 2)
            | ((self.heights[0] & 63) << 5)
            | ((self.heights[1] & 63) << 11)
            | ((self.heights[2] & 63) << 17)
            | ((self.heights[3] & 63) << 23)
    }
    pub fn unpack_u32(v: u32) -> Result<Self, &'static str> {
        if (v >> 29) != 0 { return Err("reserved upper shape bits set"); }
        let s = Self {
            d: ((v & 3) + 1) as usize,
            a: ((v >> 2) & 7) + 8,
            heights: [(v >> 5) & 63, (v >> 11) & 63, (v >> 17) & 63, (v >> 23) & 63],
            sec_code: 0,
        };
        s.validate()?;
        Ok(s)
    }
    pub fn exact_sig_bytes(&self) -> usize {
        32 + N_BYTES * (K_FORS * (1 + self.a as usize) + self.d * L_WOTS + self.total_h() as usize)
    }
}

// --- 5. Exact CNS Multinomial WOTS-MT Unranking (with hu55a1n1 A1 underflow-free fix!) ---

fn choose(n: usize, k: usize) -> u128 {
    if k > n { return 0; }
    let k = k.min(n - k);
    let mut r = 1u128;
    for i in 1..=k {
        r = (r * (n - k + i) as u128) / (i as u128);
    }
    r
}

fn unrank_comb(n: usize, k: usize, mut r: u128) -> Vec<usize> {
    let mut out = Vec::with_capacity(k);
    let mut top = n; // A1 fix: hold exclusive upper bound so zero underflow!
    for rem in (1..=k).rev() {
        let mut x = rem - 1;
        while x + 1 < top && choose(x + 1, rem) <= r {
            x += 1;
        }
        r -= choose(x, rem);
        out.push(x);
        top = x;
    }
    out
}

pub fn wots_mt_digits(msg16: &[u8; 16]) -> [u8; L_WOTS] {
    let lo = u64::from_le_bytes(msg16[0..8].try_into().unwrap());
    let hi = u64::from_le_bytes(msg16[8..16].try_into().unwrap());
    let slices = [
        (lo & ((1u64 << 57) - 1)) as u128,
        (((lo >> 57) | (hi << 7)) & ((1u64 << 35) - 1)) as u128,
        ((hi >> 28) & ((1u64 << 24) - 1)) as u128,
        ((hi >> 52) & ((1u64 << 12) - 1)) as u128,
    ];
    let mut rem_pos: Vec<usize> = (0..L_WOTS).collect();
    let mut digits = [4u8; L_WOTS];
    for d in 0..4 {
        let n = rem_pos.len();
        let k = WOTS_COUNTS[d];
        let chosen = unrank_comb(n, k, slices[d]); // strictly descending indices into rem_pos
        for &idx in &chosen {
            digits[rem_pos[idx]] = d as u8;
        }
        for &idx in &chosen {
            rem_pos.remove(idx);
        }
    }
    debug_assert_eq!(digits.iter().map(|&x| x as usize).sum::<usize>(), 89);
    digits
}

// --- 6. Core Tree & 4-ary Folding Primitives (All Through Uniform `thash_block`) ---

pub(crate) fn fold_4ary<F: Fn(u64) -> u64>(pk_seed: &[u8; 32], items: &[[u8; 16]], tw_fn: F) -> [u8; 16] {
    let mut cur: Vec<[u8; 16]> = items.to_vec();
    let mut step = 0u64;
    while cur.len() > 1 {
        let mut next = Vec::with_capacity((cur.len() + 3) / 4);
        for chunk in cur.chunks(4) {
            let mut blk = [0u8; 64];
            for (idx, node) in chunk.iter().enumerate() {
                blk[idx * 16..(idx + 1) * 16].copy_from_slice(node);
            }
            let h = thash_block(pk_seed, &blk, tw_fn(step));
            step += 1;
            next.push(h[0..16].try_into().unwrap());
        }
        cur = next;
    }
    cur[0]
}

fn wots_chain(pk_seed: &[u8; 32], mut node: [u8; 16], l: u64, pos: u64, c: u64, start: u8, steps: u8) -> [u8; 16] {
    for s in start..(start + steps) {
        let mut blk = [0u8; 64];
        blk[0..16].copy_from_slice(&node);
        let h = thash_block(pk_seed, &blk, tw_wots_step(l, pos, c, s as u64));
        node.copy_from_slice(&h[0..16]);
    }
    node
}

fn wots_sk_chain(sk_seed: &[u8; 32], l: u64, pos: u64, c: usize) -> [u8; 16] {
    let out = b3_prg(sk_seed, tw_wots_prg(l, pos, (c / 2) as u64));
    let off = (c % 2) * 16;
    out[off..off + 16].try_into().unwrap()
}

fn wots_pk_leaf(sk_seed: &[u8; 32], pk_seed: &[u8; 32], l: u64, pos: u64) -> [u8; 16] {
    let mut tips = [[0u8; 16]; L_WOTS];
    for c in 0..L_WOTS {
        let sk_c = wots_sk_chain(sk_seed, l, pos, c);
        tips[c] = wots_chain(pk_seed, sk_c, l, pos, c as u64, 0, (WOTS_W - 1) as u8);
    }
    fold_4ary(pk_seed, &tips, |st| tw_wots_fold(l, pos, st))
}

fn wots_sign(sk_seed: &[u8; 32], pk_seed: &[u8; 32], msg16: &[u8; 16], l: u64, pos: u64) -> [[u8; 16]; L_WOTS] {
    let v = wots_mt_digits(msg16); // v[c] = verifier remaining steps (sum = 89)
    let mut sig = [[0u8; 16]; L_WOTS];
    for c in 0..L_WOTS {
        let sk_c = wots_sk_chain(sk_seed, l, pos, c);
        sig[c] = wots_chain(pk_seed, sk_c, l, pos, c as u64, 0, (WOTS_W as u8 - 1) - v[c]);
    }
    sig
}

fn wots_pk_from_sig(pk_seed: &[u8; 32], msg16: &[u8; 16], sig: &[[u8; 16]; L_WOTS], l: u64, pos: u64) -> [u8; 16] {
    let v = wots_mt_digits(msg16);
    let mut tips = [[0u8; 16]; L_WOTS];
    for c in 0..L_WOTS {
        let start = (WOTS_W as u8 - 1) - v[c];
        tips[c] = wots_chain(pk_seed, sig[c], l, pos, c as u64, start, v[c]);
    }
    fold_4ary(pk_seed, &tips, |st| tw_wots_fold(l, pos, st))
}

/// Binary Merkle subtree stored as heap `1..(2^(h+1))` (with optional `h_min` partial-cut cache).
#[derive(Clone)]
pub struct PartialCutTree {
    pub h: u32,
    pub h_min: u32,
    pub layer: u64,
    pub tree_idx: u64,
    /// Nodes `1..(2^(h - h_min + 1))` (index 0 unused).
    pub nodes: Vec<[u8; 16]>,
}

pub(crate) fn hash_pair(pk_seed: &[u8; 32], left: &[u8; 16], right: &[u8; 16], tw: u64) -> [u8; 16] {
    let mut blk = [0u8; 64];
    blk[0..16].copy_from_slice(left);
    blk[16..32].copy_from_slice(right);
    thash_block(pk_seed, &blk, tw)[0..16].try_into().unwrap()
}

/// Compute subtree root & full/partial heap for height `h` at `(layer, tree_idx)`.
pub fn build_ht_tree(sk_seed: &[u8; 32], pk_seed: &[u8; 32], layer: u64, tree_idx: u64, h: u32, h_min: u32) -> PartialCutTree {
    assert!(h_min <= h);
    let cut_h = h - h_min;
    let n_chunks = 1usize << cut_h;
    let mut nodes = vec![[0u8; 16]; 1usize << (cut_h + 1)];
    for chunk in 0..n_chunks {
        let base_leaf = (chunk as u64) << h_min;
        let sub_root = build_ht_chunk_root(sk_seed, pk_seed, layer, tree_idx, h, base_leaf, h_min);
        nodes[n_chunks + chunk] = sub_root;
    }
    for hp in (1..n_chunks).rev() {
        let ph = (tree_idx << h) | (hp as u64);
        nodes[hp] = hash_pair(pk_seed, &nodes[2 * hp], &nodes[2 * hp + 1], tw_ht_node(layer, ph));
    }
    PartialCutTree { h, h_min, layer, tree_idx, nodes }
}

fn build_ht_chunk_root(sk_seed: &[u8; 32], pk_seed: &[u8; 32], layer: u64, tree_idx: u64, h: u32, base_leaf: u64, chunk_h: u32) -> [u8; 16] {
    let n = 1usize << chunk_h;
    let mut cur = Vec::with_capacity(n);
    for i in 0..n {
        let pos = (tree_idx << h) | (base_leaf + i as u64);
        cur.push(wots_pk_leaf(sk_seed, pk_seed, layer, pos));
    }
    let mut lv_shift = 0u32;
    while cur.len() > 1 {
        let mut next = Vec::with_capacity(cur.len() / 2);
        let lv_nodes_base = (1u64 << (h - 1 - lv_shift)) + (base_leaf >> (lv_shift + 1));
        for (k, pair) in cur.chunks_exact(2).enumerate() {
            let hp = lv_nodes_base + k as u64;
            let ph = (tree_idx << h) | hp;
            next.push(hash_pair(pk_seed, &pair[0], &pair[1], tw_ht_node(layer, ph)));
        }
        cur = next;
        lv_shift += 1;
    }
    cur[0]
}

impl PartialCutTree {
    pub fn root(&self) -> [u8; 16] { self.nodes[1] }

    /// Extract full `h`-node auth path for `leaf`, recomputing ONLY the tiny `2^h_min` bottom chunk!
    pub fn auth_path(&self, sk_seed: &[u8; 32], pk_seed: &[u8; 32], leaf: u64) -> Vec<[u8; 16]> {
        let mut path = Vec::with_capacity(self.h as usize);
        if self.h_min > 0 {
            let chunk = leaf >> self.h_min;
            let base_leaf = chunk << self.h_min;
            let n = 1usize << self.h_min;
            let mut cur = Vec::with_capacity(n);
            for i in 0..n {
                let pos = (self.tree_idx << self.h) | (base_leaf + i as u64);
                cur.push(wots_pk_leaf(sk_seed, pk_seed, self.layer, pos));
            }
            let mut idx_in = (leaf & ((1u64 << self.h_min) - 1)) as usize;
            for lv in 0..self.h_min {
                path.push(cur[idx_in ^ 1]);
                let mut next = Vec::with_capacity(cur.len() / 2);
                let lv_base = (1u64 << (self.h - 1 - lv)) + (base_leaf >> (lv + 1));
                for (k, pair) in cur.chunks_exact(2).enumerate() {
                    let ph = (self.tree_idx << self.h) | (lv_base + k as u64);
                    next.push(hash_pair(pk_seed, &pair[0], &pair[1], tw_ht_node(self.layer, ph)));
                }
                cur = next;
                idx_in >>= 1;
            }
        }
        let mut hp = (1usize << (self.h - self.h_min)) + ((leaf >> self.h_min) as usize);
        for _ in self.h_min..self.h {
            path.push(self.nodes[hp ^ 1]);
            hp >>= 1;
        }
        path
    }
}

pub(crate) fn verify_ht_path(pk_seed: &[u8; 32], mut node: [u8; 16], layer: u64, tree_idx: u64, h: u32, mut leaf: u64, path: &[[u8; 16]]) -> [u8; 16] {
    let mut hp = (1u64 << h) + leaf;
    for sib in path {
        let parent_hp = hp >> 1;
        let ph = (tree_idx << h) | parent_hp;
        node = if (leaf & 1) == 0 {
            hash_pair(pk_seed, &node, sib, tw_ht_node(layer, ph))
        } else {
            hash_pair(pk_seed, sib, &node, tw_ht_node(layer, ph))
        };
        hp = parent_hp;
        leaf >>= 1;
    }
    node
}

// --- 7. FORS (`k = 16`, variable `a ∈ [8..13]`) ---

fn fors_tree_sign(sk_seed: &[u8; 32], pk_seed: &[u8; 32], a: u32, j: u64, tree_i: u64, target_idx: usize) -> ([u8; 16], Vec<[u8; 16]>, [u8; 16]) {
    let n = 1usize << a;
    let mut sk_target = [0u8; 16];
    let mut cur = Vec::with_capacity(n);
    for grp in 0..(n / 2) {
        let prg = b3_prg(sk_seed, tw_fors_prg(a, j, tree_i, grp as u64));
        for side in 0..2 {
            let idx = 2 * grp + side;
            let sk: [u8; 16] = prg[side * 16..(side + 1) * 16].try_into().unwrap();
            if idx == target_idx { sk_target = sk; }
            let mut blk = [0u8; 64];
            blk[0..16].copy_from_slice(&sk);
            let leaf = thash_block(pk_seed, &blk, tw_fors_leaf(a, j, tree_i, idx as u64))[0..16].try_into().unwrap();
            cur.push(leaf);
        }
    }
    let mut path = Vec::with_capacity(a as usize);
    let mut idx = target_idx;
    let mut lv_base = 1u64 << (a - 1);
    while cur.len() > 1 {
        path.push(cur[idx ^ 1]);
        let mut next = Vec::with_capacity(cur.len() / 2);
        for (k, pair) in cur.chunks_exact(2).enumerate() {
            next.push(hash_pair(pk_seed, &pair[0], &pair[1], tw_fors_node(a, j, tree_i, lv_base + k as u64)));
        }
        cur = next;
        idx >>= 1;
        lv_base >>= 1;
    }
    (sk_target, path, cur[0])
}

fn fors_tree_verify(pk_seed: &[u8; 32], a: u32, j: u64, tree_i: u64, mut idx: usize, sk_leaf: &[u8; 16], path: &[[u8; 16]]) -> [u8; 16] {
    let mut blk = [0u8; 64];
    blk[0..16].copy_from_slice(sk_leaf);
    let mut node: [u8; 16] = thash_block(pk_seed, &blk, tw_fors_leaf(a, j, tree_i, idx as u64))[0..16].try_into().unwrap();
    let mut hp = (1u64 << a) + idx as u64;
    for sib in path {
        let parent = hp >> 1;
        node = if (idx & 1) == 0 {
            hash_pair(pk_seed, &node, sib, tw_fors_node(a, j, tree_i, parent))
        } else {
            hash_pair(pk_seed, sib, &node, tw_fors_node(a, j, tree_i, parent))
        };
        hp = parent;
        idx >>= 1;
    }
    node
}

// --- 8. Digest Unpacking (`fidx` low `k*a` bits, `J` high `H` bits) & Context Framing ---

pub(crate) fn unpack_x(x: &[u8; 32], shape: &VkShape) -> ([usize; K_FORS], u64) {
    let mut fidx = [0usize; K_FORS];
    let mut bit_pos = 0usize;
    let a = shape.a as usize;
    let read_bits = |start: usize, width: usize| -> u64 {
        let mut val = 0u64;
        for b in 0..width {
            let pos = start + b;
            let bit = ((x[pos / 8] >> (pos % 8)) & 1) as u64;
            val |= bit << b;
        }
        val
    };
    for i in 0..K_FORS {
        fidx[i] = read_bits(bit_pos, a) as usize;
        bit_pos += a;
    }
    let j = read_bits(bit_pos, shape.total_h() as usize);
    (fidx, j)
}

pub(crate) fn ctx_frame_prefix(ctx: &[u8]) -> Result<Vec<u8>, &'static str> {
    if ctx.len() > 255 { return Err("ctx > 255 bytes"); }
    let mut out = Vec::with_capacity(2 + ctx.len());
    out.push(0x00);
    out.push(ctx.len() as u8);
    out.extend_from_slice(ctx);
    Ok(out)
}

// --- 9. Keys, AuditKey (`AK`), 3-Call Hedged-NMAC, 3-Step CR-Free H_MSG, KeyGen/Sign/Verify ---

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct VerifyingKey {
    pub pk_seed: [u8; 32],
    pub root: [u8; 16],
    pub shape: VkShape,
}

impl VerifyingKey {
    pub fn to_bytes(&self) -> [u8; 52] {
        let mut out = [0u8; 52];
        out[0..32].copy_from_slice(&self.pk_seed);
        out[32..48].copy_from_slice(&self.root);
        out[48..52].copy_from_slice(&self.shape.pack_u32().to_le_bytes());
        out
    }
    pub fn from_bytes(b: &[u8; 52]) -> Result<Self, &'static str> {
        let shape = VkShape::unpack_u32(u32::from_le_bytes(b[48..52].try_into().unwrap()))?;
        Ok(Self {
            pk_seed: b[0..32].try_into().unwrap(),
            root: b[32..48].try_into().unwrap(),
            shape,
        })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AuditKey(pub [u8; 32]);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AuditStatus {
    Stateless,
    Healthy { device_id: u32, count: u64 },
    LocalRollback { device_id: u32, observed_count: u64, expected_min: u64 },
    UnobservedGap { device_id: u32, observed_count: u64, expected_next: u64 },
    ClonedDevice { foreign_device_id: u32, observed_count: u64 },
}

impl AuditKey {
    pub fn decrypt_r(&self, r: &[u8; 32]) -> (u32, u64) {
        let mut blk = [0u8; 64];
        blk[0..20].copy_from_slice(&r[0..20]);
        let mask = thash_block(&self.0, &blk, tw_ctrl(DOM_KDF, 3));
        let mut plain = [0u8; 8];
        for i in 0..8 {
            plain[i] = r[20 + i] ^ mask[i];
        }
        let packed = u64::from_le_bytes(plain);
        let device_id = ((packed >> 40) & 0x00FF_FFFF) as u32;
        let count = packed & ((1u64 << 40) - 1);
        (device_id, count)
    }

    pub fn inspect_signature(&self, sig: &[u8], my_device_id: u32, my_last_seen_count: u64) -> Result<AuditStatus, &'static str> {
        if sig.len() < 32 { return Err("short sig"); }
        let r: [u8; 32] = sig[0..32].try_into().unwrap();
        let (dev, cnt) = self.decrypt_r(&r);
        if dev == 0 {
            return Ok(AuditStatus::Stateless);
        }
        if dev != my_device_id {
            return Ok(AuditStatus::ClonedDevice { foreign_device_id: dev, observed_count: cnt });
        }
        if cnt <= my_last_seen_count {
            return Ok(AuditStatus::LocalRollback { device_id: dev, observed_count: cnt, expected_min: my_last_seen_count + 1 });
        }
        if cnt > my_last_seen_count + 1 {
            return Ok(AuditStatus::UnobservedGap { device_id: dev, observed_count: cnt, expected_next: my_last_seen_count + 1 });
        }
        Ok(AuditStatus::Healthy { device_id: dev, count: cnt })
    }
}

pub struct EpochCache {
    pub active_epoch: u64,
    pub bottom_tree: PartialCutTree,
    pub used_bitmap: Vec<u64>,
}

pub struct SigningKey {
    pub sk_seed: [u8; 32],
    pub sk_prf: [u8; 32],
    pub vk: VerifyingKey,
    pub top_tree: PartialCutTree,
    pub device_id: u32, // 0 = stateless; 1..(2^24 - 1) = stateful device ID
    pub sig_count: u64,
    pub epoch_cache: Option<EpochCache>,
}

/// Derive shape-isolated `(P, sk_tree, sk_prf)` from 32 B `master_seed` (`0xE:4`, `0xE:1`, `0xE:0`).
pub fn derive_shape_keys(master_seed: &[u8; 32], shape: VkShape) -> ([u8; 32], [u8; 32], [u8; 32]) {
    let mut s4_blk = [0u8; 64];
    s4_blk[0..4].copy_from_slice(&shape.pack_u32().to_le_bytes());
    let pk_seed = thash_block(master_seed, &s4_blk, tw_ctrl(DOM_KDF, 4));
    let mut ps_blk = [0u8; 64];
    ps_blk[0..32].copy_from_slice(&pk_seed);
    ps_blk[32..36].copy_from_slice(&shape.pack_u32().to_le_bytes());
    let sk_tree = thash_block(master_seed, &ps_blk, tw_ctrl(DOM_KDF, 1));
    let sk_prf = thash_block(master_seed, &ps_blk, tw_ctrl(DOM_KDF, 0));
    (pk_seed, sk_tree, sk_prf)
}

/// Deterministic single-32-byte-seed HD KeyGen (`blincs-128-vnext-2026-12-21-final`).
/// Guarantees distinct `(P, sk_tree, sk_prf)` for every distinct `shape4` value.
pub fn keygen_from_seed(master_seed: &[u8; 32], shape: VkShape, device_id: u32, top_h_min: u32) -> Result<SigningKey, &'static str> {
    shape.validate()?;
    if device_id >= (1 << 24) { return Err("device_id must be < 2^24"); }
    let (pk_seed, sk_seed, sk_prf) = derive_shape_keys(master_seed, shape);
    let top_layer = (shape.d - 1) as u64;
    let top_h = shape.heights[shape.d - 1];
    let top_tree = build_ht_tree(&sk_seed, &pk_seed, top_layer, 0, top_h, top_h_min.min(top_h));
    let vk = VerifyingKey { pk_seed, root: top_tree.root(), shape };
    Ok(SigningKey { sk_seed, sk_prf, vk, top_tree, device_id, sig_count: 0, epoch_cache: None })
}

impl SigningKey {
    pub fn audit_key(&self) -> AuditKey {
        AuditKey(thash_block(&self.sk_prf, &[0u8; 64], tw_ctrl(DOM_KDF, 2)))
    }

    /// Precompute an epoch-cached bottom subtree (`h_0`) with optional `h_min` partial-cut cache!
    pub fn init_epoch_cache(&mut self, epoch: u64, bottom_h_min: u32) {
        let h0 = self.vk.shape.heights[0];
        let bottom_tree = build_ht_tree(&self.sk_seed, &self.vk.pk_seed, 0, epoch, h0, bottom_h_min.min(h0));
        let words = ((1usize << h0) + 63) / 64;
        self.epoch_cache = Some(EpochCache { active_epoch: epoch, bottom_tree, used_bitmap: vec![0u64; words] });
    }

    /// Sign `(ctx, msg)` using 3-call `Hedged-NMAC + Mix64*`, `AuditKey`, and 3-step CR-free `H_MSG`.
    pub fn sign(&mut self, ctx: &[u8], msg: &[u8], opt_rand: &[u8; 32]) -> Result<Vec<u8>, &'static str> {
        let ctx_pref = ctx_frame_prefix(ctx)?;
        let count_for_sig = if self.device_id == 0 {
            0u64
        } else {
            if self.sig_count >= (1u64 << 40) - 1 {
                return Err("audit counter exhausted (2^40 - 1)");
            }
            self.sig_count += 1;
            self.sig_count
        };
        let meta_u64 = ((self.device_id as u64) << 40) | count_for_sig;
        let meta8 = meta_u64.to_le_bytes();

        // 1. 3-call Hedged-NMAC + Mix64* (`0x3` IN -> keyed_hash -> `0x2` OUT):
        let mut in_blk = [0u8; 64];
        in_blk[0..32].copy_from_slice(opt_rand);
        let k_in = thash_block(&self.sk_prf, &in_blk, tw_ctrl(DOM_SALT_IN, 0));
        let d_salt = keyed_hash_parts(&k_in, &[&meta8, &ctx_pref, msg]);
        let mut out_blk = [0u8; 64];
        out_blk[0..32].copy_from_slice(&d_salt);
        out_blk[32..64].copy_from_slice(opt_rand);
        let salt_raw = thash_block(&self.sk_prf, &out_blk, tw_ctrl(DOM_SALT_OUT, 0));

        // 2. Build R_msg = nonce (20B) || optional AK-masked meta (8B), and r0 = salt_raw[28..32]:
        let mut r = [0u8; 32];
        let r0 = u32::from_le_bytes(salt_raw[28..32].try_into().unwrap());
        if self.device_id != 0 {
            let twk = self.audit_key();
            let mut mask_in = [0u8; 64];
            mask_in[0..20].copy_from_slice(&salt_raw[0..20]);
            let mask = thash_block(&twk.0, &mask_in, tw_ctrl(DOM_KDF, 3));
            r[0..20].copy_from_slice(&salt_raw[0..20]);
            for i in 0..8 {
                r[20 + i] = meta8[i] ^ mask[i];
            }
        } else {
            // Core default: ZERO AuditKey calls, `R = out32` verbatim!
            r[0..28].copy_from_slice(&salt_raw[0..28]);
        }

        // 3. CR-free H_MSG steps 1 & 2 (computed ONCE, independent of R_slot!):
        let mut kmsg_blk = [0u8; 64];
        kmsg_blk[0..28].copy_from_slice(&r[0..28]);
        kmsg_blk[28..32].copy_from_slice(&self.vk.shape.pack_u32().to_le_bytes());
        kmsg_blk[32..48].copy_from_slice(&self.vk.root);
        let k_msg = thash_block(&self.vk.pk_seed, &kmsg_blk, tw_ctrl(DOM_KMSG, 0));
        let d_msg = keyed_hash_parts(&k_msg, &[&ctx_pref, msg]);

        // 4. H_MSG step 3 (`0x1`): 1-call/try R_slot grinding (`r0 ^ ctr`) if epoch_cache active!
        let mut x_blk = [0u8; 64];
        x_blk[0..32].copy_from_slice(&d_msg);
        x_blk[32..60].copy_from_slice(&r[0..28]);
        let shape = self.vk.shape;
        let h0 = shape.heights[0];
        let (fidx, j) = if let Some(ec) = self.epoch_cache.as_mut() {
            let mut chosen = None;
            for ctr in 0u32..u32::MAX {
                let r_slot = r0 ^ ctr;
                r[28..32].copy_from_slice(&r_slot.to_le_bytes());
                x_blk[60..64].copy_from_slice(&r[28..32]);
                let x = thash_block(&self.vk.pk_seed, &x_blk, tw_ctrl(DOM_X, 0));
                let (fi, cand_j) = unpack_x(&x, &shape);
                let ep = if shape.d == 1 { 0 } else { cand_j >> h0 };
                if ep == ec.active_epoch {
                    let slot = (cand_j & ((1u64 << h0) - 1)) as usize;
                    let w = slot / 64;
                    let b = 1u64 << (slot % 64);
                    if (ec.used_bitmap[w] & b) == 0 {
                        ec.used_bitmap[w] |= b;
                        chosen = Some((fi, cand_j));
                        break;
                    }
                }
            }
            chosen.ok_or("epoch exhausted")?
        } else {
            r[28..32].copy_from_slice(&r0.to_le_bytes());
            x_blk[60..64].copy_from_slice(&r[28..32]);
            let x = thash_block(&self.vk.pk_seed, &x_blk, tw_ctrl(DOM_X, 0));
            unpack_x(&x, &shape)
        };

        // 5. Emit signature: R (32 B) || FORS || Hypertree layers 0..d
        let mut sig = Vec::with_capacity(shape.exact_sig_bytes());
        sig.extend_from_slice(&r);
        let mut fors_roots = [[0u8; 16]; K_FORS];
        for i in 0..K_FORS {
            let (sk_leaf, path, root) = fors_tree_sign(&self.sk_seed, &self.vk.pk_seed, shape.a, j, i as u64, fidx[i]);
            sig.extend_from_slice(&sk_leaf);
            for p in &path { sig.extend_from_slice(p); }
            fors_roots[i] = root;
        }
        let mut cur_root = fold_4ary(&self.vk.pk_seed, &fors_roots, |st| tw_fors_fold(j, st));
        let mut rem_j = j;
        for l in 0..shape.d {
            let hl = shape.heights[l];
            let leaf = rem_j & ((1u64 << hl) - 1);
            let tree_idx = rem_j >> hl;
            let pos = rem_j;
            let wots_s = wots_sign(&self.sk_seed, &self.vk.pk_seed, &cur_root, l as u64, pos);
            for w in &wots_s { sig.extend_from_slice(w); }
            let path = if l == shape.d - 1 {
                self.top_tree.auth_path(&self.sk_seed, &self.vk.pk_seed, leaf)
            } else if l == 0 && self.epoch_cache.as_ref().is_some_and(|e| e.active_epoch == tree_idx) {
                self.epoch_cache.as_ref().unwrap().bottom_tree.auth_path(&self.sk_seed, &self.vk.pk_seed, leaf)
            } else {
                let tmp = build_ht_tree(&self.sk_seed, &self.vk.pk_seed, l as u64, tree_idx, hl, 0);
                tmp.auth_path(&self.sk_seed, &self.vk.pk_seed, leaf)
            };
            for p in &path { sig.extend_from_slice(p); }
            let leaf_pk = wots_pk_from_sig(&self.vk.pk_seed, &cur_root, &wots_s, l as u64, pos);
            cur_root = verify_ht_path(&self.vk.pk_seed, leaf_pk, l as u64, tree_idx, hl, leaf, &path);
            rem_j = tree_idx;
        }
        debug_assert_eq!(cur_root, self.vk.root);
        debug_assert_eq!(sig.len(), shape.exact_sig_bytes());
        Ok(sig)
    }
}

/// ONE universal frozen `BLINCS` verifier: reads `(a, d, h0..h3)` solely from self-describing `vk`.
pub fn verify(vk: &VerifyingKey, ctx: &[u8], msg: &[u8], sig: &[u8]) -> bool {
    if vk.shape.validate().is_err() { return false; }
    let Ok(ctx_pref) = ctx_frame_prefix(ctx) else { return false; };
    if sig.len() != vk.shape.exact_sig_bytes() { return false; }
    let r: [u8; 32] = sig[0..32].try_into().unwrap();
    let mut kmsg_blk = [0u8; 64];
    kmsg_blk[0..28].copy_from_slice(&r[0..28]);
    kmsg_blk[28..32].copy_from_slice(&vk.shape.pack_u32().to_le_bytes());
    kmsg_blk[32..48].copy_from_slice(&vk.root);
    let k_msg = thash_block(&vk.pk_seed, &kmsg_blk, tw_ctrl(DOM_KMSG, 0));
    let d_msg = keyed_hash_parts(&k_msg, &[&ctx_pref, msg]);
    let mut x_blk = [0u8; 64];
    x_blk[0..32].copy_from_slice(&d_msg);
    x_blk[32..64].copy_from_slice(&r);
    let x = thash_block(&vk.pk_seed, &x_blk, tw_ctrl(DOM_X, 0));
    let (fidx, j) = unpack_x(&x, &vk.shape);

    let mut off = 32usize;
    let a = vk.shape.a as usize;
    let mut fors_roots = [[0u8; 16]; K_FORS];
    for i in 0..K_FORS {
        let sk_leaf: [u8; 16] = sig[off..off + 16].try_into().unwrap();
        off += 16;
        let mut path = Vec::with_capacity(a);
        for _ in 0..a {
            path.push(sig[off..off + 16].try_into().unwrap());
            off += 16;
        }
        fors_roots[i] = fors_tree_verify(&vk.pk_seed, vk.shape.a, j, i as u64, fidx[i], &sk_leaf, &path);
    }
    let mut cur_root = fold_4ary(&vk.pk_seed, &fors_roots, |st| tw_fors_fold(j, st));
    let mut rem_j = j;
    for l in 0..vk.shape.d {
        let hl = vk.shape.heights[l];
        let leaf = rem_j & ((1u64 << hl) - 1);
        let tree_idx = rem_j >> hl;
        let mut wots_s = [[0u8; 16]; L_WOTS];
        for c in 0..L_WOTS {
            wots_s[c] = sig[off..off + 16].try_into().unwrap();
            off += 16;
        }
        let mut path = Vec::with_capacity(hl as usize);
        for _ in 0..hl {
            path.push(sig[off..off + 16].try_into().unwrap());
            off += 16;
        }
        let leaf_pk = wots_pk_from_sig(&vk.pk_seed, &cur_root, &wots_s, l as u64, rem_j);
        cur_root = verify_ht_path(&vk.pk_seed, leaf_pk, l as u64, tree_idx, hl, leaf, &path);
        rem_j = tree_idx;
    }
    off == sig.len() && cur_root == vk.root
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_mix64_star_bijection_and_exact_wire_sizes() {
        for seed in 0u8..32 {
            let mut blk = [0u8; 64];
            for (i, b) in blk.iter_mut().enumerate() { *b = seed.wrapping_mul(31).wrapping_add(i as u8 * 17); }
            assert_eq!(mix64_star_inv(&mix64_star(&blk)), blk);
        }
        assert_eq!(VkShape::new_128(8, &[8]).unwrap().exact_sig_bytes(), 3488);
        assert_eq!(VkShape::new_128(9, &[8]).unwrap().exact_sig_bytes(), 3744);
        assert_eq!(VkShape::new_128(11, &[8]).unwrap().exact_sig_bytes(), 4256);
        assert_eq!(VkShape::new_128(8, &[19, 11]).unwrap().exact_sig_bytes(), 4864);
        assert_eq!(VkShape::new_128(9, &[19, 11]).unwrap().exact_sig_bytes(), 5120);
        assert_eq!(VkShape::new_128(11, &[8, 8, 14]).unwrap().exact_sig_bytes(), 6656);
        assert_eq!(VkShape::new_128(11, &[8, 8, 10, 14]).unwrap().exact_sig_bytes(), 7840);
    }

    #[test]
    fn test_universal_verifier_across_shapes_partial_cut_and_negatives() {
        let seed = [0x42u8; 32];
        // 1. Embedded [8] a=9 pure stateless (3,744 B)
        let mut sk_stateless = keygen_from_seed(&seed, VkShape::new_128(9, &[8]).unwrap(), 0, 0).unwrap();
        let vk_bytes = sk_stateless.vk.to_bytes();
        let vk_rt = VerifyingKey::from_bytes(&vk_bytes).unwrap();
        assert_eq!(vk_rt, sk_stateless.vk);
        let sig1 = sk_stateless.sign(b"ZcashT", b"spend tx 1", &[0x11u8; 32]).unwrap();
        assert_eq!(sig1.len(), 3744);
        assert!(verify(&vk_rt, b"ZcashT", b"spend tx 1", &sig1));
        assert!(!verify(&vk_rt, b"WrongCtx", b"spend tx 1", &sig1));
        assert!(!verify(&vk_rt, b"ZcashT", b"spend tx 2", &sig1));
        // Bit flips across R_msg, R_slot, FORS, WOTS, auth_path all fail!
        for &pos in &[0usize, 19, 25, 31, 40, 2600, 3600, 3743] {
            let mut bad = sig1.clone();
            bad[pos] ^= 1;
            assert!(!verify(&vk_rt, b"ZcashT", b"spend tx 1", &bad), "flip at {pos} accepted!");
        }
        // 2. 2-layer epoch-cached [8, 6] a=8 with partial-cut bottom cache h_min=3 AND top h_min=2!
        let mut sk_ep = keygen_from_seed(&seed, VkShape::new_128(8, &[8, 6]).unwrap(), 0x19F0AA, 2).unwrap();
        sk_ep.init_epoch_cache(7, 3);
        for k in 0..5u8 {
            let sig = sk_ep.sign(b"epoch-test", &[k; 32], &[k.wrapping_add(5); 32]).unwrap();
            assert_eq!(sig.len(), VkShape::new_128(8, &[8, 6]).unwrap().exact_sig_bytes());
            assert!(verify(&sk_ep.vk, b"epoch-test", &[k; 32], &sig));
        }
    }

    #[test]
    fn test_audit_key_rollback_clone_gap_and_stuck_rng_duplicate_msg() {
        let seed = [0x99u8; 32];
        let shape = VkShape::new_128(8, &[8]).unwrap();
        let mut wallet_a = keygen_from_seed(&seed, shape, 0x19F001, 0).unwrap();
        let mut clone_b = keygen_from_seed(&seed, shape, 0x7A3102, 0).unwrap();
        assert_eq!(wallet_a.vk, clone_b.vk);
        let twk = wallet_a.audit_key();
        assert_eq!(twk, clone_b.audit_key());

        // Healthy count=1 and count=2 even with STUCK RNG (opt_rand=0) and IDENTICAL msg!
        let s1 = wallet_a.sign(b"ctx", b"same-msg", &[0u8; 32]).unwrap();
        let s2 = wallet_a.sign(b"ctx", b"same-msg", &[0u8; 32]).unwrap();
        assert!(verify(&wallet_a.vk, b"ctx", b"same-msg", &s1));
        assert!(verify(&wallet_a.vk, b"ctx", b"same-msg", &s2));
        // Nonce MUST NOT repeat even on stuck RNG + identical message!
        assert_ne!(&s1[0..20], &s2[0..20]);
        assert_eq!(twk.inspect_signature(&s1, 0x19F001, 0).unwrap(), AuditStatus::Healthy { device_id: 0x19F001, count: 1 });
        assert_eq!(twk.inspect_signature(&s2, 0x19F001, 1).unwrap(), AuditStatus::Healthy { device_id: 0x19F001, count: 2 });

        // Local rollback: Wallet A's counter rewinds from 2 -> 1!
        wallet_a.sig_count = 0;
        let s_rew = wallet_a.sign(b"ctx", b"new-msg", &[0x55u8; 32]).unwrap();
        assert_eq!(twk.inspect_signature(&s_rew, 0x19F001, 2).unwrap(),
            AuditStatus::LocalRollback { device_id: 0x19F001, observed_count: 1, expected_min: 3 });

        // Cloned device B signs from the restored seed!
        let s_clone = clone_b.sign(b"ctx", b"stolen-spend", &[0x77u8; 32]).unwrap();
        assert!(verify(&wallet_a.vk, b"ctx", b"stolen-spend", &s_clone));
        assert_eq!(twk.inspect_signature(&s_clone, 0x19F001, 2).unwrap(),
            AuditStatus::ClonedDevice { foreign_device_id: 0x7A3102, observed_count: 1 });

        // Unobserved off-chain gap: jump wallet_a from 2 -> 50
        wallet_a.sig_count = 49;
        let s_gap = wallet_a.sign(b"ctx", b"after-gap", &[0x88u8; 32]).unwrap();
        assert_eq!(twk.inspect_signature(&s_gap, 0x19F001, 2).unwrap(),
            AuditStatus::UnobservedGap { device_id: 0x19F001, observed_count: 50, expected_next: 3 });
    }

    fn hex_str(b: &[u8]) -> String {
        b.iter().map(|x| format!("{x:02x}")).collect()
    }

    #[test]
    fn test_bit_exact_cross_check_against_jason_7_kats_and_mix64_star() {
        let mut mix_in = [0u8; 64];
        for i in 0..64 { mix_in[i] = i as u8; }
        assert_eq!(
            hex_str(&mix64_star(&mix_in)),
            "0a060e0a0a0e060a0a060e0a0a0e060a3a323e3e3a3236363a323e3e3a323636232d2f2d23252725232d2f2d2325272528292a2b2c2d2e2f2021222324252627"
        );
        let mut master_seed = [0u8; 32];
        let mut opt_rand = [0u8; 32];
        for i in 0..32 { master_seed[i] = i as u8; opt_rand[i] = (0xa0 + i) as u8; }
        let msg = b"hello locked zero-Double BLINCS vNext";
        let ctx_annex = b"blincs-vnext-kat-v1";
        let dev = 0x123456u32;

        // 1. Core default [8,8,14] a=11 (6,656 B, ctx="", device_id=0, R=out32 verbatim!)
        let mut sk0 = keygen_from_seed(&master_seed, VkShape::new_128(11, &[8, 8, 14]).unwrap(), 0, 0).unwrap();
        assert!(hex_str(&sk0.vk.pk_seed).starts_with("441f1ee0"));
        assert!(hex_str(&sk0.vk.root).starts_with("53697354"));
        let sig0 = sk0.sign(b"", msg, &opt_rand).unwrap();
        assert_eq!(sig0.len(), 6656);
        assert_eq!(hex_str(&sig0[0..32]), "8bcf648894347ff1f9033c82c02c9d4026bb2193031330217c98791caa6b95b7");
        assert_eq!(hex_str(&keyed_hash_parts(&sk0.vk.pk_seed, &[&sig0])), "be409fad1ac64c76d720d3fbe94cd5a5e30f1473db1b49643269ef958a4f3ad2");
        assert!(verify(&sk0.vk, b"", msg, &sig0));
        println!("KAT #1 Core Default [8,8,14] (6,656 B): BIT-EXACT!");

        // 2 & 3. Annex A [8] a=8 & a=9 — completely independent P & PK.root!
        let mut sk1 = keygen_from_seed(&master_seed, VkShape::new_128(8, &[8]).unwrap(), 0, 0).unwrap();
        assert!(hex_str(&sk1.vk.pk_seed).starts_with("789be56f") && hex_str(&sk1.vk.root).starts_with("ba9b9826"));
        let sig1 = sk1.sign(b"", msg, &opt_rand).unwrap();
        assert_eq!(hex_str(&keyed_hash_parts(&sk1.vk.pk_seed, &[&sig1])), "93ddd6473a5eca2f784d70c39c60462322bfb7032a2ab1e0c42a4d8887e439e2");
        assert!(verify(&sk1.vk, b"", msg, &sig1));
        println!("KAT #2 Annex A [8] a=8       (3,488 B): BIT-EXACT!");

        let mut sk2 = keygen_from_seed(&master_seed, VkShape::new_128(9, &[8]).unwrap(), 0, 0).unwrap();
        assert!(hex_str(&sk2.vk.pk_seed).starts_with("b542e31f") && hex_str(&sk2.vk.root).starts_with("dd2ecaee"));
        assert_ne!(sk1.vk.root, sk2.vk.root);
        let sig2 = sk2.sign(b"", msg, &opt_rand).unwrap();
        assert_eq!(hex_str(&keyed_hash_parts(&sk2.vk.pk_seed, &[&sig2])), "da2aaa8afffd1fd21a7903ce377b2c74b0a84a03729b68478c0f820dc6fd8d70");
        assert!(verify(&sk2.vk, b"", msg, &sig2));
        println!("KAT #3 Annex A [8] a=9       (3,744 B): BIT-EXACT!");

        // 4. Annex B [6,4] a=8 (active_epoch=5, ctr=11)
        let mut sk3 = keygen_from_seed(&master_seed, VkShape::new_128(8, &[6, 4]).unwrap(), 0, 0).unwrap();
        assert!(hex_str(&sk3.vk.pk_seed).starts_with("0d42bd09") && hex_str(&sk3.vk.root).starts_with("34309858"));
        sk3.init_epoch_cache(5, 0);
        let sig3 = sk3.sign(ctx_annex, msg, &opt_rand).unwrap();
        assert_eq!(hex_str(&sig3[0..32]), "c193524e5ba41411234260c11541af72c7ad8968bd62ca257745ebf45529b36b");
        assert_eq!(hex_str(&keyed_hash_parts(&sk3.vk.pk_seed, &[&sig3])), "435524200018377d3440c060c62716374311cd13a0bae578a756635ae351f0bf");
        assert!(verify(&sk3.vk, ctx_annex, msg, &sig3));
        println!("KAT #4 Annex B [6,4] a=8     (4,544 B, ep=5, ctr=11): BIT-EXACT!");

        // 5. Annex B [19,11] a=8 (active_epoch=42, ctr=2224, J=22069480) via 7-XOR delta!
        let sk4 = keygen_from_seed(&master_seed, VkShape::new_128(8, &[19, 11]).unwrap(), 0, 0).unwrap();
        assert!(hex_str(&sk4.vk.pk_seed).starts_with("57aa5d87") && hex_str(&sk4.vk.root).starts_with("37a5298c"));
        let ctx_pref = ctx_frame_prefix(ctx_annex).unwrap();
        let meta8 = [0u8; 8];
        let mut in_blk = [0u8; 64]; in_blk[0..32].copy_from_slice(&opt_rand);
        let k_in = thash_block(&sk4.sk_prf, &in_blk, tw_ctrl(DOM_SALT_IN, 0));
        let d_salt = keyed_hash_parts(&k_in, &[&meta8, &ctx_pref, msg]);
        let mut out_blk = [0u8; 64]; out_blk[0..32].copy_from_slice(&d_salt); out_blk[32..64].copy_from_slice(&opt_rand);
        let salt_raw = thash_block(&sk4.sk_prf, &out_blk, tw_ctrl(DOM_SALT_OUT, 0));
        let r0 = u32::from_le_bytes(salt_raw[28..32].try_into().unwrap());
        let mut kmsg_blk = [0u8; 64];
        kmsg_blk[0..28].copy_from_slice(&salt_raw[0..28]);
        kmsg_blk[28..32].copy_from_slice(&sk4.vk.shape.pack_u32().to_le_bytes());
        kmsg_blk[32..48].copy_from_slice(&sk4.vk.root);
        let k_msg = thash_block(&sk4.vk.pk_seed, &kmsg_blk, tw_ctrl(DOM_KMSG, 0));
        let d_msg = keyed_hash_parts(&k_msg, &[&ctx_pref, msg]);
        let mut x_base = [0u8; 64]; x_base[0..32].copy_from_slice(&d_msg); x_base[32..60].copy_from_slice(&salt_raw[0..28]);
        let mix_base = mix64_star(&x_base);
        let mut found = None;
        for ctr in 0u32..50000 {
            let r_slot = r0 ^ ctr;
            let mixed = mix64_star_rslot_update(&mix_base, r_slot);
            let mut h = blake3::Hasher::new_keyed(&sk4.vk.pk_seed); h.update(&mixed);
            let mut xr = h.finalize_xof(); xr.set_position(tw_ctrl(DOM_X, 0) * 64);
            let mut x = [0u8; 32]; xr.fill(&mut x);
            let (_fi, j) = unpack_x(&x, &sk4.vk.shape);
            if (j >> 19) == 42 {
                let mut r = salt_raw; r[28..32].copy_from_slice(&r_slot.to_le_bytes());
                found = Some((ctr, r, x, j)); break;
            }
        }
        let (ctr, r_fin, x_fin, j_fin) = found.unwrap();
        assert_eq!((ctr, j_fin), (2224, 22069480));
        assert_eq!(hex_str(&r_fin), "ff73c2f5953b6b650f9342545b3407d6e99a265dae31a229273fe223ce3bf3d5");
        assert_eq!(hex_str(&x_fin), "21f9bc4c03d773c7d0707542f79ac187e8c05001e67b318825fa613c232b1f4d");
        println!("KAT #5 Annex B [19,11] a=8   (4,864 B, ep=42, ctr=2224, J=22069480): BIT-EXACT (7-XOR delta)!");

        // 6. Annex C Audited [8,8,14] (same VK as Core Default, dev=0x123456, cnt=7)
        let mut sk5 = keygen_from_seed(&master_seed, VkShape::new_128(11, &[8, 8, 14]).unwrap(), dev, 0).unwrap();
        assert_eq!((sk5.vk.pk_seed, sk5.vk.root), (sk0.vk.pk_seed, sk0.vk.root));
        assert_eq!(hex_str(&sk5.audit_key().0), "684f86cb524f550385060515a53fb7293e163b89f9b54e7d5d83c43802d2bc82");
        sk5.sig_count = 6;
        let sig5 = sk5.sign(ctx_annex, msg, &opt_rand).unwrap();
        assert_eq!(hex_str(&sig5[0..32]), "575c8fce85047f0a43a84d32a0355882ba58d02948968d924dafb7f9f16c989d");
        assert_eq!(hex_str(&keyed_hash_parts(&sk5.vk.pk_seed, &[&sig5])), "6c1aeb23b15210ec3d8584415c902f4d5ead691921176edbadb3c20d670e5348");
        assert!(verify(&sk5.vk, ctx_annex, msg, &sig5));
        println!("KAT #6 Annex C Audited       (6,656 B, AK=684f86cb...): BIT-EXACT!");

        // 7. Annex A H=40 [8,8,10,14] a=11 (7,840 B)
        let mut sk6 = keygen_from_seed(&master_seed, VkShape::new_128(11, &[8, 8, 10, 14]).unwrap(), 0, 0).unwrap();
        assert!(hex_str(&sk6.vk.pk_seed).starts_with("20dc4eac") && hex_str(&sk6.vk.root).starts_with("33ae6f32"));
        let sig6 = sk6.sign(b"", msg, &opt_rand).unwrap();
        assert_eq!(sig6.len(), 7840);
        assert_eq!(hex_str(&sig6[0..32]), "67e5259d8551f7b0dee0860d4effe2b2d174d8aeba2af8eccd7f4553e85de154");
        assert_eq!(hex_str(&keyed_hash_parts(&sk6.vk.pk_seed, &[&sig6])), "bfe7b82458b40358a2b80fac7c60c5b0a4eadd873cf8076c25a86cfc641c5c4b");
        assert!(verify(&sk6.vk, b"", msg, &sig6));
        println!("KAT #7 Annex A H=40          (7,840 B): BIT-EXACT!");
    }

    #[test]
    fn test_mix64_star_fast_paths_and_counter_guard() {
        let mut rng = 0x9E37_79B9_7F4A_7C15u64;
        let mut next_u8 = || -> u8 {
            rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17;
            (rng >> 24) as u8
        };
        for _ in 0..2000 {
            let mut blk = [0u8; 64];
            for b in &mut blk[0..16] { *b = next_u8(); }
            let c0: [u8; 16] = blk[0..16].try_into().unwrap();
            assert_eq!(mix64_star_1child(&c0), mix64_star(&blk));

            for b in &mut blk[16..32] { *b = next_u8(); }
            let c1: [u8; 16] = blk[16..32].try_into().unwrap();
            assert_eq!(mix64_star_2child(&c0, &c1), mix64_star(&blk));

            for b in &mut blk[32..60] { *b = next_u8(); }
            blk[60..64].copy_from_slice(&[0; 4]);
            let base = mix64_star(&blk);
            let rs = u32::from_le_bytes([next_u8(), next_u8(), next_u8(), next_u8()]);
            blk[60..64].copy_from_slice(&rs.to_le_bytes());
            assert_eq!(mix64_star_rslot_update(&base, rs), mix64_star(&blk));
        }
        // Exhausted 40-bit audit counter must fail closed rather than wrap to 0 (fake rollback).
        let mut sk = keygen_from_seed(&[0x42; 32], VkShape::new_128(8, &[8]).unwrap(), 7, 0).unwrap();
        sk.sig_count = (1u64 << 40) - 1;
        assert!(sk.sign(b"ctx", b"msg", &[0x11; 32]).is_err());
    }
}
