# GLn: direction-aware texture sampling (round42)
constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451, GaussianModel/TensorProducts/. 12 distinct1339 lines; explicit receipts disjoint, canonical4252 unchanged. Source-only.
- Windows/Construction.lean a400b5d81b15ff47670fdf4c3835d92494922fb9 L1–94
- Windows/Depth.lean 7fa6552bb47e25d330d22e4aab43cdef284f03a7 L1–102
- Windows/Descent.lean 0c36eb7295b000dc2e208f9a3451a6f28f58d7c8 L1–120
- Windows/Period/Basic.lean e94b36ce777ec459b29f1ff76ed18c1faefdf546 L1–120
- Windows/Period/ChangeOfLevel.lean b47132064e12d277f71b939e7eee76e385a2bad3 L1–120
- Windows/Period/Count.lean cafd48380332af62b7f3d7c80e3a31d9005e23a5 L1–120
- Windows/Period/Exponent.lean 4db84d45cb90d9c202a065ecb14a26ecad464e96 L1–120
- Windows/Period/FullRank.lean 9f3090f44475442d96b915ef9d163ce0dd941662 L1–98
- Windows/Period/Limits.lean 76939db1c6ab96633ac9c774aa25ec111aff17a4 L1–88
- Windows/Theta.lean f83bebb083404e4a4d7c3f8f53095d4424932fb9 L1–117
- Windows/UpperHalves.lean 51817fdf9ef13a8d3044f01008e53914e5e21f1c L1–120
- Windows/WindowNumbers.lean baf53be212e4bd1e882f316cc4eac69d3c7202c5 L1–120

Count L20–42 / Exponent L41 inspires 7-point Latin pattern x=(j+.5)/7−.5,y=((sj mod7)+.5)/7−.5, s1..6 chosen by response error to sinc(kx)sinc(ky) of descriptor dominant frequency. 24576 calculated box footprints random .1–5cycles/pixel, direction/phase, dominant amp1+two hidden waves0/.25/.75, metadata mismatch0/±20%. At hidden.25 exact metadata selectedRMS.10907, fixed.24241/random.24298/Hammersley.23199, ordinary analytic dominant+sample residual.07982. Mismatched selected.13816 vs random.24453; hidden.75 .24757 vs ordinary.23863. Equal six-bank selection12,288 tests ordinary random Latin best vs prime-field: pure .09754→.07373, hidden.25 .12831→.11065, .75 .26275→.25628 but max.9943→1.2649. HOLD authored frequency-aware sampling only, ordinary exact/mip/EWA/control variate stronger, selection42 response cost or LUT. Signed scalar not image display; no GPU/visual/proof claim.
