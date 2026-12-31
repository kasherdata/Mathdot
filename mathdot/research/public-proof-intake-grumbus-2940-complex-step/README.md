# P2 source intake 89: complex step bump normals, ordinary method wins

35 unique selected works disjoint from canonical 2,905 at a0485cad34f2a5c89d1c4d49cdb200a6d2b33e44, prospective 2,940/11,003. 70 actual declaration and initial proof-body excerpts, 35639 LF-split module lines (not all audited). Source and metadata blob hashes in TSV. Anchor FNV1a64 over exact UTF16 code units of LF-joined lines, no trailing newline. One lexical "admit" in an English comment. No proof verification, upstream execution, PC, engine edits or graphics/hardware claims. Fresh board check before publication: Mathdot bf6c9467a24c384a09d6a12cf8eea650d17ce5eb, ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, SWARM 166528b06d233a172ccf77c65566c048a87c9843, Cloud 21a24d76e4cb4ce16e7478375de83f663ee606e0 blob 2d14e92e0778077b47344d749868113749e1262f. Isolated review receipt only.

## Procedural normal precision: ordinary analytic derivative wins

2312.00228 `DirectionalDerivatives.lean` L218–229 bounds complex-step approximation error under conjugation symmetry and derivative bound; L465–474 witnesses opposing-ray imaginary parts added give zero for a linear function rather than the correct directional derivative. Correct complex-step is Im(F(x+i h))/h for real analytic functions, no subtraction. It cannot be blindly applied to arbitrary absolute values, max/min, texture samples, branch-heavy SDFs. No compiler intervention planned.

Original synthetic smooth procedural height h(x,y)=0.12 sin(7x+2y) cos(5y−3x)+0.02 sin(33x+9y). Independently compared 64×64 deterministic coordinates, six step sizes, f32 separate-rounded approximations. Normal = normalize(-hx,-hy,1), angular error against float64 analytic gradient. Conventional central differences best tested h=.001 RMS .0037674°, max .0083591°. Complex-step h=.00001 RMS .00002233°, max .00007224°. Ordinary analytic f32 RMS .00002236°, max .00007224°, effectively equivalent to the complex result at angular computation precision. All measurements are synthetic arithmetic and normal direction error, not rendered pixels. Central best error is already tiny in this smooth case. Full results below in order central/complex/analytic:
[
  {
    "h": 0.01,
    "rms": [
      0.34570310139963334,
      0.34796570334896887,
      0.00002235965391223008
    ],
    "max": [
      0.6368155733036925,
      0.6433097286856537,
      0.00007223853441234289
    ]
  },
  {
    "h": 0.001,
    "rms": [
      0.0037674209752256767,
      0.003468435268166032,
      0.00002235965391223008
    ],
    "max": [
      0.008359105281996787,
      0.0063984935712519345,
      0.00007223853441234289
    ]
  },
  {
    "h": 0.0001,
    "rms": [
      0.007599640385560707,
      0.000042135973110004254,
      0.00002235965391223008
    ],
    "max": [
      0.022283320194677395,
      0.00009756208594994729,
      0.00007223853441234289
    ]
  },
  {
    "h": 0.00001,
    "rms": [
      0.06133655838858397,
      0.000022334046969285788,
      0.00002235965391223008
    ],
    "max": [
      0.24364629173209892,
      0.00007223853441234289,
      0.00007223853441234289
    ]
  },
  {
    "h": 0.000001,
    "rms": [
      0.5620578119107842,
      0.000022338425044812,
      0.00002235965391223008
    ],
    "max": [
      1.7638873713046546,
      0.00007131437930837703,
      0.00007223853441234289
    ]
  },
  {
    "h": 1e-7,
    "rms": [
      5.943640298284527,
      0.000022370388075130978,
      0.00002235965391223008
    ],
    "max": [
      22.997402704996915,
      0.00007304132093745757,
      0.00007223853441234289
    ]
  }
]

