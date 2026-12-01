"""
benchmark.py

Empirically measures the baseline (DFS over all paths) and proposed
(topological sort + DP) algorithms from methods.py as input size scales.

Experiments
  1. Worst case (fully connected DAG: edge i -> j for every i < j, which has
     2^(n-1) directed paths). Baseline vs. proposed on small n.
  2. Proposed algorithm alone on large graphs (sparse random DAGs with
     m = 5n, and denser random DAGs), to check O(n + m) scaling.
  3. Bonus (best edge to remove): baseline vs. proposed on small dense DAGs,
     and the proposed bonus on larger random DAGs to check O((m+1)(n+m)).

Run with:  python benchmark.py
Outputs:   benchmark_results.csv, benchmark_plot.png, benchmark_plot_log.png,
           benchmark_scaling.png, benchmark_bonus.png
"""

import csv
import random
import statistics
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from methods import (
    analyze_pipeline,
    analyze_pipeline_baseline,
    build_pipeline_baseline,
    build_pipeline_efficient,
)

SEED = 42
MAX_DURATION = 100


# ---------------------------------------------------------------------------
# Graph generators
# ---------------------------------------------------------------------------

def dense_dag(n, rng):
    """Fully connected DAG: worst case for path enumeration (2^(n-1) paths)."""
    durations = [rng.randint(1, MAX_DURATION) for _ in range(n)]
    edges = [(i, j) for i in range(n) for j in range(i + 1, n)]
    return durations, edges


def sparse_random_dag(n, m, rng):
    """Random DAG with (up to) m distinct edges, each going from lower to
    higher index so the graph is guaranteed acyclic."""
    durations = [rng.randint(1, MAX_DURATION) for _ in range(n)]
    max_edges = n * (n - 1) // 2
    m = min(m, max_edges)
    edges = set()
    while len(edges) < m:
        u = rng.randrange(n - 1)
        v = rng.randrange(u + 1, n)
        edges.add((u, v))
    return durations, sorted(edges)


# ---------------------------------------------------------------------------
# Timing helper
# ---------------------------------------------------------------------------

def time_call(fn, *args, trials=5, min_total=0.02):
    """
    Return (mean, min, max) seconds per call over `trials` measurements.
    Very fast calls are repeated inside each trial so the timer resolution
    does not dominate.
    """
    # Calibrate how many inner repetitions we need.
    start = time.perf_counter()
    fn(*args)
    once = time.perf_counter() - start
    reps = max(1, int(min_total / once)) if once > 0 else 1000

    samples = []
    for _ in range(trials):
        start = time.perf_counter()
        for _ in range(reps):
            fn(*args)
        samples.append((time.perf_counter() - start) / reps)
    return statistics.mean(samples), min(samples), max(samples)


# ---------------------------------------------------------------------------
# Experiments
# ---------------------------------------------------------------------------

def experiment_worst_case(rows):
    """Baseline vs proposed on fully connected DAGs."""
    rng = random.Random(SEED)
    sizes = list(range(2, 25))
    result = {"n": [], "baseline": [], "proposed": []}
    for n in sizes:
        durations, edges = dense_dag(n, rng)
        trials = 5 if n <= 20 else 3
        b = time_call(analyze_pipeline_baseline, n, durations, edges, trials=trials)
        p = time_call(analyze_pipeline, n, durations, edges, trials=trials)
        result["n"].append(n)
        result["baseline"].append(b)
        result["proposed"].append(p)
        rows.append(["worst_case_analyze", "baseline", n, len(edges), *b])
        rows.append(["worst_case_analyze", "proposed", n, len(edges), *p])
        print(f"[worst case] n={n:2d} m={len(edges):3d} "
              f"baseline={b[0]:.6f}s proposed={p[0]:.6f}s")
    return result


