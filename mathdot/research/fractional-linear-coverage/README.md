# Fractional linear coverage mipmaps: integer-exact research

Research-only extension of the [strict binary MathdotCoverageMask](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/modules/mathdot/mathdot_coverage_mask_math.h). The existing native binary API must remain strict (only 0/255, no implicit fractional admission). This is a distinct proposed offline workflow for **explicitly authored linear 8-bit scalar fractional coverage**, NOT material color, sRGB, nonlinear alpha processing, alpha-test threshold preservation, premultiplied RGB, normal maps, automatic import substitution or a claim to improve generic rendering. It preserves the mathematically defined box average of the represented input byte values, and nothing more.

## Exact integer formulation

For a power-of-two width and height each in [1,4096], each mip texel is the equal-area average of a disjoint original rectangle. Track original byte sums S instead of averages, and count A=2^s. Initial A=1. Halve each nonunit dimension at every mip; each parent aggregates 2 or 4 children with exact sum, increasing s by 1 or 2. Then the represented linear coverage is S/(255 A). For all admitted dimensions s<=24, 0<=S<=D=255*2^s<=4,278,190,080=0xff000000, strictly less than 2^32. uint32_t is sufficient for both stored sums and denominator, including the maximum 4096² all-255 input. Use uint64_t for rescaling and rounding products. There is no intermediate rounding or floating-point conversion. If a mip texel's children are all zero, its sum remains zero. The total of exact sums at each level remains the original total. NPOT inputs are out of scope.

Binary16 positive subnormals are integer multiples of 2^-24, normals have 11-bit significand (including hidden bit). For ratio n/d in [0,1], choose integer exponent e starting at 0; double n until it is at least d or e reaches -14. If still below d, round n*2^24/d to nearest integer-even; the integer output directly encodes the subnormal, including carry to first normal. Otherwise round scaled n*1024/d, then carry significand 2048 to 1024 and increment exponent. Pack exponent+15 and significand-1024. Rounding compares remainder r to d-r (rather than 2*r), tie chooses even quotient.

