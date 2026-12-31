# Re-rendered radial appearance detail at 128×128 per panel

Four real original CPU ray render sheets (not enlargements of prior 48² witness) of the same synthetic analytically authored shapes, centered radius residual encoding. Each sheet 542×316 RGB PNG, entire panels 128² shading and matching camera-space normal visualization. All four use fixed camera and light within sheet, matched ray solver. The shader is a simple diffuse + specular surface illumination, not a complete native renderer. No actual GPU timing. Previous research: [spherical radial interpolation comparison](https://github.com/kasherdata/Mathdot/tree/55e7d3927dee7e468b5acec21694aab14c7316af/mathdot/research/spherical-hermite-radial-impostor); public source [arXiv:2602.20063v1](https://arxiv.org/html/2602.20063v1) §3–4. Main/board not modified; board f76a70a36bbc23cbae8fa59f1650c40594c8b953 checked.

- [rough view 1](rough-view1.png)
- [rough view 2](rough-view2.png)
- [medium whole radial model](medium-view1.png)
- [crater shaded close-up](crater-view1.png) intentionally cropped into radial surface, not silhouette test.

Visually inspected all three first views directly. The rough shape demonstrates silhouette/detail preservation; the medium shape reveals bilinear's obvious shading facets; the crater close-up makes bilinear's normal discontinuities particularly visible. Strong prefiltered scalar B-spline and Hermite both improve appearance. Cubic retains visibly clearer rough surface geometry. Smooth specialist Hermite remains potentially useful. Use ordinary high-quality cubic before inventing a more complex method.

Matched texture payload: centered scalar R16 bilinear32 with one gutter = 13,872B; Hermite RGBA16 16² with one gutter = 15,552B; prefiltered scalar R16 B-spline32 with two gutters = 15,552B. Same per-object radius offset (1) is known to all. No dimensions changed between images; ordinary higher-resolution scalar cubic comparator is important. 
Each of 4 sheets runs 16,384 actual camera rays per method = 262,144 ray evaluations, shading and normals from same hits. First positive→negative crossing of radial equation within sphere bound R1.55, 112 uniform steps across clipped chord and 20 bisections. Same schedule for truth and approximants; not a guaranteed global first intersection for grazing/tangent/multiple roots. Truth evaluates underlying unquantized analytic function directly. Source `highres.mjs` imports existing test helpers; run `node highres.mjs rough 0 > output.json` (contains PNG base64 field and metrics), then decode data to PNG with standard tools. Cases fixed from earlier controls, no selection after seeing output.

| Sheet | Bilinear silhouette mismatches | Hermite | B-spline |
|---|---:|---:|---:|
| rough 1 | 157 | 95 | 18 |
| rough 2 | 136 | 89 | 27 |
| medium 1 | 9 | 0 | 0 |
| crater crop | 0 | 0 | 0 |

No claim about silhouette in crater crop: all pixels hit under all methods. Star-shape representability is mandatory; arbitrary overhangs or hidden cavities are not reconstructed. Higher resolution original polygon mesh remains stronger fallback. Actual shadow, depth, temporal, anisotropic sampling and performance require native hardware assessment. Each PNG verified by retrieval by exact commit and byte-identical comparison.

Metrics:
```json
[
  {
    "shape": "rough",
    "view": 0,
    "res": 128,
    "w": 542,
    "h": 316,
    "extent": 2.65,
    "scans": 112,
    "counts": [
      {
        "method": "REFERENCE",
        "hits": 8751,
        "silhouetteMismatch": 0
      },
      {
        "method": "BILINEAR 32",
        "hits": 8598,
        "silhouetteMismatch": 157
      },
      {
        "method": "HERMITE 16",
        "hits": 8658,
        "silhouetteMismatch": 95
      },
      {
        "method": "B-SPLINE 32",
        "hits": 8733,
        "silhouetteMismatch": 18
      }
    ],
    "bytes": [
      0,
      13872,
      15552,
      15552
    ]
  },
  {
    "shape": "rough",
    "view": 1,
    "res": 128,
    "w": 542,
    "h": 316,
    "extent": 2.65,
    "scans": 112,
    "counts": [
      {
        "method": "REFERENCE",
        "hits": 8743,
        "silhouetteMismatch": 0
      },
      {
        "method": "BILINEAR 32",
        "hits": 8611,
        "silhouetteMismatch": 136
      },
      {
        "method": "HERMITE 16",
        "hits": 8664,
        "silhouetteMismatch": 89
      },
      {
        "method": "B-SPLINE 32",
        "hits": 8716,
        "silhouetteMismatch": 27
      }
    ],
    "bytes": [
      0,
      13872,
      15552,
      15552
    ]
  },
  {
    "shape": "medium",
    "view": 0,
    "res": 128,
    "w": 542,
    "h": 316,
    "extent": 2.65,
    "scans": 112,
    "counts": [
      {
        "method": "REFERENCE",
        "hits": 7981,
        "silhouetteMismatch": 0
      },
      {
        "method": "BILINEAR 32",
        "hits": 7974,
        "silhouetteMismatch": 9
      },
      {
        "method": "HERMITE 16",
        "hits": 7981,
        "silhouetteMismatch": 0
      },
      {
        "method": "B-SPLINE 32",
        "hits": 7981,
        "silhouetteMismatch": 0
      }
    ],
    "bytes": [
      0,
      13872,
      15552,
      15552
    ]
  },
  {
    "shape": "narrowCrater",
    "view": 0,
    "res": 128,
    "w": 542,
    "h": 316,
    "extent": 1.22,
    "scans": 112,
    "counts": [
      {
        "method": "REFERENCE",
        "hits": 16384,
        "silhouetteMismatch": 0
      },
      {
        "method": "BILINEAR 32",
        "hits": 16384,
        "silhouetteMismatch": 0
      },
      {
        "method": "HERMITE 16",
        "hits": 16384,
        "silhouetteMismatch": 0
      },
      {
        "method": "B-SPLINE 32",
        "hits": 16384,
        "silhouetteMismatch": 0
      }
    ],
    "bytes": [
      0,
      13872,
      15552,
      15552
    ]
  }
]
```
