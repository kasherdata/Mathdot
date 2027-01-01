V='{"yaw":25,"pitch":0,"dist":0.45,"fov":17,"t":[0.0,-0.02,1.60]}'
cd /tmp/w; r(){ BIN=/tmp/w/$1.bin RES=960x960 N=20 ./gd.sh true skin=new hair=$4 eyes=new frames=10 cam="$V" light=$2 ${5:+$5=1} out=f_$1_$2$5 | grep -E "ERR|res:"; }
r new day x new & r new day x new fsr & r new lamp x new & r new day x new noao & wait
