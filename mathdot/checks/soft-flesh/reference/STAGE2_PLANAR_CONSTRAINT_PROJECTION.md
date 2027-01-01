# Joint planar-interface travel and contact projection — numeric preflight

Engine Stage2A currently preserves normal spring and original wall/cap order;
no claim of exact no-lift/no-sink. Its finite disk is only used to select rest
interface points: the existing global cap can permit tangential movement
outside that disk. A later planar material-anchor constraint needs to
solve the intersection rather than clamp one condition after another.

Fix a truly designated planar interface and its rest normal offset. In its
2D tangent coordinates the allowed physical support disk and original global
travel disk, plus at most three external wall halfplanes, form a convex set.
A wall parallel to the tangent plane becomes an axial condition and may
make the requested normal offset impossible. Never invent a tangent push
or silently waive collision then. Closest feasible position to predicted
point: include unconstrained point if feasible; otherwise projection to each
single line/circle boundary and intersections of every boundary pair. For a
real-arithmetic compact nonempty convex intersection, the projection is an
interior point, single active boundary projection, or a multiple-active
intersection; coincident constraints reduce to representative boundary.
Numerical finite tolerance and degenerate boundaries need refusal/verification.
This is ordinary small convex active-set enumeration, not claimed novel.

QA `planar_disk_projection.py` (double, seed20270101): 3500 known feasible
cases, candidate always feasible, 2910 ordinary SLSQP successful comparisons
all agree <=2e-6, maximum position difference3.55e-8 (590 SLSQP non-success
excluded from optimum comparison), max successful comparison constraint error
7.22e-16. Explicit disjoint, tangent disks, parallel contradiction, tangent
line, axial-incompatible and zero-radius controls. Ordinary fixed-budget
Dykstra 8/32/128 iterations violates constraints >1e-6 in383/160/20 cases,
max violation .1646/.1033/.006346 in normalized test units; enumeration max22
candidates. No GPU time or exact predicates, no claim actual solver improvement.
Potential selective use only for physically designated interface anchors, not
all volume points; solve simultaneous constraints and refuse infeasible cases
before accepting displacement. Update velocity consistently, do not create
energy through post-collision snap, retain ordinary contact and legacy branch,
validate float32 and actual native motion. This is preflight for future Stage2
work only; current linked Stage2A workflow remains unchanged.
