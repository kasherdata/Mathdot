# Conditional medial clearance and endpoint-constrained joint deformation
Research-only independent synthetic neutral gridded sleeve geometry. No actual human model, anatomical diagnosis, autorigger modification, engine change or native GPU test. Goal: improve appearance of a **declared tubular one-axis hinge region** when an internal pivot is deliberately near surface, not infer actual anatomy from a skin mesh.

## Reproduction
```
python medial.py
python deform.py
python qa.py
python combined.py
blender -b -t 4 --python-exit-code 1 --python render.py -- /tmp/joints
python compare.py /tmp/joints
```
Numpy/scipy required for diagnostic math; Blender 4.3.2 Cycles CPU, actual 384-square 64-spp stills. All models have identical rest mesh/UV topology, neutral gridded blue sleeve material, camera/light and recomputed smooth normals. Sheets `presentation.svg` 10 panels and `offset.svg` 8 panels. Elbow-like and broad shoulder-like tube shapes are synthetic tapered convex cross-sections, **not biological elbow or shoulder joints**. No skin/hair art asset. Both rigid end transforms match the authored reference except in deliberately offset controls.

## Cross-section center is a geometric diagnostic, not anatomy
Given an explicit ordered convex plane cross-section with supporting unit normals n_i and offsets b_i, compute maximal inscribed circle by LP max r subject to n_i·c+r≤b_i. For near-optimal clearance r−ε (ε=max(.1mm,1%r)), inspect width of admissible center locus and centroid agreement. Reject appreciably nonconvex hull/area mismatch (ratio<.992), broad near-optimal locus or disagreement; compare ordinary bounding-box center, polygon area centroid, nonuniform vertex mean and declared near-surface wrong center. This is standard convex clearance math, no claim novel anatomical inference. The accepted-center box midpoint is used only if remains in near-optimal feasible region; otherwise LP center. Section axis and associations are provided; do not attempt to find shoulder joint from mesh alone. A learned or artist-authored skeleton remains essential where core isn't symmetric.

400 synthetic independent sections:
- Ellipses: 80/80 geometric acceptance, median error .020mm medial vs .011mm box/.015mm area; ordinary simple methods win. Surface-near wrong center 23.58mm, nonuniform vertex mean10.65mm; all geometry centers repair the deliberately wrong placement.
- One-sided bulged shapes: 80 convex valid, 69 accepted; all-section median errors 1.966mm medial vs 2.373mm area and 2.672mm box, while deliberate near-surface21.883mm. Accepted median clearance33.295mm medial vs17.733mm deliberate near-surface.
- Nonconvex three-lobed: all80 refused by hull-area test; symmetric area centroid remains strong. Flattened convex: 43/80 admitted; ordinary box center as accurate or better.
- **Ambiguous same-surface with intentionally noncentral authored inner core**: all80 geometric gates admit incorrectly if treated as anatomy; median center error ~10mm, P95 16.56mm. Exact repeated identical ellipse with declared alternate centers 0 and (12,−4)mm forces 12.65mm error for one. No static surface-only algorithm can distinguish these two internal targets. Thus clearance is not bone placement truth, use only declared author-assumptions or flag for review; do not automatically move bones based on this gate alone.

Combined actual authored sleeve sections: estimate planar center from median of acceptable cross-sections, with explicit known limb axis. Symmetric cases area, box and medial all recover declared exact zero offset. One-sided bulged elbow/shoulder, median area offsets 2.109/3.008mm; bbox2.866/4.115; medial .393/.597mm. With endpoint correction below, wrong near-surface pivot offset30.326/48.404mm produces joint-region RMS27.72/38.15mm, area2.18/2.56mm, medial1.07/.97mm, known true core1.06/.91mm. This held-out synthetic known-core family is useful for an authoring diagnostic, but alternative actual bone positions remain unidentifiable.

## Independent analytic deformation
Rest coordinates (s,y,z) in known sweep/hinge frame. Authored reference: smoothly bent unit-speed planar axis C(s)=∫(cosθ,sinθ) ds, θ(s) transitions with declared smooth bend profile across [-w,w]. Reference transforms outside support rigidly. The endpoints define distal rigid transform independently for competing methods. Reference is mathematical target, not measured physical deformation or proof it looks best on a human. The chosen continuous local volume-preserving transverse mapping follows Jacobian identity below.

Strong baseline LBS and signed-normalized dual quaternion blending (two proper rigid transforms, sign-consistent scalar-first real/dual quaternions, standard smooth weights) have no hidden shape-dependent fit. DQS is already optional in Mathdot; this code is independent numerical reference, not a native implementation. Mean-volume correction reorients DQ ring normal to its actual center-axis tangent and scales cross-section by 1/sqrt(λ), where λ=|C'(s)|. It conserves aggregate volume well but does **not** match authored target well, especially bends.

