#!/usr/bin/env bash
# Usage: bash mathdot/checks/spatial-pages/run.sh /path/to/godot
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
GODOT=godot
if [[ $# -gt 0 ]]; then GODOT="$1"; fi
if [[ "$GODOT" == */* ]]; then GODOT="$(realpath "$GODOT")"; fi
RUN="$(mktemp -d)"
trap 'rm -rf "$RUN"' EXIT
mkdir -p "$RUN"/mathdot/{tools,checks} "$RUN"/xdg/{data,config,cache}
cp -r "$ROOT/mathdot/tools/spatial-pages" "$RUN/mathdot/tools/"
cp "$ROOT/mathdot/checks/spatial-pages/check.gd" "$RUN/mathdot/checks/"
cat > "$RUN/project.godot" <<'PROJECT'
config_version=5
[application]
config/name="Spatial Pages Check"
[rendering]
renderer/rendering_method="gl_compatibility"
PROJECT
XDG_DATA_HOME="$RUN/xdg/data" XDG_CONFIG_HOME="$RUN/xdg/config" XDG_CACHE_HOME="$RUN/xdg/cache" \
	"$GODOT" --headless --path "$RUN" --script mathdot/checks/check.gd
