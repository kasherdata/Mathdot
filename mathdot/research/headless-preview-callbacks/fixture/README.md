# Headless preview callback and retained-resource regression

In the normal headless display driver, EditorResourcePreview.start() returns without starting a worker. On unmodified code, requests still entered the queue; edited resources remained strongly referenced for the lifetime of the preview singleton and callbacks never fired. The fix completes those requests asynchronously with the documented unavailable-preview result (both texture references empty), preserving path/edited-instance ID and userdata. The graphical editor path is identical to the old path. No singleton removal, import changes or GPU preview changes.

Run this synthetic fixture from a fresh copy and isolated user/editor profile with a matching Mathdot editor build:

```
godot --headless --editor --path <copied-fixture>
```

It creates 256 synthetic resources, each with a 256 KiB payload, queues two requests for each plus three path requests, drops its own resource references and checks for 515 deferred callbacks exactly once, original path/ID, empty preview textures, and no retained weakrefs. It does not alter or read any user assets.

Matched actual native Linux editor builds with identical other features; before candidate SHA-256 1a90679c625d9199ecf6a72b4880666fe925d442f2d6381472995899dec98f5a, after a5c1a420a318666c4fe8cd0ee444fccae4ab39f70e8682fff88c88638c769142. Before: exit 1, 0/515 callbacks, 256 retained refs, 771 failures; OS static memory baseline 495008284 B, after 562715606 B. After: exit 0, 515/515 callbacks, 0 retained refs, zero failures; baseline 495009408 B, after 495534314 B. Avoided retained growth about 67.18 MB (64.1 MiB) in this synthetic case. Single-process peak RSS measured via Python resource.ru_maxrss 904440→838884 KiB; no extrapolation to general workloads or GPU memory. No actual graphical editor in cloud; only the headless branch of the code changed. Separate isolated graphical confirmation and default-only build recommended before production merge.
