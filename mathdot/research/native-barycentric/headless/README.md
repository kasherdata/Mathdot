# Headless ClassDB barycentric API fixture

Run against a built Mathdot binary (not stock Godot), without tests-enabled build requirement:

```sh
<mathdot-binary> --headless --path /path/to/Mathdot/mathdot/research/native-barycentric/headless --script res://test.gd
```

The standalone minimal project exercises 144 exact-reference rows through ClassDB.instantiate and native query API. Inputs and adjacent scalar oracle bounds are little-endian IEEE binary64 hex, avoiding JSON decimal coordinate conversion. Endianness sentinel and bit round-trip checked; no approximate tolerances on reference enclosure. Checks status consistency, array type/length, finite values, midpoint placement, conservative radius and acceptance decision, exact degeneracies, and provenance/tolerance refusal. Expect exit 0 only if all checks pass and nonvacuity thresholds met. No PC/native execution by drafting lane.

To regenerate fixture shards (from this directory, Node.js):
```sh
for i in 0 1 2 3; do node ../generate-fixtures.cjs | node encode-fixtures.cjs "$i" > "fixtures-$i.json"; done
```
`generate-fixtures.cjs` draws independent exact rational adjacent-float references for the same C++ fixture rows. JSON shards store all 144. No model import or game assets required.
