# Round eighteen checks: better picture at the same cost
- tex.py, mip.py: brief 135, texels and mipmaps fitted to the card's own read. `fit` in tex.py is the whole method.
- mip2.py: brief 135 against sharpened mipmaps at eleven strengths, written from the maths and not taken from any engine. Takes about two minutes on 4 cores.
- taa.py, taa2.py, taa3.py, kern*.py: brief 136. kern3.py is the final table (accuracy and steadiness). taa2.py and taa3.py hold the "read the history once" idea, which lost when zooming or turning.
- shadow.py, shadow2.py: brief 137.
- taa.patch, shadow.patch: the two shader changes. shadow.patch is the third version (27 December): sharing fades out for suns between 1.5 and 2.5 degrees wide, and wider suns are identical to today. real-card/ has the pictures that showed why. Both apply to official Godot 4.8 source; they were built and run in a 4.9 dev copy.
- godot/: test scenes. exp.py bakes the textures; t.gd is the moving scene, sh.gd the shadow scene, q.gd the magnified textures. all.sh and alls.sh list the runs, score.py and scores.py compare with a 4x4 supersampled truth.
- Lost or tied: lat.py (shifted 3D grids, fitted colour tables), detail.py (detail noise that follows a scaling law).
Python needs numpy, scipy, pillow, etcpak and texture2ddecoder. Paths inside point at /tmp/m18. Test pictures are not included: brick, gravel and grass come from scikit-image, the rest from the three.js examples.

Some helper scripts and pictures named above are not included in this folder.
