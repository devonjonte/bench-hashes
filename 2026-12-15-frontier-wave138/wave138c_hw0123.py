from concurrent.futures import ProcessPoolExecutor, as_completed
from wave138c_blake3_g5_g7_exact_floor import solve_joint_g5_g7
if __name__ == "__main__":
    print("=== CHECKING JOINT (G_5, G_7) AT hw = 0, 1, 2, 3 (2.0r FULL 256-BIT COLLISION TEST!!) ===", flush=True)
    with ProcessPoolExecutor(max_workers=4) as ex:
        for fut in as_completed([ex.submit(solve_joint_g5_g7, (hw, 45)) for hw in [0, 1, 2, 3]]):
            print(" ", fut.result(), flush=True)
