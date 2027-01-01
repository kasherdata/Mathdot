# Handover

For whoever continues Mathdot, person or AI, and has seen none of the work so far. State on 26 December 2026.

Mathdot is official Godot 4.8 with 47 numbered changes and 28 extra classes on base branch `mathdot-4.8`, on top of the tag `4.8-stable`. This integration review combines the independently validated MathdotRegex, MathdotScentTracker and MathdotGroom classes, matchup decomposition, F82 material work and performance evidence. It adds three optional classes to the 28 base ones. The [README](../README.md) says what each change does, and [SOURCES.md](SOURCES.md) gives the math, the measurements and the limits of each.

The ideas came from a list of numbered math briefs, which is not in this repository. The person who runs the project has it. "Brief 73" below means number 73 in that list. The entries in `SOURCES.md` have their own numbers.

## Build and test

On Windows, with Python, SCons and Visual Studio:

```powershell
mathdot\build.ps1 -Jobs 5
mathdot\test.ps1 -Filter '*Fork]*'
mathdot\test.ps1 -Filter '*Mathdot*'
mathdot\test.ps1
```

The last line runs everything, in parallel parts. Before integration, on 26 December, all 1,606 tests on the base branch passed: 1,447 of Godot's own, 87 for the fixes and 72 for the tools. This is the base-branch result, not an integration result. A first build takes 20 to 30 minutes.

On Linux (tried on Ubuntu with GCC, about 29 minutes on 4 cores):

```
python3 -m venv venv && venv/bin/pip install scons zstandard
venv/bin/scons platform=linuxbsd target=editor tests=yes linker=lld -j4
bin/godot.linuxbsd.editor.x86_64 --headless --test
```

There, 1,611 of 1,612 tests passed at commit `7980b09d`. The other one, `[IP] resolve_hostname`, needs IPv6, which that computer didn't have. Keep the program in `bin`, or the tests can't find their data.

The separate brief 96 review ran the Linux editor/test build with default modules and graphics/display drivers disabled. Three new MathdotRegex cases passed (62,025 assertions), as did ten public script regression groups and all 1,609 selected native cases (1,625,712 assertions). Six UDS cases unavailable on this computer and three default skips were excluded. The official and preceding Mathdot RegEx searches both missed the pathological matches; MathdotRegex correctly finds them. See [the regex review](checks/regex-linear/README.md) for timings, syntax subset and exact commands.

- Run tests from the repository's root, or tests with scenes crash. `test.ps1` does this.
- Two runs at the same time empty each other's folder and can end with "success" without testing anything. `test.ps1` prevents this between its own parts.
- Without a graphics card, Godot has no real skeletons, meshes or shaders. Those are checked by the small projects in `mathdot/checks/`.
- Jolt tests share one physics world in each test case (`tests/servers/fork_jolt_world.h`), and need its short pauses.

## Where things are

| Place | What is there |
| --- | --- |
| Godot's own files | The fixes and options, one commit each. `git log 4.8-stable..` lists them |
| `tests/**/test_fork_*.cpp` | A test for each fix that can be tested without a graphics card |
| `modules/mathdot/` | The 28 base classes and three review classes, with their help pages in `doc_classes/` and tests in `tests/` |
| `mathdot/` | Sources, credits (`NOTICE.md`), scripts, checks and the logo |

Options are project settings or properties of a node or effect. "Before you use it" in the README says where each one is.

## Rules

1. Check a fault in official Godot before fixing it. One brief (52) described a fault that wasn't there.
2. One commit for each fix, with its code, a test that fails on official 4.8, an entry in `SOURCES.md`, a row in the README and updated test counts.
3. A change to how existing games look, sound or feel becomes an option that is off by default. With it off, the result must be the same as in official Godot.
4. Open every source that is cited, and check its title, authors and DOI. Say so when a fix is a plain bug fix without a paper.
5. Keep Godot's license, copyright and third-party notices. Credit code from others in `NOTICE.md`.
6. Never offer this code to Godot, and open no issues, comments or pull requests there. They don't accept AI-written code.
7. No `#123` or `@name` in commit messages, because GitHub would notify people.
8. This repository is public. Keep names, email addresses, folders and other projects out of files and commits.
9. New classes start with `Mathdot`, so they can't clash with a game's own names.
10. Use plain words in the help and the README.

