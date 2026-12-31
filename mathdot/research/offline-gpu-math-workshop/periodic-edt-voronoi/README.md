# Offline 32-bit Vulkan periodic Voronoi and Euclidean distance transform pilot

**Status:** CPU oracle, 32-bit shader-ALU parity, and Vulkan 1.1 SPIR-V compilation verified; results exact on an AMD graphics card, also at the largest sizes; no controlled timing yet. No engine runtime settings, shipping shaders, or texture import defaults changed.

This folder implements the Lane-1 (*Material and texture bakery*) exact periodic mask distance and Voronoi feature-transform demonstrator from the [offline GPU mathematics workshop proposal](../README.md). Given a binary mask $M \in \{0, 1\}^{W \times H}$ on a planar or periodic torus lattice $\mathbb{Z}_W \times \mathbb{Z}_H$, it computes at every pixel $i = y W + x$ the exact nearest marked pixel center:

- `site_id`: canonical row-major index $s_y W + s_x$ of the winning marked site (`-1` if the mask has no marked sites),
- `offset_x`, `offset_y`: shortest signed pixel offsets $(\delta_x, \delta_y)$ from the winning periodic site copy to $(x, y)$ (`0, 0` if empty),
- `distance_squared`: exact integer weighted squared distance $w_x \delta_x^2 + w_y \delta_y^2$ (`-1` if empty).

Both compute shaders ([`edt_pass1_32bit.comp`](edt_pass1_32bit.comp) and [`edt_pass2_32bit.comp`](edt_pass2_32bit.comp)) use **pure Core Vulkan 1.1 / GLSL 450 32-bit signed `int` arithmetic** with **zero `GL_ARB_gpu_shader_int64` dependency**, and compact **8-byte `ivec2` envelope stacks** (`96 MiB` maximum periodic, `32 MiB` maximum planar at $4{,}194{,}304$ pixels) strictly within Core Vulkan 1.1's `128 MiB` minimum guaranteed `maxStorageBufferRange`.

---

## 1. Canonical periodic lower envelope and Theorem 3 `int32_t` proof

### 1.1 Canonical tie-breaking across periodic seams

Unrolling three periodic copies $c \in \{0, 1, 2\}$ along an axis of length $L \in \{W, H\}$ and evaluating queries in the middle period $X = L + x \in [L, 2L)$ includes every shortest-torus representative, including both even-period antipodes $\delta = \pm L/2$. However, breaking ties solely by unrolled coordinate $q = c L + s$ flips Voronoi ownership across the $0 / (L - 1)$ tile seam: on an `8x1` periodic row with marked sites `1` and `7`, site `7` has the smaller unrolled position at query `0` ($q = 7 < 9$), whereas site `1` has the smaller unrolled position at query `4` ($q = 9 < 15$).

For two unrolled parabola candidates $p < q$ with base costs $(c_p, c_q)$, curvature $A \in \mathbb{Z}_{\ge 1}$, and canonical site IDs $(\mathrm{id}_p, \mathrm{id}_q)$, their quadratic cost difference is strictly decreasing in $x$:

$$P_q(x) - P_p(x) = \bigl(c_q + A(x - q)^2\bigr) - \bigl(c_p + A(x - p)^2\bigr) = N - D x,$$

where $D = 2 A (q - p) > 0$ and $N = (c_q - c_p) + A(q^2 - p^2)$. Under the strict lexicographic tuple $(w_x \delta_x^2 + w_y \delta_y^2,\; \mathrm{site\_id},\; \delta_y,\; \delta_x)$, candidate $q$ beats candidate $p$ on the exact integer half-line $[\mathrm{start}(p, q), +\infty) \cap \mathbb{Z}$ with:

$$\mathrm{start}(p, q) = \left\lceil \frac{N}{D} \right\rceil + \begin{cases} 1 & \text{if } (N \bmod D = 0) \text{ and } (\mathrm{id}_q > \mathrm{id}_p), \\ 0 & \text{otherwise.} \end{cases}$$

When $\mathrm{id}_q = \mathrm{id}_p$ (two periodic copies of the same site tying on an even-period antipode $\delta = \pm L/2$), the larger unrolled coordinate $q = p + L$ is not penalized (`id_q > id_p` is false) and wins at the midpoint with $\delta_q = -L/2 < +L/2$.

### 1.2 Theorem 3: exact 32-bit `int32_t` bounds across all `15,815,762` valid shapes

