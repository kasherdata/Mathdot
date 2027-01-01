# Variance-certified fractional mip footprint (CPU research, HOLD)
 
Research-only mathematical experiment; no engine changes, GPU run, or novelty claim. Background: Lance Williams, *Pyramidal Parametrics* (SIGGRAPH 1983), https://my.eng.utah.edu/~cs5610/handouts/mipmap.pdf ; Franklin Crow, *Summed-Area Tables for Texture Mapping* (SIGGRAPH 1984), https://doi.org/10.1145/964965.808600 .

## Guard

For a block of n scalar piecewise-constant base texels, mean μ, residual sum R=Σ(xᵢ−μ)², and exact nonnegative footprint weights wᵢ, centered residuals sum to zero. Consequently Σwᵢ(xᵢ−μ)=Σ(wᵢ−mean(w))(xᵢ−μ), and Cauchy–Schwarz gives bound sqrt(R·(Σwᵢ²−(Σwᵢ)²/n)). A completely covered block contributes its exact mip mean; partial rectangular weights factor in the two axes. Accept a partial block if its bound is ≤ tolerance times overlap area, otherwise subdivide until base texels. Since the accepted cells partition the footprint, summed bounds divided by footprint area are ≤ tolerance. This is a real-arithmetic theorem, not a binary32/GPU floating point certificate. Residual sums are computed directly here rather than using cancellation-prone mean-of-squares subtraction. No rotated footprints, texture compression, sRGB, anisotropic/EWA filtering, wrap modes, shading or visual claims.

## Held-out deterministic experiment
 
Fixed tolerance 0.005 and seed, 1,200 noninteger rectangular queries per texture family (64×64 linear scalar data, fully in-domain); six families, 7,200 queries. Reference integrates base texels with exact fractional rectangular overlap in ordinary binary64. Baseline emulates trilinear using max footprint extent as LOD and clamp addressing. Baseline is not full native hardware anisotropic filtering. Numerical checks use 1e−12 slack; no interval arithmetic. Zero observed bound violations; max actual error 0.002608225; max reported bound 0.004390635. Raw stats below (sum of absolute errors; leaf fetches vs block visit count, not performance).
 
```json
{
  "flat": {
    "maxErr": 3.885780586188048e-15,
    "maxBound": 0,
    "fail": 0,
    "triSum": 5.891953591685706e-13,
    "ourSum": 5.904166044956582e-13,
    "reads": 425282,
    "visits": 1200,
    "fewerThanExact": 1200,
    "within8": 1200
  },
  "smooth": {
    "maxErr": 0.0026082249986290607,
    "maxBound": 0.004390635124231729,
    "fail": 0,
    "triSum": 39.372116328015785,
    "ourSum": 0.40374128373236046,
    "reads": 412890,
    "visits": 112203,
    "fewerThanExact": 1027,
    "within8": 11
  },
  "step": {
    "maxErr": 0.000375513035431263,
    "maxBound": 0.0007202574760614155,
    "fail": 0,
    "triSum": 124.48448658983862,
    "ourSum": 0.0006726937196548481,
    "reads": 435125,
    "visits": 22282,
    "fewerThanExact": 1200,
    "within8": 463
  },
  "checker": {
    "maxErr": 1.2212453270876722e-15,
    "maxBound": 0.002889933708798533,
    "fail": 0,
    "triSum": 1.2595617083522344,
    "ourSum": 1.3172796187177482e-13,
    "reads": 450709,
    "visits": 236663,
    "fewerThanExact": 599,
    "within8": 0
  },
  "noise": {
    "maxErr": 0.0006527311408941472,
    "maxBound": 0.003797167117734098,
    "fail": 0,
    "triSum": 21.829475547913702,
    "ourSum": 0.015639367730325482,
    "reads": 441985,
    "visits": 231471,
    "fewerThanExact": 643,
    "within8": 0
  },
  "sparse": {
    "maxErr": 0.00022382612173984726,
    "maxBound": 0.0020914949212757555,
    "fail": 0,
    "triSum": 8.80795318523584,
    "ourSum": 0.002815723859742514,
    "reads": 453098,
    "visits": 55909,
    "fewerThanExact": 1196,
    "within8": 79
  }
}
```
 
## Decision

HOLD / negative for general graphics integration. Average block visits flat 1, smooth 93.5, step 18.6, checker 197.2, noise 192.9, sparse 46.6. Only flat consistently uses ≤8 block visits (trilinear up to 8 point taps; a native linear sampler may collapse those). An integral image supports rectangular filtering with four interpolated corner queries instead, though storage and precision still matter. Additional per-level residual metadata and dynamic recursion make this method unlikely to beat ordinary hardware mip sampling; visit counts exclude overlap-statistic calculations and are optimistic. The 1D squared-overlap sums can be formed from interior unit weights and at most two fractional boundary weights, but this does not remove hierarchy traversal. Consider only offline area-mean error certification or known uniform cells where metadata already exists. Do not infer pixel speedup or additional real-world texture detail from this result. No production promotion recommended.

