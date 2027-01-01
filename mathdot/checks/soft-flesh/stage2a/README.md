# Soft body fixes — Stage 2A neutral planar prototype

Only the designated neutral mechanical plane is admitted. No automatic
support for arbitrary rigs, curved support, or visual acceptance is claimed.
The main Stage 1 reference and native baseline are measured; dynamic support
reference remains provisional. This explicit opt-in test is not a merge or
final stage completion.

New global/per-part `glide` (0..1, part -1 inherit) default 0. Original scalar
compute variants, records and renderer binding remain unchanged. The test
fixture supplies a private, validated `_mathdot_glide_planes` metadata recipe
from its actual circular neutral base, rest center, normal, radius and fixed
support bone. No missing, malformed, ambiguous, incompletely covered or
non-coplanar/co-moving recipe is silently guessed. The generated moving
points in [0,.5 cell] of the declared plane and within R−.5 cell of the
circular footprint are eligible only when structural hold is positive and
not firm. Every recipe must have eligible points in every active cage.
Thickness is the actual neutral half-sphere axial thickness, not skin
proximity. Modest initial sensitivity coefficients (predeclared, no fit):
0.95×effective part glide×fat interpolation(.25..1)×nonfirm weight fraction
×smoothstep(.01,.05,physical thickness), leaving >=5% base restoring hold.
Preserve normal hold and additional lean/muscle/sheath tension. Original wall
ordering and global travel limit retained. No hard projection overriding
contacts. A planar normal spring alone cannot certify zero lift/sink; report
actual measured selected-point normal and tangent movements independently.

New separate 16B per moving point optional read-only buffer at binding22,
new point compute variants appended, existing 48B point/32B motion/112B push
ABI unchanged. Legacy flags/dispatch exact when glide=0; old shader variants
compile to byte-identical SPIR-V under the system shaderc comparison. Shader
compilation is not linked-engine or GPU validation. `get_info` distinguishes
configured vs submitted glide steps while saving; selected point IDs are
available for numerical test only during this limited prototype. Losing
rigid co-motion latches refusal until rebuild, preserving local motion and
resuming original restoring force. No switch back on matching frame until
rebuild. Default zero input never uses this extra buffer. Existing scalar
cap is an upper bound on tangential travel, not exact support retention.

Native gates: fixture selection/submission and explicit refusal; matched
fine cages; old/new zero-glide exact rest and observed frame digests; old
clothed fixture numeric readback only; actual neutral Forward+ pictures and
motion; ordinary surface/volume and selected interface displacement metrics;
no claim about hardware timing. Observed display readbacks have no coherent
source frame tag, so exact traces that differ are not waived; record the
repeatability and full difference rather than falsely certifying parity.
Other Stage 2–6 requirements remain open, including curved support, broader
automatic eligibility, stable whole-mass motion, contact quality and final
three-way film. Existing `REACH_BREAST` symbol renamed `REACH_CHEST` without
changing the value as requested.
