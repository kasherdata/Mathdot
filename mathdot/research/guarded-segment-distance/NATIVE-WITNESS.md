# Native Geometry3D corroboration (reported by root validation lane)

Root reported running actual current native Mathdot Geometry3D with local segment pair P=(0,0,0) to (L,0,0), Q=(0,−1,z) to (L,1,z), z=0 crossing and z=1 skew. Exact minimum distances are 0 and 1 respectively. This lane did not execute native tests itself.

- L=1,10,100,1000,10000,100000: native reported exact crossing distance 0 and skew distance 1.
- L=1000000: native reported crossing distance 1 and skew distance 1.414213538; closest points near endpoint, not midpoint.
- Root reported all 14 tests exit 0 (the test harness intentionally measured behavior, not asserted current native correctness).

This isolates near-parallel / high-aspect-ratio threshold behavior; NOT generic collision failure, performance issue, or claim that all native physics calls use this exact helper path. Root owns original native run evidence. No default change. Consider explicit opt-in scalar distance helper only, after rigorous independent validation. See [pinned source](https://github.com/kasherdata/Mathdot/blob/3b6f378bac6fa7b9afbe31775842743524fe3998/core/math/geometry_3d.cpp#L35-L75).
