# Water: design notes and sources

For `modules/mathdot_water`, the node `MathdotWaterBody3D`. First version, 2026-12-30.

## What it does

| Part | How | From |
| --- | --- | --- |
| Waves | Three square tiles (211, 47 and 11 m) of 256² waves each, turned from a spectrum into heights, slopes and folds by an inverse FFT in compute shaders. Each tile covers its own range of lengths, so nothing is counted twice. All waves repeat after 1,024 s, so the clock can wrap without a jump | Tessendorf 2001 |
| Which waves | JONSWAP energy for wind and fetch, less in shallow water, spread by direction, with swell | Hasselmann and others 1973 and 1980, Thompson and Vincent 1983, Horvath 2015 |
| Far away | Each mip level keeps the mean slope and the mean squared slope. The difference is steepness that a pixel can't show, and it widens the sun's highlight instead of flickering | Bruneton, Neyret, Holzschuch 2010; the same idea as LEAN mapping, Olano and Baker 2010 |
| Crest foam | Where the sideways movement folds the surface (its Jacobian gets small), foam is added and then fades over 3 s | Tessendorf 2001, Dupuy and Bruneton 2012 |
| Foam's shape | The bubble pattern is ranked, so exactly the wanted share of the surface is white | own |
| Surf on beaches | The arrival time of long waves is solved once over the ground, with their real speed at each depth. Crests then bend around headlands and come in parallel to the shore. They grow with depth^(-1/4) and break at 0.78 of the depth | fast marching: Sethian 1996; Green's law; Eckart 1952 for the speed; McCowan 1894 for the limit |
| Calm harbors | How much open water each place sees toward the wind, times the waves | own, simple |
| Where the ground is | All meshes are drawn once into a top-down map on the processor. If the first thing above the water faces up, the place is solid. If it faces down, it is a pier or a bridge, and the water goes on under it | own |
| Color by depth | Light fades with e^(-distance), by color | Beer and Lambert |
| Light on the ground | 512² sun rays go through the smallest waves with Snell's law and are counted at four depths. Each ray is shared between four cells with whole numbers, so no light is lost, also where the pattern folds | Dot's `review/shallow-water-conservative-caustics`: its map of the bent rays, its rule not to divide by the Jacobian, and its measurement that this counting has 4.3% error with one ray for each cell. Here it is four |
| Glow in crests | Light that comes through the back of a wave | Mihelich and Tcheblokov, GDC 2019 |
| Rivers | The current is solved once from the depth and the course (friction as in Manning's formula), so it speeds up in narrows and goes around rocks. Foam starts where the current outruns its waves or is torn, and drifts down | own, from the diffusive wave equation |
| Ripples on a current | Two copies that take turns, as in Portal 2. Their sum is divided by √(a² + b²), so the water doesn't get calmer in the middle of each turn | Vlachos 2010; the scaling as in Heitz and Neyret 2018 |
| Surface mesh | Square rings around the camera that melt into each other | geometry clipmaps, Losasso and Hoppe 2004; the melting as in Strugar 2009 |

Links: [Bruneton 2010](https://hal.archives-ouvertes.fr/inria-00443630v3), [Horvath 2015](https://doi.org/10.1145/2791261.2791267), [Atlas, GDC 2019](https://gpuopen.com/gdc-presentations/2019/gdc-2019-agtd6-interactive-water-simulation-in-atlas.pdf), [Portal 2](https://www.slideshare.net/slideshow/siggraph-2010-water-flow-in-portal-2/4899875).

**Unreal:** its source was not opened. Only the public pages about its [water system](https://dev.epicgames.com/documentation/en-us/unreal-engine/water-system-in-unreal-engine) were looked up, to know which features people expect: sea, lake and river bodies, shore waves, and water that is one opaque layer over the scene.

The papers were cited from what is generally known about them. Only the four links above were looked up for this note, and none was read in full.
