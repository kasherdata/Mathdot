# GLn selected source intake: parallel gap sorting stage/traffic tradeoff — HOLD

Upstream pin 9924a353b78b2920c20fdf585ae0e302d6206451, root tree 67b01c7c25b2ab0d38bded4db7c131a31dd541ce. Previous canonical receipt a292797a9fcb671ae99271aee5e521e99844493c (3,802). Checked 80 exact module blobs against tree and actual file bodies, selected 50 previously unregistered paths against conservative union of 4,056 path-shaped prior receipt references (not a canonical count). 95 proof-body excerpt anchors; 5,960 LF split lines in selected files, not a claim every line was reviewed. FNV-1a64 over UTF-16 code units selected excerpt only; source whole-file Git SHA is primary identity. Mechanical lexical markers are not proof certification. No Lean execution, dependency validation or claim of proof validity.

## Ordinary method first
Small fixed-size game sorting batches (particle depth keys, draw ordering or spatial bins) normally use bitonic compare-exchange networks, optimized subgroup shuffles, or radix sorting for larger integer arrays. Actual GLn [ForMathlib/Circuit/Shellsort.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Circuit/Shellsort.lean#L27-L90) defines a synchronous pass y'[i]=max(y[i−h],min(y[i],y[i+h])) with outside-range low/high sentinels and proves preservation of an existing gap order, new h-order given 2h and 3h order, and multiset preservation under 2h-order. Its L74–90 closed gap-set result and L93 onward choose Pratt gaps 2^a3^b. [Sorting.lean](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/Circuit/Sorting.lean#L64-L83) transfers synchronous pass to a flatten/node representation. This is known sorting mathematics; relevance to GPU is independent, not a compiler or proof-validity claim.

Use all distinct positive gaps <N from products of 2 and 3, decreasing, to keep needed larger 2h and 3h already sorted (or vacuous). Mathematical simultaneous pass may be inappropriate in-place; use old state for all reads. Dropping closure is actively wrong: one h=1 pass on [3,2,1] yields [2,3,2], losing an element. Equal keys require actual stable secondary key (or payload association); do not sort depth alone and lose track of object IDs. Key sorting also cannot make overlapping transparencies physically correct.

## Synthetic witness and calculated cost
Independent JS double/integer pass executed, no downloaded source executed. 300 cases at each power of two N=8..1,024 (descending, ascending, all zero, and pseudorandom tagged key base×N+index); all 2,400 matched ordinary comparison sort. Also 6,400 cases (100 per length N=1..64 with repeated keys) and exhaustive 256 binary N8 lists, zero measured failures. No claim of full formal verification. Bitonic stage count at power-of-two N=2^t is t(t+1)/2. Each bitonic lane ordinarily reads one peer and selects min or max, while gap pass reads two peers and does min+max (before boundary elision); these are worst-case logical peer reads per lane, not measured device memory traffic. Comparison uses same synchronization assumption (one barrier or shuffle stage per pass).

|N|Pratt stages|bitonic stages|Pratt peer reads/lane upper|bitonic peer reads/lane|
|---:|---:|---:|---:|---:|
|8|5|6|10|6|
|16|8|10|16|10|
|32|12|15|24|15|
|64|16|21|32|21|
|128|21|28|42|28|
|256|27|36|54|36|
|512|33|45|66|45|
|1024|40|55|80|55|

N1024 fewer stages (40 vs55) but higher modeled peer accesses (80 vs55) and arithmetic. N32 (12 vs15 stages) accesses 24 vs15 before elision. Bitonic XOR shuffles may be easier natively; radix/stable sorting often better on large batches. A narrow barrier-dominated, irregular-size resident group may merit an A/B, but no evidence actual engine batches bottleneck here and no hardware timing or quality gain. HOLD ordinary optimized baseline and profiling; no new sorting implementation or rendering claims. Numeric tests used bespoke finite arithmetic and no engine/actual assets.

Coordination: fresh main bf6c9467a24c384a09d6a12cf8eea650d17ce5eb; ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d; FAILED c7d37281d2a4489cb4f1eae6caff17fdd07e90d5; SWARM 166528b06d233a172ccf77c65566c048a87c9843; Cloud board commit 21a24d76e4cb4ce16e7478375de83f663ee606e0, blob 2d14e92e0778077b47344d749868113749e1262f. No engine/claimed/stopped paths, PC, private assets or main changes. Isolated review source register only.
