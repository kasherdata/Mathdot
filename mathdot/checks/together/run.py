#!/usr/bin/env python3
"""Measures all of Mathdot's new picture features in one go. Needs only Python 3.8 and the built engine.

    python run.py --engine ..\\..\\..\\bin\\godot.windows.editor.x86_64.console.exe

Writes results.md, results.json and pictures to --out. Rows that are done are skipped when it runs again.
Without --set, it measures the palace: what came in on 31 December and 1 January. --set changed has what was repaired or made
cheaper on 30 December, --set short has the main view with
all features, --set more single features from nearer, --set light3 the bounced light, --set old what was measured
first, --set all everything.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKS = HERE.parent
TRACED = "mathdot/traced_reflections/enabled=true"
HALF = "environment/screen_space_reflection/half_size="
HAZE = "mathdot/atmosphere/haze_and_cloud_shadows=true"
LOOK = "mathdot/final_picture/look="
LIGHT = ["global_illumination/sdfgi/mathdot_correct_directions=true", "global_illumination/sdfgi/mathdot_correct_sky_energy=true"]
RAYS = "global_illumination/gi/mathdot_detailed_bounce="  # 1: one ray per four pixels, 2: one per pixel, 3: four per pixel


LAMPS = "mathdot/lamp_shadows/enabled=true"
SKIN = "mathdot/skin/real_size=true"
# What an ordinary game has on at 1080p: one ray for four pixels, both for reflections and bounced light.
BLUR = "mathdot/motion_blur/enabled=true"
SQUARE = [TRACED, HAZE, LAMPS, RAYS + "1", BLUR] + LIGHT
SQUARE_ON = "sky=atmo water=new fire=new relief=1 leaves=1 look=1 cloth=1 ssao=0"


# The palace: one switch of 31 December after the other, then all of them, then with the older ones too.
GLASS = ["mathdot/projectors_in_volumetric_fog=true", "mathdot/correct_area_light_pictures=true"]
MIRRORS = "mathdot/correct_lamp_size_reflections=true"
ANGLES = "mathdot/correct_area_light_angles=true"
SMOKE = "mathdot/half_size_effects/mode=2"
NEW = GLASS + [MIRRORS, ANGLES, SMOKE]
OLDER = [TRACED, LAMPS, SKIN, LOOK + "1", RAYS + "1"] + LIGHT
# What came in on 1 January: fog and smoke that take and give light, sorting for each pixel, and spells that light the room.
BEAMS = ["mathdot/smoke_light/enabled=true", "mathdot/lamp_shadows/enabled=true"]
SORTED = "mathdot/sorted_layers/enabled=true"
SPELL = "mathdot/spell_bounce/enabled=true"
NEWEST = BEAMS[:1] + [SORTED, SPELL]


def palace_rows():
    """Stained glass, living clothes, lamps and a light panel in a polished floor, incense, a wet floor, glass and a spell, in one hall."""
    on = "glass=1 living=1"
    full = on + " wet=1 see=1 spell=1"
    bounce = [RAYS + "1"] + LIGHT
    return [
        ("palace-1-all-off", "palace", "", [], None),
        ("palace-2-stained-glass", "palace", "glass=1", GLASS, None),
        ("palace-3-plant-clothing", "palace", "living=1", [], None),
        ("palace-4-lamps-in-the-floor", "palace", "", [MIRRORS], None),
        ("palace-5-area-light-angles", "palace", "", [ANGLES], None),
        ("palace-6-much-smoke", "palace", "smoke=9", [], None),
        ("palace-7-much-smoke-half-size", "palace", "smoke=9", [SMOKE], None),
        ("palace-8-new-ones-together", "palace", on, NEW, None),
        ("palace-9-with-the-older-ones", "palace", on, NEW + OLDER, None),
        ("palace-10-wet-floor-gold-dust", "palace", "wet=1", [], None),
        ("palace-11-spell", "palace", "spell=1", bounce, None),
        ("palace-12-spell-bounce", "palace", "spell=1", bounce + [SPELL], None),
        ("palace-13-spell-lamp-shadows", "palace", "spell=1", BEAMS[1:], None),
        ("palace-14-spell-beams-in-fog-and-smoke", "palace", "spell=1", BEAMS, None),
        ("palace-15-glass-and-much-smoke", "palace", "see=1 smoke=9", [], None),
        ("palace-16-glass-and-much-smoke-sorted", "palace", "see=1 smoke=9", [SORTED], None),
        ("palace-17-everything-there-switches-off", "palace", full, [], None),
        ("palace-18-everything-on", "palace", full, NEW + OLDER + NEWEST, None),
        ("palace-above-1-all-off", "palace", "cam=game", [], None),
        ("palace-above-2-all-of-december", "palace", "cam=game " + on, NEW + OLDER, None),
        ("palace-above-3-everything-on", "palace", "cam=game " + full, NEW + OLDER + NEWEST, None),
    ]


def changed_rows():
    """What was repaired or made cheaper after 30 December. The other rows of the main view are left out."""
    names = ("above-1-all-off", "above-2-reflections", "above-3-bounced-light", "above-4-lamp-shadows", "above-11-cloth", "above-12-all-on",
             "running-1-all-off", "running-3-all-on", "running-4-all-on-clean-edges", "above-13-all-off-1440p", "above-14-all-on-1440p",
             "cloth-1-six-figures-bones", "cloth-2-six-figures-cloth")
    lamps = [
        ("lamps-20-1-no-shadows", "lamp-shadows", "mode=none all=1", [], None),
        ("lamps-20-2-new", "lamp-shadows", "mode=new all=1", [LAMPS], None),
        ("lamps-20-5-new-only-full-maps", "lamp-shadows", "mode=new all=1", [LAMPS, "mathdot/lamp_shadows/full_maps=32"], None),
        ("lamps-20-4-shadow-maps", "lamp-shadows", "mode=maps all=1", [], None),
    ]
    # A face in the shade, a hall, and the same hall turned by 45 degrees. All three are compared with a path tracer's pictures.
    light = [row for row in light3_rows() if row[0].startswith("light3-face") or row[0].startswith("light3-hall")]
    main_view = [row for row in short_rows() if row[0] in names]
    return main_view[:-2] + lamps + main_view[-2:] + light


def short_rows():
    """What is needed now. First the view of an action RPG, one feature at a time and then together."""
    game, run_ = "cam=game ", "cam=game walk=1 "
    return [
        ("above-1-all-off", "square", game, [], None),
        ("above-2-reflections", "square", game, [TRACED], None),
        ("above-3-bounced-light", "square", game + "ssao=0", LIGHT + [RAYS + "1"], None),
        ("above-4-lamp-shadows", "square", game, [LAMPS], None),
        ("above-5-stone", "square", game + "relief=1", [], None),
        ("above-6-leaves", "square", game + "leaves=1", [], None),
        ("above-7-film-look", "square", game + "look=1", [], None),
        ("above-8-fire", "square", game + "fire=new", [], None),
        ("above-9-sky-and-haze", "square", game + "sky=atmo", [HAZE], None),
        ("above-10-water", "square", game + "water=new", [], None),
        ("above-11-cloth", "square", game + "cloth=1", [], None),
        ("above-12-all-on", "square", game + SQUARE_ON, SQUARE, None),
        ("running-1-all-off", "square", run_, [], None),
        ("running-2-motion-blur", "square", run_, [BLUR], None),
        ("running-3-all-on", "square", run_ + SQUARE_ON, SQUARE, None),
        ("running-4-all-on-clean-edges", "square", run_ + SQUARE_ON, SQUARE + ["mathdot/clean_edges/enabled=true"], None),
        ("above-13-all-off-1440p", "square", game, [], (2560, 1440)),
        ("above-14-all-on-1440p", "square", game + SQUARE_ON, SQUARE, (2560, 1440)),
        ("lamps-20-1-no-shadows", "lamp-shadows", "mode=none all=1", [], None),
        ("lamps-20-2-new", "lamp-shadows", "mode=new all=1", [LAMPS], None),
        ("lamps-20-3-new-without-small-maps", "lamp-shadows", "mode=new all=1", [LAMPS, "mathdot/lamp_shadows/small_maps_per_frame=0"], None),
        ("lamps-20-4-shadow-maps", "lamp-shadows", "mode=maps all=1", [], None),
        ("stone-above-1-bumps", "relief", "mode=flat", [], None),
        ("stone-above-2-new", "relief", "mode=relief", [], None),
        ("fire-1-none", "fire", "fx=none", [], None),
        ("fire-2-eight-small-fires", "fire", "fx=brazier many=8", [], None),
        ("fire-3-explosions", "fire", "fx=explosion time=loop", [], None),
        ("cloth-1-six-figures-bones", "cloth", "mode=bones people=6 cam=game move=turn", [], None),
        ("cloth-2-six-figures-cloth", "cloth", "mode=cloth people=6 cam=game move=turn", [], None),
        ("square-1-all-off", "square", "", [], None),
        ("square-2-all-on", "square", SQUARE_ON, SQUARE, None),
        ("square-3-all-on-best", "square", SQUARE_ON, SQUARE + [RAYS + "2", HALF + "false"], None),
        ("skin-talking-1-godot", "skin", "mode=godot cam=talk", [], None),
        ("skin-talking-2-new", "skin", "mode=new cam=talk", [SKIN], None),
        ("hair-talking-1-godot", "hair", "mode=godot cam=talk", [], None),
        ("hair-talking-2-new", "hair", "mode=new cam=talk", [], None),
        ("eyes-talking-1-painted", "eyes", "mode=painted cam=talk", [], None),
        ("eyes-talking-2-new", "eyes", "mode=new cam=talk", [], None),
    ]


def more_rows():
    """Single features from nearer, for when a row above is dearer than it should be."""
    return [
        ("lamps-11-1-no-shadows", "lamp-shadows", "mode=none", [], None),
        ("lamps-11-2-new", "lamp-shadows", "mode=new", [LAMPS], None),
        ("lamps-11-3-shadow-maps", "lamp-shadows", "mode=maps", [], None),
        ("stone-near-1-bumps", "relief", "mode=flat cam=near uv=1", [], None),
        ("stone-near-2-new", "relief", "mode=relief cam=near uv=1", [], None),
        ("stone-near-3-godot-parallax", "relief", "mode=parallax cam=near uv=1", [], None),
        ("leaves-above-1-plain", "leaves", "mode=plain", [], None),
        ("leaves-above-2-new", "leaves", "mode=new", [], None),
        ("leaves-near-1-plain", "leaves", "mode=plain cam=near", [], None),
        ("leaves-near-2-new", "leaves", "mode=new cam=near", [], None),
        ("skin-near-1-godot", "skin", "mode=godot", [], None),
        ("skin-near-2-new", "skin", "mode=new", [SKIN], None),
        ("hair-near-1-godot", "hair", "mode=godot", [], None),
        ("hair-near-2-new", "hair", "mode=new", [], None),
        ("eyes-near-1-painted", "eyes", "mode=painted", [], None),
        ("eyes-near-2-new", "eyes", "mode=new", [], None),
        ("effects-1-none", "fire", "fx=none", [], None),
        ("effects-2-one-small-fire", "fire", "fx=brazier", [], None),
        ("effects-3-the-same-as-flat-cards", "fire", "fx=brazier look=cards", [], None),
        ("effects-4-explosions-stopped-by-walls", "fire", "fx=explosion time=loop block=wall set=collision_mask:1", [], None),
        ("effects-5-fire-whirl", "fire", "fx=pillar", [], None),
        ("effects-6-campfire-with-shimmer", "fire", "fx=campfire set=heat_haze:1", [], None),
        ("effects-7-smoke-in-the-sun", "fire", "fx=smoke day=1", [], None),
    ]


def light3_rows():
    """Third version of the bounced light, 2026-12-30: is it as bright on both drivers now, and cheaper than Godot's best settings?"""
    best = settings_cfg("best")
    quarter = best + LIGHT + [RAYS + "1"]
    night = "cam=hall lamps=1 nosun=1 nosky=1 expo=6 walk=0"
    return [
        ("light3-face-1-godot-best", "light", "cam=face walk=0 expo=3 preset=best occ=1", best, None),
        ("light3-face-2-new", "light", "cam=face walk=0 expo=3 preset=best+noss occ=1", quarter, None),
        ("light3-hall-1-godot-best", "light", "cam=hall preset=best occ=1", best, None),
        ("light3-hall-2-new", "light", "cam=hall preset=best+noss occ=1", quarter, None),
        ("light3-hall-turned-1-godot-best", "light", "cam=hall turn=45 preset=best occ=1", best, None),
        ("light3-hall-turned-2-new", "light", "cam=hall turn=45 preset=best+noss occ=1", quarter, None),
        ("light3-night-1-godot-best", "light", night + " preset=best occ=1 bounce=0.5", best, None),
        ("light3-night-2-new", "light", night + " preset=best+noss occ=1", quarter, None),
        ("light3-above-1-godot-best", "light", "cam=top walk=0 preset=best occ=1", best, None),
        ("light3-above-2-new", "light", "cam=top walk=0 preset=best+noss occ=1", quarter, None),
    ]


