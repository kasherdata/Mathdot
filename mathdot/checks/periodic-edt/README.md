# Exact periodic texture distance (brother's research package)

The opt-in static method `MathdotTexture.distance_squared(mask, width, height, wrap_x=false, wrap_y=false)` provides an exact integer distance-to-nearest-marked-pixel field for an authored binary/byte mask. A tiled texture can use wrap independently on X and Y so decorative borders or effects don't gain artificial seams. This computes distances to sampled pixel centers, not continuous curves, signed distance, topology preservation or a renderer operation. No existing texture preparation, material, shader, import or application default changes.

Source: Felzenszwalb and Huttenlocher, [Distance Transforms of Sampled Functions](https://www.theoryofcomputing.org/articles/v008a019/) (Theory of Computing 8, 2012, DOI 10.4086/toc.2012.v008a019). The submitted research ZIP proposed integer lower-parabola envelopes and three periodic copies; this native implementation is independent, not an import of the supplied script. Three copies are sufficient because an interior query and any site in a periodic dimension differ by at most one neighboring period when measured along the shortest arc. Integer ceiling intersections choose the lower parabola exactly. Separability follows since squared Euclidean distance is the sum of independent axis contributions. Preallocated sites are each inserted and removed at most once per axis pass; runtime O(width×height) and auxiliary scratch O(max(width,height)) plus the output field. Dimensions bounded to 1–8192 and 4,194,304 pixels (output ≤32 MiB). Any nonzero byte marks a site; all-empty valid mask returns -1 for every pixel, invalid shape returns empty. The caller owns normalization, signed usage, texture creation and GPU upload.

## Validation
The submitted archive SHA256 `7afc0e25f2f129e37433c627ddb692283fbce57b67f99172efd534fa784ba51e` contained four regular files, verified ZIP CRCs and exact draft-patch blobs. After review, its self-contained GDScript check ran on official Godot 4.8.6b1d9928d with 2112 cases, 47056 values, seam 49→1, 492 intentional periodic-versus-planar differences. This does not validate native bindings by itself.

The independent compiled C++ oracle exercises every 3×3 binary mask, all four axis modes, 350 random rectangular masks with degenerate axes/densities, and long thin max-axis sparse inputs. 3464 cases and 1,730,504 values, no mismatches. Optimized standalone CPU timings (not native binding, not GPU): 128² both axes ~0.503 ms (direct brute oracle 104.203 ms); 1024² ~46.969 ms; 2048² ~209.380 ms; 8192×512 ~209.936 ms. Timings are a single cloud sample, not a throughput promise.

An independent SciPy 1.17.0 optimized exact Euclidean distance transform on explicitly tiled arrays matched another 5,610,852 output values. At 1024² with both axes wrapping, native O2 measured 47.265 ms for its transform vs 760.133 ms including SciPy tiling and extracting/rounding the center copy. The tiled baseline allocates a 3×3 image; comparison is against that reasonable implementation, not an incumbent Godot API, GPU, or optimal periodic SciPy-specific algorithm. Ordinary planar-native result at 1024² also matched unwrapped SciPy. This validates semantics and identifies practical savings for CPU tile authoring, not a game-frame rendering optimization.

### Checking the signed and binary kernels together

The standalone oracle compares both kernels to direct distances, even with `NDEBUG` defined. A mismatch prints the dimensions, wrap flags (X = 1, Y = 2) and failing pixel index and exits nonzero. To check the failure path, temporarily increment `out[0]` after the first binary transform in the test loop. The very first empty mask must fail with expected −1 and actual 0.

For unit curvature, put −1 at marked pixels and (width − 1)² + (height − 1)² + 1 elsewhere. When a mark exists, its cost beats any background value everywhere. Signed erosion therefore gives the squared distance minus one. In-place dilation of the negated field gives the negative of that erosion. An empty mask returns −1 everywhere while a finite constant field stays constant. The checks include all four wrapping combinations and both single-axis shapes.

A separate 4096-pixel periodic line puts costs 0 and 1 at indices 0 and 2, with all other costs at the allowed maximum. At curvature 10⁹ the first site wins at pixel 1 by exactly one. In the middle copy, rounding both quadratic intercepts to binary64 before subtraction can discard that unit. The row and column tests check every pixel against the direct minimum of the two marked parabolas and the constant background.

Reproduction from engine root:
```
g++ -O2 -std=c++17 -I. -DNDEBUG -Wall -Wextra -Werror mathdot/checks/periodic-edt/oracle.cpp -o /tmp/periodic-oracle
/tmp/periodic-oracle
g++ -O2 -std=c++17 mathdot/checks/periodic-edt/run_transform.cpp -o /tmp/periodic-transform
python3 mathdot/checks/periodic-edt/scipy_compare.py /tmp/periodic-transform
<mathdot> --headless --test --test-case='*PeriodicEDT*'
<mathdot> --headless --path mathdot/checks --script periodic-edt/native_probe.gd
```
## Native validation
Exact source commit `5cde9da029039845a747a37debb7865468308885`, tree `66c6add0d4f2fdf88040de57783a7a2f086c8fae`, compiled as reduced Linux `template_debug` with tests, GDScript and Mathdot (no Vulkan/OpenGL). The build used SCons 4.11.1, `platform=linuxbsd target=template_debug tests=yes optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=no opengl3=no modules_enabled_by_default=no module_gdscript_enabled=yes module_mathdot_enabled=yes module_text_server_fb_enabled=yes module_freetype_enabled=yes module_msdfgen_enabled=yes module_svg_enabled=yes module_godot_physics_3d_enabled=yes module_godot_physics_2d_enabled=yes disable_path_overrides=no scu_build=yes scu_limit=4 -j4`, elapsed 4m50s. Binary SHA256 `4933dd33b1e3b3b0c96e8fab25c201e2dda6b16f7532a07257e211249d13ff0d`.

`--test-case='*Mathdot*Texture*'` passed all three targeted native cases: two new EDT cases and the unchanged texture color/contrast regression (18,456 assertions, zero failures). Actual public GDScript API passed 2,112 exhaustive/random cases, 33,088 compared values, 16,384 exact full-axis checks, correct invalid input handling and 2048² maximum-size exact periodic corner case in 204.057 ms in the unoptimized build. The latter timing is an illustrative single sparse-mask debug measurement, not directly comparable with the earlier dense-mask optimized benchmark. Three invalid-input error diagnostics in the probe are intentional; exit 0. Official Godot 4.8 correctly fails the native API probe with missing method, exit 1, after parsing it.

No full renderer-enabled editor build, broad engine suite, application playthrough or GPU/device performance or image quality claim is made. The review is not merged into stable.
