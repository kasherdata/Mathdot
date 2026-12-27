# Exact periodic texture distance (brother's research package)

The opt-in static method `MathdotTexture.distance_squared(mask, width, height, wrap_x=false, wrap_y=false)` provides an exact integer distance-to-nearest-marked-pixel field for an authored binary/byte mask. A tiled texture can use wrap independently on X and Y so decorative borders or effects don't gain artificial seams. This computes distances to sampled pixel centers, not continuous curves, signed distance, topology preservation or a renderer operation. No existing texture preparation, material, shader, import or application default changes.

Source: Felzenszwalb and Huttenlocher, [Distance Transforms of Sampled Functions](https://www.theoryofcomputing.org/articles/v008a019/) (Theory of Computing 8, 2012, DOI 10.4086/toc.2012.v008a019). The submitted research ZIP proposed integer lower-parabola envelopes and three periodic copies; this native implementation is independent, not an import of the supplied script. Three copies are sufficient because an interior query and any site in a periodic dimension differ by at most one neighboring period when measured along the shortest arc. Integer ceiling intersections choose the lower parabola exactly. Separability follows since squared Euclidean distance is the sum of independent axis contributions. Preallocated sites are each inserted and removed at most once per axis pass; runtime O(width×height) and auxiliary scratch O(max(width,height)) plus the output field. Dimensions bounded to 1–8192 and 4,194,304 pixels (output ≤32 MiB). Any nonzero byte marks a site; all-empty valid mask returns -1 for every pixel, invalid shape returns empty. The caller owns normalization, signed usage, texture creation and GPU upload.

## Validation
The submitted archive SHA256 `7afc0e25f2f129e37433c627ddb692283fbce57b67f99172efd534fa784ba51e` contained four regular files, verified ZIP CRCs and exact draft-patch blobs. After review, its self-contained GDScript check ran on official Godot 4.8.6b1d9928d with 2112 cases, 47056 values, seam 49→1, 492 intentional periodic-versus-planar differences. This does not validate native bindings by itself.

The independent compiled C++ oracle exercises every 3×3 binary mask, all four axis modes, 350 random rectangular masks with degenerate axes/densities, and long thin max-axis sparse inputs. 3464 cases and 1,730,504 values, no mismatches. Optimized standalone CPU timings (not native binding, not GPU): 128² both axes ~0.503 ms (direct brute oracle 104.203 ms); 1024² ~46.969 ms; 2048² ~209.380 ms; 8192×512 ~209.936 ms. Timings are a single cloud sample, not a throughput promise.

An independent SciPy 1.17.0 optimized exact Euclidean distance transform on explicitly tiled arrays matched another 5,610,852 output values. At 1024² with both axes wrapping, native O2 measured 47.265 ms for its transform vs 760.133 ms including SciPy tiling and extracting/rounding the center copy. The tiled baseline allocates a 3×3 image; comparison is against that reasonable implementation, not an incumbent Godot API, GPU, or optimal periodic SciPy-specific algorithm. Ordinary planar-native result at 1024² also matched unwrapped SciPy. This validates semantics and identifies practical savings for CPU tile authoring, not a game-frame rendering optimization.

Reproduction from engine root:
```
g++ -O2 -std=c++17 mathdot/checks/periodic-edt/oracle.cpp -o /tmp/periodic-oracle
/tmp/periodic-oracle
g++ -O2 -std=c++17 mathdot/checks/periodic-edt/run_transform.cpp -o /tmp/periodic-transform
python3 mathdot/checks/periodic-edt/scipy_compare.py /tmp/periodic-transform
<mathdot> --headless --test --test-case='*PeriodicEDT*'
<mathdot> --headless --path mathdot/checks --script periodic-edt/native_probe.gd
```
The native API probe and native engine regression cases are supplied; native runtime results will be recorded after a successful build. No core renderer/GPU performance or output quality is claimed.
