# Positivity follow-up (ordinary NMF; stop general research)

Same 24 exact synthetic matrices as README, equal scalar budgets, direct SVD vs standard Euclidean nonnegative matrix factorization. Primary [Lee & Seung, NeurIPS 2000 §4](https://proceedings.neurips.cc/paper_files/paper/2000/file/f9d1152547c0bde01830b7e8bd60024c-Paper.pdf). Four predetermined starts per scene/rank, 512 multiplicative updates, choose the lowest final raw Frobenius loss only (not display error). No fitted scene-specific tuning or claims of global convergence. Agent independent Code Mode and root NumPy reproduce aggregate outputs.

| group | rank | direct display RMS | NMF display RMS | direct negatives | NMF negatives |
|---|---:|---:|---:|---:|---:|
|broad|2|2.93444|2.93451|0|0|
|broad|3|roundoff|.60438|0|0|
|narrow moving|2|24.33303|23.72195|244|0|
|narrow moving|3|24.11205|22.90818|393|0|
|mixed|2|10.77874|10.67000|11|0|
|mixed|3|9.68499|9.56092|11|0|

All 32 starts per narrow group/rank improved modeled display RMS, but remaining ~23–24 display codes severe; mixed gains only ~1.0–1.3%, individual worst rank3 +7.18%. Root mixed rank2 three of eight per-case wins; agent four of eight (roundoff near tie). Broad rank3 direct exact to roundoff, NMF fixed-iteration not fully converged; don't compare their relative percentage. Checked loss increases zero at 32-update checkpoints, no observed raw linear SVD bound contradictions. Negative reconstructed intensities eliminated. **STOP general graphics direction**; no robust strong appearance benefit beyond positivity required by other tasks, which could warrant ordinary offline NMF. No hardware/performance/render or novel math claim. All source reproducible in nmf_followup.py.
