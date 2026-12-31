# P2 source intake 95 — scalar interpolation ordinary-first gate

18 distinct selected metadata works from union of 25 canonical checkpoint TSVs (11,003 P2 selected metadata records). Exact prior 94 canonical source TSVs plus separate 17 historical IDs union size 3,114. These 18 have no overlap; proposed 3,132, pending independent canonical adoption. Queried receipt-prefix branches 313/314/315, none found. 36 actual declaration/body excerpts, 14,773 LF-split module lines (not all lines audited); lexical sorry/admit/axiom absent in chosen modules, not proof validation. Source repository and commit, metadata and README blob, exact module SHA and excerpt windows in TSVs. FNV1a64 fingerprints over UTF-16 units in LF-joined exact excerpt. No upstream code executed. Coordination refreshed before intake and archive: {"main":"bf6c9467a24c384a09d6a12cf8eea650d17ce5eb","cloud":"21a24d76e4cb4ce16e7478375de83f663ee606e0","can":"fac420a7ffffe0aabddaa4a239bb74865effe710","ledger":"184867dbd58008d5f5c85144749bffd0cbe3bf1d","failed":"c7d37281d2a4489cb4f1eae6caff17fdd07e90d5","swarm":"166528b06d233a172ccf77c65566c048a87c9843","cb":"2d14e92e0778077b47344d749868113749e1262f"}.

## Ordinary first: four-point scalar interpolation

Source 2607.05446 FourPointScheme.lean L117–137 establishes interpolation at even indices and insertion with weights (-ω, 1/2+ω, 1/2+ω, -ω). With ω=1/16 this is ordinary Catmull–Rom midpoint (uniform key spacing), exactly reproduces degree≤3 polynomial samples at midpoint in ideal arithmetic. This is not a new renderer technique and does not reconstruct missing motion. For bounded scalar artist animation (blend weights, stylized material roughness or opacity), compare existing ordinary cubic and monotone piecewise cubic Hermite, not only linear. Negative lobe weights can overshoot even when input remains [0,1]; e.g. sample vector [1,0,0,1] yields -1/8 at midpoint. Monotonicity/shape control is essential, and unknown/dropped animation keys cannot be recovered. On deterministic synthetic sample functions, linear, ordinary four-point, and PCHIP midpoint using harmonic same-sign slopes were evaluated over 16 intervals each. Smooth sine favors four-point relative to linear and PCHIP but standard Catmull–Rom is exactly the same method. Smooth monotone logistic favors PCHIP. Step/pulse four-point introduces 2/4 out-of-local-bracket cases, while linear and monotone have none. Step is deliberately discontinuous and should use native authored discrete tracks, not interpolation. No actual visual/fidelity/engine/runtime claim; **HOLD**, ordinary native curves first with shape constraints when authored. Only a numerical comparator on known synthetic curves.

```json
[
  {
    "name": "smooth",
    "n": 16,
    "rms": [
      0.009232072526764933,
      0.0004260430555166156,
      0.0023857298132259138
    ],
    "intervalOvershoot": [
      0,
      0,
      0
    ],
    "max": [
      0.013765383071580983,
      0.0006352469445155551,
      0.006036305409778633
    ]
  },
  {
    "name": "linear",
    "n": 16,
    "rms": [
      2.7755575615628914e-17,
      5.003707553108401e-17,
      2.7755575615628914e-17
    ],
    "intervalOvershoot": [
      0,
      0,
      0
    ],
    "max": [
      1.1102230246251565e-16,
      1.1102230246251565e-16,
      1.1102230246251565e-16
    ]
  },
  {
    "name": "step",
    "n": 16,
    "rms": [
      0.125,
      0.1269381000724369,
      0.125
    ],
    "intervalOvershoot": [
      0,
      2,
      0
    ],
    "max": [
      0.5,
      0.5,
      0.5
    ]
  },
  {
    "name": "pulse",
    "n": 16,
    "rms": [
      0.1767766952966369,
      0.1795175827043134,
      0.1767766952966369
    ],
    "intervalOvershoot": [
      0,
      4,
      0
    ],
    "max": [
      0.5,
      0.5,
      0.5
    ]
  },
  {
    "name": "smooth_monotone",
    "n": 16,
    "rms": [
      0.005622683750768197,
      0.0009006033599759559,
      0.0005074712564098761
    ],
    "intervalOvershoot": [
      0,
      0,
      0
    ],
    "max": [
      0.011646647889700046,
      0.0018475369317192403,
      0.0010620452757641452
    ]
  }
]
```

Independent JS reproduction (plain arithmetic, not upstream code):
```js
const results=[];function pchip(a,b,c){const l=b-a,r=c-b;return l*r<=0?0:2*l*r/(l+r)}
for(const [name,f] of [["smooth",t=>.5+.45*Math.sin(t*.5)],["linear",t=>.45+.025*t],["step",t=>t<0?0:1],["pulse",t=>Math.abs(t)<1.2?1:0],["smooth_monotone",t=>1/(1+Math.exp(-t))]]){let sum=[0,0,0],bad=[0,0,0],max=[0,0,0],n=0;for(let k=-8;k<8;k++){let [a,b,c,d]=[k-1,k,k+1,k+2].map(f);const mid=[(b+c)/2,(-a+9*b+9*c-d)/16,(b+c)/2+(pchip(a,b,c)-pchip(b,c,d))/8];let y=f(k+.5);for(let i=0;i<3;i++){sum[i]+=(mid[i]-y)**2;bad[i]+=mid[i]<Math.min(b,c)-1e-12||mid[i]>Math.max(b,c)+1e-12?1:0;max[i]=Math.max(max[i],Math.abs(mid[i]-y))}n++}results.push({name,n,rms:sum.map(x=>Math.sqrt(x/n)),intervalOvershoot:bad,max})}return results;
```

Other conditional source insights: unit Lipschitz within a shape interior and complement, not automatically a global conservative discretized SDF; standard outward-rounded interval arithmetic. Positive boundary bias of nonnegative clamp of Gaussian estimate at zero is sigma/sqrt(2π), diagnostic rather than denoiser. Conventional finite-difference shooting, geometric affine weights, normalized scalar trades, and stable exponential-ratio calculations all have strong known alternatives. No implementation, PC, renderer, relief, mesh or stained glass changes.
