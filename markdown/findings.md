# Microservice Build Pipeline

This document looks into the implementation, results, and performance analysis of our solutions to the Microservice Build Pipeline problem. The goal is to detect circular dependencies, determine the minimum total build time, and then, for the bonus, identify the single dependency edge whose removal reduces build time the most. We compare a brute-force baseline against our proposed graph-based algorithm to determine which solution provides the best performance while staying accurate.

## Problem Formulation

The Microservice Build Pipeline problem requires us to efficiently schedule a system of services with dependency constraints. We are given $n$ services, a build-duration list $durations[v]$, and a list of directed edges $(u,v)$ indicating that a service $v$ depends on a service $u$. A service cannot finish until all of its dependencies finish, so the build time of a service is $durations[v] + \max(finish(u))$. Our goal is to detect any directed cycle, determine the critical path and total build time, and, as a bonus, identify the edge whose removal most improves the build time.

## Implementation

We implemented two algorithms into `src/methods.py` for the Microservice Build Pipeline problem: a Brute Force Baseline and a Proposed Graph-Based Solution.

The Brute Force Algorithm first checks for cycles using depth-first search. It then explores every possible directed path beginning at a service with no dependencies, tracking the duration of each path and retaining the longest one. The issue is that the number of possible paths grows exponentially as the graph becomes denser, making this algorithm impractical for worst-case large graphs. 

The Graph-Based Proposed Algorithm uses Kahn's topological sorting algorithm with dynamic programming. It processes each service once and computes $finish(v) = durations[v] + \max(finish(u))$ for each direct predecessor $u$. Predecessor pointers then reconstruct the critical path. If fewer than $n$ services are processed, the graph contains a cycle.

For the bonus, both algorithms repeat the base analysis once for the original graph and once for each edge removed from the graph. In the baseline, this repeats the exponential path enumeration. In the proposed solution, this repeats the graph-based topological sorting with dynamic programming calculation once for each possible edge removal.

## Results

We compared both algorithms using unit tests in `src/test_pipeline.py` and empirical benchmarks in `src/benchmark.py`. Unit testing consists of 25 tests, all of which pass for both algorithms. The benchmarks use random build durations from 1 to 100 and a fixed random seed for reproducibility. Each input size is measured over three to five trials, and the plots show the mean execution time with shaded bands for the minimum and maximum values. We conduct three experiments: the first compares both algorithms on fully connected DAGs, the second examines the scalability of the proposed algorithm on much larger sparse and dense DAGs, and the third compares bonus edge-removal implementations. The real times are saved in `src/benchmark_results.csv`. The plots below compare execution times and demonstrate how performance changes as graph size increases.

## Experiment 1: Comparing the Two Algorithms

The left plot shows execution time on a linear scale. On fully connected DAGs, the baseline becomes impractical quickly, so we use graphs with $n$ from 2 to 24 services. The right plot uses a logarithmic scale for the y-axis, making the baseline's exponential growth easier to observe. Each fully connected graph has $m=n(n-1)/2$ edges and $2^{n-1}$ directed paths.

| ![Benchmark Plot (Linear Scale)](../src/benchmark_plot.png)| ![Benchmark Plot (Log Scale)](../src/benchmark_plot_log.png) |
|---|---|

## Experiment 2: Proposed Algorithm Scalability

Next, we test the proposed algorithm alone on larger graphs to examine its $O(n+m)$ scaling claim. The sparse graphs have $m=5n$, with up to $n=300,000$ services and 1.5 million edges. The dense graphs have $m=n^2/10$, with up to $n=1,500$ services and 225,000 edges. The plot uses logarithmic scales on both axes and includes a dashed reference line of slope 1 for linear growth.

![Proposed Algorithm Scaling](../src/benchmark_scaling.png)

The empirical data aligns with our theoretical complexity analysis:

