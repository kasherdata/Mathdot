# GLn selected source intake: feature-balanced offline sampling prefixes — HOLD

Upstream pin 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. Previous canonical receipt 9e991444ea57f03366cdbf8f6bd3b1f5923b6b54 (4,202). Checked 80 exact module blobs against tree and actual file bodies, selected 50 previously unregistered paths against conservative union of 4,456 path-shaped prior receipt references (not a canonical count). 94 proof-body excerpt anchors; 5,206 LF split lines in selected files, not a claim every line was reviewed. FNV-1a64 over UTF-16 code units of selected excerpt only; source whole-file Git SHA is primary identity. Mechanical lexical markers are not proof certification. No Lean execution, dependency validation or claim of proof validity.

## Ordinary method first
For an offline sequence of sample positions in texture/material response integration, ordinary stratification, randomized low-discrepancy Sobol/Halton and known integrand-specific importance weighting are strong comparators. Actual [RankTwo/SecondReduction/Jensen/Sampling.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/RankTwo/SecondReduction/Jensen/Sampling.lean#L8-L41) establishes distinct-class selections with cumulative squared feature discrepancy ≤3Ck for every prefix k under bounded features 0≤x_i≤1, sum feature mass≤C, class probability≤η, and 2n²η≤1. It uses expectation of next squared discrepancy, Markov plus a union bound for already used classes. This is not a graphics sampler. Independent finite interpretation: if actual authored feature vector and its mean are known for every candidate, choose unused point minimizing ||S + (x−μ)||₂², where S is cumulative discrepancy. It is a standard greedy vector-balancing criterion, not a new sampling theorem or general accuracy guarantee. Known-feature linear combinations have error ≤||coeff||₂||S||₂/k; unknown integrands do not.

## Synthetic measured arithmetic
64×64 candidate centers, n=32, unique point class, uniform η=1/4096; 2n²η=.5 and actual max feature sum 3.125924807945686≤4. Ten *selected* features: four axis x bin memberships, four y bin memberships, indicator |x−y|<.08, and exp(-40[(x−.3)²+(y−.7)²]). Four *held-out*, not optimized: disk radius.12 centered(.7,.35), checker (floor13x+floor17y) odd, narrow bump exp(-200[(x−.73)²+(y−.21)²]), sinusoid .5+.5sin(29x+13y). Reference discrete means from all 4096 points, not continuous or actual texture. Greedy scan all unused points for each prefix; ordinary Halton bases2,3 first32 (indices1..32) mapped to nearest containing grid centers, all unique, plus mean metrics of 100 deterministic unique-random draws of 32 points using LCG. Compute vector L2 error of prefix mean vs full table; RMS over k=1..32, final and max. JS binary64, no image/rendering or timing result.

|method|features|prefix RMS|final L2|max prefix L2|
|---|---|---:|---:|---:|
|greedy|train|0.2823352|0.0095091|1.2357496|
|greedy|hold|0.2159320|0.1949452|0.5034352|
|halton|train|0.3137644|0.0476237|1.2381515|
|halton|hold|0.1620581|0.0759427|0.5164137|
|random|train|0.4590105|0.2265432|1.2792493|
|random|hold|0.2232488|0.0959689|0.6551223|

Greedy selected-feature final .00951 vs Halton .04762 and random mean .22654, but held-out final .19495 vs Halton .07594 and random .09597; prefix RMS also worse than Halton. Optimizing known features overfits this small synthetic sequence, so do not claim general antialias or rendering improvement. Standard importance/sample design and robust known response fitting may already solve cases where feature means truly known. Cost of evaluating entire feature candidate table and scanning n×N is not saved if the target itself is expensive; hidden discontinuity, camera-dependent visibility, variation across materials/time and bias require independent checks. The formal source prefix bound is broad but only for declared features. HOLD no production implementation, no scene/photo improvement claim. No overlap with prior LHS permutation variance (fixed table marginal guarantee) beyond generic sampling.

Synthetic greedy IDs (row-major 64²): 3268,1811,2594,1008,2205,3463,1826,944,2068,2016,3399,1009,2375,3361,1879,945,2140,3076,1891,880,2783,1952,3270,1010,1999,3614,2851,881,2270,3205,1761,946.
Ordinary Halton grid IDs: 1376,2704,496,1800,3176,920,2296,3588,164,1492,2932,588,1964,3356,1084,2370,3810,274,1714,3018,746,2138,3514,1158,2598,3926,54,1422,2798,478,1918,3201.

Coordination: fresh main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board commit 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. No engine/claimed/stopped paths, PC, private assets or main changes. Isolated review source register only.
