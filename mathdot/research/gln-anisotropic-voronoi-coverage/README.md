# GLn r49 — exact procedural cell coverage (HOLD)
Pin constantterm/gln 9924a353b78b2920c20fdf585ae0e302d6206451. 12 distinct FiniteCovers selected modules1358 lines; canonical4252 unchanged. CostFunction/Locality/CellSeparation L37–43 and PartitionLattice L11–17 motivate finite Voronoi coverage for footprint c+Ux+Vy,x,y∈[-.5,.5], s0 nearest center, Δi=||si−c||²−||s0−c||². If Δi>|(si−s0)·U|+|(si−s0)·V|, site i cannot beat s0 anywhere; ordinary exact halfplane clip remaining sites. Calculated 3072 finite25-site jitter±.35 grids, footprint bands .03–.2/.2–.8/.8–1.5, anisotropy1–8 random orientation. Full all25 clipping reference exact; candidate RMS/max0 double, weight sum≤2.22e−16. Ordinary two-nearest RMS .002688/.032354/.071251 max .077/.332/.412; ordinary4×4 .007542/.015022/.022776;8×8 .002509/.005531/.008416. Two-nearest fails765 above8/255,1020 true≥3 cells. Exact one-cell counts849/366/16 vs ordinary radius771/220/1; retained1215/2159/4771 vs 1322/3119/8834; full clipping calls53347/70926/105720→414/3433/17244 plus25 guards/footprint. Ordinary baked or Delaunay/Voronoi geometry stronger static; HOLD dynamic authored finite complete sites and constant cell shading only, no GPU/rendered visual or proof verification.
Exact paths relative GaussianModel/FiniteCovers:
CostFunction/Boxes/AverageCostLeak.lean 58c355aaca283c0714ccb30e5bcd9e45592f2ab0 1–120
CostFunction/Boxes/CellwiseConstants.lean 0b3bde6b49733ca2ab452fd6fadd3031df03209e 1–120
CostFunction/Boxes/RemoteTestProfile.lean e37b4a805d1f0f44fe3c7e805411f40615381012 1–120
CostFunction/Boxes/SubspaceSpreading.lean 83e556940e11b5f4dcc1e30f20510328adaea0a3 1–120
CostFunction/Boxes/Symmetry.lean fb28a99c97c2cee8b732ab6a1ab9802301fce8c2 1–120
CostFunction/Boxes/TestProfileErrors.lean 71f7ead958c9879198c2fae1ec63b52597dea274 1–120
CostFunction/Locality/BoundedOrders.lean 8f770780886e7bea28220eedc9fb3e90c523a1c9 1–70
CostFunction/Locality/CellSeparation.lean bd7cc5da4e0600ec733248d41bcb437cf9503bf3 1–120
CostFunction/Locality/CosetArrays.lean 85f708535f58559e5ac54b347fcd63210cdcb569 1–88
CostFunction/Locality/GateCost.lean d0c883a24175ecebf0f59d0d3a48b85cad727f3a 1–120
CostFunction/Locality/LocalSum.lean 40b42a73544579417fcfd767197c71c620e08eaf 1–120
CostFunction/Locality/PartitionLattice.lean 10ff62377af802c9234b22eb48157615e9800a63 1–120
