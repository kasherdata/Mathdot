# Bounded 120-step neutral fixed-holder diagnostic

Actual local C++ test of the **unchanged dense midpoint solver** through a new
isolated test-only C ABI. The former single-step ABI and linked fixture remain
unchanged. Distinct namespace/symbols can link together; this native host uses a
mutually exclusive, default-off Linux test non-SCU guard. No production path.

## Measured standalone result
120 committed primary steps and all 120 fresh sibling steps, exact matching
3,499,200-byte raw per-trajectory packet. SHA256
4cb08d3fb31ca9d8983a2a08f724105581bbc27c1b0877da987af46f8605950e.
148,460 checks, designated step60 discard/reprepare exact, invalid sequence,
dt, commit, buffer refusals and terminal step121 refusal. Prior C ABI separately
passed 3,737 checks. 104.114 seconds measured for both traces and rollback
on this cloud CPU; no real-time/performance claim.

Independent numerical and exact geometry audit **PASS** on actual C++ bytes:
first step bit-identical to previous actual linked result, 241 sampled positions
(seed + 120 endpoint + 120 true midpoint), 370,176 positive tets,
31,526,656 pair checks, including 765,640 exact pair tests. 14 geometry controls;
max q/v/mid errors 1.2490e-16 m / 6.2450e-14 m/s / 9.8879e-17 m;
max residual 1.3160658222257107e-6 N, max closure 5.51693e-20 J.
No solver input ever reads trajectory comparator. Full numerical audit SHA256
9f3b68b243c47c24aa5a506317fcf1c889684ef64892f573256841b1f8e6a70f.
Exact receipts retained privately; see core-acceptance.json for summary.

## Hosted linked motion
Preflight only: patch reconstructed with original eight exact source overlays
and applies to expected post-overlay native source hashes. Stock Godot 4.8
script parser passed, yaml and every shell block parsed. New hosted run
produces raw actual trajectory packets, primary/sibling every committed mesh
buffer, explicit rollback, and 61 actual postdraw viewport captures at steps
0,2,...120, not fake CPU renders. No hardware GPU or linked motion acceptance yet.
Offline independent auditor must read original raw artifact and immutable
frozen comparator packet (SHA256 994fe6e660b4a67f9b332ad185ceb7b9c00d1a31b66231182aa6c6d171d41178;
layout and row hashes in frozen-reference-manifest.json). Comparator is not in
runtime project, not a solver input. One unbacktracked update per step is a
strict gate; retain prefix and refuse if that changes. Exact geometry only
at sampled positions, not continuous swept collision proof. No visual or
production completeness claim.
