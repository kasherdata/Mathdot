# GLn: linear fog illumination integral (round38)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1400 selected lines, canonical4252 unchanged. Source only.
- Cycles/ThetaSums/Cosets.lean 12d6da996f166b4ce3f544f973bd56d549be4235 L1–120
- Cycles/ThetaSums/RealWhittaker.lean f76c138ef34eed3d1906de97999225cdad2a17a1 L1–120
- Cycles/ThetaSums/Terms.lean ddab76bb36b2075c859c6a371307b9c8f4408297 L1–120
- Cycles/ThetaSums/TestFunctions.lean 8471daad97a51045b93adf53ab8e5ff4de0ca9e7 L1–120
- Volume/FibreClasses.lean e7455f795f90e91b510865979c71074ea91352b6 L1–120
- Volume/Haar.lean 7574876b0a9e550aba75858255ac99bdfe2552e2 L1–112
- Volume/Halves.lean 15ab740ccaf447c17b8d70723ac940008a4a8684 L1–88
- Volume/Independence.lean 831d3910fdd13a799d1a3619a35d9695b87d7d92 L1–120
- Volume/Limit.lean 300b0dbfa15b1a2d3ad3285f78982deb5e06b4ce L1–120
- Volume/Periods.lean 7b9d1263abfccec0cb07234ce13497945f81ac0d L1–120
- Volume/Translates.lean 37b240a608779099f7d106d2e9c205fe07a342d5 L1–120
- Volume/Tube.lean 9eedc7f1918cf7fbc0ebf93777e2d5342f01b5d6 L1–120

Volume/Haar L20–33 and Limit L29 inspired constant extinction τ, linear source a+(b−a)u. W=−expm1(−τ), J=(W−τexp(−τ))/τ or small τ series τΣ(−τ)^k/[k!(k+2)], C=aW+(b−a)J. 16384 calculated random cells (4096 per logτ range [.00001,.02],[.02,.2],[.2,2],[2,12]), 256×2-point Gauss reference. Midpoint RMS .000002524/.00041795/.02208465/.12300350; 4 substeps .0000001577/.000026133/.00143056/.01223666; candidate max band1.91e−10 quadrature floor. At2–12 τ, midpoint3192/4096,4 substeps104/4096 >8/255, candidate0. Interior bump at τ1 ends .1 plus 4u(1−u) exact .477765, endpoint .063212, midpoint .695333. HOLD optically thick nearly linear source only; ordinary exact-linear integral same, no assumption of engine midpoint or actual GPU/display result. Not proof verified.
