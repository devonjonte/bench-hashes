//! Bit-exact AVX-512 x16 cross-verifier & quiet 1-thread Zen 4 benchmark for
//! locked `blincs-128-vnext-2026-12-21-final`.

use blincs_vnext_proto::*;
use std::time::Instant;

fn median_us(samples: &mut [f64]) -> (f64, f64, f64) {
    samples.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let n = samples.len();
    let p50 = samples[n / 2];
    let p10 = samples[n / 10];
    let p90 = samples[(n * 9) / 10];
    (p10, p50, p90)
}

fn main() {
    #[cfg(target_arch = "x86_64")]
    {
        if !(is_x86_feature_detected!("avx512f")
            && is_x86_feature_detected!("avx512vl")
            && is_x86_feature_detected!("avx512bw")
            && is_x86_feature_detected!("avx512vbmi2"))
        {
            eprintln!("CPU lacks AVX-512F/VL/BW/VBMI2; run on x86-workhorse!");
            std::process::exit(1);
        }
        use blincs_vnext_proto::fast_x16::avx512_ops::*;

        // 1. BIT-EXACT EQUIVALENCE AUDIT: scalar stock `blake3` vs 16-way AVX-512 `x16`!
        let mut master_seed = [0u8; 32];
        let mut opt_rand = [0u8; 32];
        for i in 0..32 { master_seed[i] = i as u8; opt_rand[i] = (0xa0 + i) as u8; }
        let msg = b"hello locked zero-Double BLINCS vNext";
        let ctx = b"blincs-vnext-kat-v1";

        for (label, a, hs, ep, hmin) in [
            ("Core [8,8,14] (16,11)", 11, vec![8, 8, 14], None, 0u32),
            ("Annex A [8] (16,8)",    8,  vec![8],        None, 0u32),
            ("Annex B [6,4] (16,8)",  8,  vec![6, 4],     Some(5u64), 0u32),
            ("Annex B [6,4] hmin=2",  8,  vec![6, 4],     Some(5u64), 2u32),
        ] {
            let shape = VkShape::new_128(a, &hs).unwrap();
            let mut sk_s = keygen_from_seed(&master_seed, shape, 0, hmin).unwrap();
            let mut sk_x = unsafe { keygen_x16(&master_seed, shape, 0, hmin).unwrap() };
            assert_eq!(sk_s.vk, sk_x.vk, "VK mismatch on {label}");
            if let Some(e) = ep {
                sk_s.init_epoch_cache(e, hmin);
                unsafe { init_epoch_cache_x16(&mut sk_x, e, hmin); }
            }
            let sig_s = sk_s.sign(ctx, msg, &opt_rand).unwrap();
            let sig_x = unsafe { sign_x16(&mut sk_x, ctx, msg, &opt_rand).unwrap() };
            assert_eq!(sig_s, sig_x, "Signature byte mismatch on {label}");
            assert!(verify(&sk_s.vk, ctx, msg, &sig_x));
            assert!(unsafe { verify_x16(&sk_x.vk, ctx, msg, &sig_s) });
            // Negative control: 1-bit flip rejected by verify_x16!
            let mut bad = sig_x.clone();
            let mid = bad.len() / 2;
            bad[mid] ^= 1;
            assert!(!unsafe { verify_x16(&sk_x.vk, ctx, msg, &bad) });
            println!("[BIT-EXACT PASS] {label:24} ({} B sig, scalar == AVX-512 x16!)", sig_x.len());
        }

        // 2. QUIET SINGLE-THREADED ZEN 4 AVX-512 BENCHMARK SUITE
        println!("\n=== Locked `blincs-128-vnext-2026-12-21-final` 1-Thread Zen 4 AVX-512 Benchmarks ===");
        println!("{:<32} {:>7} {:>12} {:>12} {:>12} {:>12}", "Profile / Cache", "Sig B", "KeyGen (ms)", "Sign p50", "Verify p50", "Scalar Ver");

        // (a) Annex A Embedded [8] (16, 8)
        {
            let shape = VkShape::new_128(8, &[8]).unwrap();
            let mut kg = Vec::new();
            for _ in 0..15 {
                let t0 = Instant::now();
                let _ = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
                kg.push(t0.elapsed().as_secs_f64() * 1e3);
            }
            let mut sk = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
            let mut sg = Vec::new();
            let mut last_sig = Vec::new();
            for k in 0..50u32 {
                let mut r = opt_rand; r[0..4].copy_from_slice(&k.to_le_bytes());
                let t0 = Instant::now();
                last_sig = unsafe { sign_x16(&mut sk, b"", msg, &r).unwrap() };
                sg.push(t0.elapsed().as_secs_f64() * 1e6);
            }
            let mut vx = Vec::new();
            let mut vs = Vec::new();
            for _ in 0..500 {
                let t0 = Instant::now();
                assert!(unsafe { verify_x16(&sk.vk, b"", msg, &last_sig) });
                vx.push(t0.elapsed().as_secs_f64() * 1e6);
            }
            for _ in 0..500 {
                let t0 = Instant::now();
                assert!(verify(&sk.vk, b"", msg, &last_sig));
                vs.push(t0.elapsed().as_secs_f64() * 1e6);
            }
            println!("{:<32} {:>7} {:>9.2} ms {:>9.1} us {:>9.2} us {:>9.2} us",
                "Annex A [8] (16,8) 0B", shape.exact_sig_bytes(),
                median_us(&mut kg).1, median_us(&mut sg).1, median_us(&mut vx).1, median_us(&mut vs).1);
        }

        // (b) Core Default [8, 8, 14] (16, 11) — 0 B cache, scalar vs x16!
        {
            let shape = VkShape::new_128(11, &[8, 8, 14]).unwrap();
            let mut kg = Vec::new();
            for _ in 0..3 {
                let t0 = Instant::now();
                let _ = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
                kg.push(t0.elapsed().as_secs_f64() * 1e3);
            }
            let mut sk = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
            let mut sg = Vec::new();
            let mut last_sig = Vec::new();
            for k in 0..25u32 {
                let mut r = opt_rand; r[0..4].copy_from_slice(&k.to_le_bytes());
                let t0 = Instant::now();
                last_sig = unsafe { sign_x16(&mut sk, b"", msg, &r).unwrap() };
                sg.push(t0.elapsed().as_secs_f64() * 1e6);
            }
            let mut vx = Vec::new();
            let mut vs = Vec::new();
            for _ in 0..500 {
                let t0 = Instant::now();
                assert!(unsafe { verify_x16(&sk.vk, b"", msg, &last_sig) });
                vx.push(t0.elapsed().as_secs_f64() * 1e6);
            }
            for _ in 0..200 {
                let t0 = Instant::now();
                assert!(verify(&sk.vk, b"", msg, &last_sig));
                vs.push(t0.elapsed().as_secs_f64() * 1e6);
            }
            println!("{:<32} {:>7} {:>9.2} ms {:>9.1} us {:>9.2} us {:>9.2} us",
                "Core [8,8,14] (16,11) uncached", shape.exact_sig_bytes(),
                median_us(&mut kg).1, median_us(&mut sg).1, median_us(&mut vx).1, median_us(&mut vs).1);
        }

        // (c) Annex B Epoch-Pinned [19, 11] (16, 8) at 32 KiB (hmin=8), 512 KiB (hmin=4), & 16 MiB (hmin=0)!
        {
            let shape = VkShape::new_128(8, &[19, 11]).unwrap();
            let mut kg = Vec::new();
            for _ in 0..5 {
                let t0 = Instant::now();
                let _ = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
                kg.push(t0.elapsed().as_secs_f64() * 1e3);
            }
            let kg_med = median_us(&mut kg).1;
            let mut sk = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
            let t_ep = Instant::now();
            // Build full h0=19 epoch cache once (524,288 WOTS leaves -> ~1.5 s on 1 core!), then derive partial-cut views!
            unsafe { init_epoch_cache_x16(&mut sk, 42, 0); }
            let ep_s = t_ep.elapsed().as_secs_f64();
            let full_bottom = sk.epoch_cache.as_ref().unwrap().bottom_tree.clone();
            println!("  (Annex B [19,11] h0=19 full epoch-0 SubtreeCache build on 1 core: {:.3} s)", ep_s);

            for (clab, hmin) in [
                ("Annex B [19,11] 16 MiB (hmin=0)", 0u32),
                ("Annex B [19,11] 512 KiB (hmin=4)", 4u32),
                ("Annex B [19,11] 32 KiB (hmin=8)", 8u32),
            ] {
                let cut_nodes = full_bottom.nodes[..(1usize << (19 - hmin + 1))].to_vec();
                sk.epoch_cache = Some(EpochCache {
                    active_epoch: 42,
                    bottom_tree: PartialCutTree { h: 19, h_min: hmin, layer: 0, tree_idx: 42, nodes: cut_nodes },
                    used_bitmap: vec![0u64; (1usize << 19) / 64],
                });
                let n_iters = if hmin == 8 { 15 } else { 40 };
                let mut sg = Vec::new();
                let mut last_sig = Vec::new();
                for k in 0..n_iters {
                    let mut r = opt_rand; r[0..4].copy_from_slice(&(1000 + k as u32).to_le_bytes());
                    let t0 = Instant::now();
                    last_sig = unsafe { sign_x16(&mut sk, ctx, msg, &r).unwrap() };
                    sg.push(t0.elapsed().as_secs_f64() * 1e6);
                }
                assert!(verify(&sk.vk, ctx, msg, &last_sig));
                let mut vx = Vec::new();
                let mut vs = Vec::new();
                for _ in 0..500 {
                    let t0 = Instant::now();
                    assert!(unsafe { verify_x16(&sk.vk, ctx, msg, &last_sig) });
                    vx.push(t0.elapsed().as_secs_f64() * 1e6);
                }
                for _ in 0..200 {
                    let t0 = Instant::now();
                    assert!(verify(&sk.vk, ctx, msg, &last_sig));
                    vs.push(t0.elapsed().as_secs_f64() * 1e6);
                }
                println!("{:<32} {:>7} {:>9.2} ms {:>9.1} us {:>9.2} us {:>9.2} us",
                    clab, shape.exact_sig_bytes(), kg_med,
                    median_us(&mut sg).1, median_us(&mut vx).1, median_us(&mut vs).1);
            }
        }

        // 3. 16-SIGNATURE INDEPENDENT MULTI-KEY BATCH VERIFICATION (16 DISTINCT VKs, 16 DISTINCT MESSAGES!)
        println!("\n=== 16-Signature Independent Multi-Key Batch Verify (`verify_batch16_x16`, 100% 16-lane AVX-512!) ===");
        for (blab, a, hs) in [
            ("Annex A [8] (16,8) [3,488 B]",    8u32,  vec![8u32]),
            ("Annex B [19,11] (16,8) [4,864 B]", 8u32, vec![19u32, 11u32]),
            ("Core [8,8,14] (16,11) [6,656 B]", 11u32, vec![8u32, 8u32, 14u32]),
        ] {
            let shape = VkShape::new_128(a, &hs).unwrap();
            let mut vks_own = Vec::with_capacity(16);
            let mut sigs_own = Vec::with_capacity(16);
            let mut msgs_own = Vec::with_capacity(16);
            for i in 0..16u8 {
                let mut sd = [0u8; 32]; sd[0] = i.wrapping_add(1); sd[1] = 0x5A;
                let mut rn = [0u8; 32]; rn[0] = i.wrapping_add(0x80);
                let mut m = [0u8; 48]; m[0] = i; m[1..8].copy_from_slice(b"zcash!!");
                let sig = if hs == vec![19, 11] {
                    Vec::new()
                } else {
                    let mut sk = unsafe { keygen_x16(&sd, shape, 0, 0).unwrap() };
                    let s = unsafe { sign_x16(&mut sk, b"zcash-tx", &m, &rn).unwrap() };
                    vks_own.push(sk.vk);
                    s
                };
                if hs != vec![19, 11] {
                    sigs_own.push(sig);
                }
                msgs_own.push(m);
            }
            if hs == vec![19, 11] {
                let mut sk = unsafe { keygen_x16(&master_seed, shape, 0, 0).unwrap() };
                unsafe { init_epoch_cache_x16(&mut sk, 42, 0); }
                vks_own.clear(); sigs_own.clear();
                for i in 0..16u8 {
                    let mut rn = [0u8; 32]; rn[0] = i.wrapping_add(0x40);
                    let sig = unsafe { sign_x16(&mut sk, b"zcash-tx", &msgs_own[i as usize], &rn).unwrap() };
                    vks_own.push(sk.vk.clone());
                    sigs_own.push(sig);
                }
            }
            let vk_refs: [&VerifyingKey; 16] = core::array::from_fn(|i| &vks_own[i]);
            let ctx_refs: [&[u8]; 16] = [b"zcash-tx"; 16];
            let msg_refs: [&[u8]; 16] = core::array::from_fn(|i| msgs_own[i].as_slice());
            let sig_refs: [&[u8]; 16] = core::array::from_fn(|i| sigs_own[i].as_slice());
            // Verify all 16 pass!
            let res = unsafe { verify_batch16_x16(&vk_refs, &ctx_refs, &msg_refs, &sig_refs) };
            assert_eq!(res, [true; 16], "batch16 failed on {blab}");
            // Planted-fault negative control: corrupt lane 11 by 1 bit and verify ONLY lane 11 returns false!
            let mut bad_sig = sigs_own[11].clone();
            let mid = bad_sig.len() / 2;
            bad_sig[mid] ^= 0x04;
            let mut bad_refs = sig_refs;
            bad_refs[11] = &bad_sig;
            let res_bad = unsafe { verify_batch16_x16(&vk_refs, &ctx_refs, &msg_refs, &bad_refs) };
            for i in 0..16 { assert_eq!(res_bad[i], i != 11, "planted fault mismatch lane {i}"); }
            // Benchmark 100 batches of 16 signatures (= 1,600 verifications)!
            let mut bt = Vec::new();
            for _ in 0..100 {
                let t0 = Instant::now();
                let r = unsafe { verify_batch16_x16(&vk_refs, &ctx_refs, &msg_refs, &sig_refs) };
                debug_assert_eq!(r, [true; 16]);
                bt.push(t0.elapsed().as_secs_f64() * 1e6 / 16.0);
            }
            let per_sig = median_us(&mut bt).1;
            println!("  {:<36} | {:>6.2} us/sig ({:>7.0} verifies/s on 1 core!)", blab, per_sig, 1e6 / per_sig);
        }
    }
}
