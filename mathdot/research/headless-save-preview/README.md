# Headless scene save / preview regression

A command-line editor has no rendered viewport to read back. The previous scene-save path attempted dummy texture readback during thumbnail creation, emitting an error despite saving correctly. The narrowly scoped fix skips preview generation when in command-line editor mode; it retains the existing native scene-save and dependency behavior.

Run this tiny fixture from a new copy and isolated editor profile using the matching Mathdot build:

```
godot --headless --editor --path <copied-fixture>
```

The plugin verifies the initial transform; modifies the selected fixture node; checks the file has not changed before explicit native save; saves; loads a fresh PackedScene with cache ignored; checks the persisted transform. It exits after 4 checks. Stable SHA-256 8edc8078e8ba66ec73152dd7369d10e5a306269a5c4fa7104c86e7b3f08253c3: 4/4 but error `Parameter "t" is null` from dummy rendering texture readback. Default-only candidate SHA-256 9e4cc6bc8daea62bea2474b8e838ab2e63477d6b9f974f98ff20e09509e5ab2b: 4/4, exit 0, no errors. Fresh isolated projects/profiles, Linux headless. Normal graphical editor and GPU not tested. This is a save correctness regression, not a claimed visual improvement.
