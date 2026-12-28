# Native deterministic animation timing oracle

Fixed original synthetic script builds three one-second position tracks on a
Node3D using native manually clocked AnimationPlayer and connects only native
animation_started and animation_finished signals. No method, audio or script
event tracks; no user game, arbitrary input, network, general scene loading
or remote control.

The independent numeric oracle is linear clamp for nonlooping play, positive
modulus for linear loops, triangular wave 1-|elapsed mod 2 - 1| for ping-pong.
At each of 25 fixed checkpoints the test compares native time and pose within
1e-6, playing status, and exact ordered signal ledger (75 checks total).
Exact finish advances emit one completion signal and remain stopped; additional
advance cannot duplicate it. Crucially, seeking to the exact end of a
nonlooping animation **does not emit completion**, although is_playing becomes
false. Seeking back earlier leaves is_playing false, but a later explicit
advance to the end emits completion. Thus neither the playback position nor
is_playing alone is a reliable event oracle. Linear loops wrap exact endpoint
to zero (seek and advance); ping-pong reflects at both endpoints. Neither loop
emits animation_finished. Two intervening process frames do not move the
manually clocked clip or append signals. The tested behavior is not a promise
for untested deltas, reverse playback, event tracks, blend trees or versions.

## Reproduce

Copy fixture into a fresh temporary directory and set isolated writable
XDG_DATA_HOME, XDG_CONFIG_HOME and XDG_CACHE_HOME, then:

    godot --headless --path <fresh-fixture> --script probe.gd

Expected: NATIVE_ANIMATION_TIME_CHECKS=75 FAILED=0 and no engine errors.
Two fresh matched native Mathdot material-review binary runs (SHA256
97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881)
and one independent official Godot 4.8.stable.6b1d9928d run pass 75/75 with
exit 0, no errors, zero maximum numeric residual on these binary-fraction
times, and identical ordered structured traces. Artifacts results-matched.json
and results-stock.json record the actual native output. Fixture files:
project.godot SHA256 19e7167de1ccc8358a881c2ceb1bc07d27c72080747572d3c060d6a4f3b65faa;
probe.gd SHA256 991c81307b1ad15f8840a8ad966a7ea95d328fab982c6063a3d1328cbf5222a9.

This is a narrow native behavior regression fixture, not a product feature,
general event oracle, arbitrary animation controller, or GPU/real scene test.
