# Four existing N4 fixed-cap gravity traces – actual official Godot playback source

No new simulation or new rendered evidence. Exact archived 480 sampled states: 120 each, 60Hz source times 1/60 through 2s. Source NPZ metadata cpu_fixed_cap_FEM_positions_v1 explicitly distinguishes nh_lean, linear_lean, nh_inverted, linear_inverted. **The lean traces are not 75 degrees:** actual gravity local vector [9.81,0,0] is precisely tangential (90° to outward cap normal). Inverted gravity [0,0,9.81] is outward normal. The model is fixed-cap, not moving holder; no new pressure/contact/load claims. The linear control and nonlinear Neo-Hookean cases retain their actual respective raw data. Do not invent a 75° angle, rotate time-varyingly, or smooth differences away.

All positions are copied as binary64, source step/time included, exact byte-level roundtrip. Display uses fixed proper rigid signed-permutation basis to put original gravity down. Tangential: source +X→world −Y, +Y→−Z, +Z→+X, vertical holder facing +X. Inverted: +X→+X, +Y→+Z, +Z→−Y, overhead holder facing down. Both determinant +1, orthonormal, local gravity maps to world [0,−9.81,0]. This is a constant display coordinate change, not extra deformation. Stock Godot headless verifies both bases, all 480 actual original index/position arrays and mesh readbacks (194,400 nodes total), max coordinate roundoff 3.72264e−9 m, exact cap drift 0 in all four, min source local z=0. Source boundary faces (512) exact, normals recomputed for lighting only, no geometry inflation or retessellation. Finite gray mount visually represents the z=0 anchor plane, not a simulated support model. Same one fixed orthographic camera and lights for all four cases.

Generate from pinned source:
    python prepare.py n4-positions.npz fixture-4.json traced-root-result.json project
Exact official Godot binary SHA256 282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a, Engine.hash 6b1d9928daae3867beddb1110a99468b4b09cf34.
Stock headless check:
    godot --headless --path project -- check
After approved actual software-Vulkan hosted display, on pinned official Godot engine only:
    for key in nh_lean linear_lean nh_inverted linear_inverted; do
      DOTS_ARTIFACT_DIR="/absolute/renders/$key" xvfb-run -a -s "-screen 0 960x540x24 -nolisten tcp" "$DOTS_STOCK_GODOT" --path project --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --resolution 960x540 -- "$key"
    done
    python audit_film.py project /absolute/renders /absolute/audited
Actual PNGs only. Two films of 120 actual frames / 2s each (per load, nonlinear left and linear right), at 60fps playback, not measured simulation/frame performance. Verify all image hashes/metadata and encoded frame counts before retaining selected raw indices 0, 1, 5, 14, 29, 59, 89, 119. No hosted workflow, CI, PC or branch change from this delivery. Stock rendering is not Mathdot-native solver implementation.
