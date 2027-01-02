# Five-sweep weight diffusion: actual frozen Blender and exact geometry rerun

Ordinary baseline first: original Blender 4.3.2 automatic heat weights, preserve-volume skinning, default Corrective Smooth. Candidate: five synchronous normalized equal-neighbor Jacobi sweeps at lambda=.5, stable top-eight weights and renormalization; same DQS/smoothing, mesh, 21 bones, bind matrices, pose matrices, pose labels and thresholds. No held-out retuning. Original opaque neutral mannequin variants only.

Actual cloud run: original generator 3,618 used vertices and 7,232 triangles per body. Both 50-row outputs generated with Blender 4.3.2; expected nonzero exit for each incomplete body, diagnostic files present. Compiled original exact Stage2A geometry checker (base header Git blob 17185ef29ddbea5ec738821c7910a9ad68fcc9ab); both original and candidate audited all 50 rows. Ordinary baseline reproduced all 50 previously logged contact counts and validity. Independent hash receipts match prior lane's entire 100-row records; pose matrices bit-identical.

| Measure | Ordinary | Candidate |
|---|---:|---:|
| Certified clear poses | 35/50 | 42/50 |
| Training clear | 30/40 | 37/40 |
| Held-out clear | 5/10 | 5/10 |
| Contact pairs (exact audit) | 943 | 639 |
| Unknown-only cases / budget failures | 0 / 0 | 0 / 0 |

Seven repairs: A elbow/seated, B elbow/seated, D seated, E elbow/seated. No previously clear pose lost. C elbow/seated, D elbow, all five deep crouch still fail. Max discarded diffusion mass 0.00046431579875816364 (fraction); max rest drift 4.798544105322545e-7 m. No arbitrary garment, native skinning or visual acceptance. Do not mask the eight invalid rows or reduce the planned 250-row denominator.

Exact candidate source adjacent to original binder; candidate Git blob 80fa524a972a18299a6010bd2de7728ee647822f, SHA-256 97dbfe37822444849889e7973ee33cec16a45391af7df15001f97ce988f29fa6. Earlier generator and morphological source blobs unchanged. Reproduce using original fixture README and `blender -b --factory-startup -t 2 --python-exit-code 1 --python bind_diffused_preserve_volume_smooth_candidate.py -- A_base.json A_base_diffused8.json 8` for all five. Baseline same with ordinary binder and _smooth8 output. Exact checker `g++ -std=c++17 -O2 check_body.cpp -o ../outfit-fixture-body-qa`; `python audit_poses.py ../outfit-fixture-body-qa '*_diffused8.json' exact_diffused.json`. Use original header as pinned for exact comparison. Receipts aggregate SHA256 ordinary 1123c744c28c7bce96f9f4d6bbb85491f06c3a834b34bef70ffa871937c9f3ea, candidate 759f636484cb1bb87e518f41c3ae93d93a5ebf9e1d74be2f2bae36054c02816f.

Separate proposed curved single-layer fixture `demo/test_stage2_curved.gd` has passed stock Godot 4.8 check-only parser with no errors. Linked native execution has not yet occurred; no claim of curve or garment acceptance.