def chosen_rows(options):
    sets = {"palace": palace_rows(), "changed": changed_rows(), "short": short_rows(), "more": more_rows(), "old": rows(), "light3": light3_rows()}
    return list({row[0]: row for row in sum(sets.values(), [])}.values()) if options.set == "all" else sets[options.set]


def chosen_clips(options):
    short = [("moving-running-all-on", "square", "cam=game walk=1 " + SQUARE_ON, SQUARE, None)]
    more = [("moving-square-all-on", "square", SQUARE_ON, SQUARE, None)]
    palace = [("moving-palace-everything-on", "palace", "glass=1 living=1 wet=1 see=1 spell=fly", NEW + OLDER + NEWEST, None)]
    return {"palace": palace, "changed": short, "short": short, "more": more, "old": clips(), "light3": [c for c in clips() if "light2-walk" in c[0]], "all": palace + short + more + clips()}[options.set]


def reflections_cfg(name):
    return (CHECKS / "traced-reflections" / "settings" / (name + ".cfg")).read_text().split()


# The hall of the look test, 480x270, with the software driver (--cloud), and with the path tracer (with furniture).
HALL = ["| cloud, plain Godot | 145 | 145 | 83 | 145 | 96 |", "| cloud, Godot's best | 57 | 65 | 36 | 72 | 22 |", "| cloud, new light, first version | 49 | 31 | 28 | 60 | 8 |", "| path tracer with furniture | 53 | 37 | 31 | 60 | 14 |", "| path tracer without, as in these rows | 57 | 41 | 32 | 61 | 15 |"]


