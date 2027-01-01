NEW=/tmp/w/godot/bin/godot.linuxbsd.editor.x86_64; OLD=/tmp/m18/godot_base.x86_64; O=/tmp/m18/o
for m in slide walk turn still; do for s in 0 1; do echo "$OLD $O/truth_${m}_$s $m box 4 0 $s"; for x in box fit; do echo "$OLD $O/old_${m}_${s}_$x $m $x 1 1 $s"; echo "$NEW $O/new_${m}_${s}_$x $m $x 1 1 $s"; done; done; done
