#!/usr/bin/env python3
"""Times the spell bounce on a graphics card. measure.py --engine ENGINE [--drivers vulkan,d3d12] [--sizes 1920x1080,2560x1440]
Prints the time of a whole frame on the card, in ms. Every row opens a window for some seconds."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DETAIL = 'global_illumination/gi/mathdot_detailed_bounce=1\n'
SPELL = 'mathdot/spell_bounce/enabled=true\n'
ROWS = [
    ('no fireball, detailed bounce', DETAIL, ['gi=detail', 'fire=0']),
    ('1 fireball, as before', DETAIL, ['gi=detail', 'spell=0']),
    ('1 fireball, spell bounce', DETAIL + SPELL, ['gi=detail', 'spell=1']),
    ('4 fireballs, as before', DETAIL, ['gi=detail', 'spell=0', 'more=3']),
    ('4 fireballs, spell bounce', DETAIL + SPELL, ['gi=detail', 'spell=1', 'more=3']),
    ('1 fireball, SDFGI alone, as before', '', ['gi=godot', 'spell=0']),
    ('1 fireball, SDFGI alone, spell bounce', SPELL, ['gi=godot', 'spell=1']),
]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--engine', required=True)
    a.add_argument('--drivers', default='vulkan,d3d12' if os.name == 'nt' else 'vulkan')
    a.add_argument('--sizes', default='1920x1080,2560x1440')
    a.add_argument('--frames', default='300')
    a = a.parse_args()
    for driver in a.drivers.split(','):
        for size in a.sizes.split(','):
            for name, settings, keys in ROWS:
                with tempfile.TemporaryDirectory() as d:
                    for f in ('main.gd', 'boxes.json'):
                        shutil.copy(os.path.join(HERE, f), d)
                    with open(os.path.join(HERE, 'project.godot')) as f, open(os.path.join(d, 'project.godot'), 'w') as g:
                        g.write(f.read() + settings)
                    out = subprocess.run([os.path.abspath(a.engine), '--path', d, '--rendering-driver', driver, '--resolution', size, '--audio-driver', 'Dummy', '-s', 'main.gd', '--', 'out=' + os.path.join(d, 'o'), 'stand=4', 'cam=hall', 'time=' + a.frames, *keys], capture_output=True, text=True, timeout=300)
                found = re.search(r'gpu ([\d.]+) ms', out.stdout)
                print('%-7s %-10s %-40s %s' % (driver, size, name, found[1] if found else 'FAILED: ' + (out.stdout + out.stderr)[-300:]), flush=True)


if __name__ == '__main__':
    sys.exit(main())
