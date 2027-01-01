# Mathdot Body Reactions (opt-in)

A blow runs through the spine, the shoulders, the head and the arms and settles again, on top of whatever animation plays. The same node makes a character lean into curves, starts and stops. Hips, legs and feet are never touched. A skeleton without the node is unchanged.

![Struck from the front, from behind and from both sides, while standing, running and swinging an arm](pictures/four-blows.jpg)
![Starting, a curve, another curve; in each pair the right one has the node](pictures/leaning.jpg)

(Character: Microsoft Rocketbox, MIT, not included.)

## Use

Add a `MathdotBodyReactions3D` as the last child of the `Skeleton3D`, after any foot or hand modifier. Leaning works at once. For a blow:

    reactions.add_hit(hit_position, direction_of_the_blow, 1.0)

Both in world coordinates. Strength 0.3 is a tap, 1 a good blow, 3 the most.

- The bones are found by themselves: head, hands and feet by name, everything else by how the skeleton hangs together. Godot's humanoid names, Mixamo, Unreal, Blender and 3ds Max Biped names are tested. For others fill in `head_bone`, `left_hand_bone`, `right_hand_bone`; `still_bones` names more that must stay still. `get_reacting_bones()` shows the choice, and the editor warns if none is found.
- `hit_strength`, `arm_strength`, `lean_strength` scale the parts; 0 turns one off. Lower `arm_strength` for a weapon held in both hands, or put the hand modifier after this node.
- `follow_motion` (on) reads the movement from the skeleton itself. Turn it off to use `set_motion(acceleration, turning)`, for example on a ship.

Where the blow lands matters: a high one throws the body back, a low one folds it over, one off the middle turns it, one on the head or an arm moves that most. Head and arms lag behind and swing after. Many blows add up ever more slowly, elbows never bend backwards, and arms don't swing into the body.

## Demo

Standing, running and attacking, next to the same figure without the node.

    GODOT --path demo
    GODOT --path demo -- --once --close --shots=/existing/folder

Add `--rendering-driver d3d12` or `vulkan` before the `--`.

## Checked

Built into the full editor on Linux, drawn with Forward+ on software Vulkan.

`GODOT --headless --fixed-fps 60 --path demo --script res://test_body_reactions.gd`: 62,648 checks, no failures. Feet, hips and legs move 0; ten blows of strength 3 in a second stay within every joint's limit (largest turn 40 degrees); 20, 30, 60 and 120 pictures a second give the same movement; a teleport doesn't throw the body. Fifty characters struck six times a second cost 0.15 ms more a frame on the cloud's processor.

**Not run yet:** Windows, a real game's characters, two-handed weapons.

## Limits

- The hips don't give way and no step is taken, so a blow that should throw someone back needs an animation or ragdoll.
- Only the upper body leans; the legs stay as animated.
- Needs a head bone and something upright; four-legged animals aren't tested.

## Changed from Dots' version (99bd928d)

Dots' version kept the feet still and was stable. But every joint moved by itself and came straight back, which looked stiff; six lists had to be filled in by hand for every skeleton; skeletons whose spine carries the legs (3ds Max Biped) were refused; the game had to work out acceleration and turning. The movement, the setup, the demo and the tests were redone.
