#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Benchmark three sorting algorithms: Insertion Sort, Merge Sort, and Python's built-in Timsort.

Usage examples:
    python3 benchmark_sorts.py --sizes 100 1000 3000 6000 --dists random sorted reversed nearly_sorted --plot
    python3 benchmark_sorts.py --sizes 5000 10000 --dists random
Results are printed as a table and saved to CSV.
"""

import argparse
import random
import timeit
from typing import List, Callable, Dict
import sys
import pandas as pd


# matplotlib is optional; only import if plotting requested
def try_import_matplotlib():
    import importlib
    spec = importlib.util.find_spec("matplotlib.pyplot")
    if spec is None:
        return None
    import matplotlib.pyplot as plt
    return plt


# -------------------- Algorithms --------------------

def insertion_sort(arr: List[int]) -> List[int]:
    a = arr[:]  # copy to avoid mutating input
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key
    return a


def _merge(left: List[int], right: List[int]) -> List[int]:
    i = j = 0
    out = []
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    if i < len(left): out.extend(left[i:])
    if j < len(right): out.extend(right[j:])
    return out


def merge_sort(arr: List[int]) -> List[int]:
    if len(arr) <= 1:
        return arr[:]
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return _merge(left, right)


def timsort_builtin(arr: List[int]) -> List[int]:
    return sorted(arr)


ALGS: Dict[str, Callable[[List[int]], List[int]]] = {
    "Insertion": insertion_sort,
    "Merge": merge_sort,
    "Timsort": timsort_builtin,
}


# -------------------- Data generators --------------------

def make_random(n: int, seed: int = 0) -> List[int]:
    rng = random.Random(seed)
    return [rng.randint(-10**9, 10**9) for _ in range(n)]


def make_sorted(n: int) -> List[int]:
    return list(range(n))


def make_reversed(n: int) -> List[int]:
    return list(range(n, 0, -1))


def make_nearly_sorted(n: int, swaps: int = None, seed: int = 1) -> List[int]:
    if swaps is None:
        swaps = max(1, n // 100)  # 1% swaps by default
    a = list(range(n))
    rng = random.Random(seed)
    for _ in range(swaps):
        i, j = rng.randrange(n), rng.randrange(n)
        a[i], a[j] = a[j], a[i]
    return a


DISTS = {
    "random": make_random,
    "sorted": make_sorted,
    "reversed": make_reversed,
    "nearly_sorted": make_nearly_sorted,
}


# -------------------- Timing --------------------

def time_algorithm(func: Callable[[List[int]], List[int]], data: List[int], number: int) -> float:
    timer = timeit.Timer(lambda: func(data))
    return min(timer.repeat(repeat=3, number=number)) / number


def main():
    ap = argparse.ArgumentParser(
        description="Емпіричне порівняння Insertion, Merge та Timsort (built-in) через timeit."
    )
    ap.add_argument("--sizes", nargs="+", type=int, default=[100, 1000, 3000, 6000],
                    help="Список розмірів масивів n (наприклад: --sizes 100 1000 5000)")
    ap.add_argument("--dists", nargs="+", choices=list(DISTS.keys()),
                    default=["random", "sorted", "reversed", "nearly_sorted"],
                    help="Розподіли даних для тесту")
    ap.add_argument("--csv", default="sort_benchmarks.csv", help="Куди зберегти CSV (за замовчуванням sort_benchmarks.csv)")
    ap.add_argument("--plot", action="store_true", help="Побудувати графік для випадкових даних")
    ap.add_argument("--skip-big-insertion", action="store_true", help="Пропускати insertion для n > 3000 (щоб не чекати довго)")
    args = ap.parse_args()

    records = []
    for dist_name in args.dists:
        gen = DISTS[dist_name]
        for n in args.sizes:
            data = gen(n)
            # Warm-up correctness path
            _ = sorted(data)
            for algo_name, algo in ALGS.items():
                if algo_name == "Insertion" and args.skip_big_insertion and n > 3000:
                    records.append({
                        "distribution": dist_name, "n": n, "algorithm": algo_name,
                        "time_s": float("nan"), "note": "skipped"
                    })
                    continue
                # more repetitions on small n to stabilize
                number = 50 if n <= 100 else (10 if n <= 1000 else 3)
                t = time_algorithm(algo, data, number=number)
                records.append({
                    "distribution": dist_name, "n": n, "algorithm": algo_name,
                    "time_s": t, "note": ""
                })

    df = pd.DataFrame.from_records(records)
    # Pretty print
    pivot = df.pivot_table(index=["distribution","n"], columns="algorithm", values="time_s", aggfunc="min")
    print("\n=== Результати (секунди, менше краще) ===")
    print(pivot.sort_values(["distribution","n"]))

    # Save CSV
    df.to_csv(args.csv, index=False)
    print(f"\nCSV збережено у: {args.csv}")

    if args.plot:
        plt = try_import_matplotlib()
        if plt is None:
            print("matplotlib не встановлено; пропускаю графік.", file=sys.stderr)
        else:
            sub = df[(df["distribution"]=="random") & (~df["time_s"].isna())]
            plt.figure()
            for algo in sub["algorithm"].unique():
                part = sub[sub["algorithm"]==algo].sort_values("n")
                plt.plot(part["n"], part["time_s"], marker="o", label=algo)
            plt.xlabel("Розмір масиву (n)")
            plt.ylabel("Час (секунди)")
            plt.title("Час виконання на випадкових даних")
            plt.legend()
            plt.tight_layout()
            out_png = "sort_benchmarks_random.png"
            plt.savefig(out_png, dpi=160)
            print(f"Графік збережено у: {out_png}")


if __name__ == "__main__":
    main()