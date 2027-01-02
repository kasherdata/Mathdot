"""Independently regenerate fixture C++ header from pinned topology JSON (not coordinates)."""
from pathlib import Path
import hashlib,json
O=Path(__file__).resolve().parent;D=O.parent/"soft-holder-pilot-1030"
raw=(D/"fixture-4.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf"
d=json.loads(raw)
a="#pragma once\n#include <array>\n#include <cstdint>\n"
for key,n,nm in [("tets",4,"fixture_tets"),("boundary",3,"fixture_boundary")]:
    rows=d[key];a+=f"constexpr std::array<std::array<uint32_t,{n}>,{len(rows)}> {nm} = {{{{\n"
    a+=",\n".join("{"+",".join(map(str,row))+"}" for row in rows)+"\n}};\n"
a+="constexpr std::array<uint32_t,81> fixture_cap = {"+",".join(map(str,d["cap"]))+"};\n"
b=a.encode();assert b==(O/"fixture_topology.h").read_bytes()
print(hashlib.sha256(b).hexdigest())
