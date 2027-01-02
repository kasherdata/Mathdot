# Mirrored side-compression CPU FEM replay, not native solver

Source-only extension. Exact strong (8.0 anchor, 252 accepted samples/4.2 s) and weak (0.2 anchor, 960 accepted samples/16 s), both unchanged accepted coordinates. Strong and weak first 252 have bit-identical step/time/plate schedules; no fictitious long strong hold. Produce one 252-frame comparison and separate full weak 960-frame film from the same captures. No simulation, interpolation or duplicate render required. These are the exploratory **1.10R per-axis cap slide** traces (71.5 mm), NOT the requested original 0.50R limit which was infeasible. One right pad solved, left exact reflection across world x=0; symmetric frictionless *represented* case only. Both strict skin-edge max gates fail; stronger case visible dome max 3.108x, weaker dome max 1.3238x but >1.4x cap edges and slow settling. Per-frame labels report actual complete skin max incl cap. Do not equate numerical accepted steps with visual pass or completed engine feature.

Right pad raw local source x plus 70.2 mm exact center, reflected world x gives left. Source world (x,y,z) maps to Godot (x,z,-y), determinant +1. Right face winding reversed for Godot clockwise; left additionally reverses for reflection. Original 512 faces each, no position smoothing. Both uploads checked. Actual rigid finite plate bounds source x=±inner to ±(inner+.02), y=±.125, z=0...125 mm. Gray visual holder spans exact source xy bounds ±.25, its surface is z=0; below-plane thickness illustrative. Both plate boxes fully opaque, kept in original positions. Fixed symmetric camera has zero yaw, avoids projected horizontal overlap between pads and side plates and retains finite holder. Neutral gray geometry, no character anatomy, all frames labeled as CPU FEM playback (not native Mathdot physics or real-time FPS).

Prepare from pinned trace and mesh:
    python prepare.py strong-positions.npz weak-16s-positions.npz fixture-4.json project
Stock headless check:
    godot --headless --path project -- check
Stock official Godot 4.8 binary SHA256 282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a, full Engine.hash 6b1d9928daae3867beddb1110a99468b4b09cf34.
Stock headless passed all 1212 frames / 981,720 represented vertices (both mirrored skins uploaded), source maximum wrong-side=0 and cap-plane error=0. Float32 coordinate max error 7.44799e-9 m. Verified reflected readback normals within 7.495e-5 length after Godot normal storage, no incorrect winding. Max source per-axis slide .0675999976 m. Not independently solved left side, no new proof of self-contact or continuous collision.

After authorization for actual hosted displayed Forward+ Vulkan only:
    for key in strong weak; do
      DOTS_ARTIFACT_DIR="/absolute/renders/$key" xvfb-run -a -s "-screen 0 960x540x24 -nolisten tcp" "$DOTS_STOCK_GODOT" --path project --rendering-method forward_plus --rendering-driver vulkan --audio-driver Dummy --resolution 960x540 -- "$key"
    done
    python audit_film.py project /absolute/renders /absolute/audited

Both full raw manifests/PNG hashes and videos audited before bounded retained original PNG selection. Frame rate 60fps is reproduction of source time not benchmark. No new CI, push, display render or PC use. All source/derived hashes in prepare.py / trace.json.
