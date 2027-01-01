@tool
class_name MathdotMasonrySurface
extends Node3D
## Explicit editor bake. Source mesh remains in place (including collision).
## The generated child is saved with the scene; no per-frame GDScript work.
const Baker = preload("res://addons/mathdot_masonry/masonry_baker.gd")
@export_enum("Cobble", "Flagstone", "Roof tile", "Brick", "Rough stone", "Plank", "Step or arch wedge") var style: int = 0
@export_range(0, 100, 1) var surface_index: int = 0
@export_range(0.05, 2.0, 0.01) var piece_width: float = 0.32
@export_range(0.05, 2.0, 0.01) var piece_height: float = 0.25
@export_range(0.001, 0.15, 0.001) var depth: float = 0.055
@export_range(0.001, 0.05, 0.001) var gap: float = 0.018
@export_range(0, 1, 0.01) var missing_probability: float = 0.025
@export_range(0, 1, 0.01) var wear: float = 0.25
@export var seed: int = 42
@export_range(-180, 180, 1) var grain_degrees: float = 0.0
@export_range(100, 2000000, 100) var triangle_limit: int = 80000
@export_range(1, 256, 1) var memory_limit_mib: int = 32
@export_range(64, 1024, 64) var normal_resolution: int = 256
@export var use_distance_fallback: bool = false
@export_range(5.0, 150.0, 0.5) var fallback_distance: float = 32.0
@export_tool_button("Bake masonry (editor only)", "MeshInstance3D") var bake_action = bake
@export_tool_button("Clear own bake", "Remove") var clear_action = clear_bake
@export_multiline var last_report: String = "Not baked"
func settings() -> Dictionary:
	return {"style": style, "surface": surface_index, "width": piece_width, "height": piece_height, "depth": depth, "gap": gap, "missing": missing_probability, "wear": wear, "seed": seed, "grain": deg_to_rad(grain_degrees), "triangle_limit": triangle_limit, "memory_limit": memory_limit_mib * 1048576, "res": normal_resolution}
func bake() -> void:
	if not Engine.is_editor_hint():
		push_error("Bake is editor-only; use the static Baker from a loading tool explicitly.")
		return
	if not get_parent() is MeshInstance3D:
		last_report = "Refused: parent must be MeshInstance3D"
		return
	var result: Dictionary = Baker.generate(get_parent(), settings())
	if not result.ok:
		last_report = result.error
		return
	clear_bake()
	Baker.install(self, result, use_distance_fallback, fallback_distance, get_tree().edited_scene_root)
	last_report = str(result.stats)
	if use_distance_fallback and not result.fallback_supported:
		last_report += "\nDistance fallback refused: extra material layers cannot be faithfully baked."
func clear_bake() -> void:
	for child in get_children():
		if child.has_meta("mathdot_masonry_bake"):
			remove_child(child)
			child.queue_free()
