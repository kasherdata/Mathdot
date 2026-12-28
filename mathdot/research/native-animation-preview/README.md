# Native fixed animation preview/inspection fixture

This original fixed two-bone Skeleton3D and one-track-pair AnimationPlayer scene is loaded only from its exact known resource path and checked against its fixed SHA-256 before instantiation. No caller-specified scene, clip, script, property, method, resource path, or arbitrary input. The only allowed clip is Preview: one second, linear root Y translation (0 to 1) and quarter-turn root Z rotation (identity to +90°). Tip is attached at local +X offset. No animation events or scripts in scene. Two sessions are independent native scene instances, with a manually clocked AnimationPlayer; no keyboard/mouse/global input, networking, editor launch or user projects.

The local session takes only its own exact instance ID, monotonically increasing request sequence, and typed seek time in [0,1] or forward step in (0,.25] constrained to duration. Maximum 32 accepted requests per session. No unknown operation, nonfinite or wrong numeric type, stale or wrong session, or closed-session change. Invalid inputs do not change pose or sequence. Native `AnimationPlayer.play("Preview")` is called only during fixed fixture opening. Native seek with update and native advance produce actual Skeleton3D pose; `force_update_all_bone_transforms` refreshes the pose before readback. The result includes sequence, native time, root local position and quaternion, tip local position and global-to-skeleton origin. These are local synthetic observations, not a general command server, authorization boundary, or arbitrary game control. No GPU or rendered image is tested.

The independent analytic oracle at time t has root position (0,t,0), rotation about Z by pi*t/2 and tip position (cos(pi*t/2), t+sin(pi*t/2), 0). The test validates actual native transforms, including forward native advance, backwards seek, two independently active sessions, no implicit advancement during process frames, exact stale-request refusals, request cap and close. Both original file bytes and other session pose stay unchanged.

## Reproduce

Run with a fresh copy and isolated profile:

```
XDG_DATA_HOME=<new>/data XDG_CONFIG_HOME=<new>/config XDG_CACHE_HOME=<new>/cache godot --headless --path <fixture-copy> --script preview.gd
```

Use the committed fixture scene as-is. `generate.gd` is the original generator for a standalone fresh copy; regeneration can produce different resource IDs, so deliberately review/change the fixed hash in preview.gd before testing regenerated fixture. Actual native official Godot4.8.stable.6b1d9928d: 54/54 checks, exit0, no errors, maximum pose error 1.2287812e-7 (mixed maximum of position distance, time and quaternion dot residual). This is actual native playback/seek pose verification, not skinned mesh deformation, visual preview, editor save or MCP transport.

Second independent fresh-copy run: identical 54/54, exit0, no ERROR and max pose error 1.2287812e-7. Scene SHA256 7553652a2623b0da2e41b896aeed30b5c8f358cb7d05ef4dad68bde63581b7ff; preview script SHA256 c8f6e107028ece15deb8603ef543d95d4c06926a458c24f6511b2b7dc0a28932.

Root independently ran the original fixed scene on native Mathdot material-review SHA256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881: 54/54, exit0, no ERROR, same max pose error 1.2287812e-7.