## Done, by brief

Fixes and options, as "brief → entry in `SOURCES.md`":

1 → 1 and 2 · 2 → 7 · 3 → 32 · 5 → 31 · 6 → 10 · 7 → 8 · 8 → 28 · 9 → 26 · 10 → 27 · 12 → 29 and 30 · 13 → 41 · 14 → 42 · 15 → 39 · 16 → 17 · 17 → 4, 5 and 6 · 18 → 3 · 19 → 9 · 20 → 33 · 21 → 34 · 22 → 18 and 37 · 23 → 36 · 24 → 12 · 25 → 13 · 26 → 11 · 27 → 14 · 62 → 15 · 63 → 16 · 73 → 19 · 74 → 23 · 75 → 24 · 76 → 22 · 77 → 21 · 78 → 25 · 85 → 20 · 90 → 35 · 91 → 45 · 96 → 44 (partly) · 108 → 46 · 109 → 47

Entries 38 (eight bones), 40 (lightmaps that got darker) and 43 (clear voices) were found or added along the way.

Briefs that became classes:

- **Movement:** 8 `MathdotSpin`, 25 `MathdotSpring`, 43 `MathdotMove`, 44, 45, 51, 98 and 101 `MathdotMotion`, 46 `MathdotTracker`, 61 `MathdotGait`, 66 `MathdotSway`
- **Chance:** 34, 37, 40, 41, 54, 67, 80, 95, 104, 105 and 111 `MathdotRandom`, 81 `MathdotSequence`, 82 `MathdotTiles`, 92 `MathdotSchedule`
- **Networks and crowds:** 4, 28, 31, 47, 53, 55, 56, 79, 86, 87, 102 and 103 `MathdotGraphs`, 83 `MathdotCrowdFlow`
- **Land and shapes:** 50, 57, 70 and 71 `MathdotTerrain`, 60 `MathdotWind`, 97 `MathdotWater`, 32, 36, 38, 39, 64 and 84 `MathdotShapes`, 33 `MathdotSurface`, 29 `MathdotTexture`
- **Data:** 11 and 72 `MathdotExact`, 30 `MathdotStateCoder`, 42 `MathdotRepair`, 94 `MathdotStateDiff`, 109 `MathdotText`, 58, 68, 69, 100 and 106 `MathdotStatistics`, 59 `MathdotSkill`, 65 `MathdotSound`

This list was put together from the titles of the briefs and the documentation, not from a record kept during the work. Check the entry before you rely on a number.

## Left out, and why

- 35 needs its own physics.
- 48, 49, 88, 89 and 99 are methods for developers, not features. 107 is a rule for a game.
- 52 was wrong about Godot.
- 110 and 112 remain deferred on the strength of [actual workload stress tests](checks/workload-performance/README.md); no candidate scheduling or avoidance algorithm is introduced.
- 93 (splitting match-up tables) was implemented on `review/matchup-hodge` (e427acdf); incorporated in this integration review.
- 96: base fixes the silent failure only. This review adds the optional `MathdotRegex` finite-state existence search; it does not replace RegEx, capture groups or reproduce all PCRE syntax. See [the regression and scope](checks/regex-linear/README.md).
- Smaller ideas: a reverb network, a more even `randi_range` (would break saved seeds), the CoACD library (code of others), and another random order for lightmap rays.

## Independent reviews incorporated in this integration branch