def settings_cfg(name):
    return (CHECKS / "look-test" / "settings" / (name + ".cfg")).read_text().split()


def rows():
    """name, place, arguments for the scene, extra project settings, size or None"""
    r = []
    # One place, one feature at a time, then all. The first row is the one to subtract.
    r += [
        ("together-1-all-off", "together", "", [], None),
        ("together-2-reflections", "together", "", [TRACED], None),
        ("together-3-sky", "together", "sky=atmo", [HAZE], None),
        ("together-4-film-look", "together", "", [LOOK + "1"], None),
        ("together-5-water", "together", "water=new", [], None),
        ("together-6-all-on", "together", "sky=atmo water=new", [TRACED, HAZE, LOOK + "1"], None),
        ("together-7-all-on-full-rays", "together", "sky=atmo water=new", [TRACED, HAZE, LOOK + "1", HALF + "false"], None),
    ]
    plain, traced = reflections_cfg("godot"), reflections_cfg("traced")
    r += [
        ("reflections-palace-1-none", "reflections", "cam=palace_eye ssr=0 occlusion=1", plain, None),
        ("reflections-palace-2-godot", "reflections", "cam=palace_eye occlusion=1", plain, None),
        ("reflections-palace-3-traced", "reflections", "cam=palace_eye occlusion=1", traced, None),
        ("reflections-palace-4-traced-quarter-rays", "reflections", "cam=palace_eye occlusion=1", traced + [HALF + "true"], None),
        ("reflections-palace-5-traced-rough-0.5", "reflections", "cam=palace_eye occlusion=1", traced + ["mathdot/traced_reflections/max_roughness=0.5"], None),
        ("reflections-palace-6-traced-rough-0.3", "reflections", "cam=palace_eye occlusion=1", traced + ["mathdot/traced_reflections/max_roughness=0.3"], None),
        ("reflections-street-1-godot", "reflections", "cam=street_eye occlusion=1", plain, None),
        ("reflections-street-2-traced", "reflections", "cam=street_eye occlusion=1", traced, None),
    ]
    small = "cloud_size=0.05 cloud_height=110 cloud_thickness=130 cloud_density=12 cloud_shadow_distance=250"
    r += [
        ("sky-vista-1-godot", "sky", "cam=vista sky=godot sun=8 turn=150", [], None),
        ("sky-vista-2-new-no-haze", "sky", "cam=vista sky=atmo sun=8 turn=150", [], None),
        ("sky-vista-3-new", "sky", "cam=vista sky=atmo sun=8 turn=150", [HAZE], None),
        ("sky-vista-4-new-no-clouds", "sky", "cam=vista sky=atmo sun=8 turn=150 cloud_coverage=0", [HAZE], None),
        ("sky-vista-5-new-32-steps", "sky", "cam=vista sky=atmo sun=8 turn=150 cloud_steps=32", [HAZE], None),
        ("sky-vista-6-new-96-steps", "sky", "cam=vista sky=atmo sun=8 turn=150 cloud_steps=96", [HAZE], None),
        ("sky-game-1-godot", "sky", "cam=game sky=godot", [], None),
        ("sky-game-2-new", "sky", "cam=game sky=atmo " + small, [HAZE], None),
    ]
    r += [
        ("look-hall-1-godot", "look", "scene=hall look=agx", [], None),
        ("look-hall-2-godot-auto-exposure", "look", "scene=hall look=agx_auto", [], None),
        ("look-hall-3-film", "look", "scene=hall look=lit fp.look=1", [], None),
        ("look-night-1-godot-auto-exposure", "look", "scene=night look=agx_auto", [], None),
        ("look-night-2-film", "look", "scene=night look=lit fp.look=1", [], None),
        ("look-toon-1-godot", "look", "scene=toon look=agx", [], None),
        ("look-toon-2-painted", "look", "scene=toon look=lit fp.look=2", [], None),
    ]
    r += [
        ("water-sea-1-none", "water", "scene=harbor camera=sea water=none", [], None),
        ("water-sea-2-plain", "water", "scene=harbor camera=sea water=plain", [], None),
        ("water-sea-3-new", "water", "scene=harbor camera=sea water=new", [], None),
        ("water-sea-4-new-no-reflections", "water", "scene=harbor camera=sea water=new set=reflections:0.0", [], None),
        ("water-sea-5-plain-1440p", "water", "scene=harbor camera=sea water=plain", [], (2560, 1440)),
        ("water-sea-6-new-1440p", "water", "scene=harbor camera=sea water=new", [], (2560, 1440)),
        ("water-quay-1-plain", "water", "scene=harbor camera=quay water=plain", [], None),
        ("water-quay-2-new", "water", "scene=harbor camera=quay water=new", [], None),
        ("water-rapids-1-plain", "water", "scene=river camera=rapids water=plain", [], None),
        ("water-rapids-2-new", "water", "scene=river camera=rapids water=new", [], None),
        ("water-rapids-3-new-painted", "water", "scene=river camera=rapids water=new look=1", [], None),
    ]
    # Plain Godot light. Are walls that only get bounced light nearly black on a real card too?
    r += [
        ("walls-1-occlusion-off", "reflections", "cam=palace_eye occlusion=0", plain, None),
        ("walls-2-occlusion-on", "reflections", "cam=palace_eye occlusion=1", plain, None),
    ]
    # Detailed bounced light. The names all contain "light", so that --only light picks them.
    best = settings_cfg("best")
    new = best + LIGHT
    r += [
        ("light-hall-1-plain-godot", "light", "cam=hall preset=plain", [], None),
        ("light-hall-2-godot-best", "light", "cam=hall preset=best occ=1", best, None),
        ("light-hall-3-godot-best-no-ssao-ssil", "light", "cam=hall preset=best+noss occ=1", best, None),
        ("light-hall-4-new", "light", "cam=hall preset=best+noss occ=1", new + [RAYS + "2"], None),
        ("light-hall-5-new-quarter-rays", "light", "cam=hall preset=best+noss occ=1", new + [RAYS + "1"], None),
        ("light-hall-6-new-four-rays", "light", "cam=hall preset=best+noss occ=1", new + [RAYS + "3"], None),
        ("light-hall-7-godot-best-1440p", "light", "cam=hall preset=best occ=1", best, (2560, 1440)),
        ("light-hall-8-new-1440p", "light", "cam=hall preset=best+noss occ=1", new + [RAYS + "2"], (2560, 1440)),
        ("light-yard-1-plain-godot", "light", "cam=yard preset=plain", [], None),
        ("light-yard-2-godot-best", "light", "cam=yard preset=best occ=1", best, None),
        ("light-yard-3-new", "light", "cam=yard preset=best+noss occ=1", new + [RAYS + "2"], None),
        ("light-harbor-1-all-off", "together", "", [], None),
        ("light-harbor-2-new", "together", "ssao=0", LIGHT + [RAYS + "2"], None),
        ("light-harbor-3-other-four", "together", "sky=atmo water=new", [TRACED, HAZE, LOOK + "1"], None),
        ("light-harbor-4-all-five", "together", "sky=atmo water=new ssao=0", [TRACED, HAZE, LOOK + "1", RAYS + "2"] + LIGHT, None),
    ]
    # Second version of the bounced light, 2026-12-30. --only light2 picks these.
    quarter = new + [RAYS + "1"]
    night = "cam=hall lamps=1 nosun=1 nosky=1 expo=6 walk=0"
    r += [
        ("light2-hall-1-godot-best", "light", "cam=hall preset=best occ=1", best, None),
        ("light2-hall-2-new-quarter-rays", "light", "cam=hall preset=best+noss occ=1", quarter, None),
        ("light2-hall-3-new-full-rays", "light", "cam=hall preset=best+noss occ=1", new + [RAYS + "2"], None),
        ("light2-night-1-godot-best", "light", night + " preset=best occ=1 bounce=0.5", best, None),
        ("light2-night-2-new-quarter-rays", "light", night + " preset=best+noss occ=1", quarter, None),
        ("light2-face-1-godot-best", "light", "cam=face walk=0 expo=3 preset=best occ=1", best, None),
        ("light2-face-2-new-quarter-rays", "light", "cam=face walk=0 expo=3 preset=best+noss occ=1", quarter, None),
        ("light2-above-1-godot-best", "light", "cam=top walk=0 preset=best occ=1", best, None),
        ("light2-above-2-new-quarter-rays", "light", "cam=top walk=0 preset=best+noss occ=1", quarter, None),
        ("light2-harbor-1-all-off", "together", "", [], None),
        ("light2-harbor-2-all-five-quarter-rays", "together", "sky=atmo water=new ssao=0", [TRACED, HAZE, LOOK + "1", RAYS + "1"] + LIGHT, None),
    ]
    return r


