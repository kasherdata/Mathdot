# Neutral dynamic support, 60Hz reference candidate

The same v3 numerical equilibrium gate and physical constraints published in
`STAGE1_CONTACT_AND_MOTION_QA.md` now produced 300/300 n2 cylinder reference
frames; 67 reached the additional numerical KKT equilibrium gate when
SLSQP itself reported an iteration limit. Maximum volume error .350643%,
minimum tet determinant .850522, sampled penetration at worst -6.39372e-7m
within declared 1e-5R threshold, no uncertain shrunk-boundary cases or
violating tets in accepted frames, final numerical nonadjacent contacts0.
Native baseline is unchanged. This is not continuous collision certification.

Crucial remaining weakness: 55 optimizer-success frames have projected
contact-adjusted residual >1e-4 (max .016888 at2.3s). The 67 KKT-gated
frames met independent strict numerical residual threshold, but optimizer
success alone did not ensure the remaining frames met it. At t2.8s full lift
centroid -29.458/+38.480/-.205mm, volume .9965844, velocity max16.91mm/s.
At5s max local speed39.89mm/s, centroid not restored; not settled, no timing
or high-quality dynamics claim. 120Hz same v3 repeat returned only80/600 frames, t=.675s failure
positive directional derivative. KKT stationarity1.2381e-8 but physical sample
gap -2.2023e-8R (-1.43 nanometers), outside explicit numerical gate -1e-8R;
zero violating/uncertain tets, no convergence claim. Keep strict gate,
a separate conservative +1e-7R sample margin variant is being tested.
Spatial refinement still necessary. No physical limit silently changed. Keep
all earlier failed60Hz variants. Raw per-frame JSON can be regenerated
with `neutral_dynamic_support_reference.py --n 2 --rate 60 --shape cylinder`.
Compact receipts `stage1-dynamic-support-60-summary.json` and
`stage1-dynamic-support-120-summary.json`.
