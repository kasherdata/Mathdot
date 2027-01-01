# Pictures of character marks on a realistic character

`project/real.gd` draws marks on a skinned character from the play camera, close up, running or talking; `go.sh key=value...` starts it with software Vulkan. Paths inside expect the project at `/tmp/rc`.

1. From Microsoft Rocketbox (MIT, https://github.com/microsoft/Microsoft-Rocketbox): `Female_Adult_15.fbx` as `plain.fbx`, `Female_Adult_15_facial.fbx` as `char.fbx`, `f_run_neutral_01.max.fbx` as `run.fbx`, `f_gestic_talk_neutral_01.max.fbx` as `talk.fbx`, textures in `tex/`.
2. Copy the module's `demo/` scripts and shaders to `ours/` (and Dots' commit 556130d5 to `dots/`, for which `base.gdshader` is the opted-in material).
3. Import once with `--headless --import`, make `out/`, then for example:

       ./go.sh kit=ours view=chest anim=run out=x "marks=mud,Bip01 Spine2,0.1,0,0.15,0.22,-0.5,0,-1;soak,0.48"

For the talk skin, build review/claude-talk-skin-hair with this module, set `mathdot/skin/real_size=true` and add `skin=1 fbx=char anim=talk view=face light=lamp`.
