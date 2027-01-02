# GLn r53 — endpoint motion quantization (HOLD specialist)
Pin constantterm/gln9924a353b78b2920c20fdf585ae0e302d6206451,12 distinct1328 selected lines, canonical4252 unchanged. LongSweepGate L10–18,20–22 ordinary telescoping round endpoint differences eliminate cumulative drift vs separately rounded deltas. Calculated 256-pixel periodic strips×600 frames×4 signals×3 speeds, scored1,658,880 pixel frames/method after60 warm-up, exact current box-filtered texture + history .9 motion reprojection linear or Catmull-Rom, no noise/occlusion/clamp. Display spatial/temporal RMS: full linear18.604/4.168, full cubic15.002/3.945, independent1/16 linear19.173/4.209, endpoint1/16 linear18.574/4.306, endpoint1/16 cubic14.863/4.079; quarter independent linear25.835/4.885, quarter endpoint linear18.063/5.531, cubic13.398/5.523. Phase drift max independent10.809px vs endpoint1/16 .031244px, quarter .124995, full F32 1.11e−7. Low freq full cubic .779/.017 vs endpoint cubic1.046/1.182 (flicker). Deterministic v=.018+.008sin(.031n),.12+.045sin(.03n),.14sin(.02n), x0=0; signals .5+.45sinc(k)sin(2πkx) k=.125/.3125; mixed .5+.2sinc(.0625)sin(2π*.0625x)+.15sinc(.25)cos(2π*.25x); thin g=.3+.8Σ128[2sin(πm*.25)/(πm)*sinc(m/8)*cos(2πmx/8)]. True current g(i−x), H0=true, Hcur=.1g(i−x)+.9interp(Hprior,i−q); q=F32(v) or nearest qstep or telescoping endpoints, mod256; Catmull-Rom offsets−1,0,1,2. Display255*sRGB(clamp(H,0,1)), temporal change error. Ordinary full precision wins stability, direct exact current zero synthetic error. HOLD low-bit coherent motion packing only; no general TAA/GPU/actual render/proof.
Paths GaussianModel/FiniteCovers:
CostFunction/Markings/CarriesRareEvents.lean 8cc04ce42f8ce45f629282fe0bdb5f2b1dea747a L1–120
CostFunction/Markings/ControlledTranslations.lean 209b72ace3a509ef6d104cbf8c61dc6b39e96a8a L1–120
CostFunction/Markings/DigitLevels.lean fadcc71293f3bb09352ddd5d66bce89fade646fb L1–120
CostFunction/Markings/Entropy.lean d7881ceba22f243b1f408468907732f194f6ff90 L1–120
CostFunction/Markings/MarkingBox.lean 684c3adf42499905843e52e4f8d9f67a357fae23 L1–119
CostFunction/Markings/ThinVectors.lean c672eab6d82eb177d883641d024388b0e63387f5 L1–120
CostFunction/Markings/WordsAndCarries.lean 1753cfef6a277a683676d06ebcad20b993147934 L1–119
IsolatedValues/DitheredDigits/Blocks.lean e70fdec83b01e418c5090d81c23744c299ec3d90 L1–81
IsolatedValues/DitheredDigits/CubeFace.lean e16fcc08a48cd06988d10d0cb6be2c55ca7c6133 L1–120
IsolatedValues/DitheredDigits/LongSweepGate.lean 2326aed5c27dee48e1f4ba437cd5699e38fa00c3 L1–81
IsolatedValues/DitheredDigits/RoundedPairings.lean d0d5a6e1ead90ca0edf6a8f77c40ba5649eb431b L1–88
IsolatedValues/DitheredDigits/SweepTests.lean 7b137d511ff3582aba33cdd688d7c4a8a804342d L1–120