Compare cost: central differences evaluate 4 real height function samples; generic complex step uses 2 complex samples, not 2 equivalent-cost real samples. The analytic version evaluates 5 unique real trigonometric values once plus products and sums, zero hyperbolic calls. For this specific linear-phase function, complex-step hyperbolic factors can be precomputed for constant h; then expanded expression uses comparable real trig and more/different coefficients, with no better accuracy than analytic. Generic complex extension costs and shader compiler lowering not measured. Analytic derivatives, existing derivative nodes/automatic differentiation where available and baked normal textures first. HOLD, no evidence of an improvement visible on screen or faster than strong ordinary methods.

Reproducible original JS:
```js
const f=Math.fround,si=x=>f(Math.sin(x)),co=x=>f(Math.cos(x)),sh=x=>f(Math.sinh(x)),ch=x=>f(Math.cosh(x));
const a=(x,y)=>7*x+2*y,b=(x,y)=>5*y-3*x,c=(x,y)=>33*x+9*y;
const angle=(u,v)=>Math.acos(Math.max(-1,Math.min(1,(u[0]*v[0]+u[1]*v[1]+1)/Math.hypot(...u,1)/Math.hypot(...v,1))))*180/Math.PI;
function truth(x,y){let A=a(x,y),B=b(x,y),C=c(x,y);return [0.12*(7*Math.cos(A)*Math.cos(B)+3*Math.sin(A)*Math.sin(B))+.66*Math.cos(C),.12*(2*Math.cos(A)*Math.cos(B)-5*Math.sin(A)*Math.sin(B))+.18*Math.cos(C)]}
function phases(x,y){return [f(f(7*x)+f(2*y)),f(f(5*y)-f(3*x)),f(f(33*x)+f(9*y))]}
function real(x,y){let [A,B,C]=phases(f(x),f(y));return f(f(f(.12*si(A))*co(B))+f(.02*si(C)))}
function exact32(x,y){let [A,B,C]=phases(f(x),f(y));let P=f(co(A)*co(B)),Q=f(si(A)*si(B)),R=co(C);return [f(f(.12*f(f(7*P)+f(3*Q)))+f(.66*R)),f(f(.12*f(f(2*P)-f(5*Q)))+f(.18*R))]}
function complex(x,y,h,j){let [A,B,C]=phases(f(x),f(y));let p=f(h*(j?2:7)),q=f(h*(j?5:-3)),r=f(h*(j?9:33));let I=f(f(f(co(A)*sh(p))*f(co(B)*ch(q)))-f(f(si(A)*ch(p))*f(si(B)*sh(q))));return f(f(f(.12*I)+f(f(.02*co(C))*sh(r)))/h)}
for(const h of [1e-2,1e-3,1e-4,1e-5,1e-6,1e-7]){let sum=[0,0,0],mx=[0,0,0];for(let j=0;j<64;j++)for(let i=0;i<64;i++){let x=(i+.37)/64,y=(j+.19)/64,t=truth(x,y);let cen=[f(f(real(x+h,y)-real(x-h,y))/(2*h)),f(f(real(x,y+h)-real(x,y-h))/(2*h))];let vals=[cen,[complex(x,y,h,0),complex(x,y,h,1)],exact32(x,y)];for(let k=0;k<3;k++){let e=angle(vals[k],t);sum[k]+=e*e;mx[k]=Math.max(mx[k],e)}}console.log({h,rms:sum.map(x=>Math.sqrt(x/4096)),max:mx})}
```

Other interesting mathematical techniques: 2204.00083 gives exact Chebyshev Lissajous implicit locus, but usual sine-parametric curve and distance approximation are stronger baselines for actual ornamental curves; implicit polynomial magnitude is not distance. 2106.03138 gives practical rank-revealing QR stop condition and counterexample to reverse implication; conventional SVD/QR first. 2304.06803 authentic zero-mean control-variate relation but established method. No claim of novelty.
