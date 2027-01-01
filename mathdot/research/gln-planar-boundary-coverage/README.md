# GLn: planar boundary coverage (round36)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/, 12 distinct1277 lines, canonical4252 unchanged. Source screen, not proof checked.
- Hodge/Annihilation.lean 0e5da2a84c835886e93e3187d4e7c7fd5409d5db L1–120
- Hodge/Comparison.lean 1bec07d772fd95fa0f100028b15c6059f8c74bf3 L1–120
- Hodge/Excess.lean dfa99f1c086b3b8cce5fd6cc935c978fb156d49e L1–120
- Hodge/GaussianHalves.lean 2317626d943470406ac99b17e716db5fd37fd213 L1–120
- Hodge/LatticeToCutTime.lean fee24c6e28b5a8ffb5f1aa1120b0afa0cde02e11 L1–76
- Hodge/Tube.lean 538fb598d252d3f21ca6d704c51540a583565552 L1–120
- HodgeSign/BlowUps.lean ee47520cb8e9dc7c03fd2a4dd16e9cbf5ffe9284 L1–68
- HodgeSign/ToricClassesCost.lean a1ec162393029bf5d2a516274498a43667e25ac8 L1–100
- Polarisation/Differences.lean 2b78255dfebb19646bf9fda2f53a866ddd074c63 L1–120
- Polarisation/Perturbation.lean 0044eb53e09372aa584c82de4ee697d929170b1a L1–120
- Polarisation/QuadraticErrorBoundsCost/NegligibleClasses.lean 0b3ddec2129e56f1f2af685b639c5592f223a6d8 L1–120
- Polarisation/Slope.lean bc930ac9b6de928709000353b570ad9397da4b5f L1–73

Polarisation/Differences L10–24 and Hodge/Comparison L25–30 inspire standard box-integrated threshold coverage with 0<a≤b: 1 for t≤0; 0 t≥a+b; 1−t²/(2ab) t≤a; 1−(t−a/2)/b t≤b; (a+b−t)²/(2ab) otherwise. Exact polygon clip ordinary baseline, max numerical difference3.33e−16. 16000 synthetic footprints log-uniform1e−4..1, t=(a+b)uniform[-.1,1.1]. RMS linear .040096, smoothstep .046175, SS4² .047413, SS8² .020935, SS16² .009216, four strips exact long-axis .000925, candidate7.28e−17. Linear4196/16000 >8/255 coverage error, ordinary four-strip & SS16² zero. HOLD authored locally planar crease/ridge/two-lobe light threshold only, ordinary clip exact, no native shader/GPU/visible result.
