cd /tmp/w; export RES=480x270
for s in 0 1; do for h in godot none; do ./gd.sh false light=lamp skin=godot hair=$h spot=$s out=off_$1_${s}_$h frames=4 & done; done; ./gd.sh false light=day skin=godot hair=godot out=off_$1_day frames=4 & wait
