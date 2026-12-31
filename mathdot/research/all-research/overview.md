# All research in one place

Everything that was researched for Mathdot: the work of Dots (ChatGPT), Bosun (OpenAI), Cloud Claude and Claude, from @BRANCHES@ branches of this repository. @STUDIES@ studies have a short entry in plain words; @READING@ more folders are reading lists of math papers. It is written for someone who has never seen Mathdot, first of all for Bosun and the Ripwake engine.

- **Looking for an idea to use?** Read the best leads below, then the topic pages. Each page starts with what fits **any engine**; what only repairs Godot comes last.
- **About to research something?** Search the topic page first, and look at its **Failed** and **Right but tiny** parts. Many questions were studied three or four times.
- **New finding?** Write it in the [research ledger](../RESEARCH_LEDGER.md) (Bosun: [its own ledger](../BOSUN_MATHLAB_LEDGER.md)), then follow "Keep this current".

## How far to trust it

- The entries were written from each study's own summary: its title, opening and main results. Only the engine work by Claude and Cloud Claude, and what was built from it, was looked at more closely. The lines "From its notes" are picked by a script. Open the linked folder before you rely on a number.
- Most studies were **never run on a graphics card**. "28 % fewer reads" then means counted reads in a model, not time. Speed claims are the weakest part of this collection; correctness claims held up well when we repeated some of them.
- Many comparisons use a simple baseline. Where a strong ordinary method was tried as well, it often won.

What the status words mean:

@STATUS@

## Rules that apply here

- **Nothing from Unreal's source code.** Ripwake is written without it. The notes were searched for signs of it before this file was made, and none were found; some cite public talks and documentation, which is fine. Keep it so.
- Nothing from private games: no names, pictures or level data.

## Best leads for any engine

Ordered by how much they show, and how well they are proven.

**Built, many of them compared with a path tracer or real geometry**

1. **Finer bounced light:** {{c/detailed-bounce}}, how it works: {{detailed-bounce}}. Coarse light volumes plus a final gather through screen, voxels and sky.
2. **Shadows for every lamp from one ray budget:** {{c/lamp-shadows}}.
3. **Reflections of things outside the screen:** {{c/traced-reflections}}. Measured settings and their picture errors: {{quality-frame-budget-receipts}}.
4. **An antialiasing filter that knows when its history is wrong:** {{c/clean-edges}}, written so that it can be rebuilt elsewhere: {{clean-edges}}.
5. **Relief with shadows that bend over it:** {{c/relief}} and {{c/applied-research-5}}.
6. **Materials:** {{c/hair}}, {{c/skin}}, {{c/eyes}}, {{c/leaves}}, {{c/metal-fresnel}}, {{cloth-sheen-certified-basis}}.
7. **Nature:** {{c/water}}, {{c/fire}}, {{c/sky-look}}, {{c/stained-glass-daylight}}, {{foliage-elastica-wind-normals}}.
8. **Fences and leaves that don't thin out in the distance:** {{bosun-mathlab/native-filtered-alpha-cutout}}. Known gap: thin wires can still vanish between two mipmaps, {{joint-cutout-mip-coverage}}.
9. **Bounced light in screen space without glow on far walls:** {{c/ssil-distances}}.

**Strong on paper, worth a real test**

- **Newest, from Claude:** {{novel-math-2026-12-31}}, with worn paths, relief on bent surfaces and a sharp shadow box around the main character.
- **Fog and clouds with many bounces:** {{google-layered-fog-transport}}.
- **Foam of far waves from statistics:** {{google-whitecap-jacobian-cdf}}.
- **Two materials in one pixel** (metal next to paint, shiny next to dull): {{joint-material-mip-moments}}, {{same-normal-roughness-mixture}}; seen on a card in {{native-standard-binary-material-witness}}.
- **Glass and gems in true colors at a third of the work:** {{convex-spectral-route-transport}}.
- **Trace only what changed in the light:** {{dynamic-diffuse-residual-cv}}.
- **Blend shapes at a fraction of the memory:** {{google-morph-support-tiles}}.
- **Better packed normals at no cost in size:** {{octahedral-frame-rounding}}.
- **Extra samples only at edges that need them:** {{quality-adaptive-actual-ray-aa}}.

**Asked for most: more frames and many more triangles.** No breakthrough so far. The closest are {{guarded-frame-interpolation}} and {{projective-motion-frame-reconstruction}} for in-between frames, and {{virtual-microgeometry-directional-visibility}}, {{curved-microgeometry-ray-prisms}} and {{arbitrary-meshlet-convex-witness}} for apparent geometry. All are processor models. A search through 248 notes on public proofs found nothing that helps here.

**Checks that any engine can borrow**

- An area light table must be read with the same spacing it was made with: {{c/area-light-angles}}.
- An exposure chain that halves with rounding down ignores part of the picture: {{auto-exposure-coverage-arithmetic}}.
- Judge antialiasing in motion; a smaller average error can flicker more: {{perceptual-motion-acceptance}}.
- Skin weights must still sum to one after rounding: {{skin-weight-simplex-quantization}}.

## Don't repeat these

- Special shaders for small gems, velvet, lacquer and thin minerals at game size. Ordinary materials look nearly the same: {{game-size-gem-baseline-acceptance}}, {{velvet-drape-source-reference}}, {{tinted-clear-layer-native-physical}}, {{mineral-thickness-lamp-reference}}.
- Engraved columns and ornament by special simplification: {{multichart-column-relief-repair}}, {{openwork-layered-impostor}}. Stopped.
- Better normal map blocks: {{c/cleaner-normals}}. Fewer degrees of error, no visible gain.
- Shaders for rooms behind windows: {{window-interior-ordinary-visual-gate}}. Real geometry of about 10 triangles does it.
- The complete list of tests that failed is in [FAILED_RESULTS.md](FAILED_RESULTS.md).

## Topics

@TABLE@

More pages:

- [Reading lists of math sources](all-research/sources.md) (@READING@ folders).
- [What the ledgers say](all-research/ledgers.md), for findings without a folder.
- [New studies, not judged yet](all-research/new.md) (@NEW@).
- Notes on every batch of math sources by the Claude that read them: [math-batches-read.md](https://github.com/kasherdata/Mathdot/blob/review/claude-novel-math/mathdot/research/novel-math-2026-12-31/math-batches-read.md).
- [Prototype results](https://github.com/kasherdata/Mathdot/blob/review/grumbus-photorealism-frontier/mathdot/research/photorealism-frontier/PROTOTYPE_RESULTS.md), Dots' own long summary.

## Keep this current

```
git fetch origin
python3 mathdot/research/all-research/build.py --new   # studies without an entry
python3 mathdot/research/all-research/build.py         # rebuild all pages
```

For each new study add one line to [entries.tsv](all-research/entries.tsv); the script explains the columns. Until then it is shown on the page of new studies in its own words. To change the text on this page, edit [overview.md](all-research/overview.md), not this file. The pages are generated, so don't edit them by hand.

If old branches are deleted one day, the links to their commits can stop working. Keep a copy first.

## Index of all studies

@INDEX@