## Reproduction

Save below as `experiment.js`; run with Node.js. It prints the above summary. No external packages.

```js
const experiment = function() {
const N=64, K=1200, EPS=.005;
let seed=0x9e3779b9; function rng(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)/4294967296}
const overlap=(a,b,c,d)=>Math.max(0,Math.min(b,d)-Math.max(a,c));
function oneDim(a,b,s,n){let q=0,t=0;for(let i=Math.floor(a);i<Math.ceil(b);i++){let w=overlap(a,b,i,i+1);q+=w*w;t+=w}return [t,q]}
function pyramid(f){let all=[];for(let s=1;s<=N;s*=2){let blocks=[];for(let y=0;y<N;y+=s)for(let x=0;x<N;x+=s){let m=0;for(let j=y;j<y+s;j++)for(let i=x;i<x+s;i++)m+=f[j*N+i];m/=s*s;let v=0;for(let j=y;j<y+s;j++)for(let i=x;i<x+s;i++)v+=(f[j*N+i]-m)**2;blocks.push([m,v])}all.push(blocks)}return all}
function box(f,a,b,c,d){let m=0,reads=0;for(let j=Math.floor(c);j<Math.ceil(d);j++)for(let i=Math.floor(a);i<Math.ceil(b);i++){m+=f[j*N+i]*overlap(a,b,i,i+1)*overlap(c,d,j,j+1);reads++}return [m/((b-a)*(d-c)),reads]}
function candidate(p,a,b,c,d){let area=(b-a)*(d-c), visits=0, total=0, bound=0;function rec(l,x,y){let s=2**l,n=s*s, w=overlap(a,b,x,x+s),h=overlap(c,d,y,y+s);if(w*h===0)return;visits++;let [m,v]=p[l][(y/s)*(N/s)+x/s],areaB=w*h;let E=0;if(l>0&&areaB<n){let [wx,qx]=oneDim(Math.max(a,x),Math.min(b,x+s),x,s),[wy,qy]=oneDim(Math.max(c,y),Math.min(d,y+s),y,s);E=Math.sqrt(v*Math.max(0,qx*qy-(wx*wy)**2/n))}if(E<=EPS*areaB||l==0){total+=m*areaB;bound+=E;return}let half=s/2;rec(l-1,x,y);rec(l-1,x+half,y);rec(l-1,x,y+half);rec(l-1,x+half,y+half)}rec(6,0,0);return [total/area,bound/area,visits]}
function tri(p,a,b,c,d){let L=Math.min(6,Math.max(0,Math.log2(Math.max(b-a,d-c))));function sample(l){let s=2**l,m=N/s,x=(a+b)/2/s-.5,y=(c+d)/2/s-.5,ix=Math.floor(x),iy=Math.floor(y),u=x-ix,v=y-iy;let at=(i,j)=>p[l][Math.min(m-1,Math.max(0,j))*m+Math.min(m-1,Math.max(0,i))][0];return (1-v)*((1-u)*at(ix,iy)+u*at(ix+1,iy))+v*((1-u)*at(ix,iy+1)+u*at(ix+1,iy+1))}let lo=Math.floor(L),hi=Math.min(lo+1,6);return sample(lo)*(1-(L-lo))+sample(hi)*(L-lo)}
let out={};for(let name of ['flat','smooth','step','checker','noise','sparse']){let f=[];for(let y=0;y<N;y++)for(let x=0;x<N;x++){let z=name==='flat'?.625:name==='smooth'?.5+.25*Math.sin((x+2*y)/35):name==='step'?+(x+2*y>85):name==='checker'?((x^y)&1):name==='noise'?rng():+(rng()<.015);f.push(z)}let p=pyramid(f),row={maxErr:0,maxBound:0,fail:0,triSum:0,ourSum:0,reads:0,visits:0,fewerThanExact:0,within8:0};for(let t=0;t<K;t++){let w=2**(1+5*rng()),h=2**(1+5*rng()),a=(N-w)*rng(),c=(N-h)*rng(),b=a+w,d=c+h;let [truth,reads]=box(f,a,b,c,d),[z,B,v]=candidate(p,a,b,c,d),e=Math.abs(z-truth);row.maxErr=Math.max(row.maxErr,e);row.maxBound=Math.max(row.maxBound,B);if(e>B+1e-12||e>EPS+1e-12)row.fail++;row.triSum+=Math.abs(tri(p,a,b,c,d)-truth);row.ourSum+=e;row.reads+=reads;row.visits+=v;row.fewerThanExact+=v<reads;row.within8+=v<=8}out[name]=row}return out
};
console.log(JSON.stringify(experiment(),null,2));
```
