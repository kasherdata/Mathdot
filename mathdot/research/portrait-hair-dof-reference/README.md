# Known-layer portrait/hair depth-of-field reference

**CPU reference only, not Godot native output.** Original neutral clothed mannequin with simple analytically shaped head, eyelids, eye features, and true curve hair cap/1,100 combed strands +190 side flyaways +28 temple strands. Bright distinct known distant wall, windows and lamps. No real person's likeness, private assets, actual game camera or derived game data. Designed for independent source-shaped Godot DoF comparator; not a polished character render. No mesh reduction, engine changes or PC. Source-first isolated branch.

![Actual pinhole and finite-aperture images, each 640×480 at 1:1](reference-sheet.svg)

## Actual validated inputs
- Cycles CPU 4.3.2, 64 spp, seed183 fixed each run, no denoise; 640×480, nominal eye-focus head height ~195px. Lens55mm, sensor vertical32mm, FOV32.4403874°, optical-axis focus 1.4857583m. Circular aperture f/2 and f/1.25; same camera, scene, light, exposure. Actual pinhole, background-only and subject-only transparent coverage, full-scene finite aperture moderately and strongly defocused; one extra background-only aperture f/1.25 control with alpha1. Camera matrix and actual execution timings in receipts.txt.
- Independently audited Cycles Z depth against expected world-axis back wall intersection. 65,774 perimeter centers match **axial** depth within .005m, zero match Euclidean ray-distance criterion. Raw Z is therefore already optical axis depth, first hit (not anti-aliased coverage), meters. The depth test distinguishes the two conventions at this camera and crop; not a general renderer proof.
- Actual isolated subject alpha 0..1 with 5,019 partial coverage samples. RGB source is empirically premultiplied: partial-alpha compositing against full pinhole RMS .03045 linear premul vs .06500 incorrectly treating as straight, though hidden/background secondary transport changes and finite sampling remain confounds. Data pack explicitly labels and retains premult subject RGBA and actual background RGB. This is a known background—not guessed or reconstructed. No claim arbitrary Godot hidden source layers exist.
- Actual CPU aperture image proof: windows/lanterns blur, subject remains largely sharp; small hair edge and renderer noise remain. No independent second seed, no focus shift/motion study, no native GPU timing, and no cutscene improvement claim over Godot; independent comparator is separate.
- Source pack 16 MB exact local run shared to comparator lane; source/repro scripts, numerical receipts and SHA256 of raw files archived here. The images in SVG are actual JPEG copies of original 640×480 AgX PNG (no spatial scaling), not lossless HDR inputs; original EXRs and NPZ are reproducible from these scripts. CPU rendering nondeterminism/compiler may alter hash on a different machine. The pack metadata documents axis depth and alpha inference.

## Reproduce
```
blender -b -t 4 --python-exit-code 1 --python scene.py -- /tmp/dof-portrait 64
blender -b -t 1 --python-exit-code 1 --python pack.py -- /tmp/dof-portrait
# optional actual hidden background aperture control
blender -b -t 4 --python-exit-code 1 --python background_control.py -- /tmp/dof-portrait-bg 64
blender -b -t 1 --python-exit-code 1 --python background_pack.py -- /tmp/dof-portrait-bg
```
Pack keys: pinhole linear RGB, depth positive camera-axis, reference_moderate and reference_strong linear RGB, subject premult RGBA, background actual RGB, background_depth and subject_depth. Dimensions 480×640 arrays, top-left origin. Additional optional background_aperture_strong.npy same linear RGB, all alpha1. No arbitrary live engine access, no hidden pixels invented.

Board/ledger pins before work: current main ledger 184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED_RESULTS c7d37281d2a4489cb4f1eae6caff17fdd07e90d5, Cloud 0e8d24c9c6ff70d255605fc498c1c702a5784f50, SWARM 166528b06d233a172ccf77c65566c048a87c9843. No engine/native source or claimed files changed.
