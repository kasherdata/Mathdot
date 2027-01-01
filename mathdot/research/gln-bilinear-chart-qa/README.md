# GLn/ABC 12 spectral geometry screens: bilinear chart QA
Pin9924a353b78b2920c20fdf585ae0e302d6206451; 12 actual paths distinct verified4252+later sources, 1269 selected returned lines, unknown50 no canonical count add.
| Path under AbcConjecture/Foundations/Spectral/ | Blob | Returned / selected |
|---|---|---|
| Blowup/Cone.lean|38bdb08f526da207fa2902350964119834732c44|1–115 /14–58,66–105,106–115|
| Blowup/FlatStrip.lean|f98b6f4778d661bd96ac81c61780dd8e0d95fe03|1–115 /14–35,36–68,97–115|
| Blowup/Geodesic.lean|d2b195af0545a48974530738b814d588198eaaae|1–115 /29–40,52–79,81–113|
| Blowup/HalfPlane.lean|c5b4f5d5a7e732d659b5087c2c91ec6e82e29599|1–115 /15–20,43–58,59–104|
| Plane/Strainer.lean|e903d4b4bb9d6df1bf6e944077355674d45e6fca|1–115 /11–31,39–59,60–114|
| Plane/TangentInequalities.lean|12abfb125fb13c4e8cf639aea748f9f456381568|1–81 /11–20,36–58,59–69|
| Plane/Tripod.lean|e1d428e4cd54438e397a3682d8a8258aab260df9|1–87 /13–17,35–58,59–79|
| Polygon/ConvexHull.lean|376d30e9041bec5ff872d4bcb71fc2fcb6b19d08|1–66 /24–34,38–63|
| Polygon/InscribedPath.lean|c80e8b74ab8fa2ff069b3251bedf01969a600d5e|1–115 /13–34,35–53,54–75|
| RuledSurface/FlatSquare.lean|31e659c346c49e04438801b5c64694720c9fd2de|1–115 /14–30,31–62,71–104|
| RuledSurface/Quadrilateral.lean|b7bfdc0782501144ffdcacae03d580e63b2b5d43|1–115 /14–35,36–67,88–115|
| RuledSurface/Ultralimit.lean|ada6475ce7bc0acea75dc2c662cf40a65350a187|1–115 /13–44,45–67,94–110|

Explicit bilinear X=A+u e+v f+uv w with e=B−A,f=D−A,w=C−B−D+A. J0=[e+.5w,f+.5w], ||ΔJ||≤||w||/sqrt2=δ; exact secant is J at uv midpoint times difference, so (σmin(J0)−δ)||p−q||≤||X(p)−X(q)||≤(σmax(J0)+δ)||p−q|| (require lower positive). N difference linear in u,v; δN=.5(||(e+.5w)×w||+||w×(f+.5w)||), if δN<||N0|| angular deviation≤asin(δN/||N0||). Conventional Jacobian/SVD diagnostics already strong; triangles constant derivative. Arbitrary surface square corners/flat boundary not enough: X=(u,v,h sin²πu sin²πv) has arbitrary interior h. CAT and ultralimit assumptions not finite mesh error. HOLD geometry/material QA for expressly bilinear assets only, no stopped mesh simplification revival, no rendering test.
