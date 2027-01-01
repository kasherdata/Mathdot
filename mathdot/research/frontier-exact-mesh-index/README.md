# Adaptive position-first exact mesh indexing (HOLD)

**Research-only.** No native engine implementation or speedup claim. This standalone synthetic study compares two mathematically equivalent finite integer-tuple deduplicators, attempting to avoid hashing all attributes for vertices whose positions are unique. Do not enable or merge as a default native algorithm.

## Motivation and source baseline

The public OpenAI extended Riemann hypothesis preprint's label formulation (December 11, 2026, [TeX source, one-based lines 663–723](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L663-L723)) describes how adjoining labels refines a partition into distinct tuples. This experiment transfers the elementary equivalence-class idea to mesh indexing. It is neither a consequence of RH nor a claim of novel mathematical priority.

At Mathdot revision `7c7a3e7bf778543adc03b16923387ec93a4438db`:

- [`SurfaceTool::index`](https://github.com/kasherdata/Mathdot/blob/7c7a3e7bf778543adc03b16923387ec93a4438db/scene/resources/surface_tool.cpp#L744-L769) uses an `AHashMap<Vertex &, int, VertexHasher>`, looks up each vertex, preserves first occurrence and remaps indices.
- [`SurfaceTool::Vertex::operator==` and `VertexHasher`](https://github.com/kasherdata/Mathdot/blob/7c7a3e7bf778543adc03b16923387ec93a4438db/scene/resources/surface_tool.cpp#L83-L144) compare position and attributes, but hash the bone/weight bytes and contiguous trivial member bytes.
- [`Vertex` layout](https://github.com/kasherdata/Mathdot/blob/7c7a3e7bf778543adc03b16923387ec93a4438db/scene/resources/surface_tool.h#L45-L64) separates those arrays from the trivial data range. [AHashMap matching](https://github.com/kasherdata/Mathdot/blob/7c7a3e7bf778543adc03b16923387ec93a4438db/core/templates/a_hash_map.h#L83-L138) tests its normalized hash and then actual equality.

## Exact finite-integer model

Each synthetic row has 27 finite integer fields (position tuple of three plus a 24-field attribute tuple). The baseline maps the complete string key to its first-seen index. The candidate maps each position to a class of distinct tails. For an unpromoted class, full tail equality identifies an existing representative; otherwise append a new representative. If there are already six representatives and a new one is required, promote that class to the exact tail-key map. Copy the representative mappings on promotion. The adaptive version also promotes when failed comparison work reaches one tail-width and the class already has at least two representatives.

Proof sketch: exact full tuple equality implies both position and tail equality. By induction over insertion order, representatives for a fixed position are exactly its distinct tails with first occurrence indices; promotion copies those mappings unchanged. Distinct positions cannot be merged. This is exact for the tested tuple domain, not approximate vertex welding. A class never retains more than six small representatives; scan work is bounded by the cap and promotion happens at most once per class. No quantization or dropping UV/normal/skin/custom seams.

## Reproduce

Using Node.js (no dependencies, no assets):

```sh
node fixed_cap.cjs
node fixed_cap_late_negative.cjs
node adaptive.cjs
```

The deterministic generators use the same finite integer width/cap. Each script compares complete first-occurrence mapping and representative identity against full-key indexing; small cases also compare against independent direct linear exhaustive enumeration. Timings alternate order across six runs of 24,000 rows for each family. `results.json` preserves the actual V8 measurements, including the negative control rerun. The reported field-work proxy is (number of fields sent into keys + number of direct field comparisons) divided by baseline key fields; it omits baseline hash comparisons and hashing algorithm cost, and does not measure allocations. It is not a CPU/GPU speed ratio. Some synthetic duplicates reuse an existing row object, unlike a native unpacked vertex buffer.

| Family | Fixed-cap work ratio | Adaptive work ratio | Adaptive V8 median baseline / candidate (ms) |
|---|---:|---:|---:|
| unique | 0.1111 | 0.1111 | 46.5 / 16 |
| duplicate | 0.6889 | 0.6889 | 60 / 44.5 |
| seam6 | 0.5596 | 0.5596 | 76 / 43.5 |
| seam64 | 1.0073 | 1.0073 | 54 / 58.5 |
| one_position | 1.0000 | 1.0000 | 44.5 / 53.5 |
| mixed | 0.8102 | 0.8102 | 50.5 / 50.5 |
| late6 | 2.6893 | 1.1778 | 43 / 61 |
| late100 | 1.1120 | 1.0107 | 38.5 / 46.5 |

Adaptive: 1,000 direct enumeration cases, checksum 578091, 1,152,000 larger rows (all six runs per family), no mapping or reconstruction mismatch. Fixed-cap ordinary cohort: 750 enumeration cases, checksum 448363, 864,000 larger rows. Separate late-field adversarial cohort: 250 enumeration cases, checksum 129588, 288,000 larger rows. Each of the six large repetitions checks the complete mapping. Work counters in each result row are from the last repetition, and timings are medians across all six. Late-field fixed-cap cohort uses different deterministic seeds from the adaptive cohort; work ratios are representative comparisons, not exact timing pairs across scripts.

The first cohort favors unique positions, repeated duplicates, and early-attribute differences. The hard negative cohort deliberately varies only the last field, with many seams sharing a position and nearly identical attributes. The simple six-representative cap performs 2.69x the baseline proxy in late6; comparison-budget promotion reduces this to 1.18x but still loses. Seam-heavy and one-position families also generally lose. Therefore the adaptive bound controls pathology without making the candidate universally faster.

## Native integration caveats and gates

Native `VertexHasher` operates on raw bytes; native equality uses floating-point values. Signed zero, nonfinite values, differing padding, malformed weights, custom attributes and numeric/bytewise hash semantics require careful treatment. A position-key hasher must preserve numeric equality classes, or fall back. A native experiment seeking **exact AHashMap behavior** must compare the original normalized hash (cache where appropriate) when the complete comparator matches; otherwise even numerically equal data with different original hash may merge differently from baseline. Promoted classes should use the unchanged original hasher/comparator, not a simplified tail hash. This extra full hash on successful matches is **not included** in the tuple-model proxy, making duplicate-heavy native workloads especially uncertain. Unsupported inputs should use the baseline. No actual float/NaN/padding behavior tested here.

The existing importer has a compact raw-binary Murmur/DJB2 hash rather than V8's string key; object and small-bucket memory costs also differ. Before implementation, profile actual held-out native assets for position uniqueness and seam distribution, and measure end-to-end import speed/peak memory against the unchanged native path. Require exact indices, vertex order, all attributes, material/UV/shader seam behavior, and valid regressions. In high-duplication/high-seam or unsupported workloads preserve baseline. No user game assets or private sources are included; no engine code or project defaults modified.

**Decision: HOLD.** Record the useful idea and its counterexamples, not a production feature.
