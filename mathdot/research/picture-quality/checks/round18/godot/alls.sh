NEW=/tmp/w/godot/bin/godot.linuxbsd.editor.x86_64; OLD=/tmp/m18/godot_taa.x86_64; O=/tmp/m18/o
for z in "2 1" "0 4" "0 1"; do set -- $z; t=$1_$2
echo "$OLD $O/truth_still_$t still box 4 0 1 $1 5 $2"
for q in 2 3 4; do for ta in 0 1; do echo "$OLD $O/old_$t-$q-$ta still box 1 $ta 1 $1 $q $2"; echo "$NEW $O/new_$t-$q-$ta still box 1 $ta 1 $1 $q $2"; done; done; done
