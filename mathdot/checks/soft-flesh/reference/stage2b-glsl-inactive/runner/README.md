# Isolated actual Godot Vulkan compute diagnostic runner

**Status locally: parser and schema controls passed, actual Vulkan dispatch UNRUN.** This source-only runner is separate from all Mathdot engine/shared renderer/game paths. It consumes the exact standalone shader and fixture manifest in the parent directory. It is not a fixture simulation, not active-contact support, not a soft-pad result. It requires the actual native RenderingDevice and fails without one. Output artifacts are explicitly distinguished from schema-only receipts.

## Supported real/software Vulkan run

Use Godot/Mathdot 4.8 with Vulkan and a real display server (an Xvfb virtual display works where available). This project has no game scene and the runner uses a local device, but Godot 4.8's actual RenderingServer.create_local_rendering_device requires a non-headless rendering backend. Do NOT use --headless for actual compute. On a Linux machine with an already installed Mesa lavapipe ICD and Xvfb:

    cd mathdot/checks/soft-flesh/reference/stage2b-glsl-inactive
    GODOT=/path/to/godot-or-mathdot
    export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json
    test -r "$VK_ICD_FILENAMES"
    xvfb-run -a -s '-screen 0 640x480x24 -nolisten tcp' "$GODOT"       --path "$PWD/runner" --display-driver x11 --rendering-driver vulkan       --rendering-method forward_plus --audio-driver Dummy       --script res://run_fixture.gd -- --out="$PWD/actual-result.json"

ICD filename is distribution-specific; use the real installed lavapipe manifest, or omit the environment override on an authorized real GPU/display. A supported software Vulkan environment, actual Godot build and a working virtual display are all prerequisites. If unavailable, do not report a pass. No CI setup or hardware access is performed by this runner. Output file includes actual device name/vendor, display, renderer/driver, Godot version, source and actual Godot-compiled SPIR-V hash, per-case raw status and output hex, per-case numeric comparison and actual dispatch counts. Success requires 43 real dispatches, 28 verified numeric accepts and 15 verified transactional refusals. Exit 0 = all checks pass, 1 = failed schema/compile/dispatch/verification, 2 = unsupported actual renderer/device. The pinned input hashes prevent a different shader or fixture response from counting as acceptance. Use optional --fixtures and --shader only for deliberately staged copies with identical actual-mode content; --schema-only accepts other manifest paths for negative controls.

The actual loop compiles the provided GLSL through RDShaderSource.source_compute and RenderingDevice.shader_compile_spirv_from_source(...,false), verifies compute compilation status and actual bytecode, creates shader and compute pipeline, and creates four separately allocated storage buffers per case. Four RDUniforms bind slots 0–3 in set0. Exactly one compute workgroup (1,1,1), explicit compute barrier, compute_list_end, local submit/sync, then actual buffer_get_data on status and output. Synchronous readback is diagnostic only: source RenderingDevice::buffer_get_data in servers/rendering/rendering_device.cpp:1356–1384 stalls all frames. No live per-substep integration. All RIDs and local device are freed. No shader source load/import shortcut, fake CPU fallback, fabricated results, or acceptance without dispatch.

Verification requires exact expected status/generation and valid stage/node; every refusal must return original 384-byte output sentinel unchanged. Every accepted status must satisfy finite numbers, exact hard base normal, zero padding and forbidden reaction channels, strict actual represented halfspace/holder/travel endpoints, numeric tolerances (position 2e-6 m, velocity 2e-4 m/s, force-only reaction 5e-7 Ns) against independent CPU references, and independent direct scalar equation for unselected upper DOFs from actual input records. The runner's float endpoint checks use binary32 readback and double scalar arithmetic; this is a diagnostic comparison, not proof of floating-point interval safety. No actual active collision is attempted; 15 refusal fixtures are deliberate and not losses. Parent README describes unsupported scope.

## API verification and local receipts

Official class docs in the checked Mathdot/Godot source: doc/classes/RenderingServer.xml (create_local_rendering_device; note null with OpenGL/headless), doc/classes/RenderingDevice.xml (shader compilation, storage buffers, uniform_set_create, compute list dispatch, barrier, submit/sync for local devices, buffer_get_data, free_rid), doc/classes/RDShaderSource.xml (source_compute/language), doc/classes/RDShaderSPIRV.xml (compile_error_compute/bytecode_compute), doc/classes/RDUniform.xml (binding/storage uniform/add_id), doc/classes/DisplayServer.xml (get_name reports headless).

Installed Godot 4.8 stable official parser and schema-only entry passed 43 records (28 expected-success, 15 expected-refusal), **zero actual dispatches and zero verified actual cases**. Negative manifest controls rejected duplicate generation, malformed hex, changed tolerance, and missing independent expected output, each exit1; actual-mode headless guard exit2, zero dispatches. Local Vulkan loader probe in parent compile result had VK_ERROR_INCOMPATIBLE_DRIVER (-9), so actual compute was not executed. Parser/schema/guard logs are in this folder; scratch-specific paths in text logs replaced with a placeholder.

Reproduce portable parser/schema controls on installed Godot without GPU:

    python3 schema_controls.py --godot godot

Or individually:

    godot --headless --path runner --script res://run_fixture.gd --check-only
    godot --headless --path runner --script res://run_fixture.gd -- --schema-only --out=/tmp/stage2b-schema.json

Run these from stage2b-glsl-inactive for the direct commands; schema_controls.py resolves its own project path and uses temporary XDG caches, mutates only test copies of the manifest, and checks every exit/result. Schema-only does not create a RenderingDevice, compile a shader, dispatch, or report any verified actual cases.