- **119, true edge colors for metals:** `review/metal-fresnel` (07ca62f) implements opt-in F82 across the three renderer paths. Native build and offline shader linking and standalone EGL helper readbacks passed; actual graphical engine/device parity and performance are still release gates.
- **113, sparse clue search:** `review/sparse-clue-search` (18bd4107) implements MathdotScentTracker with native and scripting regressions.
- **114–118, 120–129:** material-specific shader implementations exist in the research; no missing general renderer primitive established. Keep them as application-level examples pending stronger evidence.
- **94–112:** actual API coverage and remaining decisions are listed in [the regex review](checks/regex-linear/README.md), including correction of the brief 98 mapping.

## Comparison with Godot 4.9

Compared with commit `1d0a6fe97e`, which is both 4.9-dev1 and Godot's newest code at the time.

**Tested.** Official 4.9 was built with the tests of the fixes. Every fix whose test ran and fails on 4.8 still fails on 4.9, so none of them has been fixed there. Some calls to options that only exist here had to be taken out of those tests. An option's test also fails simply because official Godot doesn't have the option.

**Not tested in 4.9.** The tests for the visibility tree (34), draw sorting (35) and the data of accurate lightmaps (41) don't compile there. Changes that need a graphics card were not run either: 18, 31, 33, 37, 40, 42 and 45. For all of these, only Godot's changes to the same files were read, and none of them does the same job. 4.9 also has no new class that does what one of the 28 classes does.

**Only on paper.** Git can merge the two without conflicts, apart from `version.py`. The result was not built or tested.

Open pull requests at Godot that overlap:

