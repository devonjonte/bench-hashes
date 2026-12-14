import time, subprocess

src = open("/tmp/w107a_run.c").read()
# Replace main() to skip Part 1 (already done!) and test BOTH:
#  - exact hw==28 (hw4==14 && hw5==14) with 65,536 pairs (~4s!) AND fresh seed (~4s!)
#  - AND fast hw4==14 (G_4 alone! rate 1/128 -> 2^21 = 2.1M pairs in 4s!) on 3.0r & 3.5r BLAKE2b + 3.0r BLAKE2s!
# Even simpler: relax hw4<=16 && hw5<=16 vs hw4==14 && hw5==14! Let's run hw==28 (65536 pairs = ~5s) first!
old_main = '''int main() {
    test_all_d_b2b();
    run_hw28_b2b(1ULL<<20, 0x107b0001ULL, "SEED_A");
    run_hw28_b2b(1ULL<<20, 0x107b9999ULL, "SEED_B_FRESH");
    run_hw28_b2s(1ULL<<20, 0x107c0001ULL, "SEED_A");
    run_hw28_b2s(1ULL<<20, 0x107c9999ULL, "SEED_B_FRESH");
    return 0;
}'''
new_main = '''int main() {
    run_hw28_b2b(1ULL<<16, 0x107b0001ULL, "EXACT_HW28_A");
    run_hw28_b2b(1ULL<<16, 0x107b9999ULL, "EXACT_HW28_FRESH");
    run_hw28_b2s(1ULL<<16, 0x107c0001ULL, "EXACT_HW28_A");
    run_hw28_b2s(1ULL<<16, 0x107c9999ULL, "EXACT_HW28_FRESH");
    return 0;
}'''
assert old_main in src
src = src.replace(old_main, new_main)
open("/tmp/w107b_run.c", "w").write(src)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w107b_run.c", "-lm", "-o", "/tmp/w107b_run"], check=True)
subprocess.run(["/tmp/w107b_run"], check=True)
