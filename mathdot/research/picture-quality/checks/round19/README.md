# Round nineteen checks: bounced light, reflections, sky and lamp shadows
All patches fit the official Godot 4.8 source. They were built and run in a 4.9 dev copy on a software renderer, so nothing here has been timed on a real card.
- bounced.patch (brief 138): live bounced light (SDFGI). probe*.py are the one-probe models, gi.gd the ball under a known sky, room.gd the yard, pt.py the reference path tracer, giscore.py and yscore.py the scores.
- reflect.patch (brief 139): rough reflections. refl*.py fit the formula, ref.gd and refscore.py test it in Godot. The three.js example photographs used are not included.
- sky-ready/ (brief 140): the sky shader, its loader and its table. No engine change. sky*.py make the table and score it.
- spot.patch (brief 141): spot lamp shadow width. lamp.gd, lscore.py and ls2.py test it.
- shared_shadow_*.py: the new check of brief 137, on the real-card pictures and on 1080p runs here. blocks.py is the simulation of the 2x2 blocks. The corrected patch is round18/shadow.patch.
Python needs numpy, scipy and pillow. Paths inside point at /tmp/m19.

Some helper scripts and pictures named above are not included in this folder.
