# Deadline-conditioned wandering (#133)

An optional native reference-counted class, not a navigation replacement. Given
the base transition matrix P and final allowed goals, h(t,i) is the probability
of success from state i at time t. Bayes' rule gives P*(i,j)=P(i,j) h(t+1,j)/h(t,i).
Using log-sum-exp rather than a single row-wide scale prevents false impossible
states when probabilities differ by hundreds of orders of magnitude.

The user controls graph legality, RNG, timing, and actual movement. The output
is a state ID, not a movement command. Rows may sum below one to model
survival or danger penalties; the resulting conditioned walk is sampled among
surviving walks that arrive on time. Identical input variates reproduce the
same path for a fixed build and table. There is no claim of bit-identical
transcendental functions across platforms.

Validation commands from engine root:
```
g++ -O2 -std=c++17 mathdot/checks/deadline-walk/oracle.cpp -o /tmp/deadline_oracle
/tmp/deadline_oracle
godot --headless --path mathdot/checks --script deadline-walk/probe.gd
```

The first oracle enumerates every finite path independently of the recurrence:
1,000 random directed graphs (including zero-edge rows, repeated destinations,
multiple goals, sub-probability rows and zero-step horizons), 32,838 checks,
maximum absolute probability error 7.77e-16. A 400-step chain of 1e-200
probability transitions is represented by log probability -184206.807 rather
than underflowing to zero.

The second fixture exercises the actual ClassDB script entry, legal movement
and 2,000 seeded arrivals on a wall-constrained map, plus identical seed replay.

The same compiled C++ sampler used by the binding was separately exercised on
that 20-by-20 blocked grid: 2,000 completed walks plus exact replay, 300,150
legal transitions, 2.608 ms setup and 0.102 microseconds per sampling step
on the cloud CPU in the optimized standalone test. This is not a measurement
of GDScript binding overhead or full engine runtime. The script fixture was
parse-checked under official 4.8; it correctly reports the class absent there.

## Native ClassDB validation on Linux

A test-only combined checkout at exact stable base 22a7f8389b625ae0a6a844e0c510ef3db15f8c37 compiled both new modules from the byte-identical review-branch sources and registered both classes. This does not merge either branch into the other or stable.

Build command (SCons 4.11.1):
```
python3 -m SCons platform=linuxbsd target=template_debug optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=no opengl3=no modules_enabled_by_default=no module_gdscript_enabled=yes module_mathdot_enabled=yes module_text_server_fb_enabled=yes module_freetype_enabled=yes module_msdfgen_enabled=yes module_svg_enabled=yes module_godot_physics_3d_enabled=yes disable_path_overrides=no scu_build=yes scu_limit=4 -j6
```

The runtime SHA-256 was `784603f00a1b948c0990d404993b96e980fa625aa41b29f5e6fcd811cfe8f327`. For a clean test project, use config version 5, set `physics/2d/physics_engine="Dummy"` in the project physics section, and populate `.godot/global_script_class_cache.cfg` with `list=[]`. Run each GDScript via the built binary with `--headless --path <test-project> --script <fixture>`. The build is headless and reduced: no hardware rendering, 2D physics, full editor or ARPG playthrough validation. Existing integrated native API smoke probes for matchups, linear regex (10 regression groups), and scent tracker each exited zero.

Native deadline-walk probe returned exit 0: 2,000 seeded runs + exact replay reached the goal, 300,150 legal transitions. Clean rerun table setup 5.536 ms, entire sample/legality/replay loop 438.162 ms (~1.46 microseconds per step, including GDScript binding/validation). Base log probability -10.5156294607522. Also passed exact conditional weights 1/3 and 2/3 for known graph, base probability 0.75, invalid uniform boundary, unreachable terminal state, and finite log probability for a 400-step rare chain.
