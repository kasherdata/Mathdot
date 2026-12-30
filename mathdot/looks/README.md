# Ready-made looks

A new Environment in Godot has no indirect light, no shading in corners, no glow and a
straight tone curve that cuts bright colors off. These two files turn on what Godot already
has. They work in official Godot 4.8 too.

1. Copy `realistic.tres` or `painted.tres` into your project.
2. Select the **WorldEnvironment** in your scene and drag the file onto its **Environment**.
3. In Mathdot, also set **Project Settings > Rendering > Mathdot > Final Picture > Look** to
   **Film** for the realistic one, or **Painted** for the painted one.

`realistic.tres` uses SDFGI, which is the expensive part. Turn it off if you bake lightmaps.
