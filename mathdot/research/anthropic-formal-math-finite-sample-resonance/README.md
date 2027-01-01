# Anthropic formal-math r5 — finite lattice sampling resonance (REJECT)
Pin anthropics/formal-math 6bb031d7ecd6f25331359cd20e5d4333f389da9b. 12 distinct targeted bodies902 lines total56/6480. Fourier/Exp L54–65 finite centered regular mean D_N(k)=sin(πk)/(N sin(πk/N)); stable q=round(k/N),r=k/N−q, D_N=(-1)^(q(N−1))*sinc(Nr)/sinc(r). Ordinary exact box mean for affine sinusoid .5+.5cos(center phase)*sinc(kx)*sinc(ky), deliberately not Nyquist cutoff. 65,536 pixel atlas four panels×16tiles×32², low k∈±.4, moderate±4, high±32, resonance kx∈{8,16,32,64}+{0,.01,.05,.2}, ky∈[.08,.24]. Xorshift32 0x9be84c17, two k draws then phase (resonance one ky then phase), centers x+.5,y+.5. 256 direct pointx3,y7 per tile N4/8/16/64 max difference1.38778e−14. Linear RMS point/grid4/8/16/64 .30569/.18185/.17667/.14382/.08218; display code RMS70.43/37.52/36.64/29.85/17.09; >10 codes51725/23028/19113/11325/3823. Grid64 high nonresonant .0000357/code .00600, resonance .16436/code34.18 max151.3; exact ordinary continuous analytic zero by definition, also cheaper2 vs4 sinc. Calculated screen-sized numeric test, not render or perception, no GPU or arbitrary projective shader claim. REJECT general new method.
Paths relative lattices/proof/QL:
Analysis/Fourier/Exp.lean 2c2a821713b27ff8f9dce1cbedbf2b8ce0e548ad L25–52,54–65
Analysis/Fourier/Gaussian.lean a40a306f27c3e4cb70c5a8c74dd32c034fe2adf8 L25–54
Analysis/Fourier/Taylor.lean 2207bee4ad5f5e7cea77da6ceb0e1b7d9157bca5 L20–40,47–64
Analysis/Fourier/Poisson.lean c08927070201511cf50dbffe02707f365011ef5b L28–68,70–98
Analysis/Fourier/Graded.lean f13cc84e08c287d4afd73000ee00be0d5e54c363 L21–47
Analysis/Polygon/Interp.lean 6420602a2e709802009fe6e81752ae14b341895c L22–61,68–98
Analysis/Polygon/Hull.lean ca1ffd793cc594305ce6ed693dbc4036238895c1 L22–52,54–63
Analysis/Polygon/Vertices.lean 90071a532133c11e22aa0eee141431140046c8c0 L25–49,51–76,80–95
Analysis/Polygon/Concave.lean e94c7ea85fe74a92df2b4ee9c9f136392540cb39 L29–51,55–78,93–100
Analysis/Measure/Prekopa.lean 26ce4e4d86bb439150a45b8c338f29b11105118f L25–61,63–83
Analysis/Measure/Inequalities.lean 3c272ef14e49abff61af128c06fa7029c8015f27 L24–35,39–66
Analysis/Calculus/Interval.lean 0066ac432ce74b87a3a9e2f49b95fb5a62abc96e L25–30
