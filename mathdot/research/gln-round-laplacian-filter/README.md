# GLn source screening: circular Laplacian filtering is not anisotropic filtering

12 explicit new source modules, 1182 returned lines. Existing canonical gz decompressed SHA256 8ca4193b068eb229d0e6d8fb218158c9e9c32afc425b2bfb057bd290ffc1c3d8, 4252 IDs; all new paths absent and distinct from prior explicit screens. Do not increment canonical coverage while missing historical IDs unverified. Not a proof verification exercise.

Independent real-flat 2D analogue of source round averaging identity: ring mean M_R f−f(0)=(1/(2*pi))* integral over |x|<R log(R/|x|) Laplacian f(x) dx. For x²+y² correction R² exactly. For f=x²−y² Laplacian zero yet ellipse circumference-parameter mean is (a²−b²)/2, or 1.5*b² for a=2*b. Thus spherical correction says nothing about anisotropic screen footprints without full Hessian contraction tr(JJ^T H); clipping and discontinuities also invalidate naive smooth transfer. Ordinary EWA/aniso mip/exact authored analytic filter stronger. Calculated examples; no GPU/visual/native test. HOLD new shader.

Pin 9924a353b78b2920c20fdf585ae0e302d6206451, prefix GaussianModel/FormsAsCovers/FormsAtInfinity/Smoothing/.
```
Average.lean 90592bcdfd4ab65930c306ed4be74b8a953815ae L1–100,26–34
BasicSymbols.lean bbe2daa9423e5e72392022a0268dfd1ed8e68a99 L1–100,40–64
DifferentialOrders.lean 5d3e44e747117fc620be37de1f30c41e995a6a2f L1–100,23–45
FlatTranslation.lean 544e60d7c063af0608bb5b7395382a838f46cea1 L1–100,14–41
FrequencyClasses.lean 7ec38eaad8ef0bfd1deffb96439daaafa14c1d3c L1–100,20–45
GradedOrders.lean 45dc22b1e493ffc7539fcc1043f1ac645c0c592f L1–100,45–66
GreenNewtonPotential.lean a85c32a43d1db1aaa4cacdb90142bf5faef381af L1–82,19–27,41–80
InvariantFrame.lean 81b6f4aac7ec1a45b57630d1aca877b167209638 L1–100,14–24
KahlerIdentity.lean 0b477bbac79c7d21ac448676bcd1c21bc0b65bc0 L1–100,13–36
NewtonOperatorOrders.lean c5104f11c63410aec49b187b56e4237544a9f1c4 L1–100,23–63,79–94
SourceOrders.lean 35f58256674eac8101fdec2cd4fbb3cc17a5b5e8 L1–100,18,42–49,94
Symbol.lean 8e9f35456f2b59dee1d5cee844d718f576758889 L1–100,20–59
```
