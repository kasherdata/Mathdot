# v.sh name key=value... : new skin, ear, sun, 1080p
cd /tmp/w; n=$1; shift; RES=1920x1080 N=20 ./gd.sh ${REAL:-true} skin=${SKIN:-new} hair=none eyes=new frames=10 cam="$(cat cam.json)" light=${L:-day} "$@" out=$n | grep -E "ERR|res:"
