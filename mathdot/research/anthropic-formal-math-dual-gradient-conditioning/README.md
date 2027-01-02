# Anthropic formal math — dual-gradient conditioning for skew height derivatives (REJECT new runtime method)

Pinned public `anthropics/formal-math` `6bb031d7ecd6f25331359cd20e5d4333f389da9b`. Nine new QL bodies reached via explicit imports in previously checked source; paths and exact blob identities absent from all 13 central Anthropic README studies at prior ledger blob49a09030bee4244632cb56dfd189d8ea5e02d994. 1,028 returned lines, 401 selected; targeted total 161/6,480 under previously declared 152. Source screened, not proof verified.

## Ordinary method first
`Analysis/Operator/Dictionary.lean` L69–74,96–105,140–144 uses an actual independent basis and dual-coordinate/Gram conversion; root verified pinned source. With surface columns B=(U,V) and UV derivative covector h, world tangent gradient is B(BᵀB)⁻¹h. The ordinary reciprocal surface-gradient method, e.g. [Mikkelsen 2020, Surface Gradient-Based Bump Mapping Framework](https://jcgt.org/published/0009/03/04/), computes this without squaring the condition number in normal equations. For U=(a,0,0), V=(s,b,0), N=(0,0,1), ab>0, ∇H=(gu(V×N)+gv(N×U))/(ab)=(b gu, a gv−s gu, 0)/(ab). The exact represented-input reference solves gx=gu/a, gy=(gv−s gx)/b. A naive normalized-column baseline is intentionally wrong for skew derivative covectors, NOT a claim about Godot normal-map evaluation. Existing authored MikkTSpace normal maps are a different contract.

`verify.js` calculates 4 groups × 1,024 planar controls, primitive f32 operations independently rounded (no FMA) for Gram and cross; reference, naive, normal normalization/angle and continuous Lambert/sRGB 0–255 display proxy in f64. Root reproduced exact supplied numeric witness. All reference scores use the actual represented inputs; authored pre-quantization slopes compared separately.

| frame | naive angular RMS | Gram angular RMS | ordinary reciprocal angular RMS | Gram refusals |
|---|---:|---:|---:|---:|
| orthonormal |0|0|0|0/1024|
| scaled orthogonal |17.05°|9.47e−7°|7.39e−7°|0/1024|
| sheared |21.25°|1.08e−5°|1.18e−6°|0/1024|
| near parallel, 1e−6…1e−2 rad |16.40°|2.84° (413 accepted)|.000335°|611/1024|

Near-parallel accepted Gram max12.30°, modeled display RMS1.386 codes; ordinary .000333 codes over all1024. Input quantization alone near-parallel angular RMS .1346° (max1.127°), so exact computation on represented values cannot recover discarded input geometry/derivatives. Refuse actual degenerate charts; the toy regular near-parallel cases are not arbitrary surface validation.

**REJECT new Gram normal-equation runtime method.** Ordinary surface-gradient is already the stronger known method for derivative maps; HOLD any new authored workflow until real asset/visible baseline. No native shader, engine change, GPU or actual visibility claim.

## Exact source receipts relative to `lattices/proof/QL`
- `Analysis/Operator/Spectral.lean` 806442a75f7e4801439c323f07a2c86b4d65d658 L24–67 (shared eigenbasis premise).
- `Analysis/Operator/Form.lean` 91f8518913d9eb2a9b9cf03c7cccc202c4887320 L20–66 (forms/symmetry).
- `Analysis/Operator/Dictionary.lean` fe2ae9c06b9900052eefa9d61d83c845efc07911 L39–60,65–105,134–145 (Gram and dual basis).
- `LinAlg/Positive/Spectral.lean` 9b0b40408c120e26b0d1886ebb982043c9e86789 L26–99 (common O premise).
- `LinAlg/Positive/NormLe.lean` 372781018c784bbd3695e082994b4c5c0f862c9b L22–75 (PSD/PD norm premises).
- `LinAlg/Matrix/Select.lean` d63662cb2ef1217fb5df8233154db216332d9ad8 L20–47 (zero omitted support).
- `LinAlg/Tensor/Two.lean` 963e82393c30f54a532acca079ec4b238ab2b829 L54–80 (separable tensor premise).
- `LinAlg/Span/Basic.lean` c154e8a06efafa6f0990d1a4bbd0dfadc92e96c3 L20–45 (scaling preserves span, not metric).
- `LinAlg/Matrix/Cast.lean` 7db0d37bc6a47e14288949f82e79a5dca56dc90d L23–48 (ring homomorphism premise, not f32 rounding).
