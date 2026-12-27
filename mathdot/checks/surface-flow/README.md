# Brief 134: surface vorticity (optional native CPU class)

**Status:** standalone numerical core validated; Godot wrapper syntax-compiles;
actual ClassDB runtime and renderer demonstrations pending. Do not treat this as
a renderer optimization or a physically complete fluid simulation.

The discrete streamfunction Poisson equation is assembled on indexed triangles.
A deterministic sparse minimum-degree LDL transpose factorization pins vertex
zero and is reused for all four Runge-Kutta stages (and diagnostic solves).
The velocity is N cross grad psi, evaluated per triangle without a global
tangent frame. The face contribution to the advection Jacobian is integrated
to each of its three vertices, with diagonal lumped mass. On a consistently
oriented closed mesh, the weighted advection form is skew-symmetric by edge
cancellation. Hence the semi-discrete energy and total spin are invariant,
and the anticipated-vorticity term is a negative enstrophy dissipation
operator; finite-step integration does not exactly preserve either invariant.

## Reproduce

From engine root (Python dependencies numpy and scipy):
```sh
g++ -O2 -std=c++17 -Imodules/mathdot mathdot/checks/surface-flow/oracle.cpp -o /tmp/surface_oracle
OPENBLAS_NUM_THREADS=1 SURFACE_ORACLE=/tmp/surface_oracle python3 mathdot/checks/surface-flow/check.py
godot --headless --path mathdot/checks --script surface-flow/probe.gd
```
The final command requires a Mathdot build containing this class.

The independent Python implementation assembles stiffness through each
triangle's embedded coordinate Jacobian and inverse Gram matrix, uses SciPy
pivoted sparse LU, and evaluates the face advection integral directly from
physical face gradients and velocity. The C++ core derives stiffness from
cotangents and the advection from the expanded vertex determinant. The
tests include a smooth nonaxisymmetric field for 1,000 steps, with and
without anticipated vorticity, and a sphere's analytic solid-rotation solution.

Measured on the cloud CPU using the standalone optimized core:

- 42 and 162 vertices, 1,000-step evolution vs independent oracle: maximum
  absolute spin difference below 2.6e-14.
- Up through 2,562 vertices (5,120 faces), Poisson solution vs oracle:
  maximum absolute discrepancy below 3.8e-14; face velocity and masses also
  agreed within 1e-9 and 1e-12.
- Across 8 runs of 1,000 steps each, largest relative energy drift 5.4e-14,
  largest absolute total-spin drift 2.6e-14. With no anticipated term,
  enstrophy stayed within 0.1%; with it, enstrophy declined.
- Unit sphere analytical streamfunction psi=z with spin=2z: relative
  nodal L2 errors 0.6534%, 0.1458%, 0.03184%, 0.007411% as mesh subdivides.
- 2,562 vertices: sparse setup ~0.42 s, stepping ~1.8–1.9 ms per step
  on this CPU; excludes engine script bindings and unrelated game work.
- Negative tests reject invalid winding, missing face, too-large step and
  anticipated coefficient outside allowed range while retaining prior state.
- See results.txt for complete recorded data. Results are for the selected
  smooth field, not arbitrary chaotic motion, real game content or a
  demonstration that a visual speckle artifact disappears.

## Limits

Fixed geometry only, connected closed oriented manifold with Euler
characteristic 2 (no harmonic circulations through handles), welded seams,
no global geometric self-intersection checking. Setup rejects very thin
triangles and caps sparse factor work/storage. Input size cap 20k vertices
does not promise every mesh at that size will factor under the limits.
Timestep guard evaluates velocity at every RK stage and rejects if travel
exceeds a quarter of the minimum triangle altitude; additionally rejects
nonfinite results, local energy drift above 1e-5 relative, or enstrophy
increase above 1e-5 relative. Callers should reduce the timestep when false
is returned. Both guards are numerical checks, not a general stability proof.
No guarantee of bit-for-bit cross-platform output.

## Native ClassDB validation on Linux

A test-only combined checkout at exact stable base 22a7f8389b625ae0a6a844e0c510ef3db15f8c37 compiled both new modules from the byte-identical review-branch sources and registered both classes. This does not merge either branch into the other or stable.

Build command (SCons 4.11.1):
```
python3 -m SCons platform=linuxbsd target=template_debug optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=no opengl3=no modules_enabled_by_default=no module_gdscript_enabled=yes module_mathdot_enabled=yes module_text_server_fb_enabled=yes module_freetype_enabled=yes module_msdfgen_enabled=yes module_svg_enabled=yes module_godot_physics_3d_enabled=yes disable_path_overrides=no scu_build=yes scu_limit=4 -j6
```

The runtime SHA-256 was `784603f00a1b948c0990d404993b96e980fa625aa41b29f5e6fcd811cfe8f327`. For a clean test project, use config version 5, set `physics/2d/physics_engine="Dummy"` in the project physics section, and populate `.godot/global_script_class_cache.cfg` with `list=[]`. Run each GDScript via the built binary with `--headless --path <test-project> --script <fixture>`. The build is headless and reduced: no hardware rendering, 2D physics, full editor or ARPG playthrough validation. Existing integrated native API smoke probes for matchups, linear regex (10 regression groups), and scent tracker each exited zero.

Native surface-flow probe returned exit 0: asymmetric tetra, 1,000 steps, max relative energy drift 0.0 at script precision, spin genuinely evolved, face velocities tangent, oversized step rejected transactionally. Independently generated 642-vertex irregular body fixture returned exit 0: 1,000 steps, max absolute spin error 3.5e-13 against independent FEM+SciPy LU, max relative energy drift 1.505e-11, mass-weighted spin residual 0.0 at script precision, enstrophy ratio 0.93031339740582, elapsed 3879.858 ms in unoptimized debug native runtime. Geometry rounded to float32 before the independent reference to match Godot Vector3.

Reproduce the larger fixture:
```
python3 mathdot/checks/surface-flow/generate_native_fixture.py /tmp/surface-reference.json
<mathdot-binary> --headless --path mathdot/checks --script surface-flow/probe_reference.gd -- /tmp/surface-reference.json
```
