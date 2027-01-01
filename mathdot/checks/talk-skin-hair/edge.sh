# edge.sh name : day and lamp with TAA, day with FSR 2 and without smoothing
cd /tmp/w; C="$(cat cam.json)"; export RES=960x540
r(){ n=$1; shift; N=20 ./gd.sh true skin=new hair=none eyes=new frames=20 cam="$C" "$@" out=$n | grep -E "ERR|res:"; }
r rd_$1 light=day & r rl_$1 light=lamp & r rd_$1f light=day fsr=1 & r rd_$1n light=day noaa=1 & wait
