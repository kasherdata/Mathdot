# P2 source intake 93: Nyström compression diagnostic cannot replace held-out error

35 new disjoint selected works above canonical 3,045 at f16f2f3a93e43130d1948244985d8dcbb3000ccc, prospective 3,080/11,003. 70 pinned actual declaration/body excerpts; 28719 LF-split module lines, not all audited. Exact source/README/metadata blob hashes and FNV1a64 of UTF16 code units of LF-joined excerpts (no appended newline). One English-comment lexical "admit"; no proof verification or upstream execution. Fresh boards: main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM 166528b06d233a172ccf77c65566c048a87c9843, Cloud 21a24d76e4cb4ce16e7478375de83f663ee606e0 blob 2d14e92e0778077b47344d749868113749e1262f. Source-only unique review branch, no PC, engine, shared source or main edits.

## Compact low rank tables: a negative diagnostic guard

2601.11493 Preliminaries.lean L584–595 states exact symmetric Nyström leave-one-column rank-one downdate of the *approximation*, not full A. L813–823 states naive leave-one-out (LOO) equals fast Frobenius replicate estimator with H inverse, nonzero diagonal, QR and orthonormal Q. Upstream README reports missing outer square root and subtraction from wrong matrix in initial paper; later LPO/LTO additionally require reduced core invertibility. Scope: these are estimator identities, not an arbitrary deterministic sketch absolute full-residual bound. User wants higher detail with compact representations; when compression is selected by a diagnostic, need independent validation on held-out directions.

Original adversarial deterministic coordinate-sketch fixture. A=diag(I_s, alpha u u^T + eps I_d) block diagonal n=128, s=8, d=120, unit constant u_i=1/sqrt(d), eps=1e-5; positive definite. Choose sketch Omega=first s coordinate directions (not the random sketch distribution studied in the paper). H=I_s; approximation exactly diag(I_s,0). Every leave-column-out residual on its removed coordinate has norm1, therefore exact corrected LOO=1 for *every* alpha. Full Frobenius residual has known norm sqrt(alpha^2+2alpha eps+d eps^2), so alpha=.001 gives .001016 (LOO nearly 984× too high), alpha=100 gives100.00001 (LOO approximately 100× too low). Thus even perfectly computed LOO is not sufficient for adopting arbitrary low-rank asset approximations. This is a counterexample to naïve extrapolation, not paper random-sketch claims.

Ordinary independent Rademacher probes estimate squared Frobenius residual unbiased in expectation; sample norm sqrt(mean squared residual) is not itself unbiased. In original test six alpha values ×24 independently generated pseudorandom trials ×256 probes, 32-probe mean relative norm error about7.23–11.60% (max31%), 256-probe mean2.71–4.17% (max14%). Even ordinary probes not deterministic error certificates; exact residual when available or actual held-out material directions/pixels and explicit failure tolerance is stronger. This particular structured fixture admits exact residual norm analytically, so probes are not the fastest baseline here; matrix-vector probes may be cheaper than storing the dense residual in large general cases but costs not measured. No actual asset compression, visual or GPU claim, HOLD. Numerical results:
[
  {
    "alpha": 0.001,
    "truth": 0.0010158740079360235,
    "loo": 1,
    "looRel": 983.3740386976972,
    "probe32Mean": 0.10151740593343704,
    "probe32Max": 0.3003195418252828,
    "probe256Mean": 0.03975149481333674,
    "probe256Max": 0.13966140805065633
  },
  {
    "alpha": 0.01,
    "truth": 0.010010594387947202,
    "loo": 1,
    "looRel": 98.89416824279728,
    "probe32Mean": 0.07228995057893163,
    "probe32Max": 0.16706142348020617,
    "probe256Mean": 0.03199049851353127,
    "probe256Max": 0.09033268847310968
  },
  {
    "alpha": 0.1,
    "truth": 0.10001005949403291,
    "loo": 1,
    "looRel": 8.99899415177995,
    "probe32Mean": 0.10325096966128981,
    "probe32Max": 0.2294479333608046,
    "probe256Mean": 0.035456464463165215,
    "probe256Max": 0.07550680135550826
  },
  {
    "alpha": 1,
    "truth": 1.0000100059499404,
    "loo": 1,
    "looRel": 0.000010005849822351296,
    "probe32Mean": 0.11602213351537666,
    "probe32Max": 0.3090231694299148,
    "probe256Mean": 0.027054452559355707,
    "probe256Max": 0.09012935787612182
  },
  {
    "alpha": 10,
    "truth": 10.000010000595,
    "loo": 1,
    "looRel": 0.90000010000585,
    "probe32Mean": 0.0927992348175435,
    "probe32Max": 0.23419432400708973,
    "probe256Mean": 0.036143826136698295,
    "probe256Max": 0.08534785755114793
  },
  {
    "alpha": 100,
    "truth": 100.0000100000595,
    "loo": 1,
    "looRel": 0.9900000010000058,
    "probe32Mean": 0.08953125778927369,
    "probe32Max": 0.27399494951212583,
    "probe256Mean": 0.04174687652951519,
    "probe256Max": 0.12540501968536466
  }
]

Original reproducible JS:
```js
let seed=2026;const R=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
let results=[];
for(const alpha of [.001,.01,.1,1,10,100]){let n=128,s=8,d=n-s,eps=1e-5,truth=Math.sqrt(alpha*alpha+2*alpha*eps+d*eps*eps),e32=[],e256=[];for(let trial=0;trial<24;trial++){let sum=0;for(let k=0;k<256;k++){let t=0;for(let j=0;j<d;j++)t+=(R()<.5?-1:1)/Math.sqrt(d);sum+=(alpha*alpha+2*alpha*eps)*t*t+d*eps*eps;if(k===31)e32.push(Math.abs(Math.sqrt(sum/32)-truth)/truth)}e256.push(Math.abs(Math.sqrt(sum/256)-truth)/truth)}results.push({alpha,truth,loo:1,looRel:Math.abs(1-truth)/truth,probe32Mean:e32.reduce((a,b)=>a+b,0)/24,probe32Max:Math.max(...e32),probe256Mean:e256.reduce((a,b)=>a+b,0)/24,probe256Max:Math.max(...e256)})}
console.log(results)
```

Other source candidates: fixed-radius near-neighbor cross-cell ghost-point inclusion (2510.14147) under Voronoi assumptions, standard grid/BVH first; total variation polytope integrality (2508.05822) ordinary integer flow/optimization; trimmed multivariate polynomial evaluation abstract query savings (2507.00196) normal Horner/FFT controls; ordinary LSD radix stable sort source statements (2607.05302), no parallel performance claim. No novel method assigned, no hardware claim.
