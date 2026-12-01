"""
methods.py

Algorithms for the Microservice Build Pipeline problem (Project 2, Problem 5).

Input format (used by every function in this file):
    n          -- number of services, labeled 0 .. n-1
    durations  -- list of n nonnegative build times, durations[v] = t(v)
    edges      -- list of directed edges (u, v), meaning service v depends on u
                  (u must finish before v can start)

Every analyze/build function returns either the constant INVALID (if the
dependency graph has a directed cycle) or a tuple:
    analyze_*  ->  (total_time, critical_path)
    build_*    ->  (total_time, critical_path, best_edge)
where best_edge is None if no single edge removal reduces the build time.
"""

from collections import deque

INVALID = "Invalid build pipeline"


def _adjacency(n, edges, ignored_edge=None):
    """Build an outgoing-edge adjacency list, skipping ignored_edge."""
    adj = [[] for _ in range(n)]
    for (u, v) in edges:
        if (u, v) != ignored_edge:
            adj[u].append(v)
    return adj


# ---------------------------------------------------------------------------
# Baseline: brute-force DFS over every directed path
# ---------------------------------------------------------------------------

def _has_cycle(n, adj):
    """Detect a directed cycle with a three-color DFS. O(n + m)."""
    WHITE, GRAY, BLACK = 0, 1, 2
    color = [WHITE] * n

    for root in range(n):
        if color[root] != WHITE:
            continue
        # Iterative DFS so deep chains do not hit the recursion limit.
        color[root] = GRAY
        stack = [(root, iter(adj[root]))]
        while stack:
            node, it = stack[-1]
            advanced = False
            for nxt in it:
                if color[nxt] == GRAY:
                    return True
                if color[nxt] == WHITE:
                    color[nxt] = GRAY
                    stack.append((nxt, iter(adj[nxt])))
                    advanced = True
                    break
            if not advanced:
                color[node] = BLACK
                stack.pop()
    return False


def analyze_pipeline_baseline(n, durations, edges, ignored_edge=None):
    """
    Brute-force critical path. Checks for a cycle, then runs a DFS from every
    source vertex (indegree 0), exploring every directed path and keeping the
    longest one. Worst case O(n * 2^n) time.
    """
    if n == 0:
        return 0, []

    adj = _adjacency(n, edges, ignored_edge)

    if _has_cycle(n, adj):
        return INVALID

    indegree = [0] * n
    for u in range(n):
        for v in adj[u]:
            indegree[v] += 1

    best_time = float("-inf")
    best_path = []
    current_path = []

    def find_longest_path(v, path_time):
        nonlocal best_time, best_path
        current_path.append(v)

        if path_time > best_time:
            best_time = path_time
            best_path = list(current_path)

        for nxt in adj[v]:
            find_longest_path(nxt, path_time + durations[nxt])

        current_path.pop()

    for start in range(n):
        if indegree[start] == 0:
            find_longest_path(start, durations[start])

    return best_time, best_path


def build_pipeline_baseline(n, durations, edges):
    """Baseline analysis plus the bonus: best single edge to remove."""
    result = analyze_pipeline_baseline(n, durations, edges)
    if result == INVALID:
        return INVALID

    original_time, original_path = result
    best_edge = None
    greatest_improvement = 0

    for (u, v) in edges:
        new_time, _ = analyze_pipeline_baseline(n, durations, edges, (u, v))
        improvement = original_time - new_time
        if improvement > greatest_improvement:
            greatest_improvement = improvement
            best_edge = (u, v)

    return original_time, original_path, best_edge


# ---------------------------------------------------------------------------
# Proposed: topological sort + dynamic programming
# ---------------------------------------------------------------------------

def analyze_pipeline(n, durations, edges, ignored_edge=None):
    """
    Graph-based critical path using Kahn's topological sort with DP.
    finish[v] = durations[v] + max(finish[u]) over direct dependencies u.
    Returns INVALID if a cycle exists. O(n + m) time and space.
    """
    if n == 0:
        return 0, []

    adj = _adjacency(n, edges, ignored_edge)

    indegree = [0] * n
    for u in range(n):
        for v in adj[u]:
            indegree[v] += 1

    queue = deque(v for v in range(n) if indegree[v] == 0)
    finish = list(durations)
    predecessor = [None] * n
    processed = 0

    while queue:
        u = queue.popleft()
        processed += 1
        for v in adj[u]:
            # ">=" (not ">") so that every service with dependencies records a
            # predecessor even when build times are zero. This guarantees the
            # traced critical path starts at a service with no dependencies.
            if finish[u] + durations[v] >= finish[v]:
                finish[v] = finish[u] + durations[v]
                predecessor[v] = u
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)

    if processed < n:
        return INVALID

    last_service = max(range(n), key=lambda v: finish[v])
    total_time = finish[last_service]

    critical_path = []
    node = last_service
    while node is not None:
        critical_path.append(node)
        node = predecessor[node]
    critical_path.reverse()

    return total_time, critical_path


def build_pipeline_efficient(n, durations, edges):
    """Graph-based analysis plus the bonus: best single edge to remove."""
    result = analyze_pipeline(n, durations, edges)
    if result == INVALID:
        return INVALID

    original_time, best_path = result
    best_edge = None
    greatest_improvement = 0

    for (u, v) in edges:
        new_time, _ = analyze_pipeline(n, durations, edges, (u, v))
        improvement = original_time - new_time
        if improvement > greatest_improvement:
            greatest_improvement = improvement
            best_edge = (u, v)

    return original_time, best_path, best_edge