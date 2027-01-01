def can_build(env, platform):
    return not env.get("disable_3d", False)
def configure(env):
    env.module_add_dependencies("mathdot_unreal_bridge", ["gltf"])
def get_doc_classes():
    return ["MathdotLevelBridge"]
def get_doc_path():
    return "doc_classes"
