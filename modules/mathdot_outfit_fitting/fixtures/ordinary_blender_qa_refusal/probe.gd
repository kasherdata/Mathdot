extends SceneTree
func _initialize()->void:
	var h=JSON.parse_string(FileAccess.get_file_as_string("/workspace/scratch/6ad32e86360f/actual-outfit-ordinary/smooth-prerequisite.json"))
	var actual:Dictionary=h.smooth_case_status
	var expect={"blocked_body":43,"blocked_fit":168,"blocked_lod":24,"blocked_unmasked_geometry":15}
	print("DICT_EQUAL=",actual==expect," scalar_compare=",actual.blocked_body==43," actual_type=",typeof(actual.blocked_body)," expected_type=",typeof(expect.blocked_body))
	print("SCALARS=",h.get("smooth_native_clear_of_50")==24," ",h.get("smooth_frozen_clear_of_50")==42," ",h.get("smooth_both_clear_of_50")==24," ",h.get("smooth_withheld_frozen_clear_of_10")==5)
	print("ORIGINAL_EXPRESSION=",h.get("smooth_native_clear_of_50")==24 and h.get("smooth_frozen_clear_of_50")==42 and h.get("smooth_both_clear_of_50")==24 and h.get("smooth_withheld_frozen_clear_of_10")==5 and actual==expect)
	quit(0)
