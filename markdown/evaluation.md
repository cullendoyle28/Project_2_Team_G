# Empirical Evaluation
 
## Overview
We implemented two algorithms (`methods.py`) that solve the Microservice Build Pipeline problem. Both detect circular dependencies, compute the critical path (the minimum total build time), and, for the bonus, identify the single dependency edge whose removal reduces the build time the most.
 
1.  **Baseline Algorithm:** A brute-force approach that first checks for a directed cycle, then runs a DFS from every source vertex (indegree zero) to explore every possible directed path, tracking each path's total build duration and keeping the longest one. The bonus repeats this full search once per ignored edge.
2.  **Proposed Algorithm:** A graph-based approach that uses topological sorting (Kahn's algorithm) with dynamic programming. Each service's finish time is computed once as $finish(v) = t(v) + \max(finish(u))$ over its direct dependencies, and predecessor pointers recover the critical path. If fewer than $n$ services are processed, a cycle exists. The bonus reruns this calculation once per ignored edge.
Unit testing (`test_pipeline.py`, run with `python -m unittest test_pipeline -v`) consists of 25 tests, all of which pass for both algorithms. They cover:
 
*   **Edge cases:** an empty graph, a single service, independent services (no edges), zero-duration services, and duplicate edges.
*   **Structure:** a chain, a diamond with unequal branches, disconnected components, and ties between equally long paths (where we check that the returned path is a valid longest path rather than one specific path).
*   **Cycle detection:** self-loops, two-cycles, longer cycles, a cycle hidden in one component of a disconnected graph, and a graph with no source vertices at all.
*   **Bonus:** an empty graph, a graph with no edges, a chain, a redundant shortcut edge that should not be chosen, and a case where no single removal helps (two parallel critical paths).
*   **Cross-validation:** 300 random DAGs and 300 random graphs that may contain cycles, comparing the two algorithms against each other. For the DAGs we also verify that every returned path uses real edges, starts at a service with no dependencies, and sums to the reported time, and that the chosen bonus edge is truly the best single removal.
*   **Scale:** a 5,000-service chain, to confirm there are no stack overflow problems.
Writing the tests surfaced one implementation detail worth noting: with zero-duration services, a strict `>` comparison in the proposed algorithm never records a predecessor on a tie, so the traced path could start at a service that has dependencies (the build time was still correct). We fixed this by using `>=` when updating a service's finish time, which guarantees the critical path begins at a service with no dependencies.
 
## Benchmarking Results
We compare the two algorithms using `benchmark.py`. All times are the mean over 3 to 5 trials, with the shaded bands showing the minimum and maximum across trials. Build durations are random integers from 1 to 100, and the random seed is fixed for reproducibility. Raw timings are saved in `benchmark_results.csv`.
 
### Worst-case comparison
Because the baseline's running time depends on the number of directed paths, we test it on its worst case: a fully connected DAG, where every service $i$ has an edge to every service $j > i$. Such a graph with $n$ services has $m = n(n-1)/2$ edges and $2^{n-1}$ directed paths. The baseline becomes impractical very quickly on these graphs, so we vary $n$ from 2 to 24 services. The left plot shows execution time on a linear scale, while the right plot uses a logarithmic y-axis.
 
| [![Benchmark Plot (Linear Scale)](src/benchmark_plot.png)](src/bench_plot.png) | ![Benchmark Plot (Log Scale)](src/benchmark_plot_log.png) |
|---|---|
 
### Proposed algorithm on large graphs
To test the proposed algorithm's $\mathcal{O}(n+m)$ claim, we ran it alone on much larger random DAGs: sparse graphs with $m = 5n$ (up to $n = 300{,}000$ services and 1.5 million edges), and denser graphs with $m = n^2/10$ (up to $n = 1{,}500$ services and 225,000 edges). The plot uses log scales on both axes against $n + m$, with a dashed reference line of slope 1 (linear time).
 
![Proposed Algorithm Scaling](src/benchmark_scaling.png)
 
### Bonus (edge removal)
The bonus runs the base calculation once on the original graph and once per edge. The left plot compares both bonus implementations on fully connected DAGs with $n$ from 2 to 17 (the baseline bonus is much slower, so its range is smaller). The right plot shows the proposed bonus on larger random DAGs with $m = 5n$, for $n$ from 20 to 640.
 
![Bonus Benchmark Plots](src/benchmark_bonus.png)
 
## Analysis
The empirical data aligns with our theoretical complexity analysis (`planning.md`):
 
*   **Baseline Exponential Scaling:** The baseline algorithm theoretically runs in $\mathcal{O}(n2^n)$ in the worst case, because a DAG can contain exponentially many directed paths. On the fully connected DAGs, the baseline's time grows by a factor of about 2 for every additional service. From $n = 14$ to $n = 24$ it grows by a factor of roughly 980 over 10 steps, which is about 2.0 per step (individual steps vary between about 1.5 and 2.4 because of timing noise). This appears as a straight line on the log-scale y-axis. It takes 0.072 seconds at $n = 20$ and 1.25 seconds at $n = 24$. This matches the $2^{n-1}$ path count. (The extra factor of $n$ from copying paths does not show up clearly because a path is only copied when it improves on the best so far.)
*   **Proposed Algorithm Efficiency:** The proposed algorithm theoretically runs in $\mathcal{O}(n+m)$, since each service enters the queue once and each edge is examined once. On the same fully connected graphs it takes about 51 microseconds at $n = 20$ and 76 microseconds at $n = 24$. On large graphs it scales close to linearly: it handles 300,000 services and 1.5 million edges in about 1.6 seconds. The time per unit of $n + m$ rises gently from about 0.24 microseconds on small graphs to about 0.87 microseconds on the largest sparse graph, so the log-log curve bends slightly above the linear reference. We attribute this to memory and cache effects when Python handles millions of list entries rather than to a change in the algorithm's complexity, but we did not test this explicitly.
*   **Direct Comparison:** At $n = 24$ on a fully connected DAG, the proposed algorithm is approximately **16,600 times faster** than the baseline (76 microseconds versus 1.25 seconds). At $n = 20$ the gap is already about 1,400 times. Since the baseline roughly doubles with each added service while the proposed algorithm barely changes, this gap keeps growing. This illustrates that reusing already computed finish times in topological order drastically outperforms enumerating every path.
*   **Bonus Overhead:** Both bonus versions repeat their base calculation once per edge, so we expect $\mathcal{O}((m+1)n2^n)$ for the baseline and $\mathcal{O}((m+1)(n+m))$ for the proposed algorithm. On fully connected DAGs with $n = 17$ ($m = 136$), the baseline bonus takes 1.29 seconds versus 5.9 milliseconds for the proposed bonus, about 219 times faster. For the proposed bonus on larger graphs, the measured time divided by $(m+1)(n+m)$ stays roughly constant (between about 225 and 265 nanoseconds from $n = 20$ to $n = 640$), consistent with the predicted bound. In practice this quadratic-in-graph-size cost is the main limitation of the proposed bonus: it takes about 3.0 seconds at $n = 640$ and $m = 3{,}200$.
## Conclusion
The graph-based algorithm matches its $\mathcal{O}(n+m)$ analysis and scales to graphs with hundreds of thousands of services, while the path-enumeration baseline's time doubles with every added service and becomes impractical beyond roughly 25 services on worst-case graphs. The bonus follows the same pattern, with the proposed version's extra factor of $m$ being its main cost.
 
## Reproducing These Results
```
python -m unittest test_pipeline -v   # run the test suite
python benchmark.py                   # regenerate timings and plots (takes a minute or two)
```
Requires Python 3 and `matplotlib`. Timings will vary by machine, but the scaling trends should match.