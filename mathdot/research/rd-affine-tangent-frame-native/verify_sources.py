"""Fixed source parity gate; run from repo or pass its root directory.

No shader compilation, external inputs, renderer changes, or network.
Checks the actual production shader source, ABI and untouched GLES3 source
against the pinned research baseline and GPU-tested candidate blob IDs.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[3]
MARKER = "MATHDOT_RD_AFFINE_TANGENT_FRAME"
BASELINE = "df33a3fa21ebc3d34c1ff9a301c8ea31cf0fd370"
CANDIDATE = "a3af879c4a7ee07b3a8db4d133bf7f575380e055"
UNCHANGED = {
    "servers/rendering/renderer_rd/storage_rd/mesh_storage.h": "1bb4405fc4aa84b6c527493ba349921a72041cb7",
    "drivers/gles3/shaders/skeleton.glsl": "5c58449bf22ed7e29170ec623d1d0a84e7d3b49a",
    "drivers/gles3/storage/mesh_storage.cpp": "3566848deb4d890ae8a01557ea4cec20a1a16f9c",
}

def git_blob(s):
    b = s.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()

def read(path):
    # Git blobs are LF text. Universal newlines also accept Windows checkout.
    return (ROOT/path).read_text(encoding="utf-8")

def select_shader(text, enabled):
    active = None
    lines = []
    count = 0
    for line in text.split("\n"):
        if line == "#ifdef "+MARKER:
            if active is not None:
                raise ValueError("Nested correction marker")
            active = enabled
            count += 1
            continue
        if active is not None and line == "#else":
            active = not active
            continue
        if active is not None and line == "#endif":
            active = None
            continue
        if active is not False:
            lines.append(line)
    if active is not None or count != 4:
        raise ValueError("Missing or unclosed correction marker")
    return "\n".join(lines).replace("#[compute]\n\n","",1).replace("#VERSION_DEFINES\n","",1)

def main():
    shader = read("servers/rendering/renderer_rd/shaders/skeleton.glsl")
    hashes = {"default_shader": git_blob(select_shader(shader,False)),
              "enabled_shader": git_blob(select_shader(shader,True))}
    errors = []
    if hashes["default_shader"] != BASELINE:
        errors.append("default source not byte-identical to pinned baseline")
    if hashes["enabled_shader"] != CANDIDATE:
        errors.append("enabled source not byte-identical to GPU-tested fixed candidate")
    for path, expected in UNCHANGED.items():
        hashes[path] = git_blob(read(path))
        if hashes[path] != expected:
            errors.append("unexpected ABI/backend source change: "+path)
    storage = read("servers/rendering/renderer_rd/storage_rd/mesh_storage.cpp")
    defs = read("servers/rendering/rendering_server.cpp")
    if storage.count('GLOBAL_GET("rendering/mathdot/rd_affine_tangent_frame")') != 1:
        errors.append("missing/duplicate startup setting read")
    if storage.count('skeleton_modes.push_back("\\n#define MODE_2D\\n");') != 1:
        errors.append("2D shader mode changed")
    if storage.count('skeleton_modes.push_back(affine_tangent_frame ? "\\n#define '+MARKER+'\\n" : "");') != 1:
        errors.append("3D define not explicitly gated")
    if defs.count('GLOBAL_DEF_RST("rendering/mathdot/rd_affine_tangent_frame", false);') != 1:
        errors.append("missing/duplicate false restart setting")
    print(json.dumps({"ok":not errors,"hashes":hashes,"errors":errors},indent=2))
    if errors:
        raise SystemExit(1)

if __name__=="__main__":
    main()
