# Exact signed parabolic morphology

Status: isolated source overlay proposed for review, based on Mathdot b946888.
No public or local engine branch was modified. Standalone C++ oracle passed;
Godot native integration remains a release gate. Local g++ -fsyntax-only compilation of the changed module translation unit and new native-test header passed against the generated b946888 headers; XML parsed with all three seven-argument methods.

## Research sources and scope

Felzenszwalb and Huttenlocher, Distance Transforms of Sampled Functions,
Theory of Computing 8(19), 2012, DOI 10.4086/toc.2012.v008a019:
https://www.theoryofcomputing.org/articles/v008a019/
They derive the linear-time parabola-envelope minimum convolution on arbitrary
sampled functions, not only binary masks. Richard Beare, Morphology with
parabolic structuring elements, Insight Journal (2008), DOI
10.54294/aq68pt: https://insight-journal.org/browse/publication/228/
describes medical-image applications and notes that exact separable parabolic
morphology is a possible faster alternative to curved structuring elements
used in background estimation. ImageJ's official guide describes the
directional approximation in its sliding-paraboloid workflow:
https://imagej.net/ij/docs/guide/146-29.html

The prior Mathdot periodic EDT exposes only a binary nearest-marked-pixel
distance. This proposed API transfers the known generalized min-convolution
to bounded, exact, signed integer image values with independent periodic
axes and anisotropic curvature. It is an engineering adaptation, not a
new mathematical theorem or exact rolling-ball/reflectance recovery technique.

## Equations and bounds

Let C(p,q)=ax*dx(p,q)^2+ay*dy(p,q)^2 where the axis metric is the
ordinary or shortest periodic distance. E(f)(p)=min_q(f(q)+C(p,q));
D(g)(p)=max_q(g(q)-C(p,q)). The opening is D(E(f)) and the closing is E(D(f)).
The 1D lower envelope uses the first integer crossing
ceil((f(q)-f(p)+a*(q^2-p^2))/(2*a*(q-p))) for p<q.
Use exact signed integer quotient/remainder rather than float division.
Every parabola is pushed once and popped at most once. Each 2D pass is
O(width*height), with O(max(width,height)) scratch above the output.
D can be calculated as -E(-f), and closing satisfies E(D(f)) = -D(E(-f)),
preserving negative inputs including -1.

Costs are in [-10^12,10^12], a in [1,10^9], max copy coordinate q=24575
for a length-8192 periodic axis. The numerator magnitude is <2*10^12 +
10^9*24575^2 <6.04*10^17, denominator <4.92*10^13, both within int64.
A site at p always provides E(f)(p)<=f(p), and all costs are nonnegative,
so min(f)<=E(f)(p)<=max(f). Sign-dual and composition retain those input
bounds. Therefore the second pass and in-place dilation or erosion cannot overflow.

Proof of opening and closing properties: symmetry of C gives D(g)<=f iff g<=E(f),
since both statements expand to g(q)-C(p,q)<=f(p) for every p,q.
Both operators are monotone; the adjunction gives DE<=id and ED>=id.
Thus DEDE<=DE and EDED>=ED by monotonicity, and DEDE>=DE and EDED<=ED by the adjunction inequalities.
Opening is anti-extensive and idempotent, closing is extensive and idempotent,
and both preserve constants with either boundary choice.

## Usage

Scalar data, rows first. For fractional physical values, choose one fixed
point scale and round both input and curvature into those units. Methods:
- MathdotTexture.parabolic_erode(values,w,h,ax,ay,wrap_x,wrap_y)
- MathdotTexture.parabolic_dilate(values,w,h,ax,ay,wrap_x,wrap_y)
- MathdotTexture.parabolic_open(values,w,h,ax,ay,wrap_x,wrap_y)
- MathdotTexture.parabolic_close(values,w,h,ax,ay,wrap_x,wrap_y)

The output is an exact sampled integer transform, not a float shader,
not a spherical rolling ball, not a signed distance to a continuous
outline, and not a physically identifiable albedo reconstruction. No
default rendering behavior is altered. Bright-feature background estimation
is scale sensitive; dark-feature gap filling uses `parabolic_close` (or sign dual). Avoid changing intended broad brush shading.
Nonperiodic outside-image behavior is restricted to in-bounds samples.

## Test evidence

Build oracle: from engine root,
g++ -std=c++17 -O2 -Wall -Wextra -Werror -I. mathdot/checks/parabolic-morphology/oracle.cpp -o /tmp/parabolic-oracle
/tmp/parabolic-oracle
g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -I. mathdot/checks/parabolic-morphology/oracle.cpp -o /tmp/parabolic-oracle-ndebug
/tmp/parabolic-oracle-ndebug

Observed standalone exact C++17 oracle (GCC 13.5, both `-O2` and `-O2 -DNDEBUG`):
648 exhaustive 2x2 signed cases (including `-1`) across all four wrap modes and anisotropic curvatures (10,368 values);
2,400 random cases, 409,008 output values compared against independent full 2-D exhaustive E/D/open/close;
8,192 full-axis values; idempotence, anti-extensivity, extensivity, exact sign duality `close(f) == -open(-f)` and live `-DNDEBUG` mutation self-checks all passed. The standalone oracle also exercises all 512 binary 3x3 masks under all four independent wrap modes against the original brute-force nearest-marked-pixel definition (2,048 cases / 18,432 output values).
Observed approximate walltime (three-trial mean on shared CPU) for periodic
opening 256^2 11.2ms, 512^2 31.1ms, 1024^2 205.6ms, 2048^2 644.5ms.
This is not a Godot runtime measurement or promise.

Independent exploratory JS prototype: 800 tiny signed random fields
88746 E/D/open values against exhaustive oracle, all exact. A 192x128
synthetic additive log-brightness field with broad sinusoidal ground-truth
shading and five positive Gaussian features had initial background
RMSE 1912.53; a=3 opening RMSE 434.51 (77.3% lower), extracted feature
sum 1.008x true. At a=1, RMSE 1827.83, at a=32 RMSE 1500.08.
These are synthetic only; actual textures need artists' approval and
separate ground truth, dark features and seam cases. No true de-lighting
claim.

Native test header is provided and still must be compiled/run in Godot.
Use the existing full native suite and compare binary EDT regressions,
exact standalone oracle, actual native ClassDB script invocation and
invalid input guards. The CPU-only feature needs no new GPU integration.
