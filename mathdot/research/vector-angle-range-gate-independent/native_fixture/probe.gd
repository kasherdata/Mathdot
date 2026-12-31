extends SceneTree
func frombits(u: int) -> float:
    var b:=PackedByteArray()
    b.resize(4)
    b.encode_u32(0,u)
    return b.decode_float(0)
func bits(f: float) -> int:
    var b:=PackedByteArray()
    b.resize(4)
    b.encode_float(0,f)
    return b.decode_u32(0)
func v(a: Array,offset: int) -> Vector3:
    return Vector3(frombits(a[offset]),frombits(a[offset+1]),frombits(a[offset+2]))
func _initialize() -> void:
    var inputs: Dictionary={
        "complete_cancel":[1065353217,1065353216,0,1065353216,1065353214,0],
        "relative_no_fma":[800928701,2948345267,791827558,1614623678,3762040244,1605522535],
        "relative_fma":[3051602723,962355229,3114365444,3697525538,1608278045,3760288260],
        "tiny_ortho":[1,0,0,0,1,0],
        "huge_ortho":[2130706432,0,0,0,2130706432,0],
        "negative_zero":[2147483648,2147483648,2147483648,1065353216,1065353216,1065353216],
        "mixed_nan":[2143294006,1065353216,0,1065353216,4291117857,0],
        "negative_inf":[4286578688,0,0,1065353216,1073741824,1077936128]}
    var out: Dictionary={}
    for name in inputs:
        var a:Vector3=v(inputs[name],0)
        var b:Vector3=v(inputs[name],3)
        var x:float=a.angle_to(b)
        var y:float=a.signed_angle_to(b,Vector3.BACK)
        out[name]={"unsigned_bits":bits(x),"unsigned_value":x if is_finite(x) else null,"signed_bits":bits(y),"signed_value":y if is_finite(y) else null,"unsigned_nan":is_nan(x),"signed_nan":is_nan(y)}
    print("MATHDOT_ANGLE_INDEPENDENT "+JSON.stringify({"version":Engine.get_version_info(),"rows":out},"",true,true))
    quit(0)
