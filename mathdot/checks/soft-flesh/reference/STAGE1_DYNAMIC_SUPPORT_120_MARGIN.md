# Supplementary fixed-holder finite cylinder — 120Hz margin variant

60Hz v3 reported 300/300 candidate frames but not strict equilibrium; its
same-setting 120Hz repeat stopped at ~0.675s on a 1.43nm sample feasibility
violation. v4 adds a conservative +1e-7R (6.5nm) sample inequality margin,
not a relaxed physical gap limit. Original full-tet shrunk-cylinder
witness and explicit numerical physical-gap KKT gate remain in force.

Actual n2 120Hz v4 output: 600/600 valid candidate frames; 110 KKT-gated
fallback frames, max volume error .352376%, min J .848882, worst sample
gap -6.48226e-7m within 1e-5R diagnostic threshold, no shrunk-boundary
uncertainty or violating tets in valid frames. Maximum projected residual
.0259012 despite optimizer-success frames; at 5s maximum local speed
36.27mm/s, not settled. This establishes a useful feasibility path,
not a strict physical judge. Compare against the unbuffered 60Hz v3 on
common times only as cross-variant sensitivity, not exact same-model
convergence; see exact summary. Same-margin 60Hz and n3 spatial repeats
are pending. Source v3 and older failures retained. Actual native solver
unchanged by these reference tests.