def experiment_scaling(rows):
    """Proposed algorithm on large graphs."""
    rng = random.Random(SEED)
    series = {}

    # Sparse: m = 5n
    sizes = [100, 300, 1000, 3000, 10000, 30000, 100000, 300000]
    xs, ys = [], []
    for n in sizes:
        durations, edges = sparse_random_dag(n, 5 * n, rng)
        stats = time_call(analyze_pipeline, n, durations, edges, trials=5)
        xs.append(n + len(edges))
        ys.append(stats)
        rows.append(["scaling_analyze", "proposed_sparse", n, len(edges), *stats])
        print(f"[scaling sparse] n={n:6d} m={len(edges):7d} t={stats[0]:.6f}s")
    series["Sparse (m = 5n)"] = (xs, ys)

    # Dense-ish: m = n^2 / 10, n up to 1500 (about 112k edges)
    sizes = [50, 100, 200, 400, 800, 1500]
    xs, ys = [], []
    for n in sizes:
        durations, edges = sparse_random_dag(n, n * n // 10, rng)
        stats = time_call(analyze_pipeline, n, durations, edges, trials=5)
        xs.append(n + len(edges))
        ys.append(stats)
        rows.append(["scaling_analyze", "proposed_dense", n, len(edges), *stats])
        print(f"[scaling dense ] n={n:6d} m={len(edges):7d} t={stats[0]:.6f}s")
    series["Dense (m = n\u00b2/10)"] = (xs, ys)
    return series


def experiment_bonus(rows):
    """Bonus: baseline vs proposed on small dense DAGs, proposed on larger."""
    rng = random.Random(SEED)

    small = {"n": [], "baseline": [], "proposed": []}
    for n in range(2, 18):
        durations, edges = dense_dag(n, rng)
        trials = 5 if n <= 13 else 3
        b = time_call(build_pipeline_baseline, n, durations, edges, trials=trials)
        p = time_call(build_pipeline_efficient, n, durations, edges, trials=trials)
        small["n"].append(n)
        small["baseline"].append(b)
        small["proposed"].append(p)
        rows.append(["worst_case_bonus", "baseline", n, len(edges), *b])
        rows.append(["worst_case_bonus", "proposed", n, len(edges), *p])
        print(f"[bonus small] n={n:2d} m={len(edges):3d} "
              f"baseline={b[0]:.6f}s proposed={p[0]:.6f}s")

    large = {"n": [], "m": [], "proposed": []}
    for n in [20, 40, 80, 160, 320, 640]:
        durations, edges = sparse_random_dag(n, 5 * n, rng)
        p = time_call(build_pipeline_efficient, n, durations, edges, trials=3)
        large["n"].append(n)
        large["m"].append(len(edges))
        large["proposed"].append(p)
        rows.append(["scaling_bonus", "proposed", n, len(edges), *p])
        print(f"[bonus large] n={n:4d} m={len(edges):5d} t={p[0]:.6f}s")
    return small, large


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------

def band(ax, xs, stats, label, color):
    mean = [s[0] for s in stats]
    lo = [s[1] for s in stats]
    hi = [s[2] for s in stats]
    ax.plot(xs, mean, label=label, color=color, marker="o", markersize=3)
    ax.fill_between(xs, lo, hi, color=color, alpha=0.2)


def plot_worst_case(res):
    colors = {"baseline": "tab:blue", "proposed": "tab:orange"}

    fig, ax = plt.subplots(figsize=(5, 4))
    band(ax, res["n"], res["baseline"], "Baseline", colors["baseline"])
    band(ax, res["n"], res["proposed"], "Proposed", colors["proposed"])
    ax.set_xlabel("Services (n)")
    ax.set_ylabel("Time (s)")
    ax.set_title("Fully connected DAG (linear scale)")
    ax.legend(title="Algorithm")
    fig.tight_layout()
    fig.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 4))
    band(ax, res["n"], res["baseline"], "Baseline", colors["baseline"])
    band(ax, res["n"], res["proposed"], "Proposed", colors["proposed"])
    ax.set_yscale("log")
    ax.set_xlabel("Services (n)")
    ax.set_ylabel("Time (s, log scale)")
    ax.set_title("Fully connected DAG (log y-axis)")
    ax.legend(title="Algorithm")
    fig.tight_layout()
    fig.savefig("benchmark_plot_log.png", dpi=150)
    plt.close(fig)


def plot_scaling(series):
    fig, ax = plt.subplots(figsize=(5, 4))
    for (label, (xs, stats)), color in zip(series.items(), ["tab:green", "tab:red"]):
        band(ax, xs, stats, label, color)
    # Reference line of slope 1 (linear time), anchored at the first sparse point.
    first_x, first_stats = next(iter(series.values()))
    x0, y0 = first_x[0], first_stats[0][0]
    all_x = sorted(x for xs, _ in series.values() for x in xs)
    ax.plot(all_x, [y0 * x / x0 for x in all_x], "k--", linewidth=1,
            label="Linear reference")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n + m (log scale)")
    ax.set_ylabel("Time (s, log scale)")
    ax.set_title("Proposed algorithm scaling")
    ax.legend()
    fig.tight_layout()
    fig.savefig("benchmark_scaling.png", dpi=150)
    plt.close(fig)


def plot_bonus(small, large):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    ax = axes[0]
    band(ax, small["n"], small["baseline"], "Baseline", "tab:blue")
    band(ax, small["n"], small["proposed"], "Proposed", "tab:orange")
    ax.set_yscale("log")
    ax.set_xlabel("Services (n), fully connected DAG")
    ax.set_ylabel("Time (s, log scale)")
    ax.set_title("Bonus: baseline vs. proposed")
    ax.legend(title="Algorithm")

    ax = axes[1]
    band(ax, large["m"], large["proposed"], "Proposed", "tab:orange")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Edges (m), with m = 5n (log scale)")
    ax.set_ylabel("Time (s, log scale)")
    ax.set_title("Bonus: proposed algorithm on larger graphs")
    ax.legend(title="Algorithm")

    fig.tight_layout()
    fig.savefig("benchmark_bonus.png", dpi=150)
    plt.close(fig)


def main():
    rows = []
    worst = experiment_worst_case(rows)
    scaling = experiment_scaling(rows)
    bonus_small, bonus_large = experiment_bonus(rows)

    with open("benchmark_results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["experiment", "algorithm", "n", "m",
                         "mean_s", "min_s", "max_s"])
        writer.writerows(rows)

    plot_worst_case(worst)
    plot_scaling(scaling)
    plot_bonus(bonus_small, bonus_large)
    print("Saved benchmark_results.csv and plots.")


if __name__ == "__main__":
    main()