# Fifth work order Job 4.2 — unchanged spell harbor baseline fixture

**No effect or engine implementation changed.** No shader enhancement, new particle
system, smoke, shadow setting, gas or spell-bounce work. No image generated here.
Current branch `review/dots-build-spells` at
`9f3ecf151a93ccf5df2e9d19d9c0efbe826604a5` (tree
`2d21b5e0dbb5eda29d7647d6c0c9afc0553db3dd`).

Four existing presets only:

| future work-order effect | existing preset | ID |
|---|---|---:|
| fire orb | Arcane orb (blue; there is **no fire orb** in current prototype) | 3 |
| ice | Ice bloom | 8 |
| holy light | Holy light | 10 |
| shock wave | Shockwave | 0 |

The exact old gallery uses quality 2, 3.0 light energy, 3.8 radius, shadow
cast opt-in (off by default), .35/.20/.16/.75 second durations and seed kind+17.
The fixture preserves these, mesh/shader/material source and manual timing.
Original blue orb is documented as the fire-slot comparison, not mislabelled as
an existing fire effect. Actual visible improvements come only after review.

## Stage from two pinned original sources

On the spells branch, preserve all existing module files. Add these three new
source files under `modules/mathdot_spells/demo/harbor_baseline/`, optionally this
note and local parser/refusal logs. For a native hosted run stage the exact
ordinary harbor project from the already-approved licensed fixture commit
`4d58af5774a239c756c0e2ca284e6532b8c1e5fd`, not the later detail/phase experiment.

Example ephemeral staging (no production edits):

```sh
HARBOR=4d58af5774a239c756c0e2ca284e6532b8c1e5fd
git fetch --no-tags --depth=1 origin "$HARBOR"
test "$(git rev-parse FETCH_HEAD)" = "$HARBOR"
stage="$(mktemp -d)"
git archive FETCH_HEAD modules/mathdot_dots_showcase/demo \
  modules/mathdot_masonry/demo/addons/mathdot_masonry/masonry_architecture.gd \
  modules/mathdot_masonry/demo/addons/mathdot_masonry/masonry_baker.gd |
  tar -x -C "$stage"
D="$stage/modules/mathdot_dots_showcase/demo"
mkdir -p "$D/addons/mathdot_masonry" "$D/spell_baseline"
cp "$stage/modules/mathdot_masonry/demo/addons/mathdot_masonry/"{masonry_architecture,masonry_baker}.gd "$D/addons/mathdot_masonry/"
S=modules/mathdot_spells/demo
cp "$S/"{spell_fx.gd,timing_reference.gd,mesh_builder.gd,geometry.gdshader,shock.gdshader,shield.gdshader} "$D/spell_baseline/"
cp "$S/harbor_baseline/"{spell_harbor_baseline.gd,spell_harbor_baseline.tscn} "$D/"
# Materialize the pinned public CC0/MIT assets with the already approved
# original script and Blender 4.3.2. Do not bundle/download arbitrary inputs.
python "$D/fetch_public_assets.py"
```

Exact dependency receipts (Git blob hashes):

| original file | hash |
|---|---|
| showcase.gd | 9511bd6c4118f280c003a2968bb6e4c30f1d92f9 |
| showcase.tscn | 1385f01ec12fb4a682f0dd8ad1629e0e2e58b591 |
| project.godot | 1109ce698376e4c7bd3f10d0f4584f04258860e3 |
| polyhaven_assets.json | b2ad418fca00d197f0437fa45064863593034505 |
| masonry_architecture.gd | 3d43255ba61b65a7a6cfacdc4e2a66b79abc1289 |
| masonry_baker.gd | 1e9c6ed5d48abfdbf4bdd6d091a504d59d492cf3 |
| fetch_public_assets.py | edc66edb7356754ca4e8e43ab27158202baced21 |
| fetch_rocketbox.py | c33af3c6ad38224c3094f41965479c4311676721 |
| convert_avatar.py | 569c300d97dfe1042cfe05326b8d08dec55e6463 |
| spell_fx.gd | 2cfc38646fac3ebde079dfb8b11ac358c9fe3fb7 |
| timing_reference.gd | 7770caceff16c9bc1d93f60f03ff0da68aceb092 |
| mesh_builder.gd | 4c625c2715edc6d00e9cd443f35753565f5d7842 |
| geometry.gdshader | 28fe5bb7288d16e83fb28dd1bcb903fbb1c64b83 |
| shock.gdshader | 80feaacebdef33fb9bed1c383bd54c141d123f55 |
| shield.gdshader | 66dbb21c33d431b729ad35ae1d49aeb0a4a7ec08 |

