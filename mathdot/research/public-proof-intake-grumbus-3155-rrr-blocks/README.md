# P2 source intake 96 — ordinary RRR vs bitmap memory tradeoff

23 new distinct works selected from pinned canonical 25 metadata TSVs (11,003 P2 selected metadata rows). Previously fetched 94 canonical source TSVs +17 separate IDs, then verified exact TSV95 and updated union to 3,132; these 23 have zero overlap, proposed 3,155 pending canonical adoption. Checked orphan receipt prefixes 315 and 316, none found. 46 actual declaration/body excerpts, 21,890 LF-split selected module lines (not all audited). Only lexical axiom marker is English "Separation axiom" in a comment, not proof status. No Lean execution, no proof verification. Exact source module/blob, metadata blob and README blob, inclusive LF line ranges plus FNV1a64 UTF-16 fingerprint. Coordination fetched before work and publish: {"main":"bf6c9467a24c384a09d6a12cf8eea650d17ce5eb","cloud":"21a24d76e4cb4ce16e7478375de83f663ee606e0","can":"f3ba433bcda8a235a1733b399a508ded8e33adda","ledger":"184867dbd58008d5f5c85144749bffd0cbe3bf1d","failed":"c7d37281d2a4489cb4f1eae6caff17fdd07e90d5","swarm":"166528b06d233a172ccf77c65566c048a87c9843","cb":"2d14e92e0778077b47344d749868113749e1262f"}.

## Ordinary first: exact static bitvector encoding

Source 2605.25528 RRRBlockCoding.lean L115–144 gives ordinary known RRR enumerative block encoding, class = popcount and rank among blocks of that Hamming weight; L155–168 and214–227 anchor the rank range and exact left inverse. This is not an invented Mathdot codec. The potential engine workload would be optional static authored visibility or tile-category masks that need prefix rank, not GPU texture compression or general byte arrays. Native packed bitmap with popcount rank is the primary ordinary method, and a sparse list or run lengths/constant marker can be more attractive when data are sparse/clustered.

An independent original host JS arithmetic model exhaustively tested all 32,768 width-15 blocks against exact rank/unrank. No mismatch. Calculated logical storage for 65,520-bit arrays (273×240) uses 15 bit blocks; 4-bit class and ceil(log2 choose(15,c)) offset, with 64-bit per 240 bits metadata budget for rank+offset. Ordinary dense bitmap comparator has a 32-bit rank checkpoint per 240; sparse comparator stores the rarer class as 16-bit positions, excluding common length/flag and directory. Each RRR block random access without stored offsets may scan previous classes inside a 16-block superblock plus unrank (≤15 simple binomial decisions); dense rank counts usually need far less work; no timing or actual engine mask distribution. No precomputed lookup tables included, so memory model is optimistically packed, not native RRR format or measured allocated bytes. Ordinary sparse list/binary search or run-length may be stronger for low density or clustered masks; 50% and alternating cases expand even versus the ordinary bitmap. Exact values below are computed bit estimates, not actual allocated bytes or GPU results.

```json
{
  "bad": 0,
  "results": [
    {
      "name": "random01",
      "ones": 638,
      "rrrBits": 37448,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 10208,
      "rrrVsBitmap": 0.5043094160741219
    },
    {
      "name": "random05",
      "ones": 3322,
      "rrrBits": 47083,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 53152,
      "rrrVsBitmap": 0.6340632406808877
    },
    {
      "name": "random20",
      "ones": 12983,
      "rrrBits": 71847,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 207728,
      "rrrVsBitmap": 0.9675581771170007
    },
    {
      "name": "random50",
      "ones": 32927,
      "rrrBits": 89455,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 521488,
      "rrrVsBitmap": 1.2046837965955612
    },
    {
      "name": "cluster10",
      "ones": 6600,
      "rrrBits": 36000,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 105600,
      "rrrVsBitmap": 0.4848093083387201
    },
    {
      "name": "alternating",
      "ones": 32760,
      "rrrBits": 91728,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 524160,
      "rrrVsBitmap": 1.2352941176470589
    },
    {
      "name": "full",
      "ones": 65520,
      "rrrBits": 34944,
      "bitmapRankBits": 74256,
      "sparseSmallerBits": 0,
      "rrrVsBitmap": 0.47058823529411764
    }
  ]
}
```

Independent original JS reproduction:
```js
function choose(n,k){if(k<0||k>n)return 0;let c=1;for(let i=1;i<=k;i++)c=c*(n-i+1)/i;return c}function weight(v){let c=0;while(v){c+=v&1;v>>>=1}return c}function rank(v,b){let k=weight(v),r=0;for(let j=b-1;j>=0;j--)if(v&(1<<j)){r+=choose(j,k);k--;}return r}function unrank(b,k,r){let v=0;for(let j=b-1;j>=0;j--){const c=choose(j,k);if(r>=c){v|=1<<j;r-=c;k--}}return v}let bad=0;for(let v=0;v<32768;v++)if(unrank(15,weight(v),rank(v,15))!==v)bad++;const n=65520,results=[];let s=3421;function rnd(){s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296}for(const [name,fn] of [["random01",i=>rnd()<.01],["random05",i=>rnd()<.05],["random20",i=>rnd()<.2],["random50",i=>rnd()<.5],["cluster10",i=>(i%1000)<100],["alternating",i=>i%2===0],["full",()=>true]]){let ones=0,bits=0;for(let i=0;i<n;i+=15){let c=0;for(let j=0;j<15;j++)c+=fn(i+j)?1:0;ones+=c;bits+=4+Math.ceil(Math.log2(choose(15,c)));}let meta=n/240*64;results.push({name,ones,rrrBits:bits+meta,bitmapRankBits:n+n/240*32,sparseSmallerBits:16*Math.min(ones,n-ones),rrrVsBitmap:(bits+meta)/(n+n/240*32)})}return {bad,results};
```

**HOLD**, known data structure not novel; only if actual static binary mask residency and random rank performance justify density-adapted format and memory estimates including all headers, offsets, hardware alignment. No engine, renderer, PC or main work. Other source anchors cover standard exact OU damping/noise and Verlet update, mass-preserving transport convexity, conditional invariant dictionary reduction, unique real-tree bridge, and standard graph matching; no physical game or graphics advantage claimed.
