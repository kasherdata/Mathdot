# Living Faces — opt-in Mathdot module

**Native Forward+ rendering and linked native runtime were not available in this cloud.** Native translation units compiled and the independent core ran; stock Godot 4.8 ran the explicitly opted-in reference implementation on actual MeshInstance3D blend-shape instances and SkeletonModifier3D callbacks. The CPU film projects geometry evaluated from recorded actual stock Godot mesh coefficients, not a Godot screenshot. The fixture is a deliberately plain, planar cartoon teaching face, not acceptable evidence of photorealism or legible silent speech on a real character.

## Runtime

Add `MathdotLivingFace3D` as an opt-in child of a Skeleton3D, after authored head animation. Nothing is modified by merely compiling the module. Bind only the meshes for which this node owns facial control. The node sets per-instance values, never the shared ArrayMesh or material. Configure a dictionary from canonical ARKit names to your blend shape names; absent shapes are skipped, empty mapping values disable, collisions are refused. Shared LOD resources retain original geometry and surfaces. Rebind when an instance swaps to a different mesh resource. Unbinding or deactivation restores captured original values; don't let two systems simultaneously own these same shape channels.

    var f = MathdotLivingFace3D.new()
    skeleton.add_child(f)
    f.bind_meshes([NodePath("../FaceMesh")], {"jawOpen":"Jaw_Open"})
    f.set_cues([[0.0,0.12,1,0.7],[0.12,0.4,10,0.8]])
    # Every animation update, use actual audio playhead including your chosen offset:
    f.set_speech_time(audio_player.get_playback_position())
    f.set_emotion(3,0.5)
    f.set_gaze_angles(0.15,0.02)

Viseme IDs: 0 rest, 1 MBP, 2 FV, 3 TH, 4 DT, 5 KG, 6 SH, 7 SZ, 8 NL, 9 R, 10 A, 11 E, 12 I, 13 O, 14 U. These are visual classes, not language transcription. The two sides of neighboring cues meet halfway then taper on both sides within 65 ms, capped at 45% of short cue duration. A bilabial cue has exact closed central plateau and smooth edges, constrains jaw opening, rounding, spread, smile and tongue independently of emotional input. An authored blend shape rig must be calibrated for actual lip contact; no universal geometry guarantee. Do not drive both jaw bone and jaw shape unless the rig specifically expects that combination.

Emotion IDs: neutral, anger, fear, joy, grief, disgust, contempt, effort (0–7). Coefficients are bounded 0…1 and emotional channels exponentially ease. Facial events are seeded per actor; blink timing is irregular, blinks have fast closure and slower release; small gaze shifts are separately scheduled. Eyes respond faster than head, with compensatory relative eye angles when head follows. Stress nod and signed breathing signal are available; bind a real breathing chest/shoulder pose via get_breath, not mandatory facial distortion. For a rig with no shapes, configure optional jaw, eye and head bones by name with an explicit hinge axis. Bone-only animals/rigs cannot close eyelids without authored eyelid controls and cannot move lips independently of jaw. Positive-Z orientation flag flips local rotation signs; author bone axes, and verify actual mirrored rig conventions. The native ±Z rig and engine lifecycle await full linked validation. No physics, gameplay state or skin shading is modified.

