# Native release-pack fixture

A bounded original synthetic Godot project, one fixed Linux export preset,
one scene/script and a Curve dependency. No templates installed or fetched,
no executable export, deployment, network or user project. Trusted launcher
only: python run.py /absolute/local/godot (or PATH godot). No arbitrary caller
project, profile, command or output arguments. Runner copies the six exact
source files into two disposable projects with fresh editor profiles, executes
native headless import and --export-pack, bounds and hashes output. Each PCK
is run via --main-pack from a pack-only directory after renaming source away;
native runtime marker verifies the exact expected scene, Curve points, endpoint
values and fixed revision. Then bad named preset and missing preset file in a
local temporary copy must fail actual native command with no generated pack.
Exact source hashes compared before/after native operations. Two independent
exports compare SHA256/size but do not require byte equality across builds or
platforms. No project source is edited or saved. Outputs/temporary profiles
are discarded after tests. Only CPU headless pack execution verified; this
is not a tested executable template, performance, signing, platform-specific
packaging, actual shipping build, production game or MCP endpoint. Expected
negative export diagnostics are normal and tested explicitly.

Stock Godot 4.8.stable.official.6b1d9928d: 23/23 checks, two 3716-byte
PCKs both execute the same expected release proof and both preserve every
source byte. Their SHA256 values differ (29b52570... vs ce5916e1...);
do not claim byte-identical reproducible packs. Exact output manifests in
stock-results.log; only semantic result/source-byte reproducibility established.

Matched Mathdot review binary SHA256
97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881:
also 23/23 checks pass, both 3716-byte packs execute expected proof. Different
pack SHA256 (d3afb01b... vs 32bdf126...), all six input hashes same as stock.
See matched-results.log. No shipping executable or installed MCP client tested.

Independent root native review run also 23/23, packed-only runtime and source-byte checks passed. No shipping executable tested.
