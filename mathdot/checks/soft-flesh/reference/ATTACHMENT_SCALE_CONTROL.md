# Attachment stiffness and cell-size classification — calculated control

**No solver changes; no native classification result.** At exact diagnostic candidate b290645e64007e80a00204d310252d63d9193082, the existing body source `modules/mathdot/mathdot_flesh_body.cpp` (blob 080244b24ede24568351d0236a05678242a9225f, L727–742 and 772–773) accumulates stiffness-weighted core occupancy and mass, then allocates point springs. L1045–1047 classifies raw hold >= mass × firm threshold with the existing near-skin/firm exception. `mathdot_flesh_3d.cpp` (blob c253004e7b2a0b4e3be40a4adafcaff652988cad, L1050,1056) passes FIRM × scale², and L640–641 scales point hold by scale and inverse physical mass.

For non-exempt points, positive raw mass, no tiny GPU mass floor, h = physical cell size, density 1000 kg/m³, q = stiffness-weighted held fraction divided by full fraction (units Pa), structural k/m = 60q/(1000h²). This is not a measured q for either cage. A single fixed q=2000 Pa crosses the existing threshold 400,000 s⁻² on refinement:

| h (mm) | k/m (s⁻²) | q at threshold (Pa) | Hypothetical structural class |
|---:|---:|---:|---|
|25.2|188964.47|4233.6|Moving|
|8.4|1700680.27|470.4|Still|

A finite volume of independent point-to-rest springs has aggregate stiffness proportional to h⁻² at fixed q; a one-cell layer has aggregate stiffness proportional to h⁻¹. Elastic element stiffness also contains h from its gradient basis, but those are coupled deformation terms and not independent external springs. The existing point springs may deliberately approach a rigid-core penalty. No justification exists to globally lower FIRM, change the near-skin exception, or identify all held points with an interface.

For a fixed physical Robin tangential surface compliance use k_i = k_s ∫Γ N_i dA, where k_s [N/m³] is traction per displacement. For a fixed-width volume foundation use k_i = ∫Ω k_v N_i dV with k_v [N/m⁴]. Partition of unity makes rigid translation energy independent of grid size. But a boundary-half-cell mass/area ρh/2 still leads to k_i/m_i = 2k_s/(ρh): at k_s=4e6 N/m³ the values are 317460.32 vs 952380.95 s⁻², crossing the same threshold. Therefore even a correct physical traction discretization cannot make a per-point mass-normalized hard classification universally resolution-invariant.

An illustrative neutral hemisphere R=65mm, G=700 Pa, fixed 20mm shear layer, k_s=G/δ, has A=0.0132732m² and V=0.000575173m³. Its rigid-mode tangential K=464.563 N/m and F=5.450 N at 75° yield u=11.732mm. This ignores distributed strain and is not a prediction for the full pad. A corresponding one-dimensional slab under shear with H=0.065m has exact u(z)=ρaH/k_s + ρa(Hz−z²/2)/G; base17.598mm and tip46.194mm. These are analytic controls, not measured output or calibration.

## Next acceptance decision

Wait for native grid-preflight counts/histograms. If they confirm nonmoving interface points, a physically declared material/support classification and resolution-consistent force discretization may be investigated separately. Keep hard normal support and legacy zero-glide behavior. A change in point classification alone is not sufficient; independent geometry/contact/volume/stability and visual gates remain. No claim that any of these hypothetical values describe the actual fine cage.

Reproduce using `attachment_scale_control.py`. Values independently recomputed by coordinator; no engine/GPU timings.

For the next offline physical reference only, compare h=25.2,12.6,8.4,6.3mm and a shifted grid origin for a fixed holder and material. Use common points within R−max(h0,h1)/2; observe q from actual held/full and distinguish the near-skin exception. If normalized values cannot be gathered for the same point, do not infer correspondence from aggregate histograms. Independently compare lumped mass and summed spring force/energy for 1mm uniform translation: the 65mm single pad has mass .575173kg and, for the illustrative Robin parameter, total force .464563N and energy .0002322815J. Double only for two disjoint supports. This uniform-mode check is a necessary discretization control, not a volume/contact/motion certificate; the full reference and hard support geometry remain required.
