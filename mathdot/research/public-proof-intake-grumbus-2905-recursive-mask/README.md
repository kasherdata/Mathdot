# P2 selected intake 88: finite recursively patterned masks

35 unique selected works disjoint from canonical 2,870 at 4036d1f25e83e7bae62f46ec193130b35eed7465, prospective 2,905/11,003. 70 actual pinned declaration and initial proof-body excerpts, 27450 LF-split module lines (not all audited). Exact metadata, source, README blob hashes recorded. Anchor fingerprints FNV1a64 over UTF16 code units of LF-joined lines, no appended newline. One lexical "admit" in an English comment; lexical checking is not proof verification. No upstream execution or engine source modification. Before publication mathdot-4.8 bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM 166528b06d233a172ccf77c65566c048a87c9843, Cloud board 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. Review-only isolated records.

## Authored 1D recursive mask coverage (narrow candidate)

Source 2407.14168 FourierDecay.lean L108–116 exact interval indicator Fourier integral and L279–288 Cantor complement disjoint gap harmonic bound. This inspired a *finite* hierarchical pattern representation, not a claim of novel mathematics and not applying its infinite Fourier theorem to coverage.

For a level-i interval retain its two equal outer segments, each ratio r_i in (0,.5). After D levels the mask is 1 in each remaining interval and 0 elsewhere. Let M_i be total fractional retained measure from level i down, M_D=1, M_i=2 r_i M_(i+1). Prefix area of [0,x] follows exactly one branch, or stops at the central gap. For x <= r_i it is r_i F_(i+1)(x/r_i); for x in gap it is r_i M_(i+1); otherwise it is r_i M_(i+1)+r_i F_(i+1)((x-1+r_i)/r_i). Base F_D(x)=x. Exact top-hat footprint coverage [a,b] is (F_0(b)-F_0(a))/(b-a). Derived by integrating the finite indicator, not proof verification of the source paper. 

Ordinary controls first: exact explicit disjoint interval binary search with cumulative lengths, and sampled cumulative summed-area (SAT) textures at 1024 and 4096 bins (exact samples linearly interpolated). Synthetic five 12-level patterns (4096 disjoint leaves each), 2000 footprints each with widths 1e-4 to 1e-1, all interior. Float64 recursive coverage vs exact explicit intervals maximum abs error 3.069822174239789e-12, ordinary 1024 SAT RMS range 0.0239432419660604–0.038467698696702676, 4096 SAT RMS range 0.008660760800087213–0.020365122771142424; max 4096 SAT error 0.24706825658922787. Binary search 48,000 loop iterations/pattern; recursive 12831–19395, not equal work per iteration, each recurrence has division/branching. Explicit interval endpoints + prefix 12,289 scalar values; recursive 12 ratios+13 masses=25 values. 4096 SAT needs 4097 scalars and two interpolated sample reads; not timed. Secondary separate-rounded float32 simulation same seed/queries: max abs error 0.0004683278836937199, RMS 0.000009194862154041781–0.000021647598595965338, no strictly out-of-range samples. Not GPU precision, no tiny width beyond stated range or arbitrary anisotropy tested.

Potential use for explicitly authored scale-recursive stripe trim, ornamental grille mask or procedural fabric patterns where subpixel continuity matters. No generic texture compression, no arbitrary image or mesh, no claim that recursive ornament occurs in user's actual assets. For ordinary repeated regular stripes, a closed-form modulo integral is simpler; conventional authored mipmapping, anisotropic texture samples, BC quality, and ordinary analytic procedural filtering must be compared on actual 1:1 imagery before further work. The method does not cover rotated 2D pixel projection or perspective footprint without additional integration. HOLD engine implementation pending visible gameplay-scale gap and real cost. This is an optional representation, not a default.

Reproducible original JS:
```js
let seed=987654321;
const rand=()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296};
for(let test=0;test<5;test++){
 const d=12, ratios=Array.from({length:d},()=>.31+.17*rand());let iv=[[0,1]];
 for(const r of ratios)iv=iv.flatMap(([a,b])=>[[a,a+(b-a)*r],[b-(b-a)*r,b]]);
 const pref=[0];for(const [a,b] of iv)pref.push(pref.at(-1)+b-a);
 const masses=[1];for(let i=d-1;i>=0;i--)masses.unshift(2*ratios[i]*masses[0]);
 let prefixWork=0,binWork=0;
 function p64(x){let sum=0,scale=1;for(let i=0;i<d;i++){prefixWork++;let r=ratios[i],m=scale*r*masses[i+1];if(x>=1-r){sum+=m;x=(x-(1-r))/r;scale*=r}else if(x>r)return sum+m;else{x/=r;scale*=r}}return sum+scale*x}
 let F=Math.fround,rr=ratios.map(F),mm=masses.map(F);
 function p32(x){let s=0,k=1;x=F(x);for(let i=0;i<d;i++){let r=rr[i],m=F(F(k*r)*mm[i+1]);if(x>=F(1-r)){s=F(s+m);x=F(F(x-F(1-r))/r);k=F(k*r)}else if(x>r)return F(s+m);else{x=F(x/r);k=F(k*r)}}return F(s+F(k*x))}
 function binary(x){let a=0,b=iv.length;while(a<b){binWork++;let m=(a+b)>>1;if(iv[m][1]<=x)a=m+1;else b=m}return pref[a]+(a<iv.length?Math.max(0,x-iv[a][0]):0)}
 const makeSAT=N=>{let s=Array.from({length:N+1},(_,i)=>binary(i/N));return x=>{let u=x*N,i=Math.min(N-1,Math.floor(u));return s[i]+(s[i+1]-s[i])*(u-i)}};
 let sat1=makeSAT(1024),sat4=makeSAT(4096);prefixWork=binWork=0;let sum=[0,0,0,0],mx=[0,0,0,0],bad=0,q=2000;
 for(let i=0;i<q;i++){let w=10**(-4+3*rand()),a=(1-w)*rand(),b=a+w,truth=(binary(b)-binary(a))/w;let vals=[(p64(b)-p64(a))/w,(sat1(b)-sat1(a))/w,(sat4(b)-sat4(a))/w,F(F(p32(b)-p32(a))/F(w))];bad+=vals[3]<0||vals[3]>1;for(let j=0;j<4;j++){let e=Math.abs(vals[j]-truth);sum[j]+=e*e;mx[j]=Math.max(mx[j],e)}}
 console.log({test,rmse:sum.map(s=>Math.sqrt(s/q)),mx,prefixWork,binWork,bad});
}
```

Other potentially useful source techniques: 2608.05677 geometric-decay polynomial Fourier series algebra and special exact tridiagonal division; direct rational function or FFT may be stronger. 2409.00123 independent frequency-window recursive least-squares updates; standard disjoint filters already exploit this. 2401.09222 warns discrete Frechet zero distance may conflate differently timed repeated samples (stutter); preserve timestamps when comparing animation clips. No claim of novel algorithms, hardware timing or actual visual improvement.
