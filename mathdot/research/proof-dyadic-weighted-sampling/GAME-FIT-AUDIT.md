# Authorized game-source fit audit: HOLD existing weighted gameplay integration
Scope: read-only review of an authorized private Godot game branch. The following are sanitized source locations and aggregate findings only; no private project identifiers, source excerpts, authored data, character names, asset names or exact private palette contents are reproduced. No game repository changes. The Mathdot prepared weighted sampler remains a research-only generic optional native helper, preserving **RandomPCG::rand_weighted** float32 subtraction semantics under its explicit dyadic guard. That is not automatically equivalent to arbitrary gameplay weighted logic.

## Actual source locations (relative paths only)
- `logic/items/loot_roller.gd`, selection routine around lines184–207, pool construction and repeated removal around107–122: gameplay uses GDScript float (binary64), special all-same approximate equality branch with randi_range to preserve historical seeded behavior, and removes previously selected entries from the mutable candidate pool. This is not the engine weighted RNG function and not the immutable repeated-table workload. An automatic replacement can change both selected item and RNG state/consumption; no conversion.
- `logic/world/critter_plan.gd`, lines44–62: density decision before weighted selection, deterministic per-cell seed, missing weight defaults and nonnegative clamp; all-zero early return before the weighted draw, GDScript binary64 accumulation/subtraction, fallback last entry (not last positive). Tiny authored tables (25 inspected; 2–8 entries, 24 integer-weight palettes and 1 noninteger). No actual hot-path profile demonstrated.
- `logic/world/weather_plan.gd`, lines20–41: GDScript binary64 weighted selection, no draw for zero/empty total, missing weight defaults, nonnegative clamp and last entry fallback. No verified high-frequency workload.

Even integer-weight authored tables are not safe to redirect from GDScript weighted logic to native RandomPCG float32 arithmetic. Across the 25 inspected small palettes, 386 adversarial F32 draws at/adjacent to cumulative boundaries produced 23 selection mismatches in 13 palettes when comparing binary64 current algorithm to native-style binary32. These are injected boundary witnesses, not measured real RNG occurrence rates or game runtime timing. Source-derived details remain private; here is an independent synthetic demonstration with invented weights:

```js
const weights = [5, 6]; // invented example, not game data
const u = 0.45454543828964233; // representable binary32
const distance64 = u * 11;
const distance32 = Math.fround(u * 11);
console.log(distance64, distance32); // 4.999999821186066, 5
// strict first-prefix > distance: binary64 selects index 0, binary32 selects index 1.
```

The RNG input is the same representable float. It is the multiplication/subtraction precision and strict boundary behavior that differ. Additional state differences arise from branch semantics: original all-same loot calls a different random method; current zero-total weather/critter selection consumes no weighted draw; native rand_weighted calls randf before last-positive/-1 fallback. Preserving probability distribution in the limit is insufficient for deterministic replay, seeded maps, multiplayer and save compatibility.

## Disposition
HOLD integration into inspected game code. Do not quantize author weights, change float precision, skip the existing uniform branch, cache mutable arrays by identity or replace current game methods with the new helper. The generic Mathdot native test can still benchmark actual RandomPCG state and repeated large immutable tables independently. To justify production API, first identify an authorized workload already using native rand_weighted with many repeated draws over sufficiently large immutable dyadic distributions; profile actual table-size/update frequency and compare strong cached linear baseline. For current observed tiny tables and custom GDScript semantics, there is no demonstrated gain, and exact replay breakage is concrete. No additional game test or integration proposed.
