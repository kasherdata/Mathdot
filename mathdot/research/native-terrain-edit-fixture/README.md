# Fixture-only heightfield grid edits

A Godot 4.8 EditorPlugin test, no native C++ patches or MCP endpoint. Fixed
script-local synthetic scene has two CollisionShape3D nodes sharing one original
4×3 HeightMapShape3D. Capture snapshots bounded cell arrays, both native
shape/node IDs, exact fixture root and editor history version. Local monotonic
revision invalidates on scene, history and version signals; current projection
must still match on apply. One typed batch of at most four distinct cell
operations supports x/z integer coordinates; exact expected float32 stored
height represented as float; finite float replacement within [-4,4]. No
arbitrary paths/properties/methods, no file writes. Native resource is duplicated
detached, new float32 array assigned to the duplicate, native UndoRedoManager
commits only Target.shape in one action. Control retains the original unchanged.
The native PhysicsServer3D shape data reports exact width/depth/heights and
min/max. Stock editor shortcuts validate exact-reference undo and redo.

Run python run.py /trusted/local/godot (or default PATH godot). The runner
copies the fixture into a disposable directory with fresh editor settings and
checks exit, marker and absence of errors. No actual user project is read.
Verified actual stock Godot 4.8.stable.official.6b1d9928d, 26 checks passed.

Limits: exact bounded projection not general content/revision or scene graph
identity; callback invalidation covers editor history/scene changes, and direct
current value changes are detected, but unobserved direct edits that restore
values before compare are not distinguished. Copy-on-write validation
preflights and checks postcondition, seals fixture service if postcondition
fails; does not claim atomic recovery from arbitrary postcommit errors. No saved
edits; no runtime collision query, render mesh, terrain streaming, physical
simulation, production asset, GPU performance or installed client validated.

Root independently ran exact final fixture on native Mathdot material-review SHA256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881, 26/26, exit0, no ERROR.
