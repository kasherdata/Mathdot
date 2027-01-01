# Google P2: representative actual lighting samples (round 21)

Source screening, not verified proofs or a renderer implementation. 32 disjoint new canonical IDs; proposed 3705/11003, from 3673; 29,373 primary module lines retrieved, selected mathematical passages screened. Proposed sorted-ID FNV1a64 (terminating LF) 893835a8d214062f.

2205.04203 StrongRRQR L1017–1055 suggests selecting actual source columns (for example authored probe/material-response snapshots) rather than abstract basis vectors. Under the stated rank hypothesis, the spectral residual is bounded by eta*sigma1*sqrt(1+f²*k*(p-k)). For p=64,k=8, f=1 or 2, calculated multipliers ~21.19 and ~42.34. Too loose alone for perceptual acceptance. Ordinary truncated SVD gives a best spectral residual <=eta*sigma1; ordinary pivoted QR/strong RRQR only when actual source-column selection matters. No new method or visible gain. Source 2404.15188 connects homogeneous even functions' Fourier transforms and Funk equator integrals; ordinary SH remains the comparison, not a general BRDF operator. 2202.04004 principal-plane repeated reflections reduce to ordinary rotations. Standard convergence/normalization cautions retained. HOLD, source-only; no GPU, native engine or visual comparison.

## Exact receipts
Repositories google-deepmind/formal-papers-YYYY pinned 2024 386f845dce130a8604f86e8df99303918c544a9f; 2023 b88130070ffb844bc77a5c0ce553e87c8954dea7; 2022 3945eb921d3385b07ded8c4eca6bd2645f624f10; 2021 44d59df0aa601f2129f6a1eab8d44caedfddbccc. Path arxiv/<ID>/Papers/arxiv_<ID with underscore>/<module>.lean.
```
2405.12945 GridConstructions 606–622 2a663620fb37a3686e94f226ae1bf8512d836b15
2404.15188 SphericalRadonFourier 708–724,888–909 0f41ad68b312cc46f36bcbee504216b5a040e108
2401.05841 SmoothedAnalysis 933–949 466049c144b914ec42252b39410b42e4438a0738
2312.10866 EisensteinLattice 1344–1360 8a5a04f86cdbb64f6f456b8f870db43280832283
2312.02024 ConicCharts 641–657 0206bd58d495f40abe54a251008a5fb8909d5eef
2311.15767 HomogeneousSpline 775–791 f4e2f212bbf6d0d5b342f27a7c7894a4fbc24849
2306.12593 MeasureMultiplicity 564–580 90a79b540828ed6cc9ad1392c3f0d6c120c5fd0c
2306.01335 DiagonalFilter 961–977 e90e4f9bc17364779ee4ce41932e8d8c7214500c
2305.19777 LatticeBases 686–702 1e983e047b6e9f76669777f72d35d2731a31964b
2304.09188 MultibrotLemniscate 314–330 6e1de63c697b3af752ca9a4dbc300b669f7213c4
2303.09632 PlanePartition 649–665 367d32cb09a724c4d9927d71308db47b58cd0427
2203.00240 OscillatoryExamples 819–835 bc2c0dc7d56e217a85031e726f8ff7ba859f983b
2202.12381 SolutionError 1120–1136 18f3c84c110d482f5849469839688a010c97fa15
2202.09759 ConvergenceRates 1371–1387 444722768044ef915dc8ac732f38960e2095abbc
2202.04004 PrincipalAngles 1283–1299 7580f5b370c3bbd14ff77c291eea21f3f60e0f77
2202.03185 NormComparison 781–791 084918506b92917fd94396ae43bac88ecab9053c
2201.13308 BlockToeplitzSolver 988–1004 9932a7ca0e4f8e1e973f8378ee2eca69137d9a84
2201.09411 GreenOperator 1050–1066 02398ff8c2f9411975f6866c7e1fdea853c8cf13
2201.05631 Conics 521–537 fb677e9260da6d79c1010771fe8bf0b6ee895f63
2201.05628 SassenfeldMatrix 307–323 ab879eb61b290ab3e9e47f12abf88cd7f02ebd0b
2112.11765 MainInequality 789–805 e2c36ec2498ef2cee0df2e9231421b91cb302b9e
2112.04591 QuantitativeEstimates 1004–1020 5f30ec3e7cc5f03c9b041760f0ffa4079d52061f
2112.04080 HolderConvergence 569–585 5a0ba1c1118b8dff1bd517e37a34d5d18e6270b4
2112.00420 ExtendedImportanceSampling 1163–1179 7836ac121e62d1d933b0db1633845099afde368a
2112.00064 Quadruples 1461–1477 56940eab26433fc13e7814463de581153e183439
2302.12950 ComplexModel 428–435 0598afa3c835f22e94574547e519b387beaf6e8d
2301.06414 SphereGeometry 531–547 fc846b8ab2ed19b1eed933b1f5583320fa88c2db
2301.03476 Stability 760–776 46df9f8c3400ce86b809846b505c89c53a6dc048
2212.13531 OscillatoryBenchmarks 431–447 7b4b270ff0c89dd0715dd8818345d284419b8396
2207.07865 ActiveWedges 1069–1085 222dce769481c1d956a9e8f35c953e34c2e73f65
2206.09022 VarianceReduction 607–623 f03fe6ff823ae09f6bd11f9bed3006c952ee7f18
2205.04203 StrongRRQR 1017–1055 3d8cc1ea1be9d5ec9d85bf30a9f4836221154fe9
```
