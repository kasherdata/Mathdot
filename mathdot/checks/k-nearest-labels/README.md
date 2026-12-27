# Exact nearest distinct labels

An optional graph tool, not an engine behavior change. The input is a directed
graph, nonnegative integer costs, and seed points with labels. Several seed
points can share one label. For each point the result is the exact first K
distinct labels in (distance, label) order. Costs use arbitrary fixed units;
floating costs are deliberately not accepted because rounding can invalidate
the deterministic tie ordering after adding a common suffix.

A known feasible path to a vertex that is worse than K other distinct labels
there cannot be among the K best on any continuation through that vertex:
the K witnesses can follow the same suffix and retain their order. A newly
found shorter path for the excluded label can still enter. An indexed heap
keeps at most K pending/settled slots per point. The graph is stored in CSR.
The worst-case traversal cost is O((KE+S)(K+log(KV)) + VK²), including
seed offers S and final sorting, with O(E+VK) auxiliary memory plus input.
This is an adaptation of known nearest-neighbor graph Dijkstra ideas, not a
claim of a new theorem.

Reference: Sariel Har-Peled, *Computing the k Nearest-Neighbors for all Vertices
via Dijkstra* (2016), https://arxiv.org/abs/1607.07818.
Application inspiration: Olivier Dionne and Martin de Lasa, *Geodesic Binding
for Degenerate Character Geometry Using Sparse Voxelization*, DOI
https://doi.org/10.1109/TVCG.2014.2321563. The tool does not implement
voxelization, automatic skinning, bone extraction or artistic weight
optimization. It also applies to reachable destinations in a navigation graph.

Run the standalone oracle from the repository root:

```
c++ -std=c++17 -O3 -Wall -Wextra -Werror mathdot/checks/k-nearest-labels/oracle.cpp -o /tmp/mathdot-k-nearest-oracle
/tmp/mathdot-k-nearest-oracle
```

The oracle compares against one full independent Dijkstra run per distinct
label and lexicographically sorts the complete answer. 12,000 seeded random
directed graphs covered ties, disconnected components, empty and duplicate
seeds, zero costs and near-boundary integer costs. No discrepancy. A single
standalone CPU run on a synthetic 64×32×16 grid (32,768 points, 189,440 directed
arcs, 64 labels with ten seeds per label) found exactly equal outputs:

| K | Candidate ms | Full oracle ms |
|---|---:|---:|
| 4 | 49.2 | 483.1 |
| 8 | 109.3 | 446.1 |
| 16 | 390.5 | 568.4 |

These are standalone host timings including graph/result setup; the full
oracle also sorts all labels, so not a comparison against every possible
baseline. The native Godot wrapper tests are supplied, but a full engine build
and native API execution remain integration gates.