def clips():
    traced = reflections_cfg("traced")
    return [
        ("moving-palace-traced", "reflections", "cam=palace_eye occlusion=1", traced, None),
        ("moving-street-traced", "reflections", "cam=street_eye occlusion=1", traced, None),
        ("moving-sky", "sky", "cam=vista sky=atmo sun=8 turn=150", [HAZE], None),
        ("moving-together-all-on", "together", "sky=atmo water=new", [TRACED, HAZE, LOOK + "1"], None),
        ("moving-light-hall", "light", "cam=metal preset=best+noss occ=1", settings_cfg("best") + LIGHT + [RAYS + "2"], None),
        ("moving-light-harbor-all-five", "together", "sky=atmo water=new ssao=0", [TRACED, HAZE, LOOK + "1", RAYS + "2"] + LIGHT, None),
        ("moving-light2-walk-day", "light", "cam=hall walk=1.5 stroll=1 preset=best+noss occ=1", settings_cfg("best") + LIGHT + [RAYS + "1"], None),
        ("moving-light2-walk-night", "light", "cam=hall lamps=1 nosun=1 nosky=1 expo=6 walk=1.5 stroll=1 preset=best+noss occ=1", settings_cfg("best") + LIGHT + [RAYS + "1"], None),
    ]


def copy_place(place, target):
    if place == "palace":
        shutil.copytree(HERE / "palace", target)
        for check, name in (("stained-glass", "glass"), ("half-size-effects", "smoke")):
            shutil.copy(CHECKS / check / "main.gd", target / (name + ".gd"))
        shutil.copy(CHECKS / "living-clothing" / "project" / "main.gd", target / "living.gd")
    elif place == "square":
        shutil.copytree(HERE / "square", target)
        for f in ("kit.gd", "plain.gd"):
            shutil.copy(CHECKS / "water" / f, target)
        shutil.copy(CHECKS / "fire" / "kit.gd", target / "fire_kit.gd")
        shutil.copy(CHECKS / "fire" / "cards.gd", target)
        shutil.copytree(CHECKS / "fire" / "cards", target / "cards")
        shutil.copy(CHECKS / "relief" / "project" / "main.gd", target / "relief.gd")
        shutil.copy(CHECKS / "leaves" / "project" / "main.gd", target / "leaves.gd")
        shutil.copy(CHECKS / "cloth" / "project" / "main.gd", target / "cloth.gd")
    elif place == "fire":
        shutil.copytree(CHECKS / "fire", target, ignore=shutil.ignore_patterns("pictures", ".godot", "work"))
    elif place in ("lamp-shadows", "relief", "leaves", "skin", "hair", "cloth", "eyes"):
        shutil.copytree(CHECKS / place / "project", target, ignore=shutil.ignore_patterns(".godot"))
    elif place == "reflections":
        shutil.copytree(CHECKS / "traced-reflections" / "project", target)
        shutil.copy(CHECKS / "look-test" / "project" / "world.gd", target)
        shutil.copy(CHECKS / "look-test" / "project" / "project.godot", target)
        shutil.copytree(HERE / "tex", target / "tex")
    elif place == "light":
        shutil.copytree(CHECKS / "look-test" / "project", target, ignore=shutil.ignore_patterns("tex", "assets", ".godot"))
        shutil.copytree(HERE / "tex", target / "tex")
    elif place == "sky":
        shutil.copytree(CHECKS / "sky-look" / "project", target)
    elif place == "look":
        shutil.copytree(CHECKS / "final-picture" / "project", target)
    elif place == "water":
        shutil.copytree(CHECKS / "water", target, ignore=shutil.ignore_patterns("pictures", ".godot"))
    else:
        shutil.copytree(HERE / "project", target)
        for f in ("harbor.gd", "kit.gd", "plain.gd"):
            shutil.copy(CHECKS / "water" / f, target)


