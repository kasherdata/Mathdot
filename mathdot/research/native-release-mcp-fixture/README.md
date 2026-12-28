# Local fixed Mathdot release MCP fixture

This is a narrowly scoped stdio protocol demonstration, not a general build
service. It stages two original synthetic fixture families already committed
in Mathdot 06499e6729515a4cde5f71b9d46ec24371b5d7c2 under
`mathdot/research/native-release-pack-fixture` and
`mathdot/research/native-project-validation-fixture`. All original fixture
files and both runner scripts are copied byte-identically. The diagnostics
fixture (good/warning/broken cases) is separate from the release fixture; the
former is not a preflight validator for the latter.

Trusted local invocation:

```
python host.py /absolute/local/path/to/godot
python test.py /absolute/local/path/to/godot
```

Only the process launcher supplies the local executable. The session negotiates
MCP 2025-11-25 over stdio, with exactly three tools:

- `read_fixture_release_status` reports the pinned SHA256 source revision,
  fixed synthetic scope and remaining operation attempts.
- `diagnose_fixture_projects` accepts only that exact revision and runs the
  existing native ResourceLoader/scene/input checks in the three fixed
  diagnostic fixture copies. Returns structured typed diagnostic reports.
- `build_fixture_release_pack` accepts only that exact revision and runs the
  existing fixed native release-pack proof. The two independent PCK exports
  are each verified by actual headless pack-only runtime with the source project
  renamed away. Invalid/missing preset refusal is verified in the disposable
  copy. Returns artifact sizes/hashes and proof status, not actual pack bytes.
  Temporary packs are discarded, never deployed.

Both native runner scripts and every fixed source file are pinned via
manifest digest checked against a constant in host.py; each source file is
checked before each operation and compared with both original and copied
bytes after. There is no caller-supplied path, profile, executable, arbitrary
command, script, project, network, deployment, or generic tool execution.
The host serves at most 32 requests, one attempted diagnostic operation and
one attempted release operation. Input line limit is 8192 bytes; returned
output/log read limit is 65536 bytes. Native runners themselves have fixed
per-call timeouts; enclosing runner timeout 700s with owned POSIX process-group cleanup. Ordinary completion and
handled failure use disposable temporary directories. Not hardened against a
hostile trusted launcher, locally compromised process, or force-kill of the
host; not a production process sandbox. No installed third-party MCP client
or Windows support tested.

The test verifies real native outputs, stale revision and extra-field refusal,
unsupported tool refusal, operation caps, exact source bytes after and refusal
to launch a modified disposable source copy. A release means semantic native
pack-only execution, not byte-identical PCK or shipping executable.

## Verification (Linux cloud, 2026-12-28 UTC)

Matched Mathdot native editor binary SHA256
`97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881`.
Actual final bridge integration returned:

```
NATIVE_RELEASE_MCP_CHECKS=23 PASS native_diagnostics=25 native_release=23
```

The fixture families were also byte-compared against the original committed
directories. This is a local synthetic gate only, not production release
certification or proof of broader MCP interoperability.

Independent root rerun on exact matched native SHA97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881: NATIVE_RELEASE_MCP_CHECKS=23 PASS native_diagnostics=25 native_release=23, exit0. Two earlier worker native runs passed.
