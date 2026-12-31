# Cutscene depth of field — ordinary-first gate, HOLD new renderer work

**Actual scene images via Rig lane's Blender Cycles offline CPU renderer; Godot 4.8 baseline is exact source-shaped CPU simulation, not an actual native Forward+ frame.** This is an original neutral mannequin/shoulders with geometric fine hair and real background windows/lanterns, not user's private character, not photoreal final art. Full 640×480 images, head approximately 195 pixels, no zoom crop. Real scene camera/lens and actual independent finite-aperture samples, not fabricated blurred pixels. Actual hardware/Godot visual test unavailable on this cloud (no display/Vulkan device); no owner PC, no installation/workaround, no source changes. User's ordinary-first rule respected. Main bf6c9467, ledger184867db, failures c7d37281, SWARM166528b0, Cloud a9c6384f/0e8d24c9 read; final board refresh f33bb4f0/c94de157 unchanged DoF ownership; CLEAN-EDGES TAA source claimed, final-picture excludes DOF and unrelated. Previous actual layered aperture c33edfb31d and native fixture851bfa2335 retained. No new shader or engine feature.

## Actual 1:1 visual comparison

![Four unscaled complete 640x480 frames](images/strong-full-frame-1to1-comparison.jpg)

Individual unzoomed images (open at 640×480): [Pinhole](images/strong-pinhole.jpg), [ordinary lens-radius matched high circle](images/strong-physical-matched-high-circle.jpg), [ordinary Practical far-only high circle, positive transition](images/strong-practical-far-hold-high-circle.jpg), [ordinary Practical far-only high circle, negative physical transition](images/strong-practical-far-physical-hold-high-circle.jpg), [actual known background layer + native-shaped high circle + preserved subject](images/strong-known-bg-high-circle-plus-preserved-subject.jpg), [actual isolated finite-aperture background + preserved sharp subject](images/strong-actual-aperture-bg-plus-preserved-subject.jpg), [true complete finite-aperture reference](images/strong-reference.jpg).

Visual judgment: lens-matched all-depth ordinary high circle softens outer hair and shoulders slightly. The existing **Practical far-only physical transition high circle with a subject-safe start** keeps face and fine hair convincingly sharp, backgrounds blurred and visually very similar to expensive true independent-background compositor at 1:1. Known layer has small improvements at particular near-background edges and lantern spread; no compelling repeated full-frame quality gain beyond ordinary far-only. The actual reference retains slight subject blur and sampled hair noise. Do not interpret noisy hair sharpness as recovered detail.

## Stronger native comparison and actual physical reference

