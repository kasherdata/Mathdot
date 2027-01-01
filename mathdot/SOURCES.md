# Sources

The papers and other sources behind each fix. They describe the methods. The code was written for this fork, by an AI, unless an entry says that it comes from someone else. No code was copied from a paper or its accompanying software.

## 1. Position keys

No paper. The code is from Godot pull request [124368](https://github.com/godotengine/godot/pull/124368) by Silc Lizard (Tokage) Renew.

## 2. Rotation keys

- R. Duvignau, V. Gulisano, M. Papatriantafilou, V. Savic. *Piecewise Linear Approximation in Data Streaming: Algorithmic Implementations and Experimental Analysis.* 2018. [arXiv:1808.08877](https://arxiv.org/abs/1808.08877). Dropping points while every dropped point stays within a maximum error.
- K. Shoemake. *Animating rotation with quaternion curves.* ACM SIGGRAPH Computer Graphics 19(3), 245–254, 1985. [doi:10.1145/325165.325242](https://doi.org/10.1145/325165.325242). Slerp, the interpolation the error is measured against.

The method here is a simple greedy one. It guarantees the error limit, but not the fewest possible keys.

## 3. Small angles

- W. Kahan. *Computing Cross-Products and Rotations in 2- and 3-Dimensional Euclidean Spaces* (lecture notes, University of California, Berkeley). [PDF](https://people.eecs.berkeley.edu/~wkahan/MathH110/Cross.pdf). Why an arctangent measures small angles accurately and an arccosine doesn't.
- Godot pull request [126541](https://github.com/godotengine/godot/pull/126541) by zhfr7 makes the same changes to `Quaternion::get_axis()`, `get_angle()` and `log()`. This fork adds `angle_to()` and both `get_axis_angle()` functions.

## 4. Segments

No paper. A plain bug fix: the test for parallel lines compared a length to the fourth power with a fixed number, and now compares it with the lengths of the segments.

## 5. Rays and triangles

- T. Möller, B. Trumbore. *Fast, Minimum Storage Ray-Triangle Intersection.* Journal of Graphics Tools 2(1), 21–28, 1997. [doi:10.1080/10867651.1997.10487468](https://doi.org/10.1080/10867651.1997.10487468). The method Godot already uses.
- The corrected test for parallel lines is from Godot pull request [125081](https://github.com/godotengine/godot/pull/125081) by Stina Åström, who applied it to segments. This fork applies it to rays too.

## 6. Small polygons

No paper. A plain bug fix: the limit below which a triangle counts as flat was a fixed area, and now shrinks with the polygon.

## 7. Delaunay triangulation

- A. Bowyer. *Computing Dirichlet tessellations.* The Computer Journal 24(2), 162–166, 1981. [doi:10.1093/comjnl/24.2.162](https://doi.org/10.1093/comjnl/24.2.162)
- D. F. Watson. *Computing the n-dimensional Delaunay tessellation with application to Voronoi polytopes.* The Computer Journal 24(2), 167–172, 1981. [doi:10.1093/comjnl/24.2.167](https://doi.org/10.1093/comjnl/24.2.167). With Bowyer's paper, the way points are added one at a time.
- J. R. Shewchuk. *Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates.* Discrete & Computational Geometry 18, 305–363, 1997. [doi:10.1007/PL00009321](https://doi.org/10.1007/PL00009321). Exact answers to "which side is this point on?" and "is it inside this circle?".
- T. Bartels, V. Fisikopoulos, M. Weiser. *Fast Floating-Point Filters for Robust Predicates.* 2022. [arXiv:2208.00497](https://arxiv.org/abs/2208.00497). Doing the exact arithmetic only when it is needed.
- C. Marot, J. Pellerin, J.-F. Remacle. *One machine, one minute, three billion tetrahedra.* 2018. [arXiv:1805.08831](https://arxiv.org/abs/1805.08831). Adding points in the order of a Hilbert curve, for speed.

## 8. Seamless noise

- E. Heitz, F. Neyret. *High-Performance By-Example Noise using a Histogram-Preserving Blending Operator.* Proceedings of the ACM on Computer Graphics and Interactive Techniques 1(2), 2018. [doi:10.1145/3233304](https://doi.org/10.1145/3233304). Blending without losing variance, which is what contrast is here. This fork uses only that step, not the full histogram method.

## 9. Cubic image resizing

- R. G. Keys. *Cubic convolution interpolation for digital image processing.* IEEE Transactions on Acoustics, Speech, and Signal Processing 29(6), 1153–1160, 1981. [doi:10.1109/TASSP.1981.1163711](https://doi.org/10.1109/TASSP.1981.1163711)

The fix for HDR images is a plain bug fix. The wider kernel for shrinking follows what Godot already does for its Lanczos filter.

## 10. Mipmaps that average light

- M. Stokes, M. Anderson, S. Chandrasekar, R. Motta. *A Standard Default Color Space for the Internet – sRGB.* 1996. [w3.org/Graphics/Color/sRGB](https://www.w3.org/Graphics/Color/sRGB). How stored color values relate to light.

## 11. Blending animations

- S. R. Buss, J. P. Fillmore. *Spherical averages and applications to spherical splines and interpolation.* ACM Transactions on Graphics 20(2), 95–126, 2001. [doi:10.1145/502122.502124](https://doi.org/10.1145/502122.502124). The weighted average of several rotations, found in a few steps.
- H. Karcher. *Riemannian center of mass and mollifier smoothing.* Communications on Pure and Applied Mathematics 30(5), 509–541, 1977. [doi:10.1002/cpa.3160300502](https://doi.org/10.1002/cpa.3160300502). The definition of that average.

Only 3D rotation tracks use it. Rotations stored in ordinary property tracks, and the rotation of root motion, are still blended one after another.

## 12. Weight and balance of 2D shapes

- B. Mirtich. *Fast and Accurate Computation of Polyhedral Mass Properties.* Journal of Graphics Tools 1(2), 31–50, 1996. [doi:10.1080/10867651.1996.10487458](https://doi.org/10.1080/10867651.1996.10487458). Finding the mass, center and inertia of a shape from its boundary, in 3D. This fork uses the same idea in 2D (Green's theorem).

Only Godot's own 2D physics has this option. In 3D, Jolt Physics is already exact, and the older Godot Physics is unchanged.

## 13. Springs that keep swinging

- E. Catto. *Soft Constraints.* Game Developers Conference, 2011. [Slides](https://box2d.org/files/ErinCatto_SoftConstraints_GDC2011.pdf). How Jolt Physics turns a spring into a soft constraint. That method is always stable, but it adds damping of its own.
- E. Hairer, C. Lubich, G. Wanner. *Geometric numerical integration illustrated by the Störmer–Verlet method.* Acta Numerica 12, 399–450, 2003. [doi:10.1017/S0962492902000144](https://doi.org/10.1017/S0962492902000144). Why the symplectic Euler method, which this fork uses for soft springs, doesn't lose energy over time.

The gradual change back to Jolt's method for stiff springs is this fork's own choice, and doesn't come from a paper. Only generic 6DOF joints in Jolt Physics have this option. The older Godot Physics doesn't have springs in its joints.

## 14. Hanging objects that keep swinging

- J.-P. Ryckaert, G. Ciccotti, H. J. C. Berendsen. *Numerical integration of the cartesian equations of motion of a system with constraints: molecular dynamics of n-alkanes.* Journal of Computational Physics 23(3), 327–341, 1977. [doi:10.1016/0021-9991(77)90098-5](https://doi.org/10.1016/0021-9991%2877%2990098-5). The SHAKE method that this fork uses: joints are kept together at the end of a step, with forces along the directions at its start.
- H. C. Andersen. *Rattle: A "velocity" version of the shake algorithm for molecular dynamics calculations.* Journal of Computational Physics 52(1), 24–34, 1983. [doi:10.1016/0021-9991(83)90014-1](https://doi.org/10.1016/0021-9991%2883%2990014-1). The version that also corrects the velocity. This fork doesn't need that extra step.
- B. Leimkuhler, R. D. Skeel. *Symplectic Numerical Integrators in Constrained Hamiltonian Systems.* Journal of Computational Physics 112(1), 117–125, 1994. [doi:10.1006/jcph.1994.1085](https://doi.org/10.1006/jcph.1994.1085). Why both methods move objects the same way, and why the energy doesn't drift.

The limits are this fork's own choice and don't come from a paper. The correction fades out for bodies that turn by more than half a radian per step, and for joints that are pulled apart, because it could add energy there. Only Jolt Physics has this option. The older Godot Physics is unchanged.

## 15. Particles that spread evenly

- L. Devroye. *Non-Uniform Random Variate Generation.* Springer, 1986. [doi:10.1007/978-1-4613-8643-8](https://doi.org/10.1007/978-1-4613-8643-8). How to turn evenly spread random numbers into evenly spread points in other shapes, such as a ball or the surface of a sphere.

That gives the cube root for a ball, the square root for a circle, and an even choice of the cosine for a cone. How `flatness` squeezes the cone is this fork's own choice, made so that it never gets wider than the spread angle. The rings and "sphere surface" in 2D are unchanged.

## 16. Sound analyzer

- F. J. Harris. *On the Use of Windows for Harmonic Analysis with the Discrete Fourier Transform.* Proceedings of the IEEE 66(1), 51–83, 1978. [doi:10.1109/PROC.1978.10837](https://doi.org/10.1109/PROC.1978.10837). Why the pieces of sound that are analyzed should overlap when their ends are faded out.

The pieces overlap by half, so the same short sound can still read up to twice as strong at one moment as at another. With the smallest sizes (256 and 512), several pieces pass between two frames of a game, and only the last one can be read.

## 17. Spring bones

Plain math, without a paper of its own: slowing down by a fixed part in every step is a geometric series, and the sum of that series says what many small steps do together. This fork takes one step that equals as many steps at 60 FPS as fit into the frame, also for parts of a step. The problem was reported to Godot by others ([103229](https://github.com/godotengine/godot/issues/103229)).

Bones keep their length, and the direction of the pull changes while they swing. Both are still worked out once per frame, so a small difference between frame rates remains.

## 18. Light on stretched bones

- E. Lengyel. *Foundations of Game Engine Development, Volume 1: Mathematics.* Terathon Software, 2016. Why the direction a surface faces has to be turned by the cofactor matrix, and not by the matrix that moves its points.

Bones that are only turned, moved or resized evenly look the same as before.

## 19. Cheap roads

- P. E. Hart, N. J. Nilsson, B. Raphael. *A Formal Basis for the Heuristic Determination of Minimum Cost Paths.* IEEE Transactions on Systems Science and Cybernetics 4(2), 100–107, 1968. [doi:10.1109/TSSC.1968.300136](https://doi.org/10.1109/TSSC.1968.300136). A* only finds the cheapest path if its guess of the remaining cost is never too high.

Godot guesses the plain distance, which is too high once a point has a weight below 1. This fork multiplies the guess by the lowest weight. Paths with an own `_estimate_cost()`, and grids with jumping enabled, work as before.

## 20. Spin of small bodies

- J. Demmel, K. Veselić. *Jacobi's Method is More Accurate than QR.* SIAM Journal on Matrix Analysis and Applications 13(4), 1204–1245, 1992. [doi:10.1137/0613074](https://doi.org/10.1137/0613074). About the method Godot uses to find the axes a body spins around, and about judging what is left over by the size of the matrix itself.

Godot stopped at a fixed small number. The numbers of a small, light body all start below that, so its axes were never worked out.

## 21. Fewer collision shapes

- M. Keil, J. Snoeyink. *On the Time Bound for Convex Decomposition of Simple Polygons.* International Journal of Computational Geometry & Applications 12(3), 181–192, 2002. [doi:10.1142/S0218195902000803](https://doi.org/10.1142/S0218195902000803). The fewest convex pieces, cutting only from corner to corner.

The method is part of the PolyPartition library by Ivan Fratric, which Godot already includes but doesn't use here. Godot's copy crashed, because some steps through its lists were lost when it was adapted, and it could return pieces with a dent. Both are fixed here ([patch](../thirdparty/misc/patches/polypartition-0003-fix-convex-partition-opt.patch)). Outlines with holes or with more than 200 corners still use the quick method.

## 22. Drag at any tick rate

Plain math, without a paper of its own: something that loses speed in proportion to its speed slows down by `exp(-damp * time)`. The speed is now exact. The distance is not, because a body still moves at its new speed for the whole tick. With a damp of 5 at 60 ticks per second, that leaves about half of the old error.

## 23. Sound filters

- S. Butterworth. *On the Theory of Filter Amplifiers.* Experimental Wireless and the Wireless Engineer 7, 536–541, 1930. How to combine several filters so that they lose 3 dB at the cutoff, however many there are.

That `resonance` only changes the sharpest filter, by up to 4 times, and that the band-limit filter is a notch filter of twice the width, are this fork's own choices.

## 24. Equalizers

- V. Välimäki, J. D. Reiss. *All About Audio Equalization: Solutions and Frontiers.* Applied Sciences 6(5), 129, 2016. [doi:10.3390/app6050129](https://doi.org/10.3390/app6050129). Equalizers with one peak filter after another, and how to make up for what each does to the bands around it.

Neighbors that are very far apart, such as −60 dB next to +24 dB, can't be matched exactly. The closest of 12 tries is used then.

## 25. Even lines of text

- D. E. Knuth, M. F. Plass. *Breaking Paragraphs into Lines.* Software: Practice and Experience 11(11), 1119–1184, 1981. [doi:10.1002/spe.4380111102](https://doi.org/10.1002/spe.4380111102). Choosing all line breaks of a paragraph together, by the empty space they leave.

This fork only uses the basic idea: the squares of the empty spaces get the lowest sum, with the number of lines as before.

## 26. Smooth surfaces

- N. Max. *Weights for Computing Vertex Normals from Facet Normals.* Journal of Graphics Tools 4(2), 1–6, 1999. [doi:10.1080/10867651.1999.10487501](https://doi.org/10.1080/10867651.1999.10487501). The weights that are exact for a sphere.

## 27. Twist along curves

- W. Wang, B. Jüttler, D. Zheng, Y. Liu. *Computation of rotation minimizing frames.* ACM Transactions on Graphics 27(1), 1–18, 2008. [doi:10.1145/1330511.1330513](https://doi.org/10.1145/1330511.1330513). The method with two reflections.

## 28. Tumbling objects

- R. I. McLachlan. *Explicit Lie-Poisson integration and the Euler equations.* Physical Review Letters 71(19), 3043–3046, 1993. [doi:10.1103/PhysRevLett.71.3043](https://doi.org/10.1103/PhysRevLett.71.3043). Splitting a tumble into turns that are each exact. Used for Godot Physics.

Jolt Physics already has its own option for this. The setting turns it on.

## 29. Cleaner distortion

- S. Bilbao, F. Esqueda, J. D. Parker, V. Välimäki. *Antiderivative Antialiasing for Memoryless Nonlinearities.* IEEE Signal Processing Letters 24(7), 1049–1053, 2017. [doi:10.1109/LSP.2017.2675541](https://doi.org/10.1109/LSP.2017.2675541). Averaging the distorted sound between two samples.

The overdrive mode has no formula for that average, so three points on each side of 0 estimate it.

## 30. Faster sound analyzer

- H. V. Sorensen, D. L. Jones, M. T. Heideman, C. S. Burrus. *Real-valued fast Fourier transform algorithms.* IEEE Transactions on Acoustics, Speech, and Signal Processing 35(6), 849–863, 1987. [doi:10.1109/TASSP.1987.1165220](https://doi.org/10.1109/TASSP.1987.1165220). Background for transforming two real signals as one complex signal, which is a textbook method.

## 31. Even cones for VoxelGI

- R. S. Womersley. *Efficient Spherical Designs with Good Geometric Properties.* 2017. [arXiv:1709.01624](https://arxiv.org/abs/1709.01624). Background on choosing a few directions that give exact averages.

The directions and weights were worked out for this fork: cones 60° wide, exact for light that changes slowly with the direction.

## 32. Reaching far targets

- Y. Peng, B. Deng, J. Zhang, F. Geng, W. Qin, L. Liu. *Anderson Acceleration for Geometry Optimization and Physics Simulation.* ACM Transactions on Graphics 37(4), 2018. [doi:10.1145/3197517.3201290](https://doi.org/10.1145/3197517.3201290), [arXiv:1805.05715](https://arxiv.org/abs/1805.05715). Predicting where repeated steps lead, and falling back to the usual step if the prediction is worse.

## 33. Particle turbulence

- R. Bridson, J. Houriham, M. Nordenstam. *Curl-noise for procedural fluid flow.* ACM Transactions on Graphics 26(3), 2007. [doi:10.1145/1276377.1276435](https://doi.org/10.1145/1276377.1276435). The kind of motion that Godot's turbulence uses. The slopes of the noise are now calculated by ordinary calculus instead of from small steps.

## 34. Visibility checks

- J. Goldsmith, J. Salmon. *Automatic Creation of Object Hierarchies for Ray Tracing.* IEEE Computer Graphics and Applications 7(5), 14–20, 1987. [doi:10.1109/MCG.1987.276983](https://doi.org/10.1109/MCG.1987.276983). Placing boxes in a tree by their surface area.
- J. D. MacDonald, K. S. Booth. *Heuristics for ray tracing using space subdivision.* The Visual Computer 6(3), 153–166, 1990. [doi:10.1007/BF01911006](https://doi.org/10.1007/BF01911006). Why the surface area is a good measure.

The limit on the height of the tree, and the quick way for boxes that move, are this fork's own.

## 35. Sorting what gets drawn

- D. E. Knuth. *The Art of Computer Programming, Volume 3: Sorting and Searching*, second edition, section 5.2.5. Addison-Wesley, 1998. Sorting whole numbers digit by digit, without comparing them.
- U. Assarsson, T. Möller. *Optimized View Frustum Culling Algorithms for Bounding Boxes.* Journal of Graphics Tools 5(1), 9–22, 2000. [doi:10.1080/10867651.2000.10487517](https://doi.org/10.1080/10867651.2000.10487517). Background for testing only the nearest corner of a box, which Godot already does. Here, four planes are tested at once on Intel and AMD processors.

Medians of five runs on a quiet computer, with everything in view:

| Surfaces | Sorting | Finding what is in view | Processor time for drawing a frame |
| --- | --- | --- | --- |
| 2,000 | 0.013 ms instead of 0.081 ms | 0.047 ms instead of 0.050 ms | 0.32 ms instead of 0.39 ms |
| 5,000 | 0.030 ms instead of 0.209 ms | 0.058 ms, the same | 0.45 ms instead of 0.63 ms |
| 20,000 | 0.14 ms instead of 0.97 ms | 0.116 ms instead of 0.129 ms | 1.45 ms instead of 2.37 ms |

Nearly all of the gain is from sorting. Testing four planes at once saves little.

### 36. Cleaner pitched sounds

Changed: `scene/resources/audio/audio_stream.cpp`. Setting: `audio/general/clean_resampling`, off by default.

A sound that is played faster has frequencies that are too high to be played. The usual cubic interpolation doesn't remove them, so they come back as false tones, which are as loud as the real ones at double speed. The setting uses a windowed sinc filter that gets wider the faster a sound is played. In the tests, the false tones are 80 dB quieter than the sound, or more. In rough timings, each sound takes 90 to 410 ns per frame instead of 7 to 25 ns, which is about 0.4 to 2% of one processor core for each sound that is resampled.

- J. Smith and P. Gossett, "A flexible sampling-rate conversion method", ICASSP 1984. [doi:10.1109/ICASSP.1984.1172555](https://doi.org/10.1109/ICASSP.1984.1172555)

### 37. Limbs that keep their thickness where they twist

Changed: `skeleton.glsl` for all three renderers, `scene/3d/skeleton_3d.cpp`. Property: `Skeleton3D.keep_volume`, off by default.

A point between two bones is moved by the average of their matrices, but the average of two rotations is not a rotation, so twisted limbs get thinner. Halfway between two bones, a cylinder keeps 92% of its width at 45°, 71% at 90°, 38% at 135° and nothing at 180°. With the option it keeps 100% at each of these, measured in pictures from all three renderers, with four and with eight bones per point. Bones are split into a rigid motion, which is blended as a dual quaternion, and scale, which is blended as before. As the paper says, limbs bulge a little on the outside of strong bends.

- L. Kavan, S. Collins, J. Žára and C. O'Sullivan, "Geometric skinning with approximate dual quaternion blending", ACM Transactions on Graphics 27(4), 2008. [doi:10.1145/1409625.1409627](https://doi.org/10.1145/1409625.1409627)

### 38. Meshes with eight bones per point

Changed: `scene/resources/surface_tool.cpp`. A plain bug fix, with no paper behind it.

`SurfaceTool.set_skin_weight_count()` has to be called before `begin()`, but `begin()` set the count back to four, so meshes with eight bones per point couldn't be made with it.

### 39. The shortest route

Changed: `servers/nav_shortest_route.h`, `nav_mesh_queries_2d.cpp` and `nav_mesh_queries_3d.cpp`. Option: the pathfinding algorithm `Shortest Route` of navigation agents and path queries. The default is still A*.

The usual search goes from polygon to polygon and keeps a single entry point for each, so it sometimes passes an obstacle on the wrong side. The option searches over pieces of the edges between polygons instead, together with the last bend of the route, which finds the shortest route of all. Godot's own code then turns the polygons on the way into a path, as before.

In the tests, 960 routes on 24 random flat maps match a program that tries every way from corner to corner. The usual routes are 2% longer on average, and 27% in the worst case. In rough timings, a route takes about as long as before on small maps, and a third less time on maps with up to 3,200 polygons.

On uneven ground, the search looks at the map from above. That isn't always the shortest route, so it is compared with the usual one, and the shorter one is taken. The usual search is also used if regions have different costs, if there are links, if the search distance is limited, or if the target can't be reached.

- M. Cui, D. D. Harabor and A. Grastien, "Compromise-free Pathfinding on a Navigation Mesh", IJCAI 2017. [doi:10.24963/ijcai.2017/70](https://doi.org/10.24963/ijcai.2017/70)

### 40. Lightmaps that got darker with more rays

Changed: `modules/lightmapper_rd/lm_compute.glsl`.

The baker adds up the light in up to hundreds of passes, 4 rays at a time, and stores the sum with 16 bits after each pass. Graphics cards may round down every time they store a number, so a little light was lost in every pass. In a test room with 2,048 rays per point, which is what the `Ultra` quality uses, the floor came out 7.5% darker than in a bake with few passes. With 512 rays (`High`), it was 1.5%. This was measured on an AMD card. Cards that round to the nearest number lose less.

Now each sum is rounded up or down at random, with chances that make it right on average. The brightness of the floor is then the same within 0.2% for all of these bakes.

- M. Croci, M. Fasi, N. J. Higham, T. Mary, M. Mikaitis. *Stochastic rounding: implementation, error analysis and applications.* Royal Society Open Science 9(3), 2022. [doi:10.1098/rsos.211631](https://doi.org/10.1098/rsos.211631)

### 41. Baked light on bumpy surfaces

Changed: `modules/lightmapper_rd`, `scene/3d/lightmap_gi.cpp`, `lightmap_moments_inc.glsl` and the scene shaders of all three renderers. Option: `Accurate Directional` on `LightmapGI`, for directional lightmaps.

A directional lightmap stores how much light arrives and roughly from where, so that normal maps can show it. Godot reads this back with a straight-line formula, which is wrong even for flat surfaces. The option stores the plain averages of the light and its direction instead. To light a bump, it takes the smoothest spread of light that has those averages, which has a direct formula. For the flat surface itself the averages already give the exact answer, so bumps are corrected to agree with it.

In a test with two suns on strong bumps, the typical difference from real light is 4.8% instead of 15.4%. In a room with flat walls, the light is 0.5% darker than in an ordinary lightmap instead of 7%. The results are the same in all three renderers.

The bake remembers how it was stored. Bakes without the option look exactly the same as in official Godot, pixel for pixel in the tests. A bake with the option looks too bright in official Godot, which doesn't know about it.

- J. Sun. *Maximum Entropy Encoding of Energy-Weighted Spherical Moments.* 2026. [arXiv:2608.20429](https://arxiv.org/abs/2608.20429). The formula for the light on a bump. Storing it in lightmaps, the mix of rays for baking and the correction for flat surfaces were worked out here.

### 42. Crossing glass and smoke

Changed: the Forward+ renderer, `moment_transparency_inc.glsl` and `moment_transparency_merge.glsl`. Option: `Rendering > Transparency > Order Independent`, for Forward+ only.

Godot sorts whole transparent objects by distance, so where two of them cross, one covers the other everywhere. With the option, they are drawn twice. The first time adds up, for each pixel, how much light they absorb and the first four powers of their depth, which can be done in any order. From these sums, the second pass estimates how much of each surface can be seen through the ones in front of it.

The paper counts a surface partly against itself, because its share can't be told apart from the others in the sums. That made leaves in dense smoke look washed out. But each surface knows its own opacity, so here it counts by half and exactly that half is taken out again. In a calculation with four random scenes of leaves in smoke, about 6% of the pixels were wrong with this, instead of about 22%.

Three scenes were compared with exact sorting for each pixel. A pixel is wrong if a color is off by more than 5%:

| Scene | Usual sorting | With the option |
| --- | --- | --- |
| Three crossing panes | 56.6% | 1.4% |
| Large and small glass | 14.0% | 1.9% |
| Leaves in smoke | 3.1% | 2.4% |

Materials that add, multiply or subtract light, read the screen, write or ignore depth, or use a stencil or a render priority are drawn as before. Without the option, a test scene is the same as in official Godot, pixel for pixel. It was tested with Vulkan on one graphics card, but not with Direct3D 12 or Metal.

- C. Münstermann, S. Krumpen, R. Klein, C. Peters. *Moment-Based Order-Independent Transparency.* Proceedings of the ACM on Computer Graphics and Interactive Techniques 1(1), 2018. [doi:10.1145/3203206](https://doi.org/10.1145/3203206)

### 43. Clear voices at another pitch

Changed: `audio_effect_pitch_shift.cpp`, and the new `phase_vocoder.cpp`. Option: `keep_phases` of `AudioEffectPitchShift`, off by default.

The effect cuts sound into short pieces and moves each frequency on its own. The frequencies of a voice then drift out of step, which sounds hollow. The option starts with the loudest frequencies and lets the quieter ones next to them follow. Each piece is stretched this way and then played faster by as much. The paper also looks one piece ahead. That didn't help in the tests here, so it was left out, and the delay is the same as before.

The test shifts an artificial voice, and compares the loudness of all frequencies over time with the same voice made at the right pitch:

| Pitch | Usual | With the option |
| --- | --- | --- |
| 0.8 | 65% off | 4.6% off |
| 1.25 | 38% off | 1.2% off |
| 1.5 | 28% off | 1.4% off |
| 2 | 10% off | 3.0% off |

In a rough timing, one second of stereo sound took 23 to 66 ms, and 24 to 41 ms with the usual method, on a computer with other work. Real voices were not tested. Like the usual method, it also moves the resonances of a voice, so a voice that is much higher still sounds like a smaller person.

- Z. Průša, N. Holighaus. *Phase Vocoder Done Right.* 2022. [arXiv:2202.07382](https://arxiv.org/abs/2202.07382)

### 44. Searches that give up say so

Changed: `core/string/regex.cpp`.

A plain bug fix. `RegEx` stops when a pattern needs too much work, and then `search()` and `search_all()` reported the same as for text that isn't there. With the pattern `(a+)+c|z`, the "z" after 22 letters "a" wasn't found, and nothing said why. Now there is an error message. `sub()` had one, but it returned an empty text. It now returns the original text.

Such patterns still aren't found through the existing RegEx API. Writing them without a repeat inside of a repeat, here `a+c|z`, avoids the problem. The separate MathdotRegex review class below supports a finite-state existence test without modifying that API.

### 45. Less work for flat areas

Changed: `vrs.cpp`, the new `vrs_adaptive.glsl`, `renderer_scene_render_rd.cpp`, `viewport.cpp` and others. Option: the `Adaptive` mode of `rendering/vrs/mode`, off by default.

Graphics cards can shade blocks of 2×2 or 4×4 pixels at once, and still draw exact edges. Godot supports this, but only with a map that someone painted by hand. The new mode makes that map in each frame. It measures the contrast in every small tile of the last frame, moved along with the camera. A tile is shaded in blocks if the expected error is below a limit, 2% of the brightness by default. The neighbors of a tile count too, because their details may move into it.

A tile that was shaded in blocks hides its own details. So its contrast only falls slowly, and each tile is shaded in full once every eight frames.

In a test scene with a sky, a plain wall, textured ground and 60 objects, compared with full shading:

| Camera | Shading work left | Pixels off by more than 3% |
| --- | --- | --- |
| Still | 44% | under 0.001% |
| Moving | 45% | 0.002% |
| Moving five times as fast | 48% | 0.001% |
| Moving, with MSAA | 44% | 0.001% |
| Moving, with TAA | 42% | 0.48%, but two runs with full shading also differ by 0.50% |

How much time this saves depends on the materials. On a quiet computer, a frame with very heavy materials took 5.2 ms instead of 7.5 ms, about 30% less. In a rough timing on a computer with other work, a frame with simple ones took 0.74 ms instead of 0.88 ms. It was tested with Vulkan on one graphics card. Without the option, the pictures are the same as in official Godot, pixel for pixel.

- L. Yang, D. Zhdan, E. Kilgariff, E. B. Lum, Y. Zhang, M. Johnson, H. Rydgård. *Visually Lossless Content and Motion Adaptive Shading in Games.* Proceedings of the ACM on Computer Graphics and Interactive Techniques 2(1), 2019. [doi:10.1145/3320287](https://doi.org/10.1145/3320287)

### 46. Name patterns that can't freeze a game

Changed: `core/string/ustring.cpp`.

`String.match()` and `matchn()` tried every length for every `*`, one inside of the other. With several stars, that took seconds, and long texts could run out of memory for the calls. `Node.find_child()` uses the same function. Now only the last star takes one more character when something doesn't fit, because another choice for an earlier star can't help. This is a well-known method. An open pull request of Godot, 101392 by Ivorforce, also uses a loop. The code here was written independently of it.

The results are the same, which the tests check with 300,000 random patterns.

### 47. Similarity between 0 and 1

Changed: `core/string/ustring.cpp`.

A plain bug fix. `String.similarity()` compares the pairs of neighboring characters in two texts, and counted the same pair of the second text more than once. So `"aaaa".similarity("aa")` was 1.5, and swapping the texts could change the result. Now each pair counts once, as in the Sørensen–Dice coefficient that the documentation names. Texts in which no pair repeats get the same number as before.

## Built-in tools

### Motion

- `MathdotSpring`: the exact solution of a damped spring, found in any textbook on mechanics. J. L. Cieśliński. *On the exact discretization of the classical harmonic oscillator equation.* 2009. [arXiv:0911.3672](https://arxiv.org/abs/0911.3672).
- `MathdotMove`: T. Kröger, F. M. Wahl. *Online Trajectory Generation: Basic Concepts for Instantaneous Reactions to Unforeseen Events.* IEEE Transactions on Robotics 26(1), 94–111, 2010. [doi:10.1109/TRO.2009.2035744](https://doi.org/10.1109/TRO.2009.2035744). Only the simplest kind, with limited speed and acceleration.
- `MathdotSway`: D. T. Gillespie. *Exact numerical simulation of the Ornstein-Uhlenbeck process and its integral.* Physical Review E 54(2), 2084–2091, 1996. [doi:10.1103/PhysRevE.54.2084](https://doi.org/10.1103/PhysRevE.54.2084)
- `MathdotTracker`: R. E. Kalman. *A New Approach to Linear Filtering and Prediction Problems.* Journal of Basic Engineering 82(1), 35–45, 1960. [doi:10.1115/1.3662552](https://doi.org/10.1115/1.3662552)
- `MathdotGait`: Y. Kuramoto. *Chemical Oscillations, Waves, and Turbulence.* Springer, 1984. [doi:10.1007/978-3-642-69689-3](https://doi.org/10.1007/978-3-642-69689-3). Clocks that pull on each other.
- `MathdotSpin`: R. I. McLachlan. *Explicit Lie-Poisson integration and the Euler equations.* Physical Review Letters 71(19), 3043–3046, 1993. [doi:10.1103/PhysRevLett.71.3043](https://doi.org/10.1103/PhysRevLett.71.3043). Splitting a tumble into turns that are each exact.
- `MathdotMotion`, drives: L. E. Dubins. *On Curves of Minimal Length with a Constraint on Average Curvature, and with Prescribed Initial and Terminal Positions and Tangents.* American Journal of Mathematics 79(3), 497–516, 1957. [doi:10.2307/2372560](https://doi.org/10.2307/2372560)
- `MathdotMotion`, balance: R. E. Kalman. *Contributions to the theory of optimal control.* Boletín de la Sociedad Matemática Mexicana 5, 102–119, 1960. The best reaction comes from repeating the Riccati equation until it stops changing.
- `MathdotMotion`, aiming: a polynomial of degree four, solved by finding its extremes first. Plain school math.
- `MathdotMotion`, staying safe: A. D. Ames, X. Xu, J. W. Grizzle, P. Tabuada. *Control Barrier Function Based Quadratic Programs for Safety Critical Systems.* IEEE Transactions on Automatic Control 62(8), 3861–3876, 2017. [doi:10.1109/TAC.2016.2638961](https://doi.org/10.1109/TAC.2016.2638961). The closest safe push is found with J. P. Boyle, R. L. Dykstra. *A Method for Finding Projections onto the Intersection of Convex Sets in Hilbert Spaces.* 1986. [doi:10.1007/978-1-4613-9940-7_3](https://doi.org/10.1007/978-1-4613-9940-7_3)
- `MathdotMotion`, curves: textbook math, the exact solution for a push that turns with the motion.

### Chance

- `MathdotRandom`, mazes and spanning trees: D. B. Wilson. *Generating random spanning trees more quickly than the cover time.* STOC 1996, 296–303. [doi:10.1145/237814.237880](https://doi.org/10.1145/237814.237880)
- `MathdotRandom`, caves: M. E. J. Newman, R. M. Ziff. *Efficient Monte Carlo algorithm and high-precision results for percolation.* 2000. [arXiv:cond-mat/0005264](https://arxiv.org/abs/cond-mat/0005264). Opening one cell at a time and keeping track of what is joined.
- `MathdotRandom`, shuffles: J. Black, P. Rogaway. *Ciphers with Arbitrary Finite Domains.* CT-RSA 2002, 114–130. [doi:10.1007/3-540-45760-7_9](https://doi.org/10.1007/3-540-45760-7_9). Scrambling again until the number is in range. The cipher itself is this fork's own simple one, and isn't meant to be secure.
- `MathdotRandom`, even points: M. Roberts. *The Unreasonable Effectiveness of Quasirandom Sequences.* 2018. [extremelearning.com.au](https://extremelearning.com.au/unreasonable-effectiveness-of-quasirandom-sequences/)
- `MathdotRandom`, best rolls: L. Devroye. *Non-Uniform Random Variate Generation.* Springer, 1986. [doi:10.1007/978-1-4613-8643-8](https://doi.org/10.1007/978-1-4613-8643-8)
- `MathdotRandom`, contests: O. Tammelin. *Solving Large Imperfect Information Games Using CFR+.* 2014. [arXiv:1407.5042](https://arxiv.org/abs/1407.5042). The learning rule, for a single choice.
- `MathdotRandom`, loot odds: plain school math.
- `MathdotRandom`, rare events: textbook math, the geometric distribution.
- `MathdotRandom`, sliding puzzles: R. M. Wilson. *Graph puzzles, homotopy, and the alternating group.* Journal of Combinatorial Theory, Series B 16(1), 86–96, 1974. [doi:10.1016/0095-8956(74)90098-7](https://doi.org/10.1016/0095-8956%2874%2990098-7)
- `MathdotRandom`, frost: T. A. Witten, L. M. Sander. *Diffusion-Limited Aggregation, a Kinetic Critical Phenomenon.* Physical Review Letters 47(19), 1400–1403, 1981. [doi:10.1103/PhysRevLett.47.1400](https://doi.org/10.1103/PhysRevLett.47.1400). The jumps that keep the odds exact are described in Y. L. Loh. *Bias-free simulation of diffusion-limited aggregation on a square lattice.* 2014. [arXiv:1407.2586](https://arxiv.org/abs/1407.2586). Mathdot doesn't use a lattice.
- `MathdotRandom`, bursts of events: A. G. Hawkes. *Spectra of some self-exciting and mutually exciting point processes.* Biometrika 58(1), 83–90, 1971. [doi:10.1093/biomet/58.1.83](https://doi.org/10.1093/biomet/58.1.83)
- `MathdotRandom`, sharing items: I. Caragiannis, D. Kurokawa, H. Moulin, A. D. Procaccia, N. Shah, J. Wang. *The Unreasonable Fairness of Maximum Nash Welfare.* ACM Transactions on Economics and Computation 7(3), 2019. [doi:10.1145/3355902](https://doi.org/10.1145/3355902). Mathdot looks for a good product by moving and swapping items, which may miss the best one. If the result isn't fair up to one item, the players take turns instead.
- `MathdotRandom`, matching cards: textbook math. The cards are the lines of a finite projective plane.
- `MathdotLootTable`: F. A. Saad, C. E. Freer, M. C. Rinard, V. K. Mansinghka. *The Fast Loaded Dice Roller: A Near-Optimal Exact Sampler for Discrete Probability Distributions.* AISTATS 2020. [arXiv:2003.03830](https://arxiv.org/abs/2003.03830)
- `MathdotSequence`: A. Denise and others. *Uniform Random Sampling of Traces in Very Large Models.* 2006. [arXiv:cs/0606086](https://arxiv.org/abs/cs/0606086)
- `MathdotTiles`: I. Karth, A. M. Smith. *WaveFunctionCollapse is constraint solving in the wild.* FDG 2017. [doi:10.1145/3102071.3110566](https://doi.org/10.1145/3102071.3110566). Taking back wrong choices is a standard method for such problems.

### Networks and crowds

- `MathdotGraphs`, blockades: L. R. Ford, D. R. Fulkerson. *Maximal Flow Through a Network.* Canadian Journal of Mathematics 8, 399–404, 1956. [doi:10.4153/CJM-1956-045-5](https://doi.org/10.4153/CJM-1956-045-5). The smallest cut equals the largest flow.
- `MathdotGraphs`, circuits and importance of links: M. Bollhöfer, O. Schenk and others. *State-of-The-Art Sparse Direct Solvers.* 2019. [arXiv:1907.05309](https://arxiv.org/abs/1907.05309). That the resistance between two points tells how many trees use a link is due to G. Kirchhoff, 1847.
- `MathdotGraphs`, traffic: M. Frank, P. Wolfe. *An algorithm for quadratic programming.* Naval Research Logistics Quarterly 3, 95–110, 1956. [doi:10.1002/nav.3800030109](https://doi.org/10.1002/nav.3800030109). The balance itself is known as Wardrop's equilibrium.
- `MathdotGraphs`, different routes: S. Bhattacharya, V. Kumar, M. Likhachev. *Search-Based Path Planning with Homotopy Class Constraints.* AAAI 2010. This fork labels routes by the rays that they cross, and not by their complex integral.
- `MathdotGraphs`, formations: M. Turpin, N. Michael, V. Kumar. *CAPT: Concurrent assignment and planning of trajectories for multiple robots.* The International Journal of Robotics Research 33(1), 2014. Swapping until no pair improves is enough for the promise, and simpler than finding the best pairing.
- `MathdotGraphs`, spots: G. L. Nemhauser, L. A. Wolsey, M. L. Fisher. *An analysis of approximations for maximizing submodular set functions—I.* Mathematical Programming 14, 265–294, 1978. [doi:10.1007/BF01588971](https://doi.org/10.1007/BF01588971)
- `MathdotGraphs`, chain reactions: R. Meester, F. Redig, D. Znamenski. *The Abelian sandpile; a mathematical introduction.* 2003. [arXiv:cond-mat/0301481](https://arxiv.org/abs/cond-mat/0301481)
- `MathdotSchedule`: A. Kawamura. *Proof of the Density Threshold Conjecture for Pinwheel Scheduling.* 2026. [doi:10.1073/pnas.2530214123](https://doi.org/10.1073/pnas.2530214123), [arXiv:2606.27104](https://arxiv.org/abs/2606.27104). The paper proves that an order exists. Mathdot finds one by letting rare jobs take turns and then searching. In a test with 300 random lists, it always found one. If it doesn't, it uses another lane.
- `MathdotCrowdFlow`: W. Jin. *Kinematic Wave Models of Network Vehicular Traffic.* 2003. [arXiv:math/0309060](https://arxiv.org/abs/math/0309060). Splitting the crowd between several neighbors in 2D is this fork's own choice. The distances to the exits come from J. A. Sethian. *A fast marching level set method for monotonically advancing fronts.* PNAS 93(4), 1591–1595, 1996. [doi:10.1073/pnas.93.4.1591](https://doi.org/10.1073/pnas.93.4.1591)

### Land, wind and patterns

- `MathdotTerrain`, rivers: J. Braun, S. D. Willett. *A very efficient O(n), implicit and parallel method to solve the stream power equation governing fluvial incision and landscape evolution.* Geomorphology 180–181, 170–179, 2013. [doi:10.1016/j.geomorph.2012.10.008](https://doi.org/10.1016/j.geomorph.2012.10.008)
- `MathdotTerrain`, hollows: R. Barnes, C. Lehman, D. Mulla. *Priority-flood: An optimal depression-filling and watershed-labeling algorithm for digital elevation models.* Computers & Geosciences 62, 117–127, 2014. [doi:10.1016/j.cageo.2013.04.024](https://doi.org/10.1016/j.cageo.2013.04.024)
- `MathdotTerrain`, peaks: H. Edelsbrunner, D. Letscher, A. Zomorodian. *Topological Persistence and Simplification.* Discrete & Computational Geometry 28, 511–533, 2002. [doi:10.1007/s00454-002-2885-2](https://doi.org/10.1007/s00454-002-2885-2). Climbers call the same thing prominence.
- `MathdotTerrain`, compressed heights: A. R. Calderbank, I. Daubechies, W. Sweldens, B.-L. Yeo. *Wavelet Transforms That Map Integers to Integers.* Applied and Computational Harmonic Analysis 5(3), 332–369, 1998. [doi:10.1006/acha.1997.0238](https://doi.org/10.1006/acha.1997.0238)
- `MathdotTerrain`, skins: J. Swift, P. C. Hohenberg. *Hydrodynamic fluctuations at the convective instability.* Physical Review A 15, 319–328, 1977. [doi:10.1103/PhysRevA.15.319](https://doi.org/10.1103/PhysRevA.15.319). An equation for heated liquids that gives the same spots and stripes as Alan Turing's idea of 1952 about animal skins, and that can't blow up.
- `MathdotWater`: E. Audusse, F. Bouchut, M.-O. Bristeau, R. Klein, B. Perthame. *A Fast and Stable Well-Balanced Scheme with Hydrostatic Reconstruction for Shallow Water Flows.* SIAM Journal on Scientific Computing 25(6), 2004. [doi:10.1137/S1064827503431090](https://doi.org/10.1137/S1064827503431090). A test compares a breaking dam with the exact solution.
- `MathdotWind`: A. J. Chorin. *Numerical Solution of the Navier-Stokes Equations.* Mathematics of Computation 22, 745–762, 1968. [doi:10.1090/S0025-5718-1968-0242392-2](https://doi.org/10.1090/S0025-5718-1968-0242392-2). Only the step that takes out what would pile up.

### Shapes and surfaces

- `MathdotShapes`, tiles that never repeat: D. Smith, J. S. Myers, C. S. Kaplan, C. Goodman-Strauss. *A chiral aperiodic monotile.* Combinatorial Theory 4(2), 2024. [doi:10.5070/C64264241](https://doi.org/10.5070/C64264241), [arXiv:2305.17743](https://arxiv.org/abs/2305.17743)
- `MathdotShapes`, links between ropes: A. Qu, D. L. James. *Fast linking numbers for topology verification of loopy structures.* ACM Transactions on Graphics 40(4), 2021. [doi:10.1145/3450626.3459778](https://doi.org/10.1145/3450626.3459778). The number itself was found by Gauss in 1833.
- `MathdotShapes`, packing: a common method known as MaxRects, which keeps a list of the largest free areas.
- `MathdotShapes`, everything else: textbook math. The hanging cable is the catenary, solved by Leibniz, Huygens and Johann Bernoulli in 1691. Dice and tiles use groups of symmetries, and the ring is the complex logarithm.
- `MathdotSurface`: K. Crane, C. Weischedel, M. Wardetzky. *Geodesics in heat: A new approach to computing distance based on heat flow.* ACM Transactions on Graphics 32(5), 2013. [doi:10.1145/2516971.2516977](https://doi.org/10.1145/2516971.2516977)
- `MathdotGraphs`, where a runner can dodge: R. Nowakowski, P. Winkler. *Vertex-to-vertex pursuit in a graph.* Discrete Mathematics 43(2–3), 235–239, 1983. [doi:10.1016/0012-365X(83)90160-7](https://doi.org/10.1016/0012-365X%2883%2990160-7)
- `MathdotGraphs`, stiff frames: D. J. Jacobs, B. Hendrickson. *An Algorithm for Two-Dimensional Rigidity Percolation: The Pebble Game.* Journal of Computational Physics 137(2), 346–365, 1997. [doi:10.1006/jcph.1997.5809](https://doi.org/10.1006/jcph.1997.5809)
- `MathdotGraphs`, rooms with an exact number of doors: F. Viger, M. Latapy. *Fast generation of random connected graphs with prescribed degrees.* 2005. [arXiv:cs/0502085](https://arxiv.org/abs/cs/0502085). Mathdot uses the simple version, which checks after every swap that the map is still in one piece.
- `MathdotGraphs`, one route over every tile: C. Umans, W. Lenhart. *Hamiltonian cycles in solid grid graphs.* Proceedings of the 38th Annual Symposium on Foundations of Computer Science, 496–505, 1997. [doi:10.1109/SFCS.1997.646138](https://doi.org/10.1109/SFCS.1997.646138). Mathdot starts the same way, with loops that it then joins, but it joins them by trial. Unlike the paper's method, this can miss a route.

### Networks between computers, statistics, sound and textures

- `MathdotStateCoder`: I. H. Witten, R. M. Neal, J. G. Cleary. *Arithmetic coding for data compression.* Communications of the ACM 30(6), 520–540, 1987. [doi:10.1145/214762.214771](https://doi.org/10.1145/214762.214771). That a message only needs as many bits as it is surprising was shown by Claude Shannon in 1948.
- `MathdotStateDiff`: L. Yang, Y. Gilad, M. Alizadeh. *Practical Rateless Set Reconciliation.* ACM SIGCOMM 2024, 595–612. [doi:10.1145/3651890.3672219](https://doi.org/10.1145/3651890.3672219), [arXiv:2402.02668](https://arxiv.org/abs/2402.02668). Written from the paper, not from its code. The next cell of an item is found with an exact formula.
- `MathdotRepair`: I. S. Reed, G. Solomon. *Polynomial Codes Over Certain Finite Fields.* Journal of the Society for Industrial and Applied Mathematics 8(2), 300–304, 1960. [doi:10.1137/0108018](https://doi.org/10.1137/0108018)
- `MathdotExact`: the formulas for `sin`, `cos`, `atan2`, `exp` and `log` are from fdlibm by Sun Microsystems, 1993. Its notice is in the file and in [COPYRIGHT.txt](../COPYRIGHT.txt). Compared with 60-digit numbers on 6,000 inputs, they were off by at most 0.8 units in the last digit, and `atan2` by 1.2. So far this was only run on Windows with an x86-64 processor. The test compares 70,000 results bit for bit, so it will show any computer that differs.
- `MathdotStatistics`, balance tests: A. Wald. *Sequential Tests of Statistical Hypotheses.* Annals of Mathematical Statistics 16(2), 117–186, 1945. [doi:10.1214/aoms/1177731118](https://doi.org/10.1214/aoms/1177731118)
- `MathdotStatistics`, pairs of settings: D. M. Cohen, S. R. Dalal, M. L. Fredman, G. C. Patton. *The AETG system: an approach to testing based on combinatorial design.* IEEE Transactions on Software Engineering 23(7), 437–444, 1997. [doi:10.1109/32.605761](https://doi.org/10.1109/32.605761)
- `MathdotStatistics`, when to unload: A. R. Karlin, M. S. Manasse, L. A. McGeoch, S. Owicki. *Competitive randomized algorithms for nonuniform problems.* Algorithmica 11(6), 542–571, 1994. [doi:10.1007/BF01189993](https://doi.org/10.1007/BF01189993)
- `MathdotText`: G. Myers. *A fast bit-vector algorithm for approximate string matching based on dynamic programming.* Journal of the ACM 46(3), 395–415, 1999. [doi:10.1145/316542.316550](https://doi.org/10.1145/316542.316550)
- `MathdotStatistics`, votes: M. Schulze. *A new monotonic, clone-independent, reversal symmetric, and condorcet-consistent single-winner election method.* Social Choice and Welfare 36(2), 267–303, 2010. [doi:10.1007/s00355-010-0475-4](https://doi.org/10.1007/s00355-010-0475-4). A test uses a well-known example of this method with 45 voters.
- `MathdotStatistics`, waiting lines: textbook math, from A. K. Erlang's work on telephone exchanges in 1917.
- `MathdotSkill`: Bayes' rule on a list of possible levels. How to count an opponent whose level isn't sure is from M. E. Glickman. *Parameter Estimation in Large Dynamic Paired Comparison Experiments.* Journal of the Royal Statistical Society Series C 48(3), 377–394, 1999. [doi:10.1111/1467-9876.00159](https://doi.org/10.1111/1467-9876.00159)
- `MathdotSound`: textbook math, the beam equation of Euler and Bernoulli.
- `MathdotTexture`: E. Heitz, F. Neyret. *High-Performance By-Example Noise using a Histogram-Preserving Blending Operator.* Proceedings of the ACM on Computer Graphics and Interactive Techniques 1(2), 2018. [doi:10.1145/3233304](https://doi.org/10.1145/3233304)

### MathdotRegex: finite-state regular text search (brief 96)

- Ken Thompson. *Regular Expression Search Algorithm.* Communications of the ACM 11(6), 419–422, 1968. [doi:10.1145/363347.363387](https://doi.org/10.1145/363347.363387). [Original paper](https://www.jmeiners.com/efficient-programming-with-components/papers/regular-expressions.pdf).
- Russ Cox. *Regular Expression Matching Can Be Simple And Fast*, January 2007. [Article](https://swtch.com/~rsc/regexp/regexp1.html). The state-set interpretation explains why tracking reachable states, rather than paths, eliminates exponential backtracking. This implementation was written independently as an explicit state graph with bounded recursive parsing and a two-buffer state-set evaluator; no third-party source copied.
- [Native, official-engine and script regressions](checks/regex-linear/README.md). This is an opt-in existence/full-text predicate, not a PCRE replacement, capture or substring-location engine.

- `MathdotStatistics`, matchup strengths and counters (brief 93): A. Strang, K. C. Abbott, P. J. Thomas. *The Network HHD: Quantifying Cyclic Competition in Trait-Performance Models of Tournaments.* 2020. [doi:10.48550/arXiv.2011.01825](https://doi.org/10.48550/arXiv.2011.01825). For a complete graph with equal edge weights, taking the mean of each row of antisymmetric log odds gives the least-squares strength. The rest is a zero-row-sum cyclic flow; its squared norm divided by the original squared norm is the cycle share. A half-win on either side is a finite-sample smoothing convention. There must be observations for each distinct pair; equal weighting does not account for differing sample sizes, and noise or differing player skill may be mistaken for counters. The standalone C++ check uses the same solver as the engine. Across 200 generated complete matrices (2–128 characters), the largest reconstruction error was 1.8e-15, largest residual row sum 5.4e-14, and relative orthogonality error 1.3e-16. In one CPU-only Linux run, medians of nine runs at 32, 128, 512 and 1,024 characters were 0.008, 0.13, 4.21 and 18.26 ms (validation and the solver, excluding allocation and script bindings, compiled with GCC -O2). Official 4.8 fails the script API check because the class is absent. The new engine passed the same GDScript check, both matchup-specific cases (61 assertions), and all 74 Mathdot cases (870,845 assertions) on headless Linux. The environment had no graphics drivers; see the handover for full-suite details and its socket exclusion.

- `MathdotScentTracker` (brief 113): M. Vergassola, E. Villermaux, B. I. Shraiman. *'Infotaxis' as a strategy for searching without gradients.* Nature 445, 406–409 (2007), [doi:10.1038/nature05464](https://doi.org/10.1038/nature05464); A. Loisy, C. Eloy. *Searching for a source without gradients: how good is infotaxis and how to beat it.* Proceedings of the Royal Society A 478, 20220118 (2022), [doi:10.1098/rspa.2022.0118](https://doi.org/10.1098/rspa.2022.0118). The tool maintains a discrete Bayesian belief and computes the expected next-state entropy or the space-aware objective of equations 24–28, including the zero-cost terminal branch when an inspection discovers the object. It takes the game’s own conditional clue probabilities and travel-step distances, not a physical plume model. It does not track moving objects or move agents automatically. Distinct clue outcomes are supplied in blocks; the optional count helper makes three exhaustive Poisson buckets. The standalone C++ check compared 600 seeded action tables with an independently materialized posterior, worst score error 7.11e-15. In 200 matched illustrative 21×21 hidden-collectible searches using an artificial game clue rule, mean moves were 50.89 (most-likely), 42.87 (entropy), 39.06 (distance-aware); 90th percentile 108, 77, 70, respectively, with no 600-move timeouts. This is one toy distribution, not a guarantee for other level or clue designs. The optimized C++ distance-aware solver took about 0.050 ms per decision on the test CPU excluding observation updates, validation, allocation and engine bindings. The actual CPU-only Linux engine passed the GDScript check, 3 new cases (73 assertions), and all 75 built-in tool cases (870,857 assertions); the broad filtered suite passed 1,609 cases / 1,563,773 assertions. See HANDOVER for socket exclusions and exact build flags.

### Opt-in metal F82 reflectance (review branch, brief 119)

- István Lazányi and László Szirmay-Kalos. *Fresnel Term Approximations for Metals.* WSCG, 2005. [Paper](https://naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458-98e3-d3f8df920153/content#page=1). The correction basis; Naty Hoffman, *Fresnel Equations Considered Harmful*, 2019, [doi:10.2312/mam.20191305](https://doi.org/10.2312/mam.20191305), supplies the F82 parameterization.
- Stephen Hill, *LTC Fresnel Approximation*, Advances in Real-Time Rendering 2016, [notes](https://www.advances.realtimerendering.com/s2016/s2016_ltc_fresnel.pdf). The additional area-light amplitude moment is independently integrated; original Eric Heitz LTC lobe matrix and A/B amplitudes are preserved.
- Environment moments use the existing engine's GGX split-sum visibility weighting with independent numerical integration. Measured optical constants and colorimetry references, table generation, numerical regression, shader compilation, and software EGL readback are documented in [the F82 check](checks/metal-fresnel/README.md). Physical GPU image parity and performance remain release gates.

### MathdotGroom direction fields (brief 132, review)

Felix Knöppel, Keenan Crane, Ulrich Pinkall and Peter Schröder. *Globally Optimal Direction Fields.* ACM Transactions on Graphics 32(4), 2013, [doi:10.1145/2461912.2462005](https://doi.org/10.1145/2461912.2462005), [authors' project and paper](https://www.cs.cmu.edu/~kmcrane/Projects/GloballyOptimalDirectionFields/). This independent implementation uses the angle-scaled vertex connection, positive-clamped cotangent weights, hard stroke constraints and a matrix-free PCG solve. The normalized output is not asserted to minimize nonlinear unit-vector energy. See [grooming regression](checks/groom-directions/README.md).

### Periodic squared distance and signed morphology

- Pedro F. Felzenszwalb and Daniel P. Huttenlocher. [*Distance Transforms of Sampled Functions*](https://www.theoryofcomputing.org/articles/v008a019/). Theory of Computing 8(19), 415–428, 2012. [doi:10.4086/toc.2012.v008a019](https://doi.org/10.4086/toc.2012.v008a019). Lower envelopes of parabolas give exact squared distances and weighted minimum convolutions in one pass per axis.
- Calvin R. Maurer, Jr., Rensheng Qi and Vijay Raghavan. *A Linear Time Algorithm for Computing Exact Euclidean Distance Transforms of Binary Images in Arbitrary Dimensions.* IEEE Transactions on Pattern Analysis and Machine Intelligence 25(2), 265–270, 2003. [doi:10.1109/TPAMI.2003.1177156](https://doi.org/10.1109/TPAMI.2003.1177156). Carrying the winning site along each axis builds an exact discrete Voronoi diagram in linear time, including different step weights on X and Y. Here, three copies per wrapped axis and an explicit site-index tie rule make nearest sites and signed seam offsets deterministic across periodic borders and halfway antipodes.
- Richard Beare. *Morphology with parabolic structuring elements.* The Insight Journal, January–June 2008. [doi:10.54294/aq68pt](https://doi.org/10.54294/aq68pt). Separable parabolic erosion, dilation, opening and closing for scale-sensitive bright and dark detail extraction.

The [binary distance and nearest-site checks](checks/periodic-edt/README.md) and [signed parabolic erosion, dilation, opening and closing checks](checks/parabolic-morphology/README.md) compare all outputs against exhaustive nearest-site and two-dimensional morphology references. The periodic one-unit breakpoint, seam-tie and halfway-antipode cases are independent regression fixtures.

### Deferred performance ideas (briefs 110 and 112)

[Independent actual-engine and native candidate workload checks](checks/workload-performance/README.md) compare the remaining neighbor-list and timer-wheel proposals without changing engine code. Sources: L. Verlet, Physical Review 159, 98–103 (1967), [doi:10.1103/PhysRev.159.98](https://doi.org/10.1103/PhysRev.159.98); G. Varghese and T. Lauck, *Hashed and Hierarchical Timing Wheels: Data Structures for the Efficient Implementation of a Timer Facility*, SOSP 1987, [paper](https://www.cs.columbia.edu/~nahum/w6998/papers/sosp87-timing-wheels.pdf). Both have useful specialized performance characteristics but the tested candidates fail behavioral equivalence, and one regresses dense crowds. Deferred pending actual game workload and a correctness-preserving design.

### SDFGI sampling and directions (brief 138, optional)
The supplied [geometric repair](research/picture-quality/briefs-135-to-141.md#138-live-bounced-light-equal-areas-and-true-directions) samples equal sphere areas with uniform height, normalizes spherical-harmonic integration to 4π, uses actual unsqueezed directions for sky and probe light, samples texel centers, and estimates/faces unsigned-distance slopes over half a cell. The ambient texture compensates for the changed constant coefficient; spatially varying fog may still look different. Setting `rendering/global_illumination/sdfgi/mathdot_correct_directions` is false by default and captured at renderer startup, preserving incompatible probe history modes. See [checks](checks/picture-quality-138/README.md). This is a geometric bug repair, not a new paper claim.

### Detailed bounced light (review branch, optional)
Setting `rendering/global_illumination/gi/mathdot_detailed_bounce`. Rays from each pixel through the depth buffer, SDFGI's distance fields and the sky follow the order that Daniel Wright, Krzysztof Narkowicz and Patrick Kelly describe in [*Lumen*](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf), SIGGRAPH 2022 course. The change of the light with the normal is after Gregory Ward and Paul Heckbert, *Irradiance Gradients*, 1992. The filters are after Christoph Schied and others, *Spatiotemporal Variance-Guided Filtering*, 2017, and Holger Dammertz and others, *Edge-Avoiding À-Trous Wavelet Transform for fast Global Illumination Filtering*, 2010. Keeping light in voxels that stay in place while the grid moves is after Cyril Crassin and others, *Interactive Indirect Illumination Using Voxel Cone Tracing*, 2011, and Frank Losasso and Hugues Hoppe, *Geometry Clipmaps*, 2004. No code from any of them, and Unreal's source was not opened. [Details and what was tried](research/detailed-bounce/README.md).

### Soft bodies of characters (MathdotFlesh3D, optional)

An independent implementation from published methods, without code of others. See [the checks](checks/soft-flesh/README.md).

- Javier Bonet and Richard D. Wood. *Nonlinear Continuum Mechanics for Finite Element Analysis.* Cambridge University Press, 2nd edition, 2008. [doi:10.1017/CBO9780511755446](https://doi.org/10.1017/CBO9780511755446). The nearly incompressible neo-Hookean material.
- D. P. Flanagan and T. Belytschko. *A uniform strain hexahedron and quadrilateral with orthogonal hourglass control.* International Journal for Numerical Methods in Engineering 17(5), 679–706, 1981. [doi:10.1002/nme.1620170504](https://doi.org/10.1002/nme.1620170504). One strain per cell, and springs against the patterns that it doesn't see.
- Alex Pentland and John Williams. *Good vibrations: modal dynamics for graphics and animation.* SIGGRAPH 1989. [doi:10.1145/74334.74355](https://doi.org/10.1145/74334.74355). E. L. Wilson, M.-W. Yuan and J. M. Dickens. *Dynamic analysis by direct superposition of Ritz vectors.* Earthquake Engineering & Structural Dynamics 10(6), 813–821, 1982. [doi:10.1002/eqe.4290100606](https://doi.org/10.1002/eqe.4290100606). The version with few vibration shapes, tried on paper only.
- Measurements of the chest, used for its softness: runners with and without a bra, [PMC11967444](https://pmc.ncbi.nlm.nih.gov/articles/PMC11967444/); firmness fitted to MRI pictures, and the skin tied to the breastbone, [arXiv 1811.10221](https://arxiv.org/abs/1811.10221).
- Muscles: David A. Winter, *Biomechanics and Motor Control of Human Movement* (shares of the body's mass, inverse dynamics); forces and levers from A. Seth et al. 2019, shoulder, [PMC6856649](https://pmc.ncbi.nlm.nih.gov/articles/PMC6856649/), B. A. Garner and M. G. Pandy 2003, arm, and A. Rajagopal et al. 2016, leg, [doi:10.1109/TBME.2016.2586891](https://doi.org/10.1109/TBME.2016.2586891); how fast tension rises and falls, M. Millard et al. 2013, [PMC3705831](https://pmc.ncbi.nlm.nih.gov/articles/PMC3705831/); how much muscles thicken, [PMC3872419](https://pmc.ncbi.nlm.nih.gov/articles/PMC3872419/), [PMC4974924](https://pmc.ncbi.nlm.nih.gov/articles/PMC4974924/) and [doi:10.3389/fbioe.2024.1388907](https://doi.org/10.3389/fbioe.2024.1388907); how firm they get, [PMC6736689](https://pmc.ncbi.nlm.nih.gov/articles/PMC6736689/).
- Tense muscles make the flesh around them swing faster and come to rest sooner: James M. Wakeling and Benno M. Nigg. *Modification of soft tissue vibrations in the leg by muscular activity.* Journal of Applied Physiology 90(2), 412–420, 2001.
- The test figure is made from the [MakeHuman](https://github.com/makehumancommunity/mpfb2) project's base mesh, targets and skeleton, which are under CC0.