def make_project(options, place, extra, target):
    ready = options.shared / place
    if not ready.exists():
        copy_place(place, ready)
        if (ready / "cards").exists(): # Pictures of flames, which the engine has to convert once.
            subprocess.run([str(options.engine), "--headless", "--path", str(ready), "--import"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    shutil.copytree(ready, target)
    shutil.copy(HERE / "measure.gd", target / "together_measure.gd")
    with open(target / "project.godot", "a", encoding="utf-8", newline="\n") as f:
        f.write('\n[autoload]\n\nTogetherMeasure="*res://together_measure.gd"\n')
        f.write("\n[display]\n\nwindow/size/borderless=true\nwindow/vsync/vsync_mode=0\n")
        f.write("\n[rendering]\n\n" + "\n".join(extra) + "\n")


def run(options, driver, row, clip):
    name, place, arguments, extra, size = row
    if options.cloud:
        arguments = arguments.replace("occ=1", "occ=0")
    folder = options.out / driver
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / (name + ".json")
    if report.exists() and not options.again:
        return json.loads(report.read_text(encoding="utf-8"))
    size = size if size and not options.size_given else options.size
    if clip:
        size = (1280, 720)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as temporary:
        project = Path(temporary) / "project"
        make_project(options, place, extra, project)
        measured = Path(temporary) / "report.json"
        orders = {"warm_frames": options.warm, "warm_seconds": options.seconds, "count": options.frames, "clip": clip,
                  "picture": (folder / name).as_posix(), "report": measured.as_posix()}
        # Without out= the water scene runs on, the others need a large number of frames.
        user = arguments.split() + ([] if place in ("water", "together", "square", "fire") else ["frames=10000000"])
        if place in ("square", "relief"):
            user.append("cache=" + options.shared.as_posix()) # The pictures of the stones, made once.
        command = [str(options.engine), "--path", str(project), "--rendering-driver", driver, "--audio-driver", "Dummy", "--gpu-profile",
                   "--disable-vsync", "--position", "0,0", "--resolution", "%dx%d" % size]
        if place == "cloth" or "walk=1" in arguments:
            command += ["--fixed-fps", "60"] # As much motion per frame as in a game, however fast it draws.
        command += ["--"] + user
        environment = dict(os.environ, TOGETHER=json.dumps(orders))
        # Only matters for the software driver on the cloud, which otherwise makes bounced light too dark.
        environment.setdefault("GALLIVM_PERF", "no_aos_sampling")
        # A log file and not a pipe: on Windows the console starter leaves the engine running when it is stopped.
        log_file = Path(temporary) / "log.txt"
        with open(log_file, "wb") as f:
            process = subprocess.Popen(command, env=environment, stdout=f, stderr=subprocess.STDOUT)
            try:
                code = process.wait(options.timeout)
            except subprocess.TimeoutExpired:
                code = "stopped after %d s" % options.timeout
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                process.kill()
                process.wait()
        log = log_file.read_text(encoding="utf-8", errors="replace")
        errors = [l.strip() for l in log.splitlines() if re.search(r"\b(SCRIPT ERROR|ERROR|Parse Error)\b", l)]
        result = json.loads(measured.read_text(encoding="utf-8")) if measured.exists() else {"failed": True}
    result.update(name=name, exit=code, errors=sorted(set(errors))[:5], error_count=len(errors))
    if result.get("size") and tuple(result["size"]) != tuple(size):
        result["errors"].insert(0, "Picture is %dx%d, wanted %dx%d" % (*result["size"], *size))
    if result.get("driver") and result["driver"] != driver:
        result["errors"].insert(0, "Ran on %s instead" % result["driver"])
    if result.get("failed") or errors:
        (folder / (name + ".log")).write_text(log, encoding="utf-8")
    report.write_text(json.dumps(result, indent="\t"), encoding="utf-8")
    return result


def write_report(options, results, moving, compare):
    lines = ["# Results", ""]
    first = next((x for d in results.values() for x in d.values() if x.get("adapter")), {})
    lines += ["%s, %dx%d unless a row says otherwise, %s. GPU time in milliseconds, middle value of %d frames." % (first.get("adapter", "?"), *options.size, time.strftime("%Y-%m-%d"), options.frames), ""]
    drivers = list(results)
    head = ["Row"]
    for d in drivers:
        head += [d + " GPU ms", "over first row", "slowest 5 %", "whole frame ms", "memory MB"]
    lines += ["| " + " | ".join(head + ["Trouble"]) + " |", "|" + " --- |" * (len(head) + 1)]
    for row in chosen_rows(options):
        name = row[0]
        if not any(name in results[d] for d in drivers):
            continue
        group = re.match(r"(.*?)-\d+-[a-z]", name).group(1)
        cells, trouble = [name], []
        for d in drivers:
            r = results[d].get(name, {})
            ms = r.get("gpu_ms", -1)
            base = next((v.get("gpu_ms", -1) for k, v in results[d].items() if k.startswith(group + "-1-")), -1)
            if name.endswith("1440p"):
                base = next((v.get("gpu_ms", -1) for k, v in results[d].items() if k.startswith(group + "-") and k.endswith("1440p")), -1)
            cells += ["%.2f" % ms if ms >= 0 else "none", "%+.2f" % (ms - base) if ms >= 0 and base >= 0 else "", "%.2f" % r.get("gpu_ms_worst_5_percent", -1), "%.2f" % r.get("frame_ms", -1), "%.0f" % r.get("video_memory_mb", -1)]
            if r.get("failed"):
                trouble.append(d + ": no result, exit " + str(r.get("exit")))
            trouble += [d + ": " + e[:110] for e in r.get("errors", [])[:1]]
        lines.append("| " + " | ".join(cells + ["; ".join(trouble).replace("|", "/")]) + " |")
    lines += ["", "## Single passes", "", "GPU milliseconds, for the passes that belong to a feature.", ""]
    wanted = ["Mathdot Lamp Shadows", "Motion Blur", "Mathdot Detailed Bounced Light", "Process SSAO", "Process SSIL", "Trace Reflections", "Process SSR", "Mathdot Final Picture", "Glow", "Auto exposure", "Tonemap", "Setup Sky", "Atmosphere", "Render Sky", "Render Opaque Pass", "Render 3D Transparent Pass"]
    lines += ["| Row | " + " | ".join(d + " " + w for w in wanted for d in drivers) + " |", "|" + " --- |" * (len(wanted) * len(drivers) + 1)]
    for row in chosen_rows(options):
        cells = [("%.2f" % results[d].get(row[0], {}).get("passes", {})[w]) if w in results[d].get(row[0], {}).get("passes", {}) else "" for w in wanted for d in drivers]
        if any(cells):
            lines.append("| " + row[0] + " | " + " | ".join(cells) + " |")
    if compare.get("walls"):
        lines += ["", "## Walls that only get bounced light", "", "Average brightness from 0 to 255 of a wall and of a pillar's shaded side, plain Godot light:", ""]
        lines += ["- %s: wall %s, pillar %s" % (k, *v) for k, v in sorted(compare["walls"].items())]
        lines += ["- For comparison: 47 and 34 on the cloud, 32 and 32 in the path tracer."]
    if compare.get("light"):
        lines += ["", "## Brightness in the hall", "", "Average from 0 to 255 at five places that get no sun. Far off in any one place is worse than a little off in all.", ""]
        lines += ["| Picture | Left wall | Far wall | Ceiling | Wall with arches | Floor |", "| --- | --- | --- | --- | --- | --- |"]
        lines += ["| %s | %s |" % (k, " | ".join("%d" % round(x) for x in v)) for k, v in sorted(compare["light"].items(), key=lambda p: p[0].split("/")[::-1])]
        lines += HALL
    if compare.get("truth"):
        lines += ["", "## Against a path tracer", "", "Average difference per color, 0 to 255, from a perfect render of the same room (`truth`).", ""]
        lines += ["- %s: %s" % (k, v) for k, v in sorted(compare["truth"].items(), key=lambda p: p[0].split("/")[::-1])]
    if compare.get("difference"):
        lines += ["", "## Vulkan against Direct3D 12", "", "Average difference per color, 0 to 255. Moving water and clouds differ by nature.", ""]
        lines += ["- %s: %s" % (k, v) for k, v in sorted(compare["difference"].items(), key=lambda p: -p[1])]
    if moving:
        lines += ["", "## Moving camera", "", "Twelve pictures per sheet, every eighth frame:", ""] + ["- %s/%s.jpg" % m for m in moving]
    (options.out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (options.out / "results.json").write_text(json.dumps(results, indent="\t"), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--engine", type=Path, required=True)
    p.add_argument("--drivers", nargs="+", default=["d3d12", "vulkan"] if os.name == "nt" else ["vulkan"])
    p.add_argument("--out", type=Path, default=HERE / "results")
    p.add_argument("--set", choices=("palace", "changed", "short", "more", "old", "light3", "all"), default="palace")
    p.add_argument("--only", default="", help="only rows whose name contains this")
    p.add_argument("--size", default=None, help="for example 1280x720; the default is 1920x1080")
    p.add_argument("--frames", type=int, default=300, help="frames that are measured")
    p.add_argument("--warm", type=int, default=120, help="frames before that")
    p.add_argument("--seconds", type=float, default=4.0, help="and at least this long")
    p.add_argument("--timeout", type=int, default=180)
    p.add_argument("--again", action="store_true", help="measure rows again that are done")
    p.add_argument("--cloud", action="store_true", help="for the software driver, which can't do SDFGI's occlusion: turns it off in the light rows")
    p.add_argument("--no-clips", action="store_true")
    options = p.parse_args()
    options.engine = options.engine.resolve()
    options.out = options.out.resolve()
    options.size_given = options.size is not None
    options.size = tuple(int(v) for v in (options.size or "1920x1080").split("x"))
    if not options.engine.exists():
        sys.exit("There is no engine at %s" % options.engine)
    options.out.mkdir(parents=True, exist_ok=True)
    (options.out / ".gdignore").touch()

    shared = tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory()
    options.shared = Path(shared.name)
    results, moving = {}, []
    todo = [r for r in chosen_rows(options) if options.only in r[0]]
    for driver in options.drivers:
        results[driver] = {}
        for i, row in enumerate(todo):
            r = results[driver][row[0]] = run(options, driver, row, False)
            print("%s %d/%d %-44s %s ms%s" % (driver, i + 1, len(todo), row[0], r.get("gpu_ms", "none"), "   " + r["errors"][0][:90] if r.get("errors") else ""), flush=True)
            write_report(options, results, moving, {})
        if not options.no_clips:
            for row in chosen_clips(options):
                if options.only in row[0]:
                    r = run(options, driver, row, True)
                    print("%s %s%s" % (driver, row[0], "   " + r["errors"][0][:90] if r.get("errors") else ""), flush=True)
                    if not r.get("failed"):
                        moving.append((driver, row[0]))
        write_report(options, results, moving, {})
    subprocess.run([str(options.engine), "--headless", "--script", str(HERE / "compare.gd"), "--", options.out.as_posix(), (HERE / "truth").as_posix()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(HERE))
    compare = options.out / "compare.json"
    write_report(options, results, moving, json.loads(compare.read_text(encoding="utf-8")) if compare.exists() else {})
    print("\nDone: %s" % (options.out / "results.md"))


if __name__ == "__main__":
    main()
