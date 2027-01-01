# Notice

## Where this comes from

Mathdot is a modified copy of Godot Engine 4.8-stable, commit `6b1d9928d`. The changes were made in December 2026. To see all of them:

    git diff 4.8-stable..mathdot-4.8

## License

- Godot Engine is Copyright (c) 2014-present Godot Engine contributors and Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur, under the MIT license in [LICENSE.txt](../LICENSE.txt).
- The changes in Mathdot are offered under that same license. They were written by an AI, and how copyright applies to such code is unsettled. No claim is made here beyond those terms.
- [COPYRIGHT.txt](../COPYRIGHT.txt) lists the third-party code and assets in Godot with their licenses. Mathdot adds no third-party library. The formulas in `modules/mathdot/mathdot_exact.cpp` are from fdlibm by Sun Microsystems, and its notice is listed there too.

If you share a build or a game made with one, include the text of `LICENSE.txt`. Godot's documentation on [complying with licenses](https://docs.godotengine.org/en/4.8/about/complying_with_licenses.html) explains the third-party notices.

## Code by others

These changes come from open pull requests to Godot, under Godot's MIT license:

| Change | Author | Pull request |
| --- | --- | --- |
| Position keys | Silc Lizard (Tokage) Renew | [124368](https://github.com/godotengine/godot/pull/124368) |
| Test for parallel lines in the triangle intersection | Stina Åström | [125081](https://github.com/godotengine/godot/pull/125081) |
| Accurate `get_axis()` and `get_angle()` | zhfr7 | [126541](https://github.com/godotengine/godot/pull/126541) |

Those authors are not involved in Mathdot.

The test figure in `mathdot/checks/soft-flesh` is made from the MakeHuman project's base mesh, targets and skeleton, which are under CC0.

The add-on `mathdot/addons/mathdot_upscaler` works with two files from AMD's FSR SDK. They are not in this repository. Where they are passed on, AMD's license goes with them (`AMD_FSR_LICENSE.md` in that folder).

## Godot name and logo

GODOT and GODOT ENGINE are trademarks of the Godot Foundation. They are used here only to say what Mathdot is based on. The Foundation's [trademark policy](https://godot.foundation/policies-and-procedures/trademark-policy) doesn't allow another engine to use the logo as its own, so the editor shows the name Mathdot and a logo of its own. `mathdot/logo/make_logo.gd` draws it, and it is offered under the same MIT license as the rest. The word next to it is set in Inter Bold, which comes with Godot.

Godot's logo by Andrea Calabró, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), is still in the source for the systems that Mathdot isn't built for: macOS, Linux, Android, iOS and the web, and in `misc/logo`. Replace it before you offer builds for those.

Some names stay as they are on purpose. The program file is still called `godot`, and projects, saved games and export templates stay in the same folders, so that existing projects keep working. The details of the Windows program file still name Godot Engine as the maker, because most of it is their work.
