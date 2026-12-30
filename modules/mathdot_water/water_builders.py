"""Turns the shader files into C++ arrays, so the node needs no files at run time."""


def build_shaders(target, source, env):
    with open(str(target[0]), "w", encoding="utf-8", newline="\n") as out:
        out.write("/* THIS FILE IS GENERATED. EDITS WILL BE LOST. */\n\n#pragma once\n\n")
        for item in source:
            path = str(item)
            name = path.replace("\\", "/").split("/")[-1].replace(".", "_")
            with open(path, "rb") as file:
                data = file.read().replace(b"\r\n", b"\n") + b"\0"
            out.write(f"static const unsigned char {name}[] = {{\n")
            for i in range(0, len(data), 24):
                out.write("\t" + ", ".join(str(b) for b in data[i : i + 24]) + ",\n")
            out.write("};\n\n")
