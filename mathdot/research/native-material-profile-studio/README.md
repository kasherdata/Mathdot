# Trusted local fixed material fixture profiles

Run `node test.cjs /absolute/trusted/path/to/mathdot-editor`. Source uses existing native class `MathdotEditorMaterialEdit` from review/native-material-edit 28302a3978fa8cc47cd5f305e89adfdd7678fd82, unchanged. Native test engine SHA256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881.

## Profiles and scope

A single reusable fixture host/plugin handles two different original synthetic scenes:
- `box_blue` is the existing BoxMesh fixture with blue-albedo material and lamp energy 1.
- `sphere_amber` is a new SphereMesh fixture, different geometry, positions, amber color, roughness, metallic value and lamp energy 3.5.

Both share exactly the three native roles Target, Control, Lamp with one original shared material. The trusted launcher accepts a fixed profile ID (e.g. `node host.cjs /absolute/engine box_blue`), selects from a hardcoded source/hash registry, and stages the corresponding scene into a fresh private temporary **copy** at the same canonical scene path and root name required by the existing native class. The plugin verifies its fixed profile identity and SHA256 before opening that scene. Neither path nor profile ID is accepted through MCP; unknown launch profiles refuse before creating a temp project or launching an editor. Both profile originals and selected copy bytes are verified on close.

The same three specific MCP tools read native material projection, perform one typed four-field material/light transaction with exact optimistic token, and undo the one action. The snapshot now explicitly includes selected profile, actual native mesh type and scene hash. Undo checks native observed initial material/light values per profile rather than a hardcoded lamp value. Copy-on-write leaves the profile's shared original Control resource intact. There is no arbitrary property, project, API, node path, script, method, command, network, save, or filesystem access through RPC. Each host owns a separate disposable native editor/profile and is bounded by native fixture counts/lifetime. This profiles the launch fixture; it does not create a production scene-selection API or generalize the native class's hardcoded role/path gate.

Actual test starts two independent stdio MCP transports and native editor copies, observes different native geometry and material fields, verifies cross-profile revision refusal, unsupported launch profile and RPC profile/path refusal, one exact edit and one stock undo per profile, stale token refusal, shared alias isolation, all fixture originals and both selected copy bytes unchanged on exit. No Windows, actual user scene, production, or GPU claim; original native engine unchanged.

Two fresh actual native runs: 28/28 checks each, profiles=2.

Second worker run and independent root run both pass 28/28 profiles=2 on exact same restored native engine, clean exit. Three runs total.