Across the engine's full `valid_dimensions` domain

$$\mathcal{D} = \bigl\{(W, H) \in \mathbb{Z}^2 : 1 \le W \le 8192,\; 1 \le H \le 8192,\; W \cdot H \le 4{,}194{,}304 = 2^{22}\bigr\}$$

and integer step weights $w_x, w_y \in \{1, 2, 3\}$:

1. **Pass 1 (horizontal rows, division-free):** Base costs are zero and $w_x \ge 1$ cancels identically in
   $$\frac{w_x (q^2 - p^2)}{2 w_x (q - p)} = \frac{q + p}{2}, \qquad 0 \le p < q \le 3W - 1 \le 24{,}575,$$
   so `edt_pass1_32bit.comp` evaluates `sum_qp = q + prev_p <= 49,149` and `ceil_q = (sum_qp + 1) >> 1` with **zero integer divisions** (`0` `OpSDiv` in `spirv-dis`).
2. **Pass 2 (vertical columns):** Horizontal output cost satisfies $0 \le c_y \le w_x (W - 1)^2$, and $0 \le p < q \le 3H - 1$, giving
   $$|N_2| \le w_x (W - 1)^2 + w_y (3H - 1)^2 \le w \cdot \Bigl((W - 1)^2 + (3H - 1)^2\Bigr), \qquad w = \max(w_x, w_y).$$
   For $1 \le H \le 512$, $W_{\max}(H) = 8192$ is constant and $(8192 - 1)^2 + (3H - 1)^2$ peaks at $(8192, 512)$ with value $69{,}448{,}706$. For $512 \le H \le 8192$ ($K = 2^{22}$), the upper envelope $\Phi(h) = (K/h - 1)^2 + (3h - 1)^2$ has strictly positive second derivative
   $$\Phi''(h) = \frac{2K}{h^3}\left(\frac{3K}{h} - 2\right) + 18 > 18 > 0 \qquad \forall h \in [512, 8192],$$
   because $3K/h \ge 3 \cdot 2^{22} / 8192 = 1536 > 2$. By strict convexity on $[512, 8192]$, $\Phi$ attains its global maximum at the right endpoint $(W, H) = (512, 8192)$:
   $$\max_{(W, H) \in \mathcal{D}} \bigl((W - 1)^2 + (3H - 1)^2\bigr) = 511^2 + 24{,}575^2 = 604{,}191{,}746.$$
3. **Sharp `weight <= 3` safety and `weight = 4` failure:** Exhaustively scanning all **`15,815,762`** valid `(W, H)` shapes in [`oracle_and_jfa_bench.cpp`](oracle_and_jfa_bench.cpp) confirms:
   - `weight = 1`: $\max |N_2| = 604{,}191{,}746 \le 2{,}147{,}483{,}647$ (`3.55x` headroom below `INT32_MAX`),
   - `weight = 2`: $\max |N_2| = 1{,}208{,}383{,}492 \le 2{,}147{,}483{,}647$ (`1.78x` headroom),
   - `weight = 3`: $\max |N_2| = 1{,}812{,}575{,}238 \le 2{,}147{,}483{,}647$ (`1.18x` headroom),
   - `weight = 4`: fails in 32-bit signed arithmetic even on zero-cost span `(p = 0, q = 24,575)` because $4 \times 24{,}575^2 = 2{,}415{,}722{,}500 > \mathrm{INT32\_MAX}$ wraps in two's-complement `int32_t` to `-1,879,244,796` (corrupting `4,096` middle-period queries; with horizontal cost $4 \times 511^2$ at `(512, 8192)`, $N_2 = 2{,}416{,}766{,}984$ wraps to `-1,878,200,312` and corrupts `4,101` queries). Higher anisotropic weights rightly remain on the 64-bit CPU path.

---

## 2. Compact 8-byte `ivec2` stack (`<= 96 MiB < 128 MiB`) and GLSL 4.50 negative-modulo safety

### 2.1 Core Vulkan 1.1 `maxStorageBufferRange` (`128 MiB`) compliance

Vulkan 1.1 guarantees a minimum `maxStorageBufferRange` of $2^{27} = 134{,}217{,}728\text{ bytes}$ (`128 MiB`). An uncompacted `ivec4` (`16`-byte) envelope stack across $3 \times 4{,}194{,}304$ unrolled periodic slots would require `192 MiB`. Packing both pass stacks and the intermediate Pass-1 buffer to **8-byte `ivec2`** entries keeps every storage buffer strictly under `128 MiB` across all `15,815,762` valid shapes:

| Storage buffer | Element type (stride) | Max planar size ($4{,}194{,}304$ px) | Max periodic size ($4{,}194{,}304$ px) | Vulkan 1.1 `128 MiB` limit |
| --- | --- | ---: | ---: | ---: |
| `ParamsBuf` | `8 x int` (`32 B`) | `32 B` | `32 B` | Pass |
| `MaskBuf` | `int` (`4 B`) | `16 MiB` | `16 MiB` | Pass |
| `Stack1Buf` / `Stack2Buf` (shared `b_scratch`) | `ivec2` (`8 B`) | **`32 MiB`** (`33,554,432 B`) | **`96 MiB`** (`100,663,296 B`) | **Pass (`<= 96 MiB < 128 MiB`)** |
| `Pass1OutBuf` / `Pass1InBuf` (`b_pass1`) | `ivec2(site_id, dx)` (`8 B`) | **`32 MiB`** (`33,554,432 B`) | **`32 MiB`** (`33,554,432 B`) | **Pass (`32 MiB < 128 MiB`)** |
| `FinalOutBuf` (`b_out`) | `ivec4` (`16 B`) | **`64 MiB`** (`67,108,864 B`) | **`64 MiB`** (`67,108,864 B`) | **Pass (`64 MiB < 128 MiB`)** |

- **Pass 1 (`edt_pass1_32bit.comp`):** Packs `(q << 14) | sx` into `entry.x` ($q \in [0, 24{,}575]$ in bits `14..28`, $s_x \in [0, 8191]$ in bits `0..12`, positive sign bit `0`) and `start` into `entry.y`, and writes `ivec2(site_id, dx)` (or `ivec2(-1, 0)` on empty rows) to `pass1_out`.
- **Pass 2 (`edt_pass2_32bit.comp`):** Since $\delta_x \in [-8191, +8191]$, $\delta_x + 8192 \in [1, 16{,}383]$ fits in 14 unsigned bits (`0..13`), while $q \in [0, 24{,}575]$ fits in bits `15..29` of `entry.x = (q << 15) | (dx + 8192)` (`1 <= entry.x <= 805,289,983 < INT32_MAX`), with `entry.y = start`. On column $x$, unpacking `prev_p = entry.x >> 15` and `prev_dx = (entry.x & 32767) - 8192` directly recovers `prev_cost = wx * prev_dx * prev_dx`, `prev_sy` (by comparing `prev_p` against `h` and `2 * h`), and `prev_sx = x - prev_dx` wrapped once into $[0, W - 1]$ (since $x - \delta_x = (c - 1)W + s_x \in [-W, 2W - 1]$ for $c \in \{0, 1, 2\}$), **eliminating both the `192 MiB` stack and the final `pass1_in` SSBO reread** during Pass-2 output emission.

### 2.2 GLSL 4.50 negative-modulo hazard

In Pass 2, `entry_cost - prev_cost` is frequently negative (whenever a row has a site near column `x` and an earlier row had its nearest site far from column `x`), making $N_2 < 0$. Under the **GLSL 4.50 Specification (Section 5.9, Expressions)**, integer division `/` truncates toward zero (SPIR-V `OpSDiv`), whereas signed modulus `%` is explicitly **undefined if one or both operands are negative**.

Both shaders therefore avoid `%` completely (`spirv-dis` confirms zero `OpSRem` and zero `OpSMod` instructions in both shaders, and zero `OpSDiv` in Pass 1) and Pass 2 recovers the exact truncating remainder from `/`, `*`, and `-`:

```glsl
int q_div = num / denom;
int rem = num - q_div * denom;
int ceil_q = q_div + (rem > 0 ? 1 : 0);
start = ceil_q + ((rem == 0 && site_id > prev_id) ? 1 : 0);
```

Because `q_div` truncates toward zero and `denom > 0`, `|q_div * denom| <= |num| <= 1,812,575,238 < INT32_MAX`, `rem` lies strictly in `(-denom, +denom)`, and live negative-control mutations in `oracle_and_jfa_bench.cpp` verify that either flipping the sign of negative `rem` or omitting the `prev_sx` seam wrap adjustment immediately corrupts Voronoi cell ownership.

---

## 3. Periodic Jump Flooding (`JFA`, `JFA+1`, `1+JFA`) negative control

