# Anthropic formal-math r12 — logarithmic HDR compression (REJECT)
Pin anthropics/formal-math6bb031d7ecd6f25331359cd20e5d4333f389da9b.12 distinct845 selected lines total140/6480. Round/Log,Places,Powers motivate known log grids. Equal32-bit RGB9E5, R11G11B10 and custom channel log2(1+4096x),11/11/10bit UNORM max64 or65504.4096 synthetic four-texel patches×3 channels, exposure .25–4, decoded bilinear linear-light reference then Reinhard/sRGB. Smooth/moderate/saturated chromatic/near black/extreme groups RMS shared exp .0374/6.9217/.00434/20.4838 max90.1,214.7; ordinary R11G11B10 .0987/.1052/.01361/.09107 zero>1 all12288 channels max.601. Log64 manual .05239/.05714/.00889/6.9831,1525 extreme texels exceed range; log65504 manual .08241/.09072/.01313/.07601. Hardware-like log-code interpolation then decode .5496/35.5119/1.39495/115.174 max248.03; four manual fetch+decode needed. LCG0x52b21e39,1664525+1013904223, per g1024 patches exp=2^(−2+4r),u,v,base2^(−8+9r),col3=.1+.9r, bright index=floor3r; g0 texel l=base2^(−.5+r),channel l*col2^(−.2+.4r),g1 bright2^(6r),other2^(−15+15r),g2 2^(−20+12r),g3 j0/3 l2^(4+8r),j1/2 2^(−10+10r),other l2^(−12+12r). Shared exponent e=clamp(floor(log2 max)+16,0,31), step=2^(e−24), double on carry if possible, mant0..511. R11/B10 mant6/6/5 step2^(max(−14,floorlog2x)−mant), nearest round/cap. Log normalized round levels2047/2047/1023. Display255*sRGB(exp*x/(1+exp*x)). Modeled not actual bit tie/hardware/GPU/render; ordinary independent floats win.
Paths lattices/proof/QL/Num:
Bits/Basic.lean d9ffb962bc642e871b818636ef870877d09e7e5c L24–55
Bits/BitVec.lean f347c54e7ba92c9b502677d6cd7f3b85bfd736c6 L24–60
Field/Grid.lean 230a4d849c1008fb2d379c229e698ea071169101 L32–47
Field/Half.lean 15f2fa143ed43d1d841dd80f95704fa00fa7427d L17–34
Field/Inequality.lean f5e9e141e8cc476c68c2b9dfc7f52baca417b6f2 L21–35
Interval/Ball.lean 1313b88a3d2f5fb8d1d8bc39dc7dafb7f7781c93 L47–59
Interval/Functions.lean 96c7366f9723ebfc990991cedd5e5c6fc9847b3d L26–32,85–89
Round/Floor.lean 3539ea6de8faa127d2c6b1a9913cee67fddcbb4d L16–40
Round/Log.lean aa00f67777d22b824657de4c10a9107ee354704c L20–39,60–66
Round/Places.lean e1f5057dba123a7e0980595be0dcc9bbff480d9f L21–53
Round/Powers.lean d6e1c292d5d7dde6143fdc600fa0f64adba2965d L19–29,40–61
Nat/Size.lean 087d92016b538179e8374b946eb2a4f1a76f012c L23–52
