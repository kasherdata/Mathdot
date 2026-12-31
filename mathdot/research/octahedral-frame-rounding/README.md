# Native normal/tangent octahedral rounding: precision gain, integration HOLD

Research only. No engine source or defaults changed. No GPU, real mesh, shading, compressed tangent-axis representation or production performance claims. CPU native Godot 4.8.stable.official.6b1d9928d (headless); the normal/tangent uncompressed-attribute encode/decode sections of current Mathdot and official source match exactly at lines 610–710, 1500–1542 (rendering_server.cpp Mathdot b4f610c7f3c4cb4a9f05a2ae2c21e8e59ae39d79; official 9883103dfdb91a976acadb3ffbe04eb85d592e40). Vector3 octahedral encode/decode/tangent methods lines 90–131 match, blob 336cd9ba26e07b945eecb091ead91d2da9d71853. This does not apply to ARRAY_FLAG_COMPRESS_ATTRIBUTES, which encodes a frame axis separately.

Prior art: Cigolle et al. (2014), [Survey of Efficient Representations for Independent Unit Vectors](https://jcgt.org/published/0003/02/01/), §3.2 precise octahedral encoding compares four floor/ceil combinations. We adapt that idea to Godot's unsigned 16-bit pair and signed tangent y packing, then explore a coupled frame guard. No global quantization optimum or novelty claim.

## Reproduce

```sh
godot --headless --path . -s probe.gd
python analyze.py
sha256sum native.json
```

NumPy required. Deterministically generate 4096 explicitly orthonormal authored synthetic frames: 600 near axes, 600 near octahedral hemisphere boundary, 2896 random. Both handedness signs. For each N and T test native original plus up to four code-corner preimages. Tangent sign, bias and reserved sentinel are preserved/refused. A small sub-bin interior offset makes native re-encoding robust rather than blindly relying on floating-point exact code reconstruction. All 102395 resulting pairs are actually submitted via ArrayMesh, then actual decoded arrays (not predicted codes) are used for decision. No requirement that each desired code was recovered: if re-encode differs, evaluate actual result as returned, and never treat it as an exact code witness. Four-corner search does not test seam wrapping. Native raw option always included. Readback format 34359738375. Source and result hash recorded; raw data generated locally.

Use double precision normalized axes and B=normalize(N×T)*handedness; evaluate original vs decoded frame. Frobenius-like independent baseline minimizes N/T squared chord errors. Joint guard instead minimizes operator norm of frame difference E=[dN,dT,dB], which equals max unit direction ||E u|| (by SVD) while requiring individual N/T/B chord errors, absolute N·T, and operator norm all no worse than original native floor. Refused candidates revert to original, sign must be preserved. The reported degrees-equivalent is chord or norm times 180/pi, not exact angle. This model does not encode the renderer's transformed/renormalized basis, interpolation, skinned basis or BRDF response.

## Results

* 4096 cases, native sign mismatch 0 across 102395 candidates. Independent nearest improves aggregate operator norm RMS 0.00495660→0.00227166 degrees-equivalent (54.2%), but 547 bitangent regressions, 1079 orthogonality regressions, and 43 operator norm regressions relative to native.
* Strict joint guard changes 2829 frames, zero measured guard regressions; RMS 0.00280812 degrees-equivalent (43.3% smaller), 276 frames have lower operator norm than independent nearest. N/T/B RMS 0.00264267/0.00433180/0.00367804→0.00164323/0.00248802/0.00200783 degrees-equivalent. Worst operator norm 0.01178799→0.01016416. Independent nearest aggregate wins on unconstrained metric; strict guard trades average improvement for no per-frame regression in declared metrics.
* Same format, no new storage, no runtime vertex decode change in concept. Native baseline already highly accurate in absolute terms. This test is not a proof of visible quality at any distance or a justification for expensive 25-way packing globally. Hold unless actual application has evidence of visible tangent-frame error; do not modify native default. Future candidate needs actual matching engine and GPU material readback, interpolated/skinned geometry, compatibility and import timing. Malformed/nonunit/degenerate frames and compressed-axis path explicitly out of scope. Floating-point comparisons are empirical, not outward-certified.

