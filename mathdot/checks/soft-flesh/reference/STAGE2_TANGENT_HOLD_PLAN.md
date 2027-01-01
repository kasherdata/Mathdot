# Stage 2 mathematical preflight (no engine change)

Stage 1 showed scalar point hold dominates the selected native gravity
measurements. The most direct generic improvement is to distinguish support
normal hold from tangential restoring force, **not** eliminate all hold and
not change gravity. This plan does not assert that a planar normal is enough
or select physical parameters from the neutral reference experiment.

The measured native code (e0591031... shader, MODE_POINTS lines599–612)
uses scalar h and implicit update `(v+dt*f-dt*h*x)/(1+dt*(dt+lag)*h+dt*drag)`.
For a frozen unit normal n, H=h_t I + (h_n-h_t) n n^T. Split displacement,
velocity and force via Pn=n n^T and Pt=I-Pn; the implicit 3x3 update has
normal denominator 1+dt*drag+dt*(dt+lag)*h_n and tangent counterpart with
h_t. No eigendecomposition or inverse per point. 12,000 random neutral
matrix controls vs ordinary dense inverse max relative speed error3.48e-15,
normal component vs scalar h_n error1.70e-15. 10,000 no-force fixed-frame
steps, no energy increase. Equal-hold reassociation is **not** bit-identical;
legacy glide=0 must keep exact original expression/dispatch.

Preserve normal/core hold, strong/firm/unresolved supports, muscle override,
and existing nonlinear skin/sheath hold. Reduce only the designated
interface's tangential component, with nonzero restoring force and a bounded
intrinsic travel. Compute support-frame normal from the actual core boundary
or an unambiguous rigid primitive at preprocessing, not nearest skin alone
or arbitrary world-up. Refuse ambiguous support features; force current-frame
normalization and transport with the existing motion frame. No hard normal
projection of all volume vertices: that would prevent normal compression
and conflict with existing collisions. The constraint belongs to the rigid
support interface, not every point of a deforming layer.

This is not sufficient on curved support: planar slide s=.065m on a rigid
cylinder of R=.32m increases radial separation by .006535m, despite exact
normal-plane hold. For a fixed cylindrical chart with axis z and rest
point (R,0,0), intrinsic tangential coordinates (R*theta,z), radial offset
(rho-R). A potential `.5*h_n*(rho-R)^2 + .5*h_t*((R*theta)^2+z^2)`
has exact gradient components in current radial, angular, axial directions;
angular gradient scales as h_t R² theta/rho. Explicitly reject axis and
angle branch singularities. Clamping intrinsic (R*theta,z) preserves rho
without lifting/sinking; 10,000 numeric directional derivative and clipping
controls: worst normalized FD1.10e-8, radius change2.22e-16m, cap excess8.33e-17m.
This is general mechanical algebra, not a native curved-body proof, not
an instruction to project moving volumetric nodes after collision. Changing
frames, generalized curved supports, contact ordering, sleeping/patch and
F32 parity need actual native tests. Ordinary fixed-frame matrix solve and
intrinsic geometry are the baselines; no performance prediction.

Acceptance once Stage 1 reference scope is documented: start with a neutral
plane/cylinder interface fixture, weak and firm support and known thickness;
verify zero-glide exact legacy, standing displacement<1mm, intrinsic travel
bound, unchanged normal hold under tangential load, no support penetration
or separation at designated interface, preserve ordinary front press and
volume, render actual motion before claiming improvement. Test native patch
and nonpatch, teleport, 20/30/60/120Hz. Do not conflate neutral independent
modulus sweep with native calibrations. Reference geometry, timestep and
user target remain independent. Keep steps/cells cost gate. No implementation
or merge claimed here.
