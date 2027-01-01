# The January release, timed on the PC

Engine: `e393d267b6`, branch `review/claude-release-2027-01`. It starts from `208e1b4508` and adds skin `a5eeacf10a`, soft flesh `2fd3f121`, the eight modules `c0308f78c3`, Anti-Lag 2 and the `own_lamp` lines of `571af2e2`. Radeon RX 9060 XT, 1920x1080. The soft flesh times are from the build just before it, `a80ff048ac`, which differs only in those `own_lamp` lines.

## All together

[results.md](results.md): 11 rows per driver, no trouble. Another program ran on the PC at times, so differences under about 0.5 ms mean little, and the first row reads too high. In short:

- Smoke at half size: 18.4 to 7.1 ms with Direct3D 12, 17.0 to 6.4 with Vulkan.
- New and older features together: +3.3 and +3.2 ms.
- Moving sheet: no trails or crawling seen in the twelve pictures with Direct3D 12. The Vulkan sheet wasn't looked at.
- `relief-light` (question 4) wasn't run.

## Soft flesh, Direct3D 12, middle of three rounds

| Case | Graphics card ms | marked as flesh |
| --- | --- | --- |
| stiff, 1 / 3 / 6 people | 0.65 / 0.67 / 0.75 | 0 |
| shake, 1 / 3 / 6 people | 0.73 / 0.98 / 1.45 | 0.08 / 0.25 / 0.50 |
| curl, 1 / 3 people | 0.72 / 0.96 | 0.08 / 0.25 |
| curl with `muscles=1`, 1 / 3 people | 1.55 / 2.37 | 0.08 / 0.25 |
| press, fine 0.0084 | 2.33 | 0.56 |
| sit, fine 0.0084 | 2.13 | 0.54 |
| rest on the table, fine 0.0084 | 2.57 | 1.00 |

Muscles add 0.83 ms for one person and 1.41 for three, and none of it is inside the flesh marker. It is worth finding out what runs there.

With `film=` and `muscles=1` but no fine cells, `main.gd` reports "Invalid access to key 'touch_cells_awake'".

## Explosion with lamp shadows

Before the `own_lamp` lines an explosion left the room dark. With them it lights the room and people throw shadows, on both drivers.
