# Offline 32-bit Vulkan periodic Voronoi and Euclidean distance transform pilot

**Status:** CPU oracle, 32-bit shader-ALU parity, and Vulkan 1.1 SPIR-V compilation verified; physical AMD/NVIDIA GPU timing pending `GPU-VALIDATE` window. No engine runtime settings, shipping shaders, or texture import defaults changed.

This folder implements the Lane-1 (*Material and texture bakery*) exact periodic mask distance and Voronoi feature-transform demonstrator from the [offline GPU mathematics workshop proposal](../README.md). Given a binary mask $M \in \{0, 1\}^{W \times H}$ on a planar or periodic torus lattice $\mathbb{Z}_W \times \mathbb{Z}_H$, it computes at every pixel $i = y W + x$ the exact nearest marked pixel center:

- `site_id`: canonical row-major index $s_y W + s_x$ of the winning marked site (`-1` if the mask has no marked sites),
- `offset_x`, `offset_y`: shortest signed pixel offsets $(\delta_x, \delta_y)$ from the winning periodic site copy to $(x, y)$ (`0, 0` if empty),
- `distance_squared`: exact integer weighted squared distance $w_x \delta_x^2 + w_y \delta_y^2$ (`-1` if empty).

Both compute shaders ([`edt_pass1_32bit.comp`](edt_pass1_32bit.comp) and [`edt_pass2_32bit.comp`](edt_pass2_32bit.comp)) use **pure Core Vulkan 1.1 / GLSL 450 32-bit signed `int` arithmetic** with **zero `GL_ARB_gpu_shader_int64` dependency**.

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

1. **Pass 1 (horizontal rows):** Base costs are zero and $0 \le p < q \le 3W - 1 \le 24{,}575$, so $(q - p)(q + p) \le 24{,}575^2 = 603{,}930{,}625$ and $|N_1| \le 3 \times 603{,}930{,}625 = 1{,}811{,}791{,}875 < \mathrm{INT32\_MAX}$.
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

## 2. GLSL 4.50 negative-modulo hazard

In Pass 2, `entry_cost - prev_cost` is frequently negative (whenever a row has a site near column `x` and an earlier row had its nearest site far from column `x`), making $N_2 < 0$. Under the **GLSL 4.50 Specification (Section 5.9, Expressions)**, integer division `/` truncates toward zero (SPIR-V `OpSDiv`), whereas signed modulus `%` is explicitly **undefined if one or both operands are negative**.

Both shaders therefore avoid `%` completely (`spirv-dis` confirms zero `OpSRem` and zero `OpSMod` instructions in the compiled SPIR-V bytecode) and recover the exact truncating remainder from `/`, `*`, and `-`:

```glsl
int q_div = num / denom;
int rem = num - q_div * denom;
int ceil_q = q_div + (rem > 0 ? 1 : 0);
start = ceil_q + ((rem == 0 && site_id > prev_id) ? 1 : 0);
```

Because `q_div` truncates toward zero and `denom > 0`, `|q_div * denom| <= |num| <= 1,812,575,238 < INT32_MAX`, `rem` lies strictly in `(-denom, +denom)`, and a live negative-control mutation in `oracle_and_jfa_bench.cpp` verifies that flipping the sign of negative `rem` immediately corrupts Voronoi cell boundaries.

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

Verified on Linux x86_64 (`g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -pthread`, 4 CPU worker threads, `12,996` parity cases / `81,861,504` pixels / `327,446,016` integer fields compared with `0` mismatches, `0` `int32_t` overflow events, and `9` live `-DNDEBUG` negative mutations caught; full record in [`results.json`](results.json)):

| Torus size | Pixels | 64-bit CPU (1 thread) | 64-bit CPU (4 threads) | 4T speedup | 32-bit ALU emulator (1 thread) | 32-bit ALU emulator (4 threads) | Output FNV-1a64 checksum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `128 x 128` | 16,384 | 0.982 ms | 0.477 ms | 2.06x | 1.183 ms | 0.523 ms | `0xd1eb2d479bad4d42` |
| `512 x 512` | 262,144 | 16.026 ms | 4.546 ms | 3.52x | 19.638 ms | 5.661 ms | `0x911803acb725c31f` |
| `1024 x 1024` | 1,048,576 | 75.018 ms | 21.679 ms | 3.46x | 86.637 ms | 23.989 ms | `0x2b3318dd88e13fb1` |
| `2048 x 2048` | 4,194,304 | 352.095 ms | 100.603 ms | 3.50x | 382.869 ms | 111.058 ms | `0x18b13c2bd11eb920` |

### Hardware status and reproduction

- **SPIR-V shader validation:** `glslangValidator -V --target-env vulkan1.1` (Glslang `15.1.0`) and `spirv-val --target-env vulkan1.1` (SPIRV-Tools `v2025.1`) pass with zero warnings/errors (`8,404` bytes for `edt_pass1_32bit.spv`, `9,332` bytes for `edt_pass2_32bit.spv`; `spirv-dis` confirms zero `Int64` capability and zero `OpSRem` / `OpSMod`).
- **Godot 4.8 offline probe ([`vulkan_pilot.gd`](vulkan_pilot.gd)):** Verified under headless Godot `4.8.stable` (`--headless --path . --script res://vulkan_pilot.gd`), passing its 64-bit CPU reference self-check and cleanly reporting `SKIPPED_NO_VULKAN_DEVICE` with `"physical_gpu_verified": false` and `"gpu_timing_claimed": false`.
- **Physical GPU status:** CPU & shader-compile verified; physical AMD/NVIDIA GPU timing pending `GPU-VALIDATE` window. When a physical Vulkan hardware window is open, run without `--headless`:

```sh
g++ -std=c++17 -O2 -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench
./oracle_and_jfa_bench --json-out results.json

g++ -std=c++17 -O2 -DNDEBUG -Wall -Wextra -Werror -pthread oracle_and_jfa_bench.cpp -o oracle_and_jfa_bench_ndebug
./oracle_and_jfa_bench_ndebug --json-out results.json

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
