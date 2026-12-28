# Independent SDFGI colored-background linear-light correction

In the separate [SDFGI #138 Vulkan investigation](../sdfgi138-vulkan-calibration/README.md), source review found BG_COLOR passes raw sRGB Color to SDFGI (gi.cpp), but ordinary ambient and BG_CLEAR_COLOR convert to linear. This is independent of #138 directional/normalization or SKY cached brightness handling.

Added an isolated, restart-required, default-off bool `rendering/global_illumination/sdfgi/mathdot_linear_bg_color` to convert only BG_COLOR by c.srgb_to_linear(). No shader/ABI changes; separate source branch [review/sdfgi-linear-background-color](https://github.com/kasherdata/Mathdot/tree/review/sdfgi-linear-background-color), exact source commit 68ee47db1b0f65fdb3976325bd9ecd94d83c6469 on main 380b2953. #138 not in branch. Engine default unchanged; exact isolated build/regression gate pending at time of this record.

Actual exploratory build in disposable #138 test copy with independently toggleable color flag SHA256 8B22577A978F4E4FECF803C5924F8345C054BFDE67131B67231563B8ABB9EEC1 (36.54s incremental), tested with #138 disabled and enabled. 20 previous native mismatch fixtures plus 32 new runs, 52 total 240-frame scenes; zero errors/warnings. User-owned Radeon RX9060XT physical Vulkan Forward+, default 8 rays×30 history, fixed white/black/color calibration, ordinary ambient and already-linear BG_CLEAR_COLOR controls; no private game assets.

Compare against each matching white measured output × analytic sRGB decode of background color so normalization defect does not bias this independent color test. Mean absolute linear color error:
| input | #138 off, old→linear opt-in | #138 on, old→linear opt-in |
|---|---:|---:|
| #4d80cc | .0455007→.00032295 | .0355334→.00035537 |
| #804d33 | .0443702→.00009954 | .0346167→.00024188 |
| #202020 | .0209257→.00026534 | .0165334→.00015183 |
Every corrected color case max 0–1 8-bit output codes from the independently normalized target, compared with 39–47 codes old. White and black exact PNG parity 4/4; ordinary ambient and BG_CLEAR_COLOR parity 4/4; color option false identical prior PNGs 10/10. All dynamic color sequence frames converge to bit-identical panel values of static counterpart, including a black→positive change (unlike SKY texture cache). Very dark numeric uncertainty due 8-bit code quantization, no exact physical error claim beyond measured precision.

Reproduce project with provided script and variants of project.godot from #138 fixture; add setting flag true/false at startup. `probe_colored.gd` is pre-color reference, `probe_color_test.gd` new control adds clear/cycle. Args: case, y-index, occlusion, output-dir, RGB hex. `python analyze_color.py <logparent>` reproduces measurements from tags in results.json. User game regression and exact independent source branch engine build must pass before promotion. This does not fix the SKY brightness/cache defect or broader normalization; defaults remain unchanged.

Next exact source branch build in separate review copy, same test suite with #138 absent, short real-game idle calibration and default flag parity. Guard review for timeline/cost; no merge of #138/#137/#141.
