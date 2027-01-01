# Whole-architecture masonry prototype — Job 4.1, visual acceptance pending

Additive to exact own-branch base `review/dots-build-real-masonry` `d0a28eb5f859a83c6856caea11152bac71e0c3b9`. The existing flat Baker API, plugin and fixture remain unchanged. `demo/addons/mathdot_masonry/masonry_architecture.gd` is an offline tool script producing ordinary closed ArrayMesh geometry, not a renderer or a geometry simplifier. No private game or third-party code/assets.

## What changed and contracts

All builders return `{ok,parts,triangles,meta}` or `{ok:false,error}`, with no scene mutation. Each part contains `name,mesh,transform,patches,triangles`; planar patch tags provide explicit surface indices, no guessed segmentation of arbitrary imported houses. Material resources are references supplied by caller, never edited. Coordinates, UVs and normals are local metres; authored UV chart projection is tangent-aligned, and world-triplanar input materials still use original coordinates/shader. Native arrays include exact UV and tangent data, flat geometric normals and clockwise-facing triangles. UVs for newly constructed geometry are new metric charts, not a remap of arbitrary input UVs.

- `wall_panel(width,height,thick,opening:Rect2,material,uv_m=1)`: local +Z outside, y=0 base, rectangular through aperture in local x/y coordinates; empty Rect2 means solid. One opening only; front/back grid strips stay coplanar with exact shared boundaries. Tags `wall` outer/front, `wall_back` reverse, `corner` outer sides, `reveal` aperture. Door may open down to y=0, window must have solid sill.
- `walls(width,depth,height,thick,front_open,front_mat,side_mat,back_mat,uv_m=1)`: 4 closed walls with volume-disjoint meeting corner joints and exact outer extents; front has optional aperture. Side panels fit between front/back inner planes. Contact faces internal to the wall ring are retained, not a global boolean solid; individual meshes closed.
- `roof(width,depth,wall_top,pitch_degrees,thick,eave,wall_t,roof_mat,gable_mat,ridge_mat,seed=1,uv_m=1)`: two slopes as single closed shaped slab, normal thickness, underside exactly at wall top on the wall line, both triangular gable ends, and a ridge cap above actual slope intersection with continuous backing and seeded segmented pieces. `roof` tags the two pitched top surfaces; `gable` outer end triangles. Roof is structural, not a simulation of interlocking/sliding tiles.
- `arch(inner_radius,pier_height,ring_width,depth,segments,gap,stone_mat,mortar_mat,seed=1,uv_m=1)`: single closed joined pier and annular ring backing, polygonal curved aperture, narrow actual radial wedge voussoirs on both outer faces, bevel/seeded clipping and depth variation including sunken stones. Joints are backed so no unwanted sky gaps. Positive overlay heights are authoring geometry, not true physical stone/structural mechanics.
- `staircase(width,run,rise,steps,landing,mat,uv_m=1)`: closed solid from y=0, climbs toward -Z, exact rise with N tread/riser planes, last tread extends into landing. Solid supporting volume below. Caller aligns with terrain and destination; no automatic terrain fitting or collision.
- `door_frame(opening,front_z,frame_w,course_h,depth,gap,mat,seed=1,uv_m=1)`: separate chamfered stone jamb courses and lintel outside aperture; no intrusion into opening. Gaps reveal structural backing.
- `corner_quoins(width,depth,height,course_h,projection,gap,mat,seed=1,uv_m=1)`: continuous L-shaped stone per course wrapping the exterior corner, staggered long legs, clipped outer corners and varied projection. Quoin blocks intentionally overlap/sit against the structural wall surface rather than a physical masonry volume fit.

`add_to(parent:Node3D,result,name,Transform3D.IDENTITY,owner_node=null)` creates an ordinary Node3D assembly with MeshInstance3D children and marks explicit planar charts for Baker. No process callback; optional owner must be ancestor. Caller can keep and save meshes via standard scene tools. No shared scene edits or editor plugin changes.

`bake_relief(group,settings_by_tag,triangle_limit,memory_limit,owner_node=null)` explicitly uses existing Baker to prepare detail per chosen tag, then installs all-or-nothing. Aggregate estimated payload is capped in addition to per-patch caps; preparation is synchronous and estimates aren't actual peak process memory. Original structural mesh stays behind relief. Existing relief children refuse duplicate bake. Caller must deliberately remove previous relief before replacing. No distance fallback for rich materials, no new renderer. Charts are exact and local; relief retains source material/UVs. **No watertight relief-overlap guarantee** at corners; independent chart bounds clip to source triangles and visible quoin/ridge cover join regions. Keep ordinary texture comparison as the reference and inspect actual rendering before adopting relief.

Structural geometry limit 24k triangles per assembly. Relief limit explicit up to 250k triangles and 512MiB estimated payload; select larger stones or fewer charts for cost. The wrapper uses existing Baker's piece generator and clips, no unrelated mesh simplification.

## Suggested harbor integration (do not alter original baseline captures)

