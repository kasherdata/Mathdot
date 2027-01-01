# GLn shift-factor frequency notch (round 34)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct,1248 returned lines. Canonical4252 unchanged; subsequent explicit receipts disjoint. Source extraction not proof verification.
- Crossing/SparserLattices.lean 28bc1a27d63f3d8adf5e7056ed997e02610a66c5 L1–56
- Crossing/SublatticeChain.lean de8d05eaa531c62d7cff99b344798ce53132a88e L1–120
- CuspForms/FrequencyDeletion.lean 5b4cf775c1da2a6ed9614dfa6ea19d15ee428a37 L1–120
- CuspForms/FrequencyDeletion/CauchyIdentity.lean 5e64a8ddb3fb791ff3785ca06ce8788942be4406 L1–120
- CuspForms/PoincareSeriesKernels.lean d78362eb89118880d982d5af07c1fb0e2cd2a360 L1–95
- CuspForms/PoincareTail.lean a29c44cbf786f80d0767f4ba07390e9d6b638daa L1–120
- CuspForms/Smooth/BoundedHeightLattices.lean 7163c0451f77ed81f398f557357cbe8c09085f13 L1–55
- CuspForms/Smooth/Convolution.lean 5bb283c010516922816f687afb3bfeadf5ecdd4f L1–120
- CuspForms/UniformErrors.lean f62fda306b7fba24134d251802851a9cd9dbc307 L1–82
- CuspForms/WhittakerDecay.lean ea1ce3b5751139ad313cb66ba3ebb501fd8dbd7f L1–120
- Hodge/LatticeGaussians.lean 115ab0c6040c92a7adcc9af7951f1c846b824605 L1–120
- Windows/PatchLattice.lean a133a275b3b27da6c852657868ee2efff51b6507 L1–120

CauchyIdentity L22–33 shift factor gives ordinary FIR H(ω)=(cosω−cosω0)/(1−cosω0). ω0=.8π taps [.2763932,.4472136,.2763932]; 8192 calculated checks difference≤2.19e−14. ±1/5/10% frequency drift RMS leakage .00576/.02883/.05780, peaks .00831/.04425/.09485. Genuine .3π/.5π detail amplitudes .77213/.44721. HOLD general; ordinary notch identical, EWA/mips/temporal AA stronger. No native/visible evidence.
