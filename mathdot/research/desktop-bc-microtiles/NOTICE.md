# External dependency notice

Texture fixtures: publicly available Poly Haven CC0 material maps, source URLs and hashes in public_sources.json (not redistributed). Pillow (installed v13.0, original project licenses), native DDS BC1/BC3/BC5 encode and BC7 decode: https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html.

BC7 CPU encode/decode: Richard Geldreich, Jr., bc7enc_rdo, commit b9438627eef73a1157e84201b6fa6eb2ffd6d9f0, dual MIT/public-domain license; this experiment chooses MIT. Copyright 2020-2021 Richard Geldreich, Jr. Original license is fetched along with the four source files and verified by exact Git blob hash in bc7-source.json. Source and binary are not vendored/distributed in this branch. Original source and full text of license: https://github.com/richgel999/bc7enc_rdo/tree/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0 and https://github.com/richgel999/bc7enc_rdo/blob/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0/LICENSE . Standalone wrapper is independent project research.

Prior source and actual ASTC metrics from Mathdot review/baked-spectral-microtiles bf4f1b0a855c3276a67b5f48e823ac4fbddbd770 (project-owned research), Arm astcenc5.7.1 official release pinned there; no ASTC encoder executed in this desktop run.
