# Stage 2 follow-up: bounded cylindrical support coordinates

Read-only mechanical derivation; no engine update. Applies to a uniquely
designated material interface on an actual rigid, finite cylinder, with exact
support geometry and owner provenance. Stage2A remains the planar test. This
is not a claim about a general soft body or an approved reference judge.

Let the owner define a rigid orthonormal frame e0,e1,a, support radius R,
rest interface radius rho0=R+delta0 (clearance known, zero for attachment), and
rest axial coordinate z0. A chart is
S(s,z)=c+rho0(cos(s/R)e0+sin(s/R)e1)+(z0+z)a.
Support intrinsic travel is sqrt(s^2+z^2)<=L, with hard finite arc and axial
bounds. The material offset arc has a rho0/R factor; do not confuse it with
the support arc. Reserve margins at axial features, competing primitives,
and chart seams. The material tangent metric is diag((rho0/R)^2,1).
For arbitrary point q, with rho=radial length, phi=azimuth, xi=axial offset,
ordinary squared closest distance is
rho^2+rho0^2-2*rho*rho0*cos(s/R-phi)+(z-xi)^2.
On a rectangular chart ordinary angle and axial clamps solve this exactly
(on the appropriate unwrapped angle branch); if a coupled intrinsic disk is
present, Euclidean closest point is not in general Euclidean chart projection.

Calculated counterexamples (static neutral primitives):
- R=.065m, quarter-turn chord=.09192388m, arc=.10210176m.
  Chord limit .1m accepts a move forbidden by intrinsic .1m; largest
  corresponding arc .11409273m. A planar tangent .065m slide on a .32m
  cylinder lifts .00653484m from support.
- Unit cylinder wall x>=.9: q=(.9,1.2) satisfies wall; radial projection
  (.6,.8) violates by .3. Subsequent x clamp (.9,.8) lifts radius
  1.20415946. Exact joint closest allowed angle is acos(.9)=25.84193°,
  not target angle53.1301°.
- With arc +/-30° and wall y>=.75R, maximum admissible y=.5R.
  Joint feasible set truly empty; cannot alternate clamps.
- A finite rigid cylinder R=1,H=2 versus capsule with axis endpoints
  +/-1: point (.9,0,1.9) is inside the finite cylinder but capsule distance
  sqrt(.9²+.9²)=1.2728>1. Don't substitute a capsule approximation for a
  certified true finite support. Cap/rim/corner/axis ambiguity must refuse.

Ordinary 2D planar active-set comparator: SPD metric constrained by linear
walls, box and optional intrinsic disk. Enumerate unconstrained point, each
single-line metric projection M^-1 a(b-a.q*)/(a^T M^-1 a)+q*, line pairs,
disk-only metric projection (M+lambda I)^-1 M q* with norm L, line-circle
intersections. Verify feasibility and choose minimum objective; see the
separate planar projection study. This is a characterization in exact math,
not a finite-precision certificate.

Curved wall inequality g=n.S-b has |partial_ss g|<=rho0*|n_perp|/R²=M_i.
In a local trust interval |ds|<=sigma a sufficient conservative linear
wall is g+grad(g).dq >= .5*M_i*sigma²+epsilon. Always verify reconstructed
g and support/arc/edge bounds. Empty conservative subset means *no certified
step*, not globally infeasible. For the independent offline oracle, fix s,
intersect all axial lower/upper bounds (including +/-sqrt(L²-s²)); walls
with zero axial coefficient constrain s only. Clamp z to feasible interval
and minimize one-dimensional squared distance over the actual feasible arc,
with interval subdivision and conservative trig/sqrt bounds. Do not claim
global optimality from local Newton steps. No runtime performance claimed.

Velocity: retain unwrapped chart/owner state, update relative velocity after
position projection, include moving wall partial_t g in active tangent
velocity inequalities. Use minimum metric change; check energy injection
and dissipation, not arbitrary restitution. Refuse incompatible constraints
or owner change. Teleport as a rigid-frame change without chart impulse.
Never constrain general volume nodes to the interface.

Validation to follow actual Stage2A evidence: analytic finite-side/edge controls
first, independent constrained 1D oracle vs local method, rigid transforms/scales,
then neutral single-cylinder rest/tilt/weak/firm cases, then simultaneous
walls and swing/teleport/20–120Hz, preserving original zero-glide dispatch
and previous contact/volume/visible motion. No implementation or test
of curved native supports yet. No PC.