`simple=true` restores the owned channels then writes only jaw, close and two blinks; set this at chosen LOD distance (actor's LOD driver, not per-node camera polling). No mesh changes in absent-node control. For speech pauses call clear_cues, feed zero audio features, or let the timed timeline advance outside its intervals; no microphone permissions, no cloud transfer, no runtime recognition binaries. The live path is a short (2–4096 PCM samples) energy/difference preview and cannot identify bilabials reliably; use timed recognition/corrected cues for meaningful close-up dialogue.

## Recorded voice, editor bake

Enable the bundled editor dock for an uncompressed mono/stereo PCM16 `AudioStreamWAV` resource and optional sorted timed viseme JSON or Rhubarb JSON. Bake emits a new JSON containing 20 ms energy/texture windows, duration and cue rows, refuses invalid inputs and overwrite, only runs editor/loading. Read its `cues` and feed set_cues; without timed cues, drive set_audio_features from envelope windows. For automatic dialogue install the official [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync/releases) package separately on your editor machine. Use the explicit Python helper with its binary path:

    python demo/rhubarb_bake.py /path/to/rhubarb voice16k.wav new_cues.json

Use `--english` for the English recognizer instead of the approximate language-independent phonetic recognizer. It does not recognize all language phonemes accurately; audio must be at least 16 kHz for this version. The optional helper calls a user-installed binary without shell, no bundled models. The engine never runs it. Import resulting JSON into dock and review/repair timings. The original fixture is regenerable with installed Flite on Linux (`python demo/make_synthetic_fixture.py`); speech file and dependency are intentionally not distributed. Timing JSON comes from synthetic output. Demo defaults to exact synthetic source timing, `--automatic` uses an actual Rhubarb phonetic-output fixture, `--audio` plays the separately generated WAV if imported.

Verified actual upstream Rhubarb v1.14.0 package (ZIP SHA256 a9a9074862cff47b2d59b8bf399a678a3b0b74f9452ad6ad94cb292913dd8667), its license, and included model README (US English acoustic model, Alpha Cephei BSD-2-like terms). Its phonetic recognizer ran on original synthetic English sentence “Please bring my blue map.” after conversion to 16 kHz. It produced 15 mouth intervals: four closures vs six reference Flite phoneme intervals, with only 0.189123 s overlap of 0.548371 s reference closure duration. Phonetic timestamps are imperfect and the original TTS segment timeline differs from waveform trailing silence. **Automatic acceptance is not achieved**, no multilingual/human benchmark. This is an optional rough editor starting point. The exact timed path can preserve all authored closures; no claim of silent intelligibility or real multilingual recognition. Review on real voice; do not ship automatic dialogue unattended.

## Demo and evidence

![Close camera CPU projection, actual evaluated shape geometry](visual/close.jpg)
![14m CPU projection; facial detail is too small at this distance](visual/game.jpg)

[30-second actual evaluated reference pose film](visual/listener-close.mp4). Inspected close and 14 m contact sheets; 14 m face width only a few pixels at 640x360, so distant simple mode is warranted. Close film shows distinct occlusion of stylized aperture in MBP and round vowels, asynchronous gaze and blinking. In actual photographs (e.g. Figure 3 of [Visual Speech Recognition with Lightweight Psychologically Motivated Gabor Features](https://pmc.ncbi.nlm.nih.gov/articles/PMC7761847/pdf/#page=10), open mouth dark gap, opening revealing teeth, closed aperture), realistic teeth, tongue, lip contour and cheek tissue matter. The fixture cannot distinguish teeth visibility or tongue articulation and is plainly cartoon-like. It is not appropriate to claim the full sentence is lip-readable. Real 3D character calibration and blind human visual evaluation remain required. No third-party photos or film in repository.

    GODOT --headless --path modules/mathdot_living_faces/demo --script res://test_face.gd
    GODOT --path modules/mathdot_living_faces/demo --rendering-method forward_plus --rendering-driver vulkan -- --close
    GODOT --path modules/mathdot_living_faces/demo --rendering-method forward_plus --rendering-driver d3d12 -- --close

Native commands remain unrun. Stock reference only:

    godot --headless --path demo --script res://test_face.gd -- --reference
    godot --headless --path demo --fixed-fps 60 -- --reference --once --record=/absolute/path/record.jsonl
    python visual/film.py /absolute/path/record.jsonl /absolute/output

Stock reference geometry uses a shared two-surface, LOD-bearing ArrayMesh with vertex colors and relative shape delta arrays. Recording reads actual mesh instance blend values, evaluates relative shape geometry, and transforms it using actual head mesh node transform. It emits every third 60Hz sample (600 samples across 30s). CPU perspective projection uses 40° FOV, correct distances, no native lighting/renderer LOD. 8 listener blink peaks in 30s. Actual 50-face shared-mesh stock scene test: 479,859 checks, closure under all emotion IDs, actual bound per-instance values, finite outputs, audio bake and safe save/reload, actual automatic cue import. Last stock reference wall time 6.82 ms/update including deferred engine callback — **not** native or GPU performance. Module has two native translation units; both compiled from current pinned headers and archived. No linked engine. Native independent C++ core 256,358 assertions, 1/10/50 core batch ~0.0012/0.0080/0.0392 ms per frame on cloud CPU, excludes Godot calls and rendering; no integrated 1 ms guarantee. LOD simple mode reduces mesh writes to four channels. Native facial rig tests, actual material/skin deformation, performance on D3D12/Vulkan, 30 real seconds of natural nonrepeating listening and intelligibility remain gates.

## Sources and licensing

Original implementation and synthetic mesh. Viseme timing and coefficient constraints inspired by visual speech research ([Visual speech discrimination and identification of natural and synthetic consonant stimuli](https://pmc.ncbi.nlm.nih.gov/articles/PMC4499841/)), documented [Apple ARKit blend shape naming](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation) and [mouthClose](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation/mouthclose). Blink timing is a stylized stochastic design, not clinical model, informed by [Humans quickly learn to blink strategically](https://pmc.ncbi.nlm.nih.gov/articles/PMC5834680/) and [real-time eye movement MRI](https://pmc.ncbi.nlm.nih.gov/articles/PMC8751851/). Original speech generated locally by CMU [Flite](https://github.com/festvox/flite/blob/master/COPYING) (BSD-like commercial-permissive runtime, locally installed voice). No Flite model/code/wave included. Optional external Rhubarb license verified [official license](https://github.com/DanielSWolf/rhubarb-lip-sync/blob/main/LICENSE.md), MIT and permissive dependencies/model; separate end user's installation, no binary or voice/model inside Mathdot. No Unreal/game source, renderer or existing module changes.
