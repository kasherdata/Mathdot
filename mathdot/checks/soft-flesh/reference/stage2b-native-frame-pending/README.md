# Pending native one-cell frame diagnostic (source-only)
 
Independent worker delivered the two exact shader sources after compiling them with shaderc. This is an archived candidate, not a connected renderer change or a native frame acceptance result. No production shader or C++ code is changed in this commit.
 
- Solver: SHA-256 0586064b21308ef26de830e0e80f74e0ab8639f697b36d04d4666cbaddb7fe06; compiled SPIR-V 94,072 bytes, SHA-256 96fd2a2de2fa54bd27f7909cdce4566a7fe90f0d97e306d813e2724a13cb0d4c.
- Commit companion: SHA-256 00a8fe2ea4c73b9f99db5f336ef3717692622c23a1ba597e0408402e7f092ab5; compiled SPIR-V 4,152 bytes, SHA-256 f1b0173a1ac30b0b68fe5c0838b246872d5620bfe4e1a43915b1143693f4388b.
 
Candidate maps actual native PREPARE/CELLS inputs through the canonical sorted cell_points and point_cells; separates A-metric positional reaction from physical diagonal-M velocity impulse; stages candidate state pending whole-frame validation. It is not a general multi-cell solver. Fixture 176 bytes, status 32 bytes, trace 192 bytes/node. Actual native capture, integration, true contact impulse and rollback audit must precede a claim of successful execution. The already-running native diagnostic is pinned to its own commit. This source-only archival commit does not trigger that workflow. 