Reference native integer sketch (not integrated or compiled on this branch):
```cpp
// Validate 0 <= s <= 24, S <= D before calling.
uint64_t rn_even(uint64_t n, uint64_t d) {
    const uint64_t q = n / d, r = n % d;
    return q + (r > d - r || (r == d - r && (q & 1)));
}
uint16_t fractional_half(uint32_t S, uint32_t s) {
    const uint64_t D = uint64_t(255) << s;
    if (S == 0) return 0;
    int e = 0;
    uint64_t scaled = S;
    while (scaled < D && e > -14) { scaled <<= 1; --e; }
    if (scaled < D) return uint16_t(rn_even(uint64_t(S) << 24, D));
    uint64_t q = rn_even(scaled << 10, D);
    if (q == 2048) { q = 1024; ++e; }
    return uint16_t((e + 15) * 1024 + q - 1024);
}
```
In the normal branch scaled <2D, so the scaled numerator is <2048D<2^43. Subnormal branch S*2^14<D, so S*2^24<1024D<2^42. Every uint64 operation is safely bounded. In JavaScript fixture, these same integers are exact binary64 integers below 2^53, and quotient floor is exact: nonintegral quotient distance from an integer >=1/D>2^-32, far above quotient spacing around <=2048; exact integer quotients are representable. It is still recommended to implement native operations as integer arithmetic. No float-to-half double-rounding or precision-dependent native cast used. For further detail see [Khronos OpenCL C specification, half formats and conversions](https://registry.khronos.org/OpenCL/specs/unified/html/OpenCL_C.html) and [Vulkan fundamentals, normalized fixed point](https://docs.vulkan.org/spec/latest/chapters/fundamentals.html). Mathematical R8 means represented code/255, irrespective of hardware floating decode implementation.

## Independent exact oracle and tests

`node fixture.mjs > results-new.json`; no dependencies, external inputs, PC/engine access. Stress cases may take minutes. Full results stored in `results.json`; timings are illustrative hosted JS only. Independent BigInt oracle binary-searches all nonnegative binary16 codes 0..0x3c00, compares exact integer distance after lifting both rational input and half codes onto common denominator d*2^24, and resolves exact equality by even code. It does not use the candidate's exponent or significand formula.

1,018,879 converter comparisons, zero mismatch; 93,198 exact midpoint ties. Includes all 256 base byte values, 65,033 exhaustive sum ratios at shifts 0..7, 863,590 distinct per-shift probes at every half spacing boundary and neighbors through shift 24, 50,000 random sum ratios and 40,000 recursive half-unit ratios. Max sum tested at 4096² all255 and returns 0x3c00. At 4096² a single byte1 contributes ~2.3374e-10, below half minimum and rounds zero; a byte255 impulse yields 2^-24 exactly (code1). Validated identical sum mass across every mip of 17 generated masks (constant codes incl 0/255, all codes, gradients both orientations, checker, sparse fractional impulses, random, stripes, 4096x1,1x4096, max 4096² and 4096x2048). No source pixel is excluded. A total of 83,730 additional reduced-mip oracle samples verify both exact and recursive RH conversion.

## Comparative results, and why R8 is not obsolete

Four paths:
- Exact RH: original exact integer sum, convert correctly to nearest-even half once.
- Ideal recursive RH: **also** exact nearest-even half at base (stronger baseline than any less accurate native converter); average child half values exactly in half-subnormal-unit integers, round once to half at every level.
- Exact R8: original exact byte sum divided by area, round nearest-even byte.
- Recursive R8: child integer average rounded nearest-even each level.
Every error relative to exact original-source box average. Exact pairwise absolute-error comparison uses common denominator 255*2^24: target integer S*2^(24-s) and decoded numerator either 255*halfUnits or 2^24*R8code. All these integers fit uint32 without tolerance-based ties; SSE/RMS accumulations are float64 summaries.

Because exact RH rounds to the nearest point of the same representable value set, no recursively produced half value can have smaller absolute error for that texel. There is no analogous dominance over R8, a different value set.

| Reduced mips | Count | Exact RH RMS | Ideal recursive RH RMS | Exact R8 RMS | Recursive R8 RMS |
|---|---:|---:|---:|---:|---:|
| 14 ordinary synthetic cases | 273,068 | .0000636580 | .0000705740 | .000883369 | .000896802 |
| All 17 incl massive stress | 14,254,081 | .00000881088 | .00000976811 | .000136910 | .000138588 |

Total texels incl base: 56,999,937. Exact RH beat ideal recursive RH on 8,488 reduced texels, tied 14,245,593; zero worse (checked every texel). Max reduced error .000243183 (exact RH) vs .000559130 (recursive RH), .001960784 (exact R8), .003952206 (recursive R8). Counts across all reduced levels; huge all-zero/all-one/sparse stress inputs dominate the global RMS, so separate ordinary aggregate is shown. No equivalence to actual native engine sampler is claimed.

Across ordinary reduced mips exact R8 was strictly better than exact RH 78,195 times, worse 94,057 and equal 100,816. Exact R8 lost 3,212 nonzero coverage averages to zero, while exact RH lost none on ordinary cases. Across all stress mips exact R8 lost 133,079 and RH only four (single-byte1 impulse), but exact R8 still wins 88,846 texels. Constants byte1,128,254 remain exactly represented at every R8 level, yet RH has persistent errors. Checker 31/223 has integral mean 127; exact and recursive R8 are exact there. **Base R8 always preserves its own authored code exactly**, while RH changes 254 of 256 distinct byte values (uniform-byte base RMS .0001063357, worst .0002431832 at byte239). Exact RH's per-texel dominance only applies to same format, not arbitrary texture sampling/shading or the R8 format.

Storage: uncompressed full mip chain 4096² is 22,369,621 texels, i.e. R8 22,369,621 bytes, RH 44,739,242 bytes (2x). No performance gain claimed. Pyramid prototype holds multiple comparison arrays and is intentionally not optimized; 17 cases took ~138s in V8. Production exact-only prep could use two uint32 sum levels, encode output directly and derive first reduced level from source bytes without expanding base to uint32. Output remains 2 bytes/texel; no extra runtime code, but real GPU bandwidth/memory/decoder, texture sample quality, alpha blending/masking, and actual authored asset workload require independent validation. The original native binary API is untouched; a future fractional API should be separate, explicit, opt-in, and use precise integer conversion only after input validation. No automatic substitutions recommended.