- **Baseline Exponential Scaling:** The baseline algorithm theoretically runs in $O(n2^n)$ in the worst case because a DAG can contain exponentially many directed paths. On fully connected DAGs, the baseline's time grows by a factor of about 2 for every additional service. It takes 0.072 seconds at $n=20$ and 1.25 seconds at $n=24$, while the log-scale plot shows a near-linear line, consistent with exponential growth.
- **Proposed Algorithm Linear Scaling:** The proposed algorithm theoretically runs in $O(n+m)$ because each service enters the topological queue once and each edge is examined once. At $n=20$, it takes about 51 microseconds, and at $n=24$, it takes about 76 microseconds. On large sparse graphs, it handles 300,000 services and 1.5 million edges in about 1.6 seconds.
- **Direct Comparison:** At $n=24$ on a fully connected DAG, the proposed algorithm is approximately **16,600 times faster** than the baseline. At $n=20$, the gap is already about 1,400 times.

## Experiment 3: Bonus Edge Removal

Finally, we compare the edge-removal bonus. The left plot compares both bonus implementations on fully connected DAGs with $n$ from 2 to 17. The baseline bonus is much slower, so its benchmark range is smaller. The right plot shows the proposed bonus on larger sparse DAGs with $m=5n$ for $n$ from 20 to 640.

![Bonus Benchmark Plots](../src/benchmark_bonus.png)

- **Baseline Bonus Exponential Scaling:** The baseline bonus reruns its $O(n2^n)$ analysis once per edge and is therefore $O((m+1)n2^n)$ in the worst case.
- **Proposed Bonus Polynomial Scaling:** The proposed bonus reruns its $O(n+m)$ analysis once per edge and is therefore $O((m+1)(n+m))$. At $n=17$ and $m=136$, the baseline bonus takes 1.29 seconds versus 5.9 milliseconds for the proposed bonus, approximately **219 times faster**.
- **Large-Graph Bonus Scaling:** The measured proposed-bonus time divided by $(m+1)(n+m)$ remains roughly constant from $n=20$ to $n=640$, consistent with the theoretical bound. It takes about 3.0 seconds at $n=640$ and $m=3{,}200$.

## Correctness Analysis

All algorithms produce the correct build time and critical path for tested DAGs, and both return `INVALID` for graphs containing directed cycles.

**Brute Force Algorithm.** The Brute Force Algorithm returns a longest path because it checks for a cycle and then explores every directed path beginning at every source vertex. It retains the path with the greatest sum of service durations, so no valid path can produce a larger build time.

**Graph-Based Algorithm.** The proposed algorithm processes services in topological order. Each service's finish time is finalized only after all of its dependencies have been processed, and therefore equals its own duration plus the largest finish time of a direct predecessor. Reconstructing predecessor pointers returns a directed critical path. If fewer than $n$ services are processed, a cycle prevents the graph from receiving a complete topological ordering.

**Bonus Edge Removal.** The bonus implementations remove each edge individually and rerun the original analysis. They select the edge only when removal improves the original build time, producing the edge with the greatest measured improvement.

## Complexity Analysis

**Brute Force Algorithm.** Checking for cycles takes $O(n+m)$. Exploring all directed paths in a dense DAG takes $O(n2^n)$ in the worst case because the graph can contain exponentially many paths. Cycle detection and adjacency construction require $O(n+m)$ auxiliary space.

**Graph-Based Algorithm.** Constructing the adjacency lists and indegrees takes $O(n+m)$. Topological sorting and dynamic programming process every service and edge once, giving $O(n+m)$ time and $O(n+m)$ auxiliary space. Reconstructing the critical path takes $O(n)$.

**Bonus Edge Removal.** The baseline bonus considers every edge and reruns the $O(n2^n)$ path enumeration, giving $O((m+1)n2^n)$ in the worst case. The proposed bonus reruns the $O(n+m)$ calculation once for every edge, giving $O((m+1)(n+m))$ time and $O(n+m)$ auxiliary space for each run.

## Conclusion

Our experiments show that the choice of algorithm significantly affects Microservice Build Pipeline performance. The brute-force baseline guarantees a longest path by exhausting all valid paths, but its worst-case exponential running time makes it impractical for dense graphs beyond roughly 25 services. The proposed graph-based algorithm achieves the same objective using topological sorting and dynamic programming, with $O(n+m)$ time and scaling to graphs with hundreds of thousands of services. The bonus follows the same pattern: removing edges makes the proposed algorithm more expensive by a factor of $m$, but it remains far faster than rerunning exhaustive path enumeration. Random tests, unit tests, and benchmark measurements support our conclusion that the graph-based algorithm is the most efficient and practical solution.
