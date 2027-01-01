import pathlib
import tempfile
import unittest
import sys
import json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"export"))
from export_character import export_character

class Object:
    def __init__(self, path="", **attrs):
        self.path=path
        self.attrs=attrs
    def get_path_name(self): return self.path
    def get_editor_property(self,name): return self.attrs[name]
    def set_editor_property(self,name,value): self.attrs[name]=value

class Mesh(Object): pass

class Mock:
    AssetExportTask=Object
    FbxExportOption=Object
    SkeletalMesh=Mesh
    SkeletalMeshExporterFBX=Object
    SkeletalMeshEditorSubsystem=Object
    TextureExporterPNG=Object
    def __init__(self):
        self.assets={"/Game/H.H":Mesh(materials=[Object(material_slot_name="skin",material_interface=Object("/Game/M.M"))]),
                     "/Game/B.B":Mesh(materials=[]),"/Game/T.T":Object(srgb=True,compression_settings="TC_DEFAULT"),
                     "/Game/F.F":Object()}
        self.calls=[]
        self.Exporter=self
    def load_asset(self,name): return self.assets.get(name)
    def get_editor_subsystem(self,cls): return self
    def get_lod_count(self,obj): return 3
    def run_asset_export_task(self,task):
        self.calls.append(task.attrs)
        pathlib.Path(task.attrs["filename"]).write_bytes(b"synthetic fake exporter data")
        return True

class Tests(unittest.TestCase):
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            p=pathlib.Path(temp)
            dna=p/"sample.dna"; dna.write_bytes(b"synthetic not real DNA")
            abc=p/"sample.abc"; abc.write_bytes(b"synthetic not real Alembic")
            mock=Mock()
            cfg={"character":"Invented", "head":"/Game/H.H","body":"/Game/B.B",
                 "textures":[{"source":"/Game/T.T","semantic":"base_color"}],
                 "dna":[{"source":"sample","sidecar":str(dna)}],
                 "hair_strands":[{"source":"sample","sidecar":str(abc),"purpose":"hair"}],
                 "not_present":["clothes","hair_cards","beard","brows","lashes","fuzz"]}
            m=export_character(cfg,p/"out",mock)
            self.assertFalse(m["complete"])
            self.assertEqual(m,json.loads((p/"out/manifest.json").read_text()))
            self.assertEqual(len(mock.calls),3)
            self.assertEqual(mock.calls[0]["options"].attrs,{"level_of_detail":True,"export_morph_targets":True,"export_source_mesh":False})
            self.assertEqual([r["lod_count"] for r in m["records"] if r["role"] in ("head","body")],[3,3])
            self.assertEqual(m["records"][0]["materials"][0]["material"],"/Game/M.M")
            self.assertTrue(any(r["role"]=="materials" and r["status"]=="manual" for r in m["records"]))
            self.assertEqual(len([r for r in m["records"] if r["status"]=="copied"]),2)
            for r in m["records"]:
                if "file" in r:
                    self.assertGreater((p/"out"/r["file"]["path"]).stat().st_size,0)
            with self.assertRaises(FileExistsError): export_character(cfg,p/"out",mock)
    def test_no_silent_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            p=pathlib.Path(temp)
            m=export_character({"head":"/Missing","hair_strands":"/Game/F.F","dna":"not_provided"},p/"out",Mock())
            for role in ["head","body","clothes","textures","materials","hair_strands","dna","brows","lashes","beard","fuzz"]:
                self.assertTrue(any(r["role"]==role and r["status"]=="manual" for r in m["records"]))

if __name__=="__main__": unittest.main()

