# P2 selected intake 87: sparse coefficient threshold and conventional methods

35 unique selected works from the pinned Google P2 inventory, disjoint from the coordinator's 2,835 IDs (canonical 544133446fbf9d95c8f25e90a91c29c62a28c741); prospective 2,870/11,003 selected works. 70 declaration/initial-body excerpts from 32875 LF-split source module lines (not all lines audited), source and metadata hashes recorded. The declaration register fingerprints the exact LF-delimited span, no appended newline, FNV-1a-64 over UTF-16 code units. Two lexical occurrences of "admit" are English comments; this lexical check is not proof verification. Upstream modules were read, not built or executed. This archive is source screening, no engine edits or GPU/visual results. Fresh before publication: mathdot-4.8 bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, RESEARCH_LEDGER 184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED_RESULTS c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM_BOARD 166528b06d233a172ccf77c65566c048a87c9843, Cloud board 21a24d76e4cb4ce16e7478375de83f663ee606e0 blob 2d14e92e0778077b47344d749868113749e1262f. Source-only isolated review files; root coordinator controls canonical adoption.

## Texture coefficient negative: compare ordinary hard threshold first

2406.00571 `ProximalTL1.lean` L53–105 defines transformed-L1 threshold and trigonometric cubic proximal branch; L169–172 zero threshold, L540–545 minimizer statement for positive a and lambda. The penalty solves a different objective than equal-size coefficient reconstruction. For an orthonormal transform and fixed retained coefficient count k with exact scalar values, retaining the k largest absolute coefficients is globally optimal squared reconstruction error (Parseval, rearrangement argument). Nonzero shrinkage cannot improve that objective. For measurement I generated eight deterministic synthetic signed coefficient arrays, 256 entries each, varying coefficient falloff. Six lambda values and a=.25, equal nonzero counts, all exact float64 coefficient storage. TL1 beats conventional soft threshold 48/48 but hard threshold beats it 48/48. Mean squared coefficient errors hard .0110757676972; TL1 .0115679421653; soft .0207565261619; retained k ranged 6–251. TL1's nonzero branch requires acos/cos as well. No timing; no file-rate or perceptual comparison, no actual images, codec or GPU claims. This is a HOLD. Real BC/ASTC or ordinary sparse quantization and stronger perceptual/rate-aware baselines would be needed before an asset study. Nonconvex TV segmentation is not the same as coefficient storage, not rejected by this check.

Original reproducible JS (not upstream code):
```js
const a=.25; let seed=12345;
const rnd=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296};
const results=[];
for(let scene=0;scene<8;scene++){
 const t=Array.from({length:256},(_,i)=>(rnd()<.5?-1:1)*rnd()**(scene/2+1)*Math.exp(-i/200));
 for(const lam of [.001,.005,.02,.05,.1,.2]){
  const th=lam>a*a/(2*(a+1))?Math.sqrt(2*lam*(a+1))-a/2:lam*(a+1)/a;
  const z=t.map(v=>Math.abs(v)<=th?0:Math.sign(v)*(2/3*(a+Math.abs(v))*Math.cos(Math.acos(Math.max(-1,Math.min(1,1-27*lam*a*(a+1)/(2*(a+Math.abs(v))**3))))/3)-2*a/3+Math.abs(v)/3));
  const k=z.filter(x=>x!==0).length;
  const ix=new Set(t.map((v,i)=>i).sort((u,v)=>Math.abs(t[v])-Math.abs(t[u])).slice(0,k));
  const hard=t.map((v,i)=>ix.has(i)?v:0);
  const soft=t.map(v=>Math.sign(v)*Math.max(Math.abs(v)-th,0));
  const mse=y=>y.reduce((s,v,i)=>s+(v-t[i])**2,0)/t.length;
  results.push({k,hard:mse(hard),tl:mse(z),soft:mse(soft)});
 }
}
console.log(results);
```

Other transfer notes:
* 2401.04332 proves a genuinely zero signed radial Gaussian kernel can occur from equal-and-opposite parameters; ordinary separable Gaussian, FFT and explicit L1 zero handling remain controls. 
* 2307.15339 gives normalized CDF scaling invariance and monotonicity. Ordinary quantile maps can morph one-dimensional authored distributions, but no evidence of a new 2D texture representation.
* 2603.07948 establishes the Li Chao segment lower-envelope query equals exhaustive minimization, potentially useful for dynamic piecewise-linear quality/cost curves. Existing exact Li Chao and static convex hull/LUT are stronger conventional baselines; no engine proposal.
* 2602.19452 has source statements for three-operation exact error decomposition (FastTwoSum) under binary representation ordering; ordinary TwoSum remains baseline without the magnitude precondition. No new floating-point method.
* 2512.20826 establishes minimax Chebyshev reconstruction for orthonormal observations and a model subspace with disjoint observation kernel. Actual texture errors and SVD baseline are needed; no super-resolution inference.

For other sources see TSV dispositions. No novelty claim, no GPU/PC tests, no production paths.
