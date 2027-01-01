# Research briefs 133–137: integration scope

Reviewed against stable `mathdot-4.8` base `22a7f8389b625ae0a6a844e0c510ef3db15f8c37`.

- 133: optional [MathdotDeadlineWalk](../deadline-walk/README.md), deadline-conditioned discrete wandering, from `review/deadline-walk` (`14f000f0`).
- 134: optional [MathdotSurfaceFlow](../surface-flow/README.md), fixed connected genus-zero mesh vorticity, from `review/surface-flow` (`582522dd`).
- 135: opt-in [offline fitted color-texture baker](../../tools/fitted-color-textures/README.md), DDS mip chains and optional BC7, from `review/fitted-color-textures` (`ca8eeb27`).
- 136–137: [TAA and directional-shadow audit](../round18-render-audit/README.md), from `review/round18-render-audit` (`6a0e7d04`). Neither proposed shader is integrated.

The only overlap among the four review branch files is Mathdot module registration; both new optional classes have been registered. The reviewed files are preserved byte-for-byte except that registration reconciliation. Added normal engine regression cases for both native APIs. Existing renderer, material, game, and engine behavior are unchanged; F82 remains disabled by default. Independent test evidence is linked above. Actual graphics quality and hardware parity remain unverified.
