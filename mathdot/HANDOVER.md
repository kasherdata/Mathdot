# Handover

For whoever continues Mathdot, person or AI, and has seen none of the work so far. State on 26 December 2026.

Mathdot is official Godot 4.8 with 47 numbered changes and 28 extra classes on the base (the clue-search review branch adds one optional class). The work is on branch `mathdot-4.8`, on top of the tag `4.8-stable`. The [README](../README.md) says what each change does, and [SOURCES.md](SOURCES.md) gives the math, the measurements and the limits of each.

The ideas came from a list of numbered math briefs, which is not in this repository. The person who runs the project has it. "Brief 73" below means number 73 in that list. The entries in `SOURCES.md` have their own numbers.

## Build and test

On Windows, with Python, SCons and Visual Studio:

```powershell
mathdot\build.ps1 -Jobs 5
mathdot\test.ps1 -Filter '*Fork]*'
mathdot\test.ps1 -Filter '*Mathdot*'
mathdot\test.ps1
```

The last line runs everything, in parallel parts. On 26 December, all 1,606 tests passed: 1,447 of Godot's own, 87 for the fixes and 72 for the tools. Only documentation has changed since. A first build takes 20 to 30 minutes.

On Linux (tried on Ubuntu with GCC, about 29 minutes on 4 cores):

```
python3 -m venv venv && venv/bin/pip install scons zstandard
venv/bin/scons platform=linuxbsd target=editor tests=yes linker=lld -j4
bin/godot.linuxbsd.editor.x86_64 --headless --test
```

There, 1,611 of 1,612 tests passed at commit `7980b09d`. The other one, `[IP] resolve_hostname`, needs IPv6, which that computer didn't have. Keep the program in `bin`, or the tests can't find their data.

The brief 113 review branch ran with default modules, editor and tests enabled, but no display or graphics drivers:

```
scons platform=linuxbsd target=editor tests=yes optimize=none debug_symbols=no accesskit=no x11=no wayland=no vulkan=no opengl3=no -j6
bin/godot.linuxbsd.editor.x86_64 --headless --test --test-case='*Mathdot*'
bin/godot.linuxbsd.editor.x86_64 --headless --test --test-case-exclude='*UDSServer*'
bin/godot.linuxbsd.editor.x86_64 --headless --path mathdot/checks/scent-tracker --script check.gd
```

26 December: clean build in 14 minutes 47 seconds, all three new cases (73 assertions) and all 75 tool cases (870,857 assertions) passed. Native GDScript check passed; official Godot 4.8 correctly failed because the class does not exist there. The broad filtered run passed 1,609 cases / 1,563,773 assertions. Six UDS cases were excluded because this execution environment rejects AF_UNIX socket creation with EPERM, directly verified outside Godot; three upstream cases have existing skip decorators. This is the same environment limitation identified in the earlier matchup review run. Check the actual doctest summaries; if a custom XDG cache root is chosen, create it before running the test commands to avoid an empty successful exit. No graphics drivers were enabled, and no Windows or hardware rendering verification is claimed.


- Run tests from the repository's root, or tests with scenes crash. `test.ps1` does this.
- Two runs at the same time empty each other's folder and can end with "success" without testing anything. `test.ps1` prevents this between its own parts.
- Without a graphics card, Godot has no real skeletons, meshes or shaders. Those are checked by the small projects in `mathdot/checks/`.
- Jolt tests share one physics world in each test case (`tests/servers/fork_jolt_world.h`), and need its short pauses.

## Where things are

| Place | What is there |
| --- | --- |
| Godot's own files | The fixes and options, one commit each. `git log 4.8-stable..` lists them |
| `tests/**/test_fork_*.cpp` | A test for each fix that can be tested without a graphics card |
| `modules/mathdot/` | The 28 classes, with their help pages in `doc_classes/` and tests in `tests/` |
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

- **Movement:** 8 and 98 `MathdotSpin`, 25 `MathdotSpring`, 43 `MathdotMove`, 44, 45, 51 and 101 `MathdotMotion`, 46 `MathdotTracker`, 61 `MathdotGait`, 66 `MathdotSway`
- **Chance:** 34, 37, 40, 41, 54, 67, 80, 95, 104, 105 and 111 `MathdotRandom`, 81 `MathdotSequence`, 82 `MathdotTiles`, 92 `MathdotSchedule`
- **Networks and crowds:** 4, 28, 31, 47, 53, 55, 56, 79, 86, 87, 102 and 103 `MathdotGraphs`, 83 `MathdotCrowdFlow`
- **Land and shapes:** 50, 57, 70 and 71 `MathdotTerrain`, 60 `MathdotWind`, 97 `MathdotWater`, 32, 36, 38, 39, 64 and 84 `MathdotShapes`, 33 `MathdotSurface`, 29 `MathdotTexture`
- **Data:** 11 and 72 `MathdotExact`, 30 `MathdotStateCoder`, 42 `MathdotRepair`, 94 `MathdotStateDiff`, 109 `MathdotText`, 58, 68, 69, 100 and 106 `MathdotStatistics`, 59 `MathdotSkill`, 65 `MathdotSound`

This list was put together from the titles of the briefs and the documentation, not from a record kept during the work. Check the entry before you rely on a number.

## Left out, and why

- 35 needs its own physics.
- 48, 49, 88, 89 and 99 are methods for developers, not features. 107 is a rule for a game.
- 52 was wrong about Godot.
- 110 and 112 gain too little.
- 93 (splitting match-up tables) has not been built.
- 96: only the silent failure was fixed. A search that never has to go back would be a new search engine.
- Smaller ideas: a reverb network, a more even `randi_range` (would break saved seeds), the CoACD library (code of others), and another random order for lightmap rays.

## Not started

- **119, true edge colors for metals.** This is the one that fits the engine. Official Godot fades the edge of every metal to white. One extra stored color for each material would fix iron, chrome and titanium. It should be an option. The direct light, the reflections and the three renderers all have their own copy of that formula. No open pull request for it was found at Godot. No code exists yet.
- **113, sparse clue search:** implemented in a review branch as the new class `MathdotScentTracker`; the standalone math and toy-level tests, actual script API, all three new engine cases and all 75 Mathdot tool cases passed in a CPU-only Linux editor. Windows/graphics parity has not been rerun.
- **114 (cracks), 115 (rock roughness and wear), 116 (sand ripples), 117 (damp rock), 118 (filtering procedural relief):** the research already has ordinary shaders. These are material-local algorithms; 118 needs the material's footprint/slopes and is not an automatic renderer fix. Leave them as shader examples until a common engine primitive needs them.
- **120 (thin film), 121 (convex gems), 122 (skin), 123 (creases), 124 (wood), 125 (weave):** all have ordinary shader implementations in the research. Thin-film lookup, convex surface ray tracing, skin-specific optics, and pore/weave/wood geometry need the artist's material parameters; adding engine copies is not justified. Some require real GPU performance and independent physical verification.
- **126 (rust), 127 (ice), 128 (wax), 129 (pearl):** the research contains shader examples for each. Each is driven by material-specific inputs or a fitted lookup rather than a missing general renderer primitive. Keep application-level implementations until stronger evidence supports a shared engine change.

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