| Pull request | Overlaps with | State | Advice |
| --- | --- | --- | --- |
| [99570](https://github.com/godotengine/godot/pull/99570) | 12, weight and balance of 2D shapes | Approved twice, planned for 4.9 | Take Godot's once it is merged, and drop ours. It is always on, while ours is an option. The two were compared by reading only |
| [124368](https://github.com/godotengine/godot/pull/124368) | 1, position keys | Planned for 4.9 | The same code. Drop ours once it is merged |
| [126541](https://github.com/godotengine/godot/pull/126541) | 3, small angles | Open | If merged, keep only our `angle_to()` and `get_axis_angle()` |
| [125081](https://github.com/godotengine/godot/pull/125081) | 5, segments against triangles | Open | If merged, keep only our part for rays |
| [101392](https://github.com/godotengine/godot/pull/101392) | 46, name patterns | Open, quiet since February | Either would do |
| [75965](https://github.com/godotengine/godot/pull/75965) | `MathdotText` | Open, quiet since February | If merged, `count_typos` is no longer needed, but `find_closest` is |
| [123647](https://github.com/godotengine/godot/pull/123647) | 37, twisted limbs | Open | Another method for the same problem. Compare them if it is merged |
| [99916](https://github.com/godotengine/godot/pull/99916) | 45, less work for flat areas | Draft | Decides by place on the screen, mainly for VR, and not by contrast. Keep ours |
| [126467](https://github.com/godotengine/godot/pull/126467) | 45 | Planned for 4.9 | Changes the same files, so expect conflicts |
| [118400](https://github.com/godotengine/godot/pull/118400) | 27, twist along curves | Open | A different goal, but it changes the same function |

Moving to a new version, with 4.9 as the example:

```
git fetch --depth 1 origin tag 4.9-stable
git switch -c mathdot-4.9 mathdot-4.8
git rebase --onto 4.9-stable 4.8-stable
```

Skip the commits that Godot has made unnecessary, then build and run every test.

## Tried with a real game

A private game with 2,955 tests of its own ran on Linux without a graphics card. The same 9 tests fail in official 4.8 and in Mathdot, with 15 of the optional project settings off and on. One more fails by chance in all of them.

On the game's 5,699 animations, the worst rotation error from optimizing falls from 72° to 0.57°, with about half as many keys. Most clips have slightly larger errors than before, but within that limit.

## Speeds on a quiet computer

Medians of five runs on one Windows computer. The drawing test had everything in view, and the pictures were identical.

| Surfaces | Sorting | Finding what is in view | Processor time for drawing a frame |
| --- | --- | --- | --- |
| 2,000 | 0.081 → 0.013 ms | 0.050 → 0.047 ms | 0.39 → 0.32 ms |
| 5,000 | 0.209 → 0.030 ms | 0.058 → 0.058 ms | 0.63 → 0.45 ms |
| 20,000 | 0.97 → 0.14 ms | 0.129 → 0.116 ms | 2.37 → 1.45 ms |

- These are parts of a frame, not frames per second. Testing four planes at once (the middle column) gains little, and could be removed to keep the code small.
- Shading flat areas in less detail: 7.5 → 5.2 ms for a frame with very heavy materials. Simple materials were only timed on a busy computer (0.88 → 0.74 ms).
- `MathdotShapes.pack_rects` against `Geometry2D.make_atlas`, in 200 random tests with both sides rounded up to a power of 2: smaller in 122, larger in none.
- `MathdotLootTable` against `rand_weighted`: the same for 5 items, 15 times faster for 1,000.

## Known limits

- An AI wrote the code, and no human expert has reviewed it.
- Only the editor has been built and tested, on Windows and Linux. On Linux, nothing that is drawn or heard was tested, and no options that are set on a node. There are no export templates or downloads.
- Drawing was only tested with one graphics card. Order-independent transparency and adaptive shading only work in Forward+.
- Clear voices at another pitch were tested with made-up voices, not with recordings.
- Each entry in `SOURCES.md` lists its own limits.

## Integration review

Combined the review heads for matchup-hodge, linear-regex, sparse-clue-search, metal-fresnel, groom-directions and workload-benchmarks. Only README, HANDOVER, SOURCES and module class registration overlapped; all other source and tests are preserved byte-for-byte. The combined source tree at commit `997639b7` built on Linux x86_64 in 17m20s:
```
python3 -m SCons platform=linuxbsd target=editor tests=yes optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=yes opengl3=yes -j4
bin/godot.linuxbsd.editor.x86_64 --headless --test --test-case-exclude='*UDSServer*'
```
All 1,618 selected test cases and 1,627,472 assertions passed, zero failures (six Unix-domain socket cases unavailable on this host, three default skips). All five public scripting entry-point checks passed (matchups, regex, scent tracker, material API and grooming); standalone EGL helper checked 10,240 floating-point pixels with maximum absolute reference discrepancy below 3e-7. Vulkan and OpenGL3 code compiled; the headless engine used a dummy renderer, not a graphical device. The F82 native graphical fixture and device/performance parity remain release gates. No hardware or graphical quality claim.

Briefs 130 and 131 were exercised on a private game workload, not synthetic-only proposals, and remain deferred rather than integrated. Brief 130's actual serial main-thread phase trace predicted its held-out idle period within 0.09%, but the separate controlled +1ms trial failed to isolate the injected delay (35.17% period prediction error); scene/host variation, no real device and no GPU dependency trace make a scheduling change unjustified. Brief 131's 64-sample CPU path-traced indirect-light experiment on captured runtime static geometry achieved 32.85% held-out relative RGB RMSE with rank-8 SVD and shrinkage versus 34.61% for SH9. This is an approximate material, single-region offline bake; error remains substantial and the engine lightmapper did not participate. Neither result supports a renderer or scheduler feature yet. Raw private workload evidence is intentionally not in this public repository.

Godot 4.9-dev1 at `1d0a6fe9` was compared with 4.8-stable. No equivalent Mathdot classes, finite-state regex fix, or F82 material option were found. Upstream visibility/culling and D3D12 format fixes are useful candidates for a future measured port, but 66 changed paths overlap this integrated fork and no application-specific benefit has been demonstrated. Stay on 4.8 until measured benefit justifies a separate port and new native/graphical tests.
