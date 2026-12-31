"""Optional exact background-only aperture control. Invoke with Blender:
blender -b -t 4 --python-exit-code 1 --python background_control.py -- OUT 64
"""
from pathlib import Path
s=Path(__file__).with_name('scene.py').read_text()
start=s.index("render('pinhole')\nrender('background'")
exec(compile(s[:start]+"render('background_aperture_strong',1.25,fg_visible=False,bg_visible=True,transparent=True)\n",str(Path(__file__).with_name('scene.py')),'exec'))