The original `fetch_public_assets.py` validates exact source size and SHA/MD5
hashes, CC0 manifest, separate pinned MIT Rocketbox rig; original total is
under 150MB. All four effects appear one at a time next to the licensed skinned
avatar already in the scene. Same ordinary harbor; no masonry detail toggle.
Original spell gallery default glow is enabled uniformly across ordinary,
light-only and spell captures and explicitly recorded in the manifest.
Unchanged captured scene includes cobble and human, no dummy panels.

## Hosted native acceptance

Run existing native spell tests before capture (without `--reference`):
```sh
"$DOTS_ENGINE" --headless --path modules/mathdot_spells/demo -s res://test_spells.gd
"$DOTS_ENGINE" --headless --path "$D" res://spell_harbor_baseline.tscn -- --spell-check
export DOTS_ARTIFACT_DIR="$PWD/artifacts/spell-baseline" # new empty absolute path
xvfb-run -a -s "-screen 0 960x540x24 -nolisten tcp" timeout 1800 "$DOTS_ENGINE" \
  --path "$D" res://spell_harbor_baseline.tscn \
  --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy \
  --resolution 960x540 -- --spell-capture
python "$S/harbor_baseline/audit_spell_baseline.py" "$DOTS_ARTIFACT_DIR" \
  --engine-sha "$GITHUB_SHA" --output artifacts/spell-baseline-audit.json
```

Use originally scoped workflow permissions/checkout and pinned software Vulkan
ICD from preceding native tests. The fixture refuses a missing native
`MathdotSpellFX3D`, stock reference, wrong actual renderer/driver/display, missing
assets, wrong viewport size, overlapping modes, stale output, or broken
native phase/stop. Existing ordinary reference timing script is merely a
preloaded dependency, never instantiated here. Manual time is held constant
during five actual `frame_post_draw` waits for each picture.

Expected **56 actual 960x540 native PNGs** plus one manifest:

- 4 no-spell controls (same 14m/3.2m views × low sun/night).
- 48 unchanged spell captures (4 presets × 2 views × 2 lighting modes ×
  three temporal samples gather .20, release .46, hit .63).
- 4 close/night hit light-only controls with identical native OmniLight3D
  state to the full hit frame, effect mesh and screen-reading shell hidden.
  These help isolate visible direct lighting of the scene/human.

The independent Python artifact audit checks exact filenames, SHA256 and
dimensions, native class, pinned engine SHA, phase/mesh/light metadata,
matching camera/background states, and exact full-hit vs light-only metadata
except geometry visibility. RGB image changes are descriptive, **not**
a visual acceptance or measured speed. ROI masks/actual scenes must be
viewed at native dimensions. These three temporal samples are not a
continuous film; motion/flicker/animated acceptance remains later.

## Local evidence only

Stock Godot 4.8 `--headless --path . --script res://spell_harbor_baseline.gd --check-only`
exits 0, no errors, original six spell dependency and original map/addon
Git blob identities verified. Stock actual `--spell-check` exits 2 and
explicitly refuses missing native class. This is **not** a linked or native
visual execution. The artifact audit's CLI help was verified, actual
images and audit results pending. No repository ref update, CI or PC use.

