# Optional native scalar screened diffusion correction — review only

This isolated review adds **MathdotLocalDiffusion**, an explicitly configured scalar solver for the exact-real matrix `A=M+tau L`. No renderer, mesh, animation, physics, navigation, or existing gameplay code is changed; the engine does not invoke the class automatically. Prior guarded local-diffusion research and optimized standalone graph measurements motivated this narrow API. This is classical residual correction and graph Laplacian mathematics, with a proof-inspired operator bound; no new RH theorem, geometry or general physics claim.

## Reproduce native tests

Build the review branch's editor normally with the mathdot module enabled. From this directory:

    godot --headless --path . --script res://probe.gd

The fixture uses the actual registered ClassDB API. Exit zero requires every check to pass. The native doctest header `modules/mathdot/tests/test_mathdot_local_diffusion.h` is also available for an editor built with tests. A normal editor does not provide the native `--test` option; the headless GDScript fixture works without that rebuild. **Neither test has been executed by the source author**; compilation, exact ClassDB execution and performance comparison on the review build remain release gates. No private game assets are included.

## Contract and example

`configure(rows, neighbors, weights, masses, tau)` validates and copies zero-indexed CSR. Array bounds: 1..250000 nodes, 0..2000000 directed edges. Every edge must have exactly one reverse edge with exactly equal original input weight; no duplicate/self edges, but unsorted rows are sorted during configuration. Weights may be zero, in which case they do not create local graph connectivity. Tau is nonnegative and masses strictly positive. A failed configure invalidates the object. All nonzero scalar inputs, including tolerance, must have magnitudes within [2^-200, 2^200]; rejects unsupported extremes rather than claiming a certificate. Solve uses copied operator and fresh RHS; no graph changes, networking, project writes, arbitrary execution or GPU dependencies. Do not reconfigure while solving in another thread.

    var solver := MathdotLocalDiffusion.new()
    if solver.configure(PackedInt32Array([0,1,2]), PackedInt32Array([1,0]),
            PackedFloat64Array([1.0,1.0]), PackedFloat64Array([1.0,1.0]), 0.2):
        var got := solver.solve(PackedFloat64Array([1.0,0.0]), 1e-4)
        if got.ok:
            print(got.solution, got.error_bound)

`solve(rhs, tolerance=1e-4, force_pcg=false)` returns `ok=false` with error and no partial solution if input, scale, arithmetic or convergence is unsupported. `force_pcg=true` is an explicit matched baseline using the identical system, global audit and PCG fallback. Successful results contain the scalar solution (original node order), route, residual, error_bound, and rounding_allowance = max reported bound minus max reported binary64 residual (not a per-row quantity). Only `used_local=true` means accepted local coordinate push. Zero RHS is analytically exact. Diagnostics count attempted local edges even when discarded, total edge visits, local updates and PCG iterations; not elapsed times.

Repeated solves share validated graph, scaled weights and diagonal. Both routes include per-solve RHS conversion, support scan, workspace allocation, audit, and fallback. Compare timings only at identical graph, rhs, tolerance and output check. Report configuration separately because repeated corrections are the intended workload. No guaranteed speedup; dense, stiff, long-hop or high-degree data may go global. The local precheck requires support <= min(8, floor(N/8)), maximum coupling <= .98, and all sources within six positive-weight hops of the first source. Queue threshold .95*tolerance, four edge sweeps including BFS, updates and final full audit. Fallback starts PCG independently at zero. PCG uses .98*tolerance trigger, four possible audited restarts, 4000 iterations and 100M node+edge sweep-work units; on failure returns no approximate solution.

## Pointwise error and conservative finite-arithmetic audit

Since all conductances are nonnegative and masses positive, at a coordinate i that maximizes |e_i|, where e = x_exact - x_returned and r = b - A x_returned, multiplication by sign(e_i) gives

    m_i |e_i| <= |r_i|.

Thus ||e||_infinity <= max_i |r_i|/m_i, independent of mixed signs in b or graph components. The unbounded exact-real statement does not automatically certify a rounded residual.

The returned solution is first canonicalized: nonfinite/out-of-range components above 2^200 are refused, and magnitudes below 2^-200 are set to zero before evaluating the residual. All nonzero masses, weights, tau, RHS values and returned x components therefore lie within the stated normal range. Exact nonzero scaled conductances c=tau*w are in [2^-400,2^400], rounded to chat for iterations. Nonzero differences of returned x can be as small as 2^-252 but remain normal. Products are within approximately [2^-652,2^601]; each row has at most two million terms, so sums cannot overflow. Cancellation of representable terms remains an exact multiple of a normal power-of-two grid (at least 2^-704 in the smallest-product case), so no nonzero direct audit result suffers subnormal underflow. Positive scale and normalized bound arithmetic also remain normal whenever nonzero. Runtime audit refuses nonfinite sum, scale, residual or bound. Require IEEE binary64, round to nearest, and no fast-math; mainstream Godot Windows and Linux compiler settings disable unsafe contraction, but unsupported arithmetic is refused. This does not assume a wider long-double implementation.

Let u = 2^-53 and d be the row degree. Let T = |b_i| + m_i |x_i| + sum_j chat_ij (|x_i|+|x_j|). The computed residual rhat uses m_i*x_i + sum_j chat_ij*(x_i-x_j), evaluated directly with the returned x (not an iterative residual). For finite normal operations:

- |c-chat| <= 2u*chat; the product of the rounded difference and chat, rounded once more, contributes at most (2u+u^2)*chat*(|x_i|+|x_j|), so each term's error relative to the exact input coefficient is bounded by 5u times its corresponding positive scale. Zero coefficients or exact zero differences contribute zero.
- Summing d terms after the base multiplication has standard sequential gamma_d <= 2du here (d*u < 3e-10); rounded terms have magnitude at most (1+3u) times the scaled input magnitudes. The final subtraction from b adds at most another approximately u times the positive scale. A loose total upper bound 8(d+1)u*T covers these operations, including the first multiplication.
- The calculated scale That uses only nonnegative sums and products with at most d+3 rounding layers per term; hence That >= (1-u)^(d+3)*T > T/2. The allowance 32(d+2)u*That is strictly larger than the resulting 16(d+1)u*That bound, with generous margin for its own arithmetic.
- Compute (|rhat| + allowance)/m_i, inflate by 1+16u and move to the next larger representable double. These final operations include an explicit outward margin. A row with exactly zero scale has exactly zero residual and needs no inflation. Max with the measured normalized residual and across rows gives error_bound.

This is a conservative sufficient check, not a claim that the iterative method solves every admissible graph. Extremely stiff, badly scaled or too-tightly requested cases can be refused. The audit bounds the exact supplied operator and RHS, not an uncertain asset measurement, a different nonlinear physical model, accumulated correction history, or errors in the way a caller formed b. For an earlier approximate solution x0, caller must supply b_new-A*x0 faithfully or separately account for omitted old residuals. No unshifted Poisson/saddle-point or signed negative-weight cotangent systems.

## Native gates

The headless fixture tests accepted point and cluster, independent forced tighter PCG reference, distant-source and zero-conductance locality rejection, dense constant exact solution, stiff-coupling rejection, high-degree budget rejection, exact zero RHS, malformed/asymmetric/duplicate/negative/out-of-range/NaN and extreme-scale data, failed configure invalidation, analytic non-dyadic pair, and refusal of an unresolvable sub-roundoff tolerance. Native C++ header covers the core matched reference and invalid input. Root's real asset-topology tests should independently check errors against tighter forced PCG and report accepted/fallback routes and timings before any recommendation. No production merge on source review alone.
