# P2 source intake 94 — adaptive radix comparator

34 distinct exact selected metadata records, 68 inspected declaration/body excerpts, 28832 LF-split module lines (not all proof text read). Canonical 3,080 plus these 34 = 3,114 proposed, pending independent canonical adoption. Pinned source references and blob SHA in TSV. FNV64 uses UTF16 code units. Lexical whole module none for sorry/admit/axiom, not Lean validation. No upstream execution; no graphics proof validation, no GPU, no visual claim. Coordination refreshed before intake and publish: {"main":"bf6c9467a24c384a09d6a12cf8eea650d17ce5eb","cloud":"21a24d76e4cb4ce16e7478375de83f663ee606e0","can":"ee6f9fecdab373fffc581b733348a4dfcdc23245","ledger":"184867dbd58008d5f5c85144749bffd0cbe3bf1d","failed":"c7d37281d2a4489cb4f1eae6caff17fdd07e90d5","swarm":"166528b06d233a172ccf77c65566c048a87c9843","cb":"2d14e92e0778077b47344d749868113749e1262f"}.

## Ordinary-first compute candidate: 2411.07526
Pinned Algorithms.lean implements a stable two-pass counting sort: digit remainder then quotient; bypass when quotient zero. The source abstract count is 7n + d - 1 + floor((range-1)/d) + 2 for two passes. Compare ordinary stable radix with adaptive digit width including 12/16 bits and standard one-pass counting where possible, not comparison sorting alone. Exact source algorithm is mathematically valid under its integer-key assumptions; the power-of-two full ranges make QR exactly a particular radix choice. Separate key construction and min/max scans are omitted from common loop count below, so not a hardware estimate. Synthetic repeated keys preserve original identity. 12 cases across n=512,4096,16384 and 8/16/24/32-bit full ranges. All candidate and ordinary output orders exactly equal stable sort; ordinary digit widths equal or beat QR loop counts in all 12. At n=16384,32-bit QR 196,608 visits vs ordinary 103,424, and QR needs 131,072 bins vs smaller 11/11/10-bit histograms. At 24 bits, 12-bit conventional exactly reproduces QR. At 8 bits, one pass ordinary cheaper. HOLD new sorter; this is a special case of existing radix, not novelty. It may be useful as a diagnostic for material/instance ID sorting only if actual profiling shows this cost and keys fit the envelope; sparse nonuniform ranges and GPU histogram contention not tested. Conventional algorithms can also choose nonpower-of-two radix. No GPU timings, wall clock, visual gains or production modification. Counts calculated from synthetic host-side exact stable outputs.

Results:
```json
[
  {
    "n": 512,
    "bits": 8,
    "qrBins": 32,
    "qrLoop": 2080,
    "sourceModel": 3616,
    "radix": {
      "b": 8,
      "p": 1,
      "cost": 1280
    }
  },
  {
    "n": 512,
    "bits": 16,
    "qrBins": 512,
    "qrLoop": 2560,
    "sourceModel": 4096,
    "radix": {
      "b": 8,
      "p": 2,
      "cost": 2560
    }
  },
  {
    "n": 512,
    "bits": 24,
    "qrBins": 8192,
    "qrLoop": 10240,
    "sourceModel": 11776,
    "radix": {
      "b": 8,
      "p": 3,
      "cost": 3840
    }
  },
  {
    "n": 512,
    "bits": 32,
    "qrBins": 131072,
    "qrLoop": 133120,
    "sourceModel": 134656,
    "radix": {
      "b": 8,
      "p": 4,
      "cost": 5120
    }
  },
  {
    "n": 4096,
    "bits": 8,
    "qrBins": 32,
    "qrLoop": 16416,
    "sourceModel": 28704,
    "radix": {
      "b": 8,
      "p": 1,
      "cost": 8448
    }
  },
  {
    "n": 4096,
    "bits": 16,
    "qrBins": 512,
    "qrLoop": 16896,
    "sourceModel": 29184,
    "radix": {
      "b": 8,
      "p": 2,
      "cost": 16896
    }
  },
  {
    "n": 4096,
    "bits": 24,
    "qrBins": 8192,
    "qrLoop": 24576,
    "sourceModel": 36864,
    "radix": {
      "b": 12,
      "p": 2,
      "cost": 24576
    }
  },
  {
    "n": 4096,
    "bits": 32,
    "qrBins": 131072,
    "qrLoop": 147456,
    "sourceModel": 159744,
    "radix": {
      "b": 11,
      "p": 3,
      "cost": 29696
    }
  },
  {
    "n": 16384,
    "bits": 8,
    "qrBins": 32,
    "qrLoop": 65568,
    "sourceModel": 114720,
    "radix": {
      "b": 8,
      "p": 1,
      "cost": 33024
    }
  },
  {
    "n": 16384,
    "bits": 16,
    "qrBins": 512,
    "qrLoop": 66048,
    "sourceModel": 115200,
    "radix": {
      "b": 8,
      "p": 2,
      "cost": 66048
    }
  },
  {
    "n": 16384,
    "bits": 24,
    "qrBins": 8192,
    "qrLoop": 73728,
    "sourceModel": 122880,
    "radix": {
      "b": 12,
      "p": 2,
      "cost": 73728
    }
  },
  {
    "n": 16384,
    "bits": 32,
    "qrBins": 131072,
    "qrLoop": 196608,
    "sourceModel": 245760,
    "radix": {
      "b": 11,
      "p": 3,
      "cost": 103424
    }
  }
]
```
Independent executable JS function body (not upstream code):
```js
let s=127;function rng(){s=(Math.imul(1664525,s)+1013904223)>>>0;return s;}function pass(a,k,key){let c=new Uint32Array(k),out=new Array(a.length);for(const v of a)c[key(v)]++;let t=0;for(let j=0;j<k;j++){let n=c[j];c[j]=t;t+=n;}for(const v of a)out[c[key(v)]++]=v;return out;}let rows=[];for(const n of [512,4096,16384])for(const bits of [8,16,24,32]){let max=2**bits-1;const a=Array.from({length:n},(_,i)=>({k:i===0?0:i===1?max:rng()% (max+1),i}));const ref=a.slice().sort((x,y)=>x.k-y.k);const d=Math.ceil(Math.sqrt(max+1)),q=Math.floor(max/d)+1;const qr=pass(pass(a,d,v=>v.k%d),q,v=>Math.floor(v.k/d));let best=null;for(const b of [4,8,11,12,16]){let arr=a;let bins=0,p=0;for(let off=0;off<bits;off+=b){let k=2**Math.min(b,bits-off);bins+=k;p++;arr=pass(arr,k,v=>Math.floor(v.k/2**off)%k);}const cost=2*n*p+bins;if(arr.some((v,i)=>v!==ref[i]))throw Error("radix");if(!best||cost<best.cost)best={b,p,cost};}if(qr.some((v,i)=>v!==ref[i]))throw Error("qr");rows.push({n,bits,qrBins:d+q,qrLoop:4*n+d+q,sourceModel:7*n+d+q,radix:best});}return rows;
```

Other scope: weighted branching-angle laws for plant-like geometry (2603.13687) are equilibrium at an interior weighted geometric median, not a full plant model or animation; ordinary authored branch angles and weighted Fermat-Weber optimization first. Source zSort counterexamples prevent assuming estimated means preserve order or progress. Static sparse rank/prefix bitsets and co-ranking already have strong ordinary baselines. No renderer or engine changes recommended from this batch.
