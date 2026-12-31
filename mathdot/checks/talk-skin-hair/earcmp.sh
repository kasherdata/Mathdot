# earcmp.sh light prefix : all variants
cd /tmp/w; C="$(cat cam.json)"; l=$1; k=${l:0:1}; export RES=960x540
r(){ n=$1; shift; N=20 ./gd.sh "$@" light=$l hair=none eyes=new frames=8 cam="$C" out=r${k}_$n | grep -E "ERR|res:|RROR: S"; }
 
r k4 true skin=new & wait
