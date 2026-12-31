# New studies, not judged yet

Found by the script on some branch, without a line in entries.tsv. The text is the study's own. Back to [all research](../ALL_RESEARCH.md).

**Frame generation.** A street to run through, with moving boxes, thin posts, cut-out leaves, an interface and a label that follows a place in the world. … It shows whether a frame generation plugin works with RenderingDevice.screen_set_swap_chain_provider() and RenderingServer.viewport_set_before_2d_callback(), and measures it. … truth.py compares every generated picture with really drawn ones 10 ms apart. … The neighbours 10 ms away differ by 8 to 9, so the movement is right.  
*Where:* [`mathdot/checks/frame-generation`](https://github.com/kasherdata/Mathdot/tree/eaabda2988c67e6153c901ec74a2804c4c4890db/mathdot/checks/frame-generation), branch `review/claude-frame-generation`, commit eaabda2988, 2026-12-31

**Smoke and spells at half size.** Setting rendering/mathdot/half_size_effects/mode: 0 off (default), 1 only while effects cover much of the screen, 2 always. … How to offer it to players: AGENT_GUIDE.md. … With little smoke on the screen, mode 2 can be slower than off. … Direct3D 12, Radeon RX 9060 XT, 1920 x 1080, hidden window.  
*Where:* [`mathdot/checks/half-size-effects`](https://github.com/kasherdata/Mathdot/tree/c4e67efd62d968b6cbf0988adb37b418e9c8edb5/mathdot/checks/half-size-effects), branch `review/claude-half-size-effects`, commit c4e67efd62, 2026-12-31

**Two ideas looked at, not built (2026-12-31).** It helps only where the graphics card is the limit, not where the processor is. … A rough guide: most of the card's work grows with the number of pixels, so 85 % of the width and height would save up to about a quarter of that work. … Test: a still scene with FSR 2 from Godot, 77 % changed to 70 % (960 x 540). … If the walk were half of it, 0.65 ms, a quarter to two fifths less would be 0.16 to 0.26 ms, minus the time for building the planes (a guess: about 0.1 ms).  
*Where:* [`mathdot/research/graphics-ideas-2026-12-31`](https://github.com/kasherdata/Mathdot/tree/c4e67efd62d968b6cbf0988adb37b418e9c8edb5/mathdot/research/graphics-ideas-2026-12-31), branch `review/claude-half-size-effects`, commit c4e67efd62, 2026-12-31
