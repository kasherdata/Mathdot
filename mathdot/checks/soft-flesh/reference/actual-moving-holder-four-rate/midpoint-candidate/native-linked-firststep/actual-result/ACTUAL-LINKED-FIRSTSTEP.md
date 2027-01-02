# Actual linked first-step result: native PASS, original auditor schema failure, corrected replay PASS

Measured Jan 2, 2027. Exact native source commit `e4605f179aef7a4cf4c2f47cd27a7648b3340f5b`.
[Original hosted run](https://github.com/kasherdata/Mathdot/actions/runs/53295616823)
(job 165049630115, step 9 failed). The hosted build, existing flesh and conforming
regressions, and the actual test scene completed. Native test output:
`NATIVE_MIDPOINT_FIRSTSTEP primary=1 sibling=1 rollback=true images=0 checks=13557 failures=0`.
Actual renderer Vulkan Forward+ through llvmpipe, not physical GPU. No screenshots
or visual acceptance. Build digest 6d3e39bd0be77c6bed8b915bf3bb3279ced4d6e59e406f7a6e36cc822dfe4c5e.

Original uploaded artifact 18466343036, ZIP length 274928, verified SHA256
dd0c2f403eced0ebb1ee0ea081a3d8babea9488d81889f17d58f7ea5e329bad9, all 54 ZIP
entries CRC-clean. The frozen artifact is retained unmodified. See native receipt
and raw array receipts inside it; only JSON and textual receipts are copied here.
The original Python audit refused valid negative Resource ObjectIDs. In the
exact engine source, core/object/object.h L884–888 and object.cpp L2546–2558
encode ref-counted ObjectIDs with bit 63, nonzero validator (39 bits), and
slot (24 bits). object_id.h L37–49 converts this explicitly to int64.
core/io/json.cpp L73–75 serializes Variant::INT exactly; Resource inherits
RefCounted; shape and mesh are Resources. RIDs have positive validator fields
(core/templates/rid_owner.h L157–163). Native report shape_resource_id
-9223371994391640512 and -9223371991690508714 are valid signed ref-counted IDs.
The corrected auditor requires appropriate signed type/validator and positive
RIDs, no coercion. All disjointness, exact receipt bytes, reference, solver,
rollback, geometry and independent work conditions are unchanged. 29 invalid
ID controls refused. Original failing CI status and original auditor preserved;
no CI rerun or solver modification to fix this Python schema mistake.

Replayed in cloud from unchanged actual artifact: independent
ACTUAL_LINKED_FIRSTSTEP_AUDIT PASS: all 33 exact receipts, sibling/retry equality,
actual committed skin/index/normal/surface captures, actual holder geometry,
three sampled geometry states (4608 positive tetrahedra, closed volume and
embedded boundaries), 14 geometry controls. Native candidate packet
2903124d80b42fff79e31dcf983139ff4b466c0ed77b76d05fbd5d8daad61873
matches prior standalone bit-for-bit. Maximum q/v/midpoint component errors
2.77556e-17 m / 3.33067e-15 m/s / 1.38778e-17 m, independently recomputed
residual 1.3160658222257107e-6 N, work closure 1.1044882277087419e-20 J,
linear relative residual 2.0623888037593994e-13. Actual geometry frame packet
SHA256 ef8dba1de7903ce0b7a3957e673ced1b400ad297b8aef5e29cd71fc67a0a97b5;
reconstruct via corrected auditor, not input to solver.
This accepts only the isolated first step; no continuous swept geometry,
120-step motion, production solver, hardware GPU, performance, or whole work
order acceptance. Next bounded actual motion test must independently satisfy
predeclared short trajectory, work and sampled geometry bounds.

Replay:
```sh
python audit-signed-resource-id.py --seed-dir ../../native-seed --fixture ../../../fixture-4.json --geometry-js ../../../audit_boundary.js --linked-dir /path/to/original/capture --out /path/to/new-audit
python check-signed-resource-id.py /path/to/original/capture/native-midpoint-firststep.json
```
