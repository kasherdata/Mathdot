# Scene-scale measured material-mip residency (research only)
Engine source pinned Mathdot mathdot-4.8 80acbce3de5f80060be41e9946275293a84d410a. Cloud Claude board 3808bd63fe9e0fd9d0ce7605f6fed0d5ecd086bb: texture scope unclaimed. CPU simulation, actual public texture encodes/decodes, standalone C++ and shader fixtures only. Native integration and GPU performance **HOLD**. No PC, production/defaults, engine source or proprietary code changed.

## Approach and prior art

Instead of requesting every large-on-screen texture equally, prioritize the specific mip detail which most changes the imported material's shading, normal and roughness, under the same page memory, upload and latency limits. This is not a new invention of perceptual texture caching: [Perceptually-Based Texture Caching (2000)](https://diglib.cgv.tugraz.at/items/73a4fd68-f5a4-4049-95fe-0bb886571ea8) uses viewpoint/light/frequency; [Neu, Virtual Texturing (2010)](https://www.graphics.rwth-aachen.de/media/papers/neu_virtual_texturing_high_031.pdf) explicitly measures mip differences and page-importance; [Software Virtual Textures](https://www.mrelusive.com/publications/papers/Software-Virtual-Textures.pdf) discusses pages/borders/aniso. [Epic's public texture streaming overview](https://dev.epicgames.com/documentation/unreal-engine/texture-streaming-overview-for-unreal-engine), [metrics](https://dev.epicgames.com/documentation/unreal-engine/texture-streaming-metrics-in-unreal-engine), and [streaming virtual texturing](https://dev.epicgames.com/documentation/unreal-engine/streaming-virtual-texturing-in-unreal-engine) motivate visibility/demand/temporary pool and feedback baselines, not reproducing Epic's private implementation. [Microsoft sampler-feedback spec](https://github.com/microsoft/DirectX-Specs/blob/master/d3d/SamplerFeedback.md), [Vulkan sparse resources](https://registry.khronos.org/vulkan/specs/latest/html/vkspec.html#sparsememory) are optional platform-specific capabilities.

Current Mathdot native source: scene/resources/compressed_texture.cpp:39–95 reads dimensions/metadata incl mipmap_limit:69, then loads image:89; 151–159 creates/replaces texture from image; 313–388 reads/combines mips; 408–413 reads full compressed payload. servers/rendering/renderer_rd/storage_rd/texture_storage.cpp:991–1039 initializes p_image mip count, sets rd_format.mipmaps and creates texture from data slices. This ordinary path is full native mip-chain allocation, not proof no unrelated custom streaming exists. A complete-image native mip chain is a strong static baseline; compare also conventional per-page screen demand, same exact DP, and optimistic exact optical oracle. Independent opt-in atlas research, not native patch. Previous affine/residual/stochastic microtile research remains separate: results on 128² crops cannot blindly be extrapolated to 512² residency, no invented authored detail.

## Fixtures and exact objective

Four public Poly Haven CC0 1K materials: wood_floor, fabric_leather_01, denim_fabric, rock_04; two off-diagonal 512x512 crops each, eight virtual materials. Diffuse sRGB, OpenGL normal XY, AO/rough/metal. Exact source hashes manifest. **Opaque only.** Alpha masks, silhouette/displacement, UI and special materials must retain conventional residency unless separately verified. Actual Pillow BC1 color (8B/block), BC5 normal (16B), BC1 ORM (8B); CPU decoder, no device parity. Mip0 4x4 pages, mip1 2x2 parents, pinned 128²→1 tail. Logical page128²+4-texel real wrapped gutters each side, physical136². Actual native payload36,992B/page, 12.89% border overhead. 32,768 native full-mip vs aligned page random bilinear samples exactly identical in CPU decoder. Parent-before-child mandatory, atomic page covers all material channels. Desired LOD clamped to finest resident ancestor; native tail handles mip2+.

51 explicit planar objects forming synthetic market aisle (floor, walls, counters/tops, hanging objects, rear wall), repeated/offset UVs, nearest opaque ray intersection and analytic perspective derivatives. Four 96-tick paths: walk, inspect, hard cut, oscillating yaw. 160x90 evaluation points, derivative calibrated to 1080p, 12,366–12,656 visible points/tick. Not a loaded game or actual rasterized geometry. Reference full original mip chain at requested LOD; full native BC also compared. Shading proxy fixed tangent view, normal reconstruction, bounded GGX-like direct/ambient term, four light azimuths (independent eight held-out directions). Score = mean shaded RGB squared error + .025 mean normal-component squared error + .01 roughness squared error. Exploratory weights, not perceptual standard or photoreal guarantee. Individual components retained; no actual shadow/GI/exposure/TAA.

Import 16x16 quadrature points per child, nine LOD buckets0..2 by .25, four light angles; measure exact BC shading vs original with coarse/parent/child levels available. Store signed marginal reduction; parent averaged across four quadrants. Projected page counts split among adjacent LOD buckets; dot product with import profile predicts page utility. Signed values retained (quantization/interpolation can cause negative gain). Conventional demand = count × missing requested mip deficit. Same capacity/ancestry/DP. For one pixel with parent p, child c, losses e2,e1,e0:
```
x_c <= x_p; E(x)=e2 - x_p*(e2-e1) - x_c*(e1-e0)
```
Summing center-based isotropic queries yields additive objective. 288 direct policy-frame resurveys match aggregate score <=2.4e-13 floating discrepancy. Four-tap elongated footprint separately evaluated because filtering material across pages then shading is nonlinear, not exact additive.

Every 5-page subtree has 17 admissible masks. DP groups with resident count b, upload count u, previous states and held locks: maximize summed measured score minus specified transfer/eviction penalty for legal masks under capacity and uploads. Exact one-update estimated objective, not optimal future sequence. Static conventional greedy and exact-demand, static estimated-quality and actual optical oracle (unlimited transfers/zero latency) are stronger controls. Static full-image native oracle exhaustively tests 3^8 whole-mip combinations under same physical payload envelope; full parent mip131,072 B, fine524,288 B. Native whole-mip dynamic staging not modeled: optimistic zero-latency baseline. At 48 slots static gains from content weighting only ~2.6% typical and shrink at abundant memory.

300 brute checks of random signed 2-group values, locks, caps and uploads. Standalone compiled C++ discards dominated same-(b,u) choices and inactive nonpositive empty groups; 384 actual plans objective equality <=4.44e-16 and exact feasibility; cloud median .146ms, p95 .504ms on160 pages. 8k page exact planner 88–324ms, not live-frame approach. Scalable independent group dual:
```
upper = lambda*B + nu*U + sum_g max_m [reward_g(m)-lambda*b_g(m)-nu*u_g(m)]
lambda,nu >= 0
```
For each nonnegative price pair, this is an upper bound on feasible one-update objective (real arithmetic; FP receipts not intervals). Coordinate price search, feasible prior fallback and one-group improvement. 384 actual plans median0% suboptimal, p95 .217%, worst1.24%; upper-bound gap p95 .519%, worst2.963%; 8k stress medians5.85–12.0ms async only. Keep prior valid allocation or exact small-region solver if gap too large. This certificate applies to estimated current objective, not future evidence or perceptual fidelity.

## Temporal and memory account

30Hz decision ticks, not actual GPU fps. Cold tail only, feedback 1 tick delayed, plan based t-1; two ticks transfer latency and old pages stay until atomic swap. No overlapping update. Maximum6 BC pages/transaction, old+pending explicitly reserved. Hold/forecast variant keeps resident pages age<6 ticks, EMA .5, limited .35 previous-score extrapolation, transfer penalty median-positive score*.10 (+.35x for evictions). Both conventional and quality same policy and limits. Cut/oscillation may forecast badly. Completed uploads counted; end-trace incomplete pending not counted and must be charged as abandoned requests if production. No native IO latency measured.

Logical payload totals, not device allocation:
* pinned tails eight x43,744=349,952B; full eight unpaged chains5,592,832B; full virtual fine+parent5,918,720 plus tails=6,268,672B.
* 24/48/80 slots x36,992=887,808/1,775,616/2,959,360B, respectively.
* six new-page staging slots221,952B, each transfer plus same bytes local GPU copy on completion. Maximum logical 3.33MB/s at two-tick cadence assuming all slots.
* double 160x4-byte page table rounded to256-byte boundaries=1536B, eight 64-byte material descriptors512B, two count feedback buffers160x9x4=11,520B. CPU import table5760B + age/state and planner; exact C++ small48-slot trace10,976B and two double DP arrays5488B. Actual feedback reduction not implemented.
* total logical GPU texture+staging+table+descriptor+double feedback: 1,473,280 /2,361,088 /3,544,832 B. Excludes unrelated textures/geometry/RTs, actual feedback raster, device allocation/heap granularity. Conservative D3D-style 256-byte block-row upload pitch yields60,928B/page (2 BC1 planes 34x512 each, BC5 34x768), 365,568B six-page host/transfer buffers plus offset alignment; charge real API requirements separately. Vulkan driver format, memory requirements/sparse-block sizes must be queried; logical virtual page not necessarily one hardware sparse page. No actual VRAM claim.
* format pools independent, spare capacity cannot morph formats automatically. Native ASTC support queried per hardware.

## Main results

Equal-memory and upload/latency policy, measured quality vs conventional screen demand (same exact DP), combined RMS reduction:
| slots | walk | inspect | cut | oscillate |
|---:|---:|---:|---:|---:|
|24|18.79%|13.31%|14.71%|16.47%|
|48|7.80%|7.58%|9.04%|11.78%|
|80|4.36%|5.64%|2.58%|6.81%|

24-slot uploads conventional→quality: 129→126,90→104,62→60,132→145; 48-slot 208→186,179→170,101→102,260→235; 80-slot 213→217,230→222,109→108,278→273. Not always fewer transfers. P95 frame RMS mostly improves, cut80 tied. Unheld variants also improve 2.6–16.4%. Predicted vs exact optical marginal correlation .994–.998, not perfect ranking. Under abundant memory gains become negligible. Native whole-mip static oracle competitive, sometimes better than conventional tiles; see validation.json. Cold-start dynamic quality lower than optimistic static oracle/full chains. This benefit relates to visible error under *genuine texture-memory pressure*, not automatic extra FPS or quality vs full resident assets.

Four-tap independent elongated footprint, longest UV derivative and minor/major/4 selected LOD, correct page addressing for every tap across boundaries. 72 selected camera views x4 policies. 48-slot hold combined RMS conventional→quality walk .006521→.005641, inspect .006362→.005852, cut .006489→.005879, oscillate .007743→.006900 (8.0–13.5%). All four independent unseen-light hold comparisons improve combined RMS, roughness can worsen on cut. Standard 4-tap approximation not actual hardware anisotropy, no temporal alias proof; authored high-frequency and masked surfaces need separate guards.

### Transition refinement

Initial subset of 18 cut path views showed pop .000618→.001537, a 2.5x adverse spike subset; **not whole-trace generalization**. Exhaustive all affected transitions+next ticks, unchanged frames zero and common visible denominator, cut combined same-view pop .001119 demand / .001097 quality. Upgrade-only half-weight first completion tick, next full: old ancestor guaranteed retained; no extra old fine-slot storage. Downgrade cannot blend an evicted higher level. Cut pop .000828/.000805 (~26% lower), extra lookup on ~2.5% of all valid visible pixels, reference RMS ~0.9% worse on affected transition ticks. Oscillation fade also reduces affected-tick pop .002155→.001864 conventional, .001863→.001574 quality, extra lookup on3.5%/4.4% of affected visible points. Material interpolation before shading, not inventing details. Pop compares same view under changed residency incl fade, not camera temporal motion. Optional only; shader extra sampling and latency require hardware evaluation.

## Automatic per-material codec, conditional ASTC platform

Arm astcenc5.7.1 actual native ASTC6/8 medium preset two planes (sRGB color+AO and UNORM XY+rough+metal). Strong actual BC comparator three planes. 16 trials eight crops ×2 formats. 8192 random UV/LOD train and independent hold samples, four/eight angles. Choose family on crop0 train only: shade RMS<=1.05xBC, combined<=1.02x, roughness<=1.1x, normal angle p99<=2°, shade p99<=1.1x, no alpha class change. Confirm crop1 heldout. Wood only chooses ASTC6 and passes; leather/denim/rock BC. Wood ASTC6 p99 normal1.82–1.92° vs BC .91–.94° (~2x accurate error but absolute threshold), shade and roughness improve. A stricter relative-normal gate refuses even wood. ASTC8 rejected. Native ASTC6 page16,928B=two 23x23 blocks, physical atlas pitch138 (not136), tails21,024B vs BC43,744; **actual supporting GPU only**, no assertion current desktop AMD/NVIDIA ASTC. Separate pools fixed a priori 24 ASTC6 slots wood, 37 BC other, uploads2/5 respectively: 1,774,976 resident <=48 BC1,775,616; staging218,816<=221,952; tails304,512<=349,952; no capacity sharing, actual descriptor alignment TBD. Two exact independent planners, same hold/forecast/latency. Heldout three paths mixed quality vs BC quality combined RMS inspect .005558→.005484 (-1.3%), cut .004642→.004341 (-6.5%), oscillation .006147→.006041 (-1.7%), payload upload 6,288,640→6,218,400 (-1.1%), 3,773,184→3,249,632 (-13.9%), 8,693,120→6,731,904 (-22.6%). **Normal RMS regresses inspect and oscillation; not universal better.** Per-material author-selected tolerance and native device feature gating; BC-only default. Earlier residual/microtile codecs cannot be silently substituted without actual page-shape/block/gutter/held-out evidence.

## Native shader-shaped overhead and recommendation

Standalone GLSL BC texture-array helper with page table, exact declared 4x4/2x2/tail mapping, repeat UV derivative and explicit LOD. Native full chains:3 sampler calls, virtual1–2 page lookups and3 single-mip or6 trilinear samples; four-tap max24 vs explicit native12. Real native hardware anisotropy may be one sampler call with internal taps, extra software branch/address/feedback cost unknown. Eight shaderc compile variants opt0/2 native/virtual isotropic/four-tap. Optimized module1568B native vs6016B virtual (21 static sample instructions across branches); 2648B native4tap vs10900B virtual4tap (42 static sample instructions). Dynamic max as above; static count no timing. No driver readback.

Recommendation: first profile actual native complete-mip residency and whether memory pressure truly limits quality. Opt-in BC virtual pool with budget and native fallback only when justified; exact small working set or bounded async dual for large project. Real dense scenes, camera cuts, moving textures, hardware BC/BC7/ASTC support and native quality baseline, actual physical allocations/feedback/render times, normal/alpha/anisotropic and motion controls mandatory. No assumption saving texture bytes increases FPS; page-indirection/sample cost may outweigh benefit. Keep authored source intact, no hallucinated missing pixels, always pin tail, atomic all-channel residency.

## Reproduction and archive status

Python3.12 NumPy2.3.5 Pillow13.0.0, g++14.2 C++17, libshaderc.so.1, Arm ASTC5.7.1 official Linux binary pinned hash manifest; obtain verified official binary and put bin/astcenc-sse2, no executable download in fetch_public.py. Run:
```sh
python fetch_public.py
OPENBLAS_NUM_THREADS=1 python residency.py
OPENBLAS_NUM_THREADS=1 python schedule.py
g++ -std=c++17 -O3 -shared -fPIC planner.cpp -o planner.so
OPENBLAS_NUM_THREADS=1 python planner_test.py
g++ -std=c++17 -O3 -shared -fPIC dual.cpp -o dual.so
OPENBLAS_NUM_THREADS=1 python dual_test.py
OPENBLAS_NUM_THREADS=1 python codec.py
OPENBLAS_NUM_THREADS=1 python mixed.py
OPENBLAS_NUM_THREADS=1 python validate.py
OPENBLAS_NUM_THREADS=1 python unseen_light.py
OPENBLAS_NUM_THREADS=1 python fade.py
OPENBLAS_NUM_THREADS=1 python preview.py
python compile.py
```
**Archive recovery caveat:** all listed experiments and compiles ran successfully on CPU/cloud, with observed receipts summarized above and in observed-summary.json. Immediately afterward the cloud transport disconnected and reattachment returned a new empty scratch workspace. The original raw NPZ/JSON, source scripts and preview image could not be recovered; they are NOT included here. Prior pinned material reference script, public source hash manifest and fetch helper are included for future reproduction. The commands above describe the exact original workflow, but are not executable from this archive alone until scripts are reconstructed and independently rerun. No post-recovery rerun was performed, and the full reproducibility gate remains HOLD. Timing cloud workload only; no game frame performance.
