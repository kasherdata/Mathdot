# Angular Glint Research Lab

Open `project.godot` in Godot 4.8 or Mathdot and run the project. Four rows compare two narrow direction families with woven and five-direction orientation distributions. Four columns compare Fourier4, rational AR4, an explicit authored hybrid tag, and the costly independent direct 40-sample reference. The first three use the same eight floating point moment channels. The tag is a per-material choice, not inferred classification.

Move the width slider (rho=.80, .95, .995, .998) and pause or animate the light. With fallback debug enabled, magenta indicates that a rational fit was rejected and the conventional result substituted. The five-direction family intentionally demonstrates lost information: first four moments cannot preserve those five evenly spaced directions. The complex rows use the conventional tag even if AR happens to be better at certain widths.

This is a scalar axial angular glint experiment, not a full physical hair BRDF, a real hair mesh, or measured frame-rate improvement. Reference evaluates 40 samples, so do not use whole-grid render timings to compare individual methods.

Tested with official Godot 4.8 and Mathdot native editor build headless: 16 materials created, no script or shader-language compiler errors after fixing a reserved identifier. The headless dummy backend validates shader syntax, not actual GPU driver compilation, real shader execution, or visual results. CPU model in `test_shader_model.js`: `node test_shader_model.js`; 393,216 independent reference comparisons across fixed light angles and all swatches, explicit rounded operations, 0 modeled guarded fallbacks; actual GPU arithmetic can differ. Known two narrow directions at rho=.995 RMSE .02895→ .00001, woven .00592→.00679 (choose conventional), near-single .01930→.00552, comb unchanged. Full data in model-results.json. No production engine settings changed.

The lab source is independently written and applies established mathematics. See the ongoing Mathdot research ledger and the associated angular-glint-hybrid.js experiment for moving held-out numerical evidence.