To test the workshop README requirement (*"Signed periodic EDT exact against original oracle; avoid replacing exact algorithm with approximate jump flooding by default"*), `oracle_and_jfa_bench.cpp` evaluates periodic `JFA` (Rong & Tan 2006), `JFA+1` (Rong & Tan 2006), and `1+JFA` (Rong & Tan 2007) with the identical canonical tie-breaker against the exact 32-bit feature transform across **200 seeded periodic masks** (`100` at `64x64` and `100` at `128x128`, `2,048,000` total pixels across four structural families):

| Method | Masks with distance error | Wrong-distance pixels (ppm) | Masks with site-ID error | Wrong-site pixels (ppm) | Max $d^2$ error | Max Euclidean error (px) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Exact 32-bit periodic FT** | **0 / 200 (0.0%)** | **0 (0.00)** | **0 / 200 (0.0%)** | **0 (0.00)** | **0** | **0.000000** |
| Periodic `JFA` | 112 / 200 (56.0%) | 323 (157.71) | 140 / 200 (70.0%) | 460 (224.61) | 139 | 1.688711 |
| Periodic `JFA+1` | 19 / 200 (9.5%) | 30 (14.65) | 24 / 200 (12.0%) | 40 (19.53) | 47 | 0.697598 |
| Periodic `1+JFA` | 8 / 200 (4.0%) | 13 (6.35) | 10 / 200 (5.0%) | 15 (7.32) | 12 | 0.362025 |

Breakdown of wrong-distance pixels by periodic mask family (`50` masks / `512,000` pixels per family):

| Mask family (`50` masks each) | Exact 32-bit FT | `JFA` | `JFA+1` | `1+JFA` |
| --- | ---: | ---: | ---: | ---: |
| `random_poisson_clusters` | 0 px (0 masks) | 67 px (30 masks) | 6 px (3 masks) | 0 px (0 masks) |
| `acute_voronoi_clusters` | 0 px (0 masks) | 59 px (29 masks) | 2 px (2 masks) | 1 px (1 mask) |
| `thin_periodic_slit_barriers` | 0 px (0 masks) | 128 px (28 masks) | 9 px (7 masks) | 2 px (2 masks) |
| `seam_trim_sheet_islands` | 0 px (0 masks) | 69 px (25 masks) | 13 px (7 masks) | 10 px (5 masks) |

Even `1+JFA` leaves orphaned Voronoi lobes when a seed's true Voronoi region threads a narrow 2-pixel slit barrier or hollow trim-sheet island pore across a periodic seam, whereas the 2-pass 32-bit parabolic envelope is exact on all 200 masks (`0` wrong pixels).

---

## 4. Multithreaded C++17 CPU baseline and verification summary

Verified on Linux x86_64 (`g++ 14.2.0` across `-std=c++17 -O2`, `-std=c++17 -O2 -DNDEBUG`, and `-std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer` with `-Wall -Wextra -Werror -pthread`, 4 CPU worker threads, `12,996` parity cases / `81,861,504` pixels / `327,446,016` integer fields compared with `0` mismatches, `0` `int32_t` overflow/bitpack-range events, `0` ASan/UBSan diagnostics, and `10` live `-DNDEBUG` negative mutations caught; full record in [`results.json`](results.json)):

| Torus size | Pixels | 64-bit CPU (1 thread) | 64-bit CPU (4 threads) | 4T speedup | 32-bit 8B-stack ALU emulator (1 thread) | 32-bit 8B-stack ALU emulator (4 threads) | Output FNV-1a64 checksum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `128 x 128` | 16,384 | 1.077 ms | 0.484 ms | 2.23x | 1.624 ms | 0.590 ms | `0xd1eb2d479bad4d42` |
| `512 x 512` | 262,144 | 17.062 ms | 5.415 ms | 3.15x | 24.310 ms | 7.061 ms | `0x911803acb725c31f` |
| `1024 x 1024` | 1,048,576 | 103.003 ms | 24.516 ms | 4.20x | 104.105 ms | 31.528 ms | `0x2b3318dd88e13fb1` |
| `2048 x 2048` | 4,194,304 | 338.310 ms | 94.492 ms | 3.58x | 401.827 ms | 107.700 ms | `0x18b13c2bd11eb920` |

### Hardware status and reproduction

