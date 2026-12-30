# Cheap local wetness/temperature cues with conservative phase relaxation

Baseline 80acbce3de5f80060be41e9946275293a84d410a; standalone research, low priority, no native/PC/main/WATER/SKY-CLOUDS/fog/claimed files. Cloud Claude board refreshed. This is an authored game-environment local bulk model for neutral stone, cloth surface, leaves; NOT a full weather, meteorology, plant or human physiology, hair/cuticle, condensation film fluid, evaporation energy-balance, freezing or real material solver. Prior coarse graph heat research distinct; here coupled local phase conversion and wetness visual cues. No GPU or frame-time claim.

Primary prior: [Bolton 1980 saturation vapor pressure](https://igf.fuw.edu.pl/en/courses/d/7ZLY5MFPN4LGKAWSLQXZEKDPIEFWTBIE2EJUUAM7HH56CAH32RXQ/bolton_1980.pdf), [ASHRAE psychrometrics](https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch01/F25_Ch01_si.aspx), [FAO weather and evaporation inputs](https://www.fao.org/4/x0490e/x0490e07.htm). The ideal vapor-density law S(T)=1000*611.2 exp(17.67 T/(T+243.5))/(461.5(T+273.15)) g/m³. Bolton formula only for water, limited T; synthetic model [-20,35] Celsius (subzero represents supercooled liquid reference, NOT physically modeled ice; real freezing conditions refuse). Constant latent heat L=2.45 kJ/g, effective cell heat capacity C kJ/K, fixed 1m³ equivalent volume, one common bulk temperature, physically simplified modeled energy C*T+L*m (not exact moist air enthalpy at arbitrary pressure). Rates k author parameter, not measured wind/mass-flux calibration. External heat/rain/vent sources explicitly accounted.

## Mathematical local update and bound

m is vapor grams, w liquid film grams, M=m+w, H=C*T+L*m. During isolated phase change, preserve M,H by reconstruction T=(H−Lm)/C,w=M−m. Let q(m)=m−S((H−Lm)/C), dm/dt=−k q(m) projected onto [0,M]. q'=1+(L/C)S'(T)>0. S'=S*A, A=17.67*243.5/(T+243.5)^2−1/(T+273.15); S''=S(A²+A'), lower bound on [-20,35] positive from extrema analytic terms (source checks). Hence S' bounded by endpoint values for certified temperature interval. Dry unsaturated with no film, equilibrium, or kdt=0 exactly skip. No negative film/vapor.

Initial sign of q gives direction of motion to unique constrained equilibrium; x is nonnegative displacement. With q0=|q(m0)|, x'=k(q0−∫_0^x q' ds). q'≥1 provides reachable bound min(available, q0(1−exp(−kdt))). This bounds T during step and allows λ_min≤q'≤λ_max from endpoints. Comparison with two linear ODEs, clipped at available mass, yields
x_lo=min(available,q0 * (1−exp(−kdt λ_max))/λ_max),
x_hi=min(available,q0 * (1−exp(−kdt λ_min))/λ_min).
Choose midpoint clamped to available and conservative q0/λ_max (does not overshoot equilibrium), record error max distance to interval endpoints. Partition timestep when tolerance not met; add accepted error budgets (phase flow is nonexpansive in m on fixed invariants due monotone q). Temperature error ≤ L/C times water error; synthetic wetness V=1−exp(−w/1.2) Lipschitz ≤1/1.2, so conservative local visual-driver error. No rendering/shading guarantee.
For stiff long step, bracket constrained equilibrium within reachable interval and verified temperature domain, bisection and exponential residual bound |m(t)−m*|≤|m0−m*|exp(−kdt), with practical 2e-13 additive roundoff allowance for tested range (not formal outward floating bound). Refuse out-of-range temperatures; no extrapolation or clamping away latent heat. No guarantee of accuracy for changing external sources within the isolated step. Time splitting across transport and phase unverified continuum order, field comparison uses same splitting to isolate phase integration.

## 839 local stiff controls

Six effective C=.6,1.5,4,12,35,100, rate .02–1.52, dt .08–20s, varied initial humidity and film. Reachable model-domain prefilter, qualifying high-resolution projected RK4 comparison at 2048/4096 substeps (max gap 1.57e-13). All 839 admitted, no bound contradictions; max mass error .002005g, invariants near roundoff. Error budget min(.004g,.015*C/L). Strong tangent single-step exponential comparator (same enthalpy, but derivative fixed at initial T, can overshoot true equilibrium); explicit 1 and16 substeps (stiff clipping harms accuracy), backward Euler solve (28 bisections, stable but first order).

|Heat capacity C|Tangent mass RMS g|Certified mass RMS g|Mean counted sat/derivative evals|
|---|---:|---:|---:|
|.6|.02962|.000359|22.24|
|1.5|.01593|.000254|13.39|
|4|.00746|.000280|8.08|
|12|.001832|.000330|3.29|
|35|.000204|.0000833|3.06|
|100|.00004395|.0000272|2.73|
At low C and stiffness high accuracy costs more (worst141 evaluations), strong tangent already excellent for high C; optional tolerance tier and exact dry skip, NO universal speedup. Stiff equilibrium bisection expensive; reduce only after preserving bracket and numerical controls.

## Dynamic 12×12 weather grid
100 half-second steps, closed pairwise symmetric moisture diffusion and sensible heat exchange, vapor transported latent energy LΔm. Film stationary. External authored rain adds film without latent heat at reference, ventilation mass carries latent energy only (bulk simplification), local heater/cooling terms. Candidate's own source accounting compared to own state; positive states and budget conservatively checked. Effective C=1.5/6/35 for three neutral surface classes, no calibrated material properties. Reference same operator splitting with projected RK4 128 substeps; ordinary tangent, one clipped explicit step and **oracle best global mean wetness** reference scalar controls. No transport timestep convergence claim, no wind advection or hydraulic runoff, no continuum weather simulation.
14,400 cell steps; mean counted local saturation/derivative evaluations1.2425, zero refused/contradictory local bounds. Max water budget drift1.77e-12g, energy budget drift3.08e-11kJ; modeled T 10.04–18.00°C, humidity .669–1.009 (transient supersaturation permitted in finite rate model).
|Method|Synthetic wetness RMS|Max|Wet threshold disagreements|
|---|---:|---:|---:|
|Candidate|5.38e-6|.000227|0|
|Tangent|5.60e-5|.00365|0|
|Explicit|.005827|.20855|29|
|Oracle global mean|.052803|.40123|812|

The main practical value is regional cues that persist in damp shaded areas after rain and respond locally to heat/ventilation, not the tiny error difference against already-good tangent. Candidate more trustworthy for abrupt/stiff updates; lightweight ordinary tangent may suffice at gentle scene rates. No whole-field compression claim, no GPU timing. Previous user goals (humidity affecting hair, heat affecting characters/plants) could consume authored field values with independently calibrated mappings, not this model pretending to infer physiology. Recommend optional low-frequency environmental driver with author control, cheap local skip, explicit dry/ice/overflow/unsupported fallback. HOLD production until scene art and physical calibration/wind/mass-transport budgets established.
Run node local.mjs and node field.mjs; results.json contains all exact aggregate values.