Actual Cycles pinhole RGB/depth, separate subject premult RGBA/hidden background and true full aperture f/2 and f/1.25 (same authored perspective focal55mm, sensor vertical32mm, actual FOV32.4404°, focus1.485758m, 64 spp, seed183). Positive axial Z independently validated against known wall: 65,774 perimeter matches <5mm vs zero for Euclidean distance. Actual input NPZ SHA256 336cc0ef548f8cee2a32be901fd5c3e4cb5524184d8f0b4f3561b8e1db2e3ec6; actual strong isolated background aperture NPY SHA256 790a84204e7d10d4f9306f90307d2ed13837d6696dccf72518ea2db2668e8b81. Rig [actual portrait scene and exact receipts](https://github.com/kasherdata/Mathdot/tree/e74aa89a7464fd3b6008120d1b507bd7a9cb6d2f/mathdot/research/portrait-hair-dof-reference) (71c0c131 source-first). Actual Cycles noise floor unmeasured independently; 64spp hair noise visible, no claim that all numeric color error is screen DoF error. No motion/focus-rack animation reference in this gate; different apertures only. Actual user's game asset/camera not tested.

Godot pinned actual `bokeh_dof.glsl` blob48c1b0a3, `bokeh_dof.cpp` b7b78701, `bokeh_dof_inc.glsl`4a2b0edc, `camera_attributes.cpp` c94df313, `camera_attributes_storage.h` e8afd981, ProjectSettings XML2b3a1ab1. Source mode default low quality1, hex shape1, jitter=false. Actual full-res HIGH hex/box use steps24 (49 taps/dir, hex two diagonals min RGB); circular HIGH always half size, spiral scale .5, actual alpha ordering, weighted running mean and full-resolution composite. Practical amount ×64 radius. Both physical transitions negative force max32 cap regardless local blur. CPU fully reproduces half quantized base/pass outputs and exact clamp bilinear normalized coordinates; does not reproduce device shader arithmetic/compiler or actual native depth/AA. In circular CPU model mathematically zero-weight tail skipped only after maximum |CoC|+.5; source total loop counts retained, finite rounding may differ. Prior archived source circular witness cross-check tone RMS2.34e−5/2.39e−5 (output half quantization difference), uniform no-op exact.

Godot Physical overrides vertical FOV from fixed sensor height24mm, with arbitrary host scale/5×64, so literal Blender focal55mm would misframe. Calibrated native Physical camera focal41.25mm and aperture f/1.5 (moderate) / f/.9375 (strong) match projection and lens radius (supported aperture range0.5–64), but host CoC coefficient10.05186/16.08298 exceeds actual target7.63499/12.21598. Additional strong existing Practical both negative transitions amount target coefficient/64 compares actual intended physical blur at same projection. Far-only positive transition, and far-only negative physical transition calibrated to actual background median, protect subject. No reference-color tuning. Source actual subject 99th-percentile visible depth1.625722m, background median3.5855775m; actual finite aperture subject |CoC| p95 .4903 / .7845 px, full max4.5861 /7.3377px. This explains why holding most subject sharp is effective.

## CPU results (finite reference, actual data)

Whole-frame tone RMS lower is better; strong ordinary modes vs actual scene/layers:
| source path | f/2 | f/1.25 |
|---|---:|---:|
| Pinhole | .02663 | .03665 |
| ordinary Physical matched FOV/lens high circle | .01384 | .01522 |
| ordinary matched-CoC high full hex | .02218 | .02649 |
| ordinary matched-CoC high circle | **.01021** | .01089 |
| ordinary Practical far hold high circle, positive transition | .01114 | .01295 |
| ordinary Practical far physical hold high circle | .01058 | .01154 |
| known bg high circle + preserved sharp subject | .01064 | .01141 |
| actual isolated aperture bg + preserved sharp subject | not rendered | .01003 |

At strong actual aperture, manually annotated face ROI gradient energy relative actual pinhole: matched all-depth high circle 95.26%; practical far-only physical high circle99.71%; true reference ~99.41% (reference noise and physical blur); true bg+preserved100% by construction. Hair edge ROI tone RMS matched all-depth .05074, far-only physical .05608, actual true bg+preserved .05585. Near-background edge RMS .01074, .01150, .00335 respectively. Independent subject/background pinhole mismatch .00471 overall and .01167 face; preserved actual opaque face source reduces .00310 overall/0 face, hair edge source mismatch still .01576. Separate background GI/noise and independently averaged occlusion distributions not exact. Candidate cannot infer hidden surfaces, and sharp-subject assumption is approximate when actual subject moves off focus or foreground curls defocus. Tao independent [exact limited real hidden-source band proof](https://github.com/kasherdata/Mathdot/tree/a03c339b641ae1a69d159f1afdd5a1e1fe7f8e0d/mathdot/research/sharp-subject-dof-real-edge-band); no native captured-mask integration proposed.

**Decision HOLD.** True aperture background layer has modest better full metric in strong pose and clearer isolated near-background error, but costs an actual additional scene/render and does not show clear visible improvement of hair/face beyond existing ordinary protected-focus configuration. Known actual linear layer compositing need not produce correct joint aperture visibility. Ordinary high circle meets intended visual use in this actual synthetic portrait. Native PC acceptance still mandatory on real cutscene head/hair, foreground shoulder, focus rack, actual camera motion and actual hardware. No remaining shader/renderer work justified.

## Practical cutscene camera settings (existing Godot only)

Example exact authored portrait only, not universal camera distances:
- Preserve actual Camera3D FOV and intended exposure with **CameraAttributesPractical**, enable far blur, near blur disabled when subject/foreground must remain sharp. Choose far_distance behind the furthest relevant face/hair/subject plane (here 1.6257m derived from 99th percentile actually visible subject depth), far_transition=-1, near_transition=1.
- Far blur amount calibrate against actual desired background radius at representative background depth, using existing source formula. Here .127816 (f/2 matched) / .204506 (f/1.25 matched). More generally for positive axial subject-safe begin (z_s), representative far depth (z_b>z_s), and desired radius (r_b) in render pixels: amount = (r_b/[64(1-z_s/z_b)]), valid 0..1. Actual render resolution changes radius calibration. Refuse if z_b<=z_s or amount outside range; use artistic settings and verify visually, not clipping to hide mismatch. Keep near off only if focus intent warrants.
- Set circle and HIGH, jitter off for cutscenes, measure real timing. Existing public calls (not native run here):
```gdscript
var a = CameraAttributesPractical.new()
a.dof_blur_far_enabled = true
a.dof_blur_far_distance = 1.625722 # example only; actual shot subject-safe depth
a.dof_blur_far_transition = -1.0
a.dof_blur_near_enabled = false
a.dof_blur_near_transition = 1.0
a.dof_blur_amount = 0.204506 # example only; calibrated for 640x480 strong lens reference
camera.attributes = a
RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_CIRCLE)
RenderingServer.camera_attributes_set_dof_blur_quality(RenderingServer.DOF_BLUR_QUALITY_HIGH, false)
```
Quality/shape global renderer settings; restore previous general gameplay policy after cutscene if desired. Existing native HIGH circular sample loop count for this authored far-only radius66/170 per half pixel moderate/strong vs 1023 when both physical transitions cap32; this is exact source logical sample count, **not** measured GPU performance. Positive far hold strong51 taps may suffice if even cheaper acceptable. Strong ordinary high hex full-res was visibly/quantitatively poorer blur shape here, but other art scenes may prefer it. Actual no near blur is intended, not a physically general camera model. For rack focus/near foreground blur, ordinary native both-direction physical may be required; this test did not cover actual motion.

## Reproduction

Rig generated the actual portrait pack and true aperture-background control; no raw private assets. Run source of Rig's original scene and pack on authorized Blender CPU computer, then:
```
python portrait_compare.py PATH_TO_OUT --which moderate
python portrait_compare.py PATH_TO_OUT --which strong --images
python supplement.py PATH_TO_OUT
python make_sheet.py PATH_TO_OUT
```
Adapter expects Rig's `inputs.npz` and `pack_metadata.json`; separate actual strong BG control NPY in adjacent `bg_control` directory. Main receipt captures original native/known-layer variants from earlier source (identical calculations); supplemental receipt captures extra existing negative-transition far-only and actual isolated background. Images here selected full-size and hash-verified after export. Actual depth conventions and exact metadata in JSON. No native script parser or actual native render run in this task; ordinary source-shaped comparison only. Existing native GDScript API settings above require PC/native verification, not additional renderer implementation.
