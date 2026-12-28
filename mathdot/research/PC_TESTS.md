# Mathdot PC test projects

Pull the ordinary `mathdot-4.8` branch to get all four standalone rendering experiments. No special engine build required for these four tests. Open the listed `project.godot` in Godot 4.8 or Mathdot and run it. The demos intentionally do not change any production renderer defaults or game assets.

| Project | Path under mathdot/research | What it compares |
|---|---|---|
| Character Focus | frontier-rendering-labs/character-focus/project.godot | Adaptive isolated portrait supersampling, background workload and optional VRS |
| Procedural Veins | frontier-rendering-labs/procedural-veins/project.godot | Point, sampled, analytical and mipmapped procedural material |
| Reciprocal Cavity | frontier-rendering-labs/reflection-cavity/project.godot | Scalar reflection approximation, numerical reference and interval |
| Angular Glint | frontier-rendering-followup/angular-glint-lab/project.godot | Fourier4, rational AR4, explicit material tag and direct reference; highlight-width slider |

Each folder contains its documented controls or test scripts. The CPU research scripts and reproducible numerical results are also included. Headless startup/parser checks passed, but actual graphics-driver compilation, visual comparison and GPU performance are still required. The scalar cavity and glint experiments are not physical directional reflection or complete hair rendering.

Engine-level experimental features remain on explicitly named review branches until their validation gates are satisfied. Test projects requiring candidate engine APIs must use the matching review-branch engine. This index will be maintained as new standalone projects are added.
