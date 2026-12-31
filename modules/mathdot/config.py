def can_build(env, platform):
    return not env["disable_3d"]


def configure(env):
    pass


def get_doc_classes():
    import os

    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "doc_classes")
    return sorted(os.path.splitext(name)[0] for name in os.listdir(folder) if name.endswith(".xml"))


def get_doc_path():
    return "doc_classes"