Use existing `materials.stone`, `materials.half_timber`, `materials.plaster`, `materials.roof`, etc., no new external assets. To access the addon from the showcase project, copy the two addon scripts into the isolated showcase project at `res://addons/mathdot_masonry/` for the acceptance fixture (the existing project path boundary prevents cross-project res:// preload). Reference both scripts from their exact own-branch versions.

```gdscript
const Arch = preload("res://addons/mathdot_masonry/masonry_architecture.gd")
# house(cx,cz,w,d,hero), lower original exterior footprint preserved:
var base_t:=Transform3D(Basis.IDENTITY,Vector3(cx,0,cz))
var opening:=Rect2(-(.8 if hero else .6),0,1.6 if hero else 1.2,2.3)
var lower:=Arch.walls(w,d,2.8,.45,opening,materials.stone,materials.stone,materials.stone)
var lower_node:=Arch.add_to(self,lower,"LowerStone",base_t)
# Existing upper floor is y2.85. Keep window/beam/sign dressing unless separate repair.
var upper:=Arch.walls(w,d,2.3,.4,Rect2(),materials.half_timber,materials.plaster,materials.half_timber)
Arch.add_to(self,upper,"UpperWall",Transform3D(Basis.IDENTITY,Vector3(cx,2.85,cz)))
var roof:=Arch.roof(w,d,5.15,32,.20,.35,.40,materials.roof,materials.plaster,materials.roof,17)
Arch.add_to(self,roof,"PitchedRoof",base_t)
Arch.add_to(self,Arch.door_frame(opening,d*.5,.22,.34,.08,.018,materials.stone,21),"DoorFrame",base_t)
Arch.add_to(self,Arch.corner_quoins(w,d,2.8,.33,.075,.018,materials.stone,23),"LowerQuoins",base_t)
# Omit old overlapping roof/eave, pier and stair boxes; lower solid wall has a real through-door.
# Quoins/surround can replace or back up the original timber posts, do not duplicate at z-fighting depth.

# Hill at x13.5, z from -9.2 to -15.2: run 5.2 + landing .8 ends exactly on y1.7 plateau.
# Terrain formula along x13.5 lies below stair top until plateau; support solid runs to y0.
Arch.add_to(self,Arch.staircase(2.4,5.2,1.7,8,.8,materials.stone),"HillStairs",Transform3D(Basis.IDENTITY,Vector3(13.5,0,-9.2)))
# Ruin center (14,1.7,-18.5), arch plane +2.7; base/piers match prior layout.
Arch.add_to(self,Arch.arch(1.30,2.05,.65,.72,13,.02,materials.stone,materials.stone,17),"RuinArch",Transform3D(Basis.IDENTITY,Vector3(14,1.7,-15.8)))
# Optional actual geometric relief on designated EXTERIOR lower stone charts after plain structure A/B.
# Base material remains exact source. At 14m, ~.025m joint width and .07m depth are sensible
# experimental scale, not a hardware-verified visibility or quality claim.
var relief:={"wall":{"style":0,"width":.48,"height":.30,"depth":.07,"gap":.025,
	"missing":.02,"wear":.28,"seed":34,"grain":0.0,"res":64}}
var fit:=Arch.bake_relief(lower_node,relief,60000,96*1048576)
# On refusal, original structure remains. Do not enable on timber textures by default.
```

Compare A ordinary original material on corrected geometry vs B same corrected structure and material with selected relief enabled, *same* cameras/lighting and no other visual changes. Correct geometry itself (earlier roof clipping and floating stairs) is a separate comparison to the original harbor. Consider roof chart relief only if same actual roof texture visually aligns with stone/tile dimensions; no blanket extra detail. Record actual triangle/payload stats and visible differences, not GPU FPS from software Vulkan. Use settled sky lighting for the comparison.

## Evidence

Run `godot --headless --path demo -s res://test_architecture.gd`. Actual stock Godot 4.8.official tests: 108,537 checks, zero failures at current implementation (log included). 18 additional varied roofs/arches/stairs plus primary fixture. Actual ArrayMesh vertex/UV/tangent data, unit and orthogonal tangent frames, clockwise face normals, material reference equality, planar chart checks from geometric triangles rather than quantized vertex normal, deterministic same-seed roof/arch bytes, exact welded-position undirected edge closure of each generated solid part, aperture ray clearance and structural hit checks, roof/gable/landing dimensions, explicit input refusal and all-or-nothing real Baker relief install/clipping/source identity/duplicate rejection. Example structural face counts: wall44/window64/ring80/roof516/stair68/arch1524/frame420/quoins864. Individual parts may intentionally overlap backing, not global watertight boolean unions or physical dynamics.

No actual linked Mathdot picture or graphical measurement has been performed in this isolated run. Native hosted paired harbor acceptance remains required. The existing stopped mesh simplification and renderer work is not involved.

Existing unchanged flat Baker regression rerun after the new helper: 160,927 checks, zero failures, stock Godot 4.8 official; `tests/architecture-legacy-stock.log`. No engine compile, real Forward+ run or renderer changes.

Hosted own-branch fixture: `ci_architecture_capture.gd` constructs the same closed architecture with/without optional wall relief; matched day/night, 14m, close, arch and two moving viewpoints. Local stock headless fixture accepted 16,469 relief triangles and 5,140,896 estimated bytes over four charts. Procedural noise materials are deliberately not a photoreal texture baseline; the separate licensed harbor comparison is the actual visual gate. Hosted linked run pending.