- **SPIR-V shader validation:** `glslangValidator -V --target-env vulkan1.1` (Glslang `15.2.0`) and `spirv-val --target-env vulkan1.1` (SPIRV-Tools `v2025.1`) pass with zero warnings/errors (`8,120` bytes for `edt_pass1_32bit.spv`, `11,736` bytes for `edt_pass2_32bit.spv`; `spirv-dis` confirms `0` `Int64` capability, `0` `OpSRem` / `OpSMod` in both shaders, `0` `OpSDiv` in Pass 1, and `1` `OpSDiv` in Pass 2 with `0` final `pass1_in` rereads).
- **Godot 4.8 offline probe ([`vulkan_pilot.gd`](vulkan_pilot.gd)):** Verified under headless Godot `4.8.stable` (`--headless --path . --script res://vulkan_pilot.gd`), passing its 64-bit CPU reference and `128 MiB` Vulkan 1.1 SSBO budget self-checks (`96 MiB` max periodic stack, `32 MiB` max planar stack, `32 MiB` max Pass-1 buffer, `64 MiB` max final output buffer) and cleanly reporting `SKIPPED_NO_VULKAN_DEVICE` with `"physical_gpu_verified": false` and `"gpu_timing_claimed": false`.
- **Physical GPU status:** run on 2026-12-29 on an AMD Radeon RX 9060 XT (Vulkan 1.4.367, Windows). All six built-in cases match the CPU reference in every field, and so do the largest sizes, periodic with weight 3:

  | Marked sites | `512 x 8192` | `8192 x 512` |
  | --- | ---: | ---: |
  | 1 | 0 mismatches, 11.3 ms | 0 mismatches, 8.4 ms |
  | up to 700, so many rows are empty | 0 mismatches, 18.7 ms | 0 mismatches, 25.4 ms |
  | about 30% of all pixels | 0 mismatches, 41.5 ms | 0 mismatches, 29.3 ms |

  The times are wall time for both passes and the wait, from the last of four repeats while other programs ran, so they are no benchmark. Not run on NVIDIA. To run it again, without `--headless` (add `-- --large=512x8192,sparse` or similar for the large sizes):

```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench
./oracle_and_jfa_bench --json-out results.json

g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench_ndebug
./oracle_and_jfa_bench_ndebug --json-out results.json

g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench_san
./oracle_and_jfa_bench_san --json-out /tmp/results_san.json

glslangValidator -V --target-env vulkan1.1 edt_pass1_32bit.comp -o /tmp/edt_pass1_32bit.spv
glslangValidator -V --target-env vulkan1.1 edt_pass2_32bit.comp -o /tmp/edt_pass2_32bit.spv
spirv-val --target-env vulkan1.1 /tmp/edt_pass1_32bit.spv
spirv-val --target-env vulkan1.1 /tmp/edt_pass2_32bit.spv

godot --path <this-folder> --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --script res://vulkan_pilot.gd
```

---

## 5. Primary sources

1. Pedro F. Felzenszwalb and Daniel P. Huttenlocher, *"Distance Transforms of Sampled Functions,"* **Theory of Computing**, Vol. 8, Article 19, pp. 415–428, 2012. DOI: [`10.4086/toc.2012.v008a019`](https://doi.org/10.4086/toc.2012.v008a019).
2. Calvin R. Maurer, Jr., Rensheng Qi, and Vijay Raghavan, *"A Linear Time Algorithm for Computing Exact Euclidean Distance Transforms of Binary Images in Arbitrary Dimensions,"* **IEEE Transactions on Pattern Analysis and Machine Intelligence**, Vol. 25, No. 2, pp. 265–270, 2003. DOI: [`10.1109/TPAMI.2003.1177156`](https://doi.org/10.1109/TPAMI.2003.1177156).
3. Guodong Rong and Tiow-Seng Tan, *"Jump Flooding in GPU with Applications to Voronoi Diagram and Distance Transform,"* **Proceedings of the 2006 Symposium on Interactive 3D Graphics and Games (ACM I3D '06)**, pp. 109–116, 2006. DOI: [`10.1145/1111411.1111431`](https://doi.org/10.1145/1111411.1111431).
4. Guodong Rong and Tiow-Seng Tan, *"Variants of Jump Flooding Algorithm for Computing Discrete Voronoi Diagrams,"* **4th International Symposium on Voronoi Diagrams in Science and Engineering (ISVD 2007)**, pp. 176–181, 2007. DOI: [`10.1109/ISVD.2007.41`](https://doi.org/10.1109/ISVD.2007.41).
