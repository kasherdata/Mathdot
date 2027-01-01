# run.sh binary script args... : one headless-screen run
B=$1; shift; timeout 170 xvfb-run -a $B --path /tmp/m19/g --rendering-method forward_plus --audio-driver Dummy --script "$@" 2>&1 | grep -iE "error|warn" | grep -v -i "vsync\|v-sync" | head -5
