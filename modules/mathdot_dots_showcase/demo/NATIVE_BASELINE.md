# Ordinary harbor native baseline — January 1, 2027
Actual hosted run [53125840164](https://github.com/kasherdata/Mathdot/actions/runs/53125840164), exact source a7ea5e6fd03dea1c1d132e272385cc363d48e1b6. Artifact18398455888 SHA256 fe85cd380659a9799a3ef686d57b070d7dbd0f5d603f0d5734a7afa1b031ee05, verified downloaded bytes. Linked Mathdot4.8 Forward+ Vulkan1.4.318, llvmpipe LLVM20.1.2 software adapter, not owner hardware. 72/72 combined steps passed; native doctest1703 passed,3 skipped,2,746,320 assertions passed. No false renderer-speed claim. 
- All74 pinned CC0 Poly Haven and nine MIT Rocketbox inputs verified. Actual official Blender4.3.2 generated avatar23,245,024B SHA256 409356b4deb9f5001717487ad87af059f17b6b01482fda57e00b2db6819d8380; differs by128B from exact earlier local derivative (same version but differing dependency encoders; cause not proven). Final runtime assets116,172,846B <150MB. Native rest geometry matches known body extents, 80 bones/175 morphs,6535 evaluated skin vertices; ordinary public original character only. No private user art.
- 181 geometric fixtures,8 asset families, missing=[]; all 15 PNGs actually decoded as RGB960×540 with exact hashes below. Audio device absent in CI, fallback dummy; no render block.
- Visual review: ordinary harbor textures and lighting create useful test baseline, but houses read as a blockout; roof/eave planes intrude into walls and hide ridge; stairs too high relative to ruin landing; arch coarse squared voussoirs and visible large wedges; many walls are planar. Night exterior ruin near black, cellar dark. Some public prop models are deliberately broken/weathered. Avatar clothed in neutral A-pose, no motion/polish claim. At14m stone normal maps can read well; actual role of joint/silhouette depth needs matched before/after. Do not claim completed photoreal masonry.
- First baseline-capture-only fixes: static sky PROCESS_MODE_QUALITY to avoid previous lighting radiance layers (previous mode waited only3 frames),5 post-draw frames, exact960×540 dimension gate. Explicit dim cool moon direction and modest ambient lift at night, cellar ambient from.065→.16. Ordinary scene lighting only, not an engine renderer innovation. Stock parser check passed; actual revised night visuals still to be inspected. Geometry unchanged in this intermediate revision; subsequent masonry module repair should use identical revised lighting/cameras for before/after.
- User asked absence-of-feature comparison: next native workflow tests equal empty/simple ordinary scenes using exact a3d52a8b4e5a5c717b7abcc857d21bdb1833d42c original engine base and this combined branch; actual no-feature comparison pending. Headless CPU and software Forward+ pixels, no GPU timing. See mathdot/checks/dots-no-feature/README.md.

## Original actual PNG receipt
`showcase-pictures/` inside artifact; SHA256:
- cellar_night.png cdf102be4cb284420768a78fa9f8bc0345b5710b9ad811301441426e1c977b0d
- face_low_sun.png 31eca2f9dec0992ddb03f7ff3dd595e0cdba77fbc8c2da0c07be2dcfc18d1939
- quay_low_sun.png 7f59423b88814e4c417e9584452e63ecf8092da876f45beabefc262a17008cf2
- ruin_close_low_sun.png 2a3323dd359cbfb67b472651e197bfd6d95422e7af7fdbb9c4fa7c1d7f065a3b
- ruin_close_night.png 3d539baa640584b216a6aa704ddca1f26d42a31351c848f51db6ed912e9e5689
- ruin_close_noon.png de04fe7a8fa351361865c47d47747365000e28791477afcfafe7c8d6382f4a7f
- ruin_low_sun.png 4d103e0b7d355de1f5b45b5a0d60ef543d8692202d6812855a0deb404b93211d
- ruin_night.png 4d60b81d089b13dc5f8035830ea2f3d6c7439385bc27b2de407d214146ad09e0
- ruin_noon.png 82919538f8ff14d3b1eafbc1914d106b68f9d759eb1af6a47543c021ac5e529e
- street_low_sun.png e93a9e8ff5d6bca2c46d12ec27f70ed0bf1f0a42a300deb0ada9a32ee2a59415
- street_night.png 0217732c6f9d32e5d8831664ce017a550e2adc56ad8d485554777b56bd171be3
- street_noon.png 0dc67c3ca027560542fe1cbe0b759a8fa8f7527f1a11a5495cd35889e07ee590
- tavern_close_low_sun.png e455258e67064ab87f5759fd1f75a440240cd35812bda83d1aea6eae73996626
- tavern_close_night.png f0bf3b3cf8daf5a44236381c6ac26675ef5b764866314de5671eb5ef28c2e9a0
- tavern_close_noon.png 27eeeac1305ad09f9e8bfb4ca4d44d70133c0ac896971d181b85ab127cea282d