Candidate endpoint-based sweep is independent of interior reference: construct cubic Hermite or C² quintic curve from only two end positions and tangent vectors (magnitude 2w in normalized interval), quintic adds zero endpoint acceleration. Coefficients satisfy six linear endpoint constraints; no per-pose fitting to interior vertices. At each authored cross-section, compute λ=|C'|, tangent/normal, signed curvature κ=(C'_x C''_y−C'_y C''_x)/λ³. For area-average correction use transverse scaling 1/sqrt(λ). For stronger local volume correction with z unchanged:
```
F(s,y,z)= C(s)+n(s)q(s,y)+b z
det J = λ(s) (1−κ(s)q) ∂q/∂y
q − κ q²/2 = y/λ
q = 2y/[λ(1+sqrt(1−2κy/λ))]
```
The local determinant identity equals 1 where discriminant positive and branch remains orientation-preserving; q expression avoids cancellation in straight limit. This is not global injectivity or self-contact guarantee. Candidate refuses any sampled discriminant<.10 or λ outside[.35,2.5], DQ centerline local correction stricter .18. These sample checks are not universal continuous guarantees; for nonplanar/twisted branches, unknown per-section ordering, multi-bone overlap, clothing collision or severe bend/contact, refuse and use native DQS / artist corrective shapes or contact-aware method. The reference itself refuses if its discriminant ≤0. A high-quality model has known skeleton articulation and explicit author section-provenance, not merely a static skin surface.

## Calculated model results
121×64 surface sections, closed triangle surface volume vs same rest; edge length quantiles/stretch, center-outward normal proxy and RMS matching reference positions. Note model error is vertex correspondence, not perceptual score. On declared cubic angle-profile reference:
| case | LBS / ordinary DQS joint-region RMS mm | DQS mean-volume correction | quintic+local correction | mesh volume error DQS → candidate |
|---|---:|---:|---:|---:|
| elbow90° | see results.txt /20.820 |21.816|1.020|+9.328% →−.0030%|
| elbow105° | see results.txt /24.764 |25.889|1.652|+12.885% →−.0031%|
| shoulder75° | see results.txt /26.669 |28.071|.899|+9.594% →+.00054%|
| shoulder90° | see results.txt /32.628 |34.273|1.569|+14.004% →+.00190%|

Independent alternative reference curvature profiles (cosine, quintic, skew) with new end transforms: 20 valid reference cases, 18 local quintic accepted (2 skew severe refused), max4.2622mm accepted RMS, avg1.5121, best of all compared methods13/18. Simple quintic mean-area correction wins five quintic curvature cases and remains a strong fallback under severe skew. Across all profiles, 28 valid,26 accepted, local correction wins21/26. Four additional reference cases invalid due too-tight curvature and two other initial severe cases invalid. The model target and candidate both favor smooth bending by explicit author declaration, so these are useful bounded synthetic controls, not validation on characters. Ordinary pose-preserving alternatives may better fit a deliberately sharp/kinked joint. 
- Example cosine elbow90 DQS20.367mm, cubic Hermite7.444, quintic1.511; cosine shoulder75 DQS26.122, cubic9.007, quintic1.529. 
- DQ-only mean volume correction reduces calculated volume errors close to zero but worsens shape RMS: determinant/volume alone is not a quality metric.
- Strict nonadjacent triangle interior piercing, actual triangle meshes N81×48 at elbow90 and shoulder75 including near-surface offset. Explicit true/false triangle controls pass. 18 tested meshes, thousands of broadphase candidate pairs per shape, **zero strict crossings for every method**, so no demonstrated intersection advantage. Coincident/tangent/coplanar contacts and boundary-only crossings are not covered, do not interpret as watertight collision cert. Signed normal center-out proxy not actual full inversion test.
- Actual CPU stills: rightmost authored reference and previous quintic correction closely match visually under identical camera and cloth grid. DQS area scaling doesn't produce the smoother authored centerline. Offset sheet shows near-surface pivot distorts silhouette/terminal positioning of both methods; actual pictured centered core is authored known center, not claimed to be automatically inferred. Combined script separately checks estimated centers.
- Actual render logs ~1.27–2.19s per 384-square panel on cloud CPU, no realtime/native or speed claim.

## Practical next step / no default change
Good offline rig QA for explicit authored limb-axis and convex sectional topology: identify suspicious surface-adjacent bones by clearance, compare ordinary area/box center and robust medial locus, present suggested adjustment for artist/agent review. Do not silently auto-center arbitrary character joints. For special tubular articulated geometry (sleeves/modeled mannequin arms, creature appendage with known single planar hinge), author section metadata, cache endpoint-conditioned center/tangent/curvature per ring, apply mean-area or local guarded correction in optional high quality tier; compare native DQS, corrective blend shapes, artist target and real game animation over full range. Frame cost, 3D twisting/shoulder multi-axis, real skinned topology, bone weights, cloth folds and self-contact are completely untested. A narrow specialist might avoid shape collapse, not a generic body deformation or anatomically correct autorigger. Native default unchanged.

## Primary sources
- Baran and Popović, [Automatic Rigging and Animation of 3D Characters](https://people.csail.mit.edu/jovan/assets/papers/baran-2007-ara.pdf), SIGGRAPH 2007: medial geometry + generic skeleton constraints and learned embedding, much stronger general rigging problem than our section diagnostic.
- Kavan et al., [Skinning with Dual Quaternions](https://users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.html), 2007, strong baseline.
- Le and Hodgins, [Real-time Skeletal Skinning with Optimized Centers of Rotation](https://la.disneyresearch.com/publication/skinning-with-optimized-cors/), 2016; actual corrective skinning approach, not reproduced here.
- Vaillant et al., [Implicit Skinning: Real-Time Skin Deformation with Contact Modeling](https://researchportal.bath.ac.uk/en/publications/implicit-skinning-real-time-skin-deformation-with-contact-modelin/), 2013, handles contact/bulges beyond this sweep model; general comparison would require implementation and real authored inputs.

Fresh Mathdot main, ledger184867db, failures c7d37281, Cloud board8e893943 and SWARM_BOARD166528b0 read prior to new work. Independent research branch; no engine/shared/Cloud claims touched, no user PC, no copyrighted source.
