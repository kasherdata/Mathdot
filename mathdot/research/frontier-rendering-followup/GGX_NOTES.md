# Angular filtering of anisotropic GGX (CPU only)

Unlike the earlier wrapped-Cauchy scalar toy, this experiment uses a normalized form of the actual anisotropic GGX normal distribution and correlated Smith visibility math used by Godot 4.8 Forward+ (source: https://github.com/godotengine/godot/blob/4.8-stable/servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl). It still tests orientation distributions, not native rendered pixels, a complete material, or a physical fiber scattering BSDF. Godot material anisotropy uses tangents and strength/flow map: https://docs.godotengine.org/en/4.8/classes/class_basematerial3d.html.

The rotated anisotropic NDF denominator has form (a+b cos(theta-azimuth))² in doubled angular coordinates. Stable Delta = sqrt(lo*hi), rho = -b/(a+Delta); write F(z)=sum of circular moments times z^k for z=rho exp(-i azimuth). Differentiating the geometric/Poisson expansion gives the normalized NDF response lo² * [a(2 Re F-1)/Delta³ + 2 Re(zF')/Delta²]. AR reconstruction makes F rational, evaluate analytic derivative with Horner; Fourier truncation uses same stored moments. This is a scalar surface normal distribution integration. The full visibility model depends on orientations too; the separate 32-harmonic/66-angle numerical convolution experiment is deliberately expensive, not a runtime shader recommendation. Its independent true-moment check differed at most .0005144 normalized from discrete direct full per-orientation integration.

Run `node angular-glint-ggx.js`. Fixed seed, 9 held-out moving families, 8 clips, 20 frames, 9 normal/mid/grazing half-vector/light configurations: 12,960 queries per representation. Inputs use native-shaped roughness and anisotropy strength ranges; max |rho| .80254. Direct NDF expansion identity max absolute discrepancy 9.22e-15. Each normalized query compares against a direct discrete average of the same sampled orientation distribution; no AR fit failure. For actual native mean tangent approximation the coherence-scaled variant intentionally adjusts anisotropy strength by first moment magnitude. This is a proxy, not measured stock Godot texture filtering. Angular response normalized by theoretical maximum; temporal error uses changes of residual across moving frames.

| Method | NDF RMSE | NDF temporal RMSE | Full D×Smith RMSE | Full temporal RMSE |
|---|---:|---:|---:|---:|
| mean tangent | .175597 | .201374 | .176399 | .201907 |
| coherence-adjusted mean tangent | .060814 | .005633 | .057065 | .005735 |
| Fourier4 | .023246 | .002513 | .023298 | .002522 |
| AR4 | .009789 | .000906 | .009817 | .000928 |
| authored tag 8 floats | .012771 | .001307 | .012819 | .001319 |
| Fourier6 | .012107 | .001683 | .012157 | .001687 |
| AR6 | .006507 | .000466 | .006529 | .000475 |
| authored tag 12 floats | .007472 | .000897 | .007522 | .000903 |

The authored tag predeclares narrow/discrete two/three-direction fixtures, uses conventional Fourier for all complex categories; this is not inferred classification. Against favorable coherence-adjusted mean proxy, tagged8 NDF error reduced 79.0%, temporal 76.8%; full 77.5%/77.0%, but the full-kernel convolution is not cheap or GPU tested. AR6 lower aggregate but higher cost and some temporal failure; some woven patterns cause AR flicker, finite moments still miss equal-angle combs. Native Godot anisotropy strength has bounded aspect sqrt(1-.9a), so toy rho=.995 corresponds beyond ordinary native anisotropy. No physical hair rendering or actual stock GPU superiority claim. HOLD engine defaults.

Actual renderer comparison: identical synthetic/real authorized hair-card mesh and high-resolution angular source; stock StandardMaterial3D anisotropic GGX baseline, candidate shader, same scene/lights/alpha scissor/roughness, stock 8x/16x supersampling as converged angular reference; fixed cameras and light trajectory, compare linear radiance/delta error, separate edge/interior ROI, real GPU timing warmup and interleaved A/B runs, no readback during timing. Real hair physics requires independent fiber BSDF reference (e.g. Chiang et al. https://doi.org/10.1111/cgf.12830). Do not compare this CPU proxy against a native rendered frame or claim a shader is faster because its mathematical error is smaller.
