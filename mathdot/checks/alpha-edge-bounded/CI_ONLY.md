# CI-only review branch

This branch is not intended to merge. It leaves the alpha-edge engine candidate unchanged and adds one narrowly scoped standard Ubuntu Actions job. The job checks out and verifies exact candidate `a1ca5326e1b0a0acdee4604257aa900d1dbea238`, tree `f5f7c4ff8ea6362608b74b3c7d59c751b840a417`, runs native correctness/importer checks, and does not upload artifacts or use secrets/private game data. The inherited all-platform workflow ignores pushes to this branch only. Native timing and actual game smoke remain separate release gates.
