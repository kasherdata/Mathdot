# External dependency notice

Texture fixtures are original synthetic Mathdot fields from prior project-owned research, including authored binary mask variants; no external texture images used or distributed. Pillow (installed v13.0, original project licenses), native DDS BC1/BC3/BC5 encode and BC7 decode: https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html.

BC7 CPU encode/decode: Richard Geldreich, Jr., bc7enc_rdo, commit b9438627eef73a1157e84201b6fa6eb2ffd6d9f0, dual MIT/public-domain license; this experiment chooses MIT. Copyright 2020-2021 Richard Geldreich, Jr. Original license is fetched along with the four source files and verified by exact Git blob hash in bc7-source.json. Source and binary are not vendored/distributed in this branch. Original source and full text of license: https://github.com/richgel999/bc7enc_rdo/tree/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0 and https://github.com/richgel999/bc7enc_rdo/blob/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0/LICENSE . Standalone wrapper is independent project research.

Prior source and comparison context from Mathdot review/nonaffine-residual-material-dictionary 4b9214f08718974e0aeb0b991d28f9d229bab7a0 and review/desktop-bc-microtiles b491c9af538a862a414a8f55c20d92012b96d674 (project-owned research); no ASTC encoder executed in this run.
