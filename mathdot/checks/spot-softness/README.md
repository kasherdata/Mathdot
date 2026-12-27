# Perspective-correct spot lamp softness (brief 141)

Enable `rendering/lights_and_shadows/positional_shadow/correct_spot_softness` (off by default) and restart. Both RD Forward+ and Mobile use the shared spot-light shader and compile its alternative branch when this setting is true. The Compatibility renderer is unchanged. No-size spots, omni, area and directional lights keep their existing code. The legacy branch is verbatim when disabled; soft shadow quality still controls sample counts. Near=far shadow projections are invalid and keep the legacy branch rather than introducing a new projection policy.

The supplied patch had a 0.0001 normalized receiver floor and a 1.0001 range/near floor; this port derives the receiver floor from the actual near-plane ratio and leaves degenerate projections on the old path. For valid receivers in the shadow frustum, this keeps the intended similar-triangle result even with a very short or long range. The existing atlas, bias, kernel and sample count stay untouched.

```sh
python3 mathdot/checks/spot-softness/check.py --compile
```

The script checks the independent triangle formula over 10,000 randomized configurations at each of ranges 12 and 30 (20,000 evaluations), touching-blocker cases, and verifies that the legacy expressions remain present. It compiles the two actual replacement snippets with shaderc, enabled and disabled, to SPIR-V. This is an isolated shader compilation and numerical check; the full scene shaders and engine have not been built or rendered here.

The provided brief reports measured images and hardware timing, but the integrated Mathdot change still needs full native build and image acceptance: render the same camera/scene, fixed blocker and receiver positions, sized spot lamp at ranges 12 and 30, identical atlas region and exposure; normalize lighting, compare penumbra profile. Also compare no-size lamp and setting disabled pixel-for-pixel against the unmodified engine. Check Forward+ and Mobile separately, and time the surface pass on a real GPU. Large sized lamps at low quality may show grain; short-range large lamps can still be too dark in the centre (PCSS approximation limitation).
