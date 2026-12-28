# Native MCP exported-game class absence

Actual Windows native template built from current-base experimental review b39b1478afe1b021b33cd73faaf91465fc1c324b in 639.22 seconds. The default template intentionally rejected command-line --path overrides. Do not change that protection for testing. Instead import the tiny provided project in the matched editor, export a Windows Desktop PCK with the regular editor export-pack operation, place a copy of the standard no-tools template next to the correspondingly named PCK (and optional matching console wrapper), launch the exported game normally with --headless. No arbitrary script or resource access is enabled by the export build.

Expected: an actual exported scene script prints a JSON result and cleanly quits. Verified Node and MeshInstance3D positive controls, editor feature false, all five named experimental editor classes completely absent; exit 0. This is stronger evidence than earlier editor-executable game mode refusal, but not a conclusion about every platform or future service.

Files in fixture/ were used in the test; evidence.json includes exact binaries' SHA256 and source. Keep isolated from production user data. This is a scoped review result, not production approval or a feature-default change.
