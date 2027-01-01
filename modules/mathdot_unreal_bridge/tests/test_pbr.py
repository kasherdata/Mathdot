import hashlib
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from types import SimpleNamespace as NS
# Share only the original synthetic fake API.
from test_export import api, approvals, make_fixture
from export_level import export_level
from pbr_receipt import extract_pbr

def chunk(typ,b):
    return struct.pack(">I",len(b))+typ+b+struct.pack(">I",zlib.crc32(typ+b)&0xffffffff)
def png(pixel):
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"\0"+bytes(pixel)))+chunk(b"IEND",b"")
def glb(doc,blob):
    j=json.dumps(doc,separators=(",",":")).encode();j+=b" "*((-len(j))%4)
    b=blob+b"\0"*((-len(blob))%4)
    return struct.pack("<4sII",b"glTF",2,28+len(j)+len(b))+struct.pack("<II",len(j),0x4e4f534a)+j+struct.pack("<II",len(b),0x004e4942)+b
def fixture():
    image=png([10,127,230,200])
    doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":len(image)}],
         "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":len(image)}],
         "images":[{"bufferView":0,"mimeType":"image/png","name":"../../do_not_use"}],
         "samplers":[{"magFilter":9729,"minFilter":9987,"wrapS":10497,"wrapT":33071}],
         "textures":[{"source":0,"sampler":0}],
         "materials":[{"name":"synthetic",
          "pbrMetallicRoughness":{"baseColorTexture":{"index":0,"texCoord":1,"extensions":{"KHR_texture_transform":{"offset":[.1,.2],"scale":[2,3],"rotation":.4,"texCoord":0}}},
                                  "baseColorFactor":[.25,.5,.75,1],
                                  "metallicRoughnessTexture":{"index":0},"metallicFactor":.6,"roughnessFactor":.7},
          "normalTexture":{"index":0,"scale":.8},"occlusionTexture":{"index":0,"strength":.3},
          "emissiveTexture":{"index":0},"emissiveFactor":[.1,.2,.3],"alphaMode":"MASK","alphaCutoff":.4,"doubleSided":True}],
         "extensionsUsed":["KHR_texture_transform"]}
    return doc,image

class PBRTests(unittest.TestCase):
    def test_exact_bytes_channels_and_uv(self):
        d,img=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.glb";p.write_bytes(glb(d,img))
            out=Path(tmp)/"maps";r=extract_pbr(p,out);m=r["materials"][0];roles=m["roles"]
            self.assertEqual(r["unique_images"],1);self.assertEqual(r["losses"],[])
            self.assertEqual(roles["roughness"]["encoding"],"linear_G")
            self.assertEqual(roles["metallic"]["encoding"],"linear_B")
            self.assertEqual(roles["base_color"]["encoding"],"srgb_rgb_linear_alpha")
            self.assertEqual(roles["normal"]["scale"],.8);self.assertEqual(roles["occlusion"]["strength"],.3)
            self.assertEqual(roles["emission"]["encoding"],"srgb_rgb")
            self.assertEqual(roles["base_color"]["uv_transform"]["texCoord"],0)
            self.assertEqual(roles["base_color"]["texcoord"],1)
            self.assertEqual(roles["base_color"]["sampler"]["wrapT"],33071)
            self.assertEqual(m["base_color_factor"],[.25,.5,.75,1])
            self.assertEqual(m["height"]["status"],"not_in_standard_gltf")
            p2=next(out.iterdir())
            self.assertEqual(p2.name,hashlib.sha256(img).hexdigest()+".png")
            self.assertEqual(p2.read_bytes(),img)
            self.assertEqual(extract_pbr(p,out),r)
    def test_out_of_bounds_view(self):
        d,img=fixture();d["bufferViews"][0]["byteOffset"]=4
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.glb";p.write_bytes(glb(d,img))
            r=extract_pbr(p,Path(tmp)/"maps")
            self.assertEqual(r["unique_images"],0)
            self.assertTrue(any("bounded" in x["reason"] for x in r["losses"]))
    def test_external_uri_no_read(self):
        d,img=fixture();d["images"][0]={"uri":"../private.png"}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.glb";p.write_bytes(glb(d,img))
            r=extract_pbr(p,Path(tmp)/"maps")
            self.assertTrue(any("URI images" in x["reason"] for x in r["losses"]))
            self.assertEqual(list((Path(tmp)/"maps").iterdir()),[])
    def test_invalid_texture_and_extensions_named(self):
        d,img=fixture();d["materials"][0]["normalTexture"]["index"]=999
        d["materials"][0]["extensions"]={"KHR_materials_clearcoat":{}}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.glb";p.write_bytes(glb(d,img));r=extract_pbr(p,Path(tmp)/"maps")
            self.assertEqual(r["materials"][0]["roles"]["normal"]["status"],"unavailable")
            self.assertTrue(any("clearcoat" in x["reason"] for x in r["losses"]))
    def test_explicit_export_bake_dependency_gates(self):
        a,reg=make_fixture(1,0);doc,img=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            u=api(a,reg)
            u.GLTFMaterialBakeMode.USE_MESH_DATA=2
            class Exporter:
                @staticmethod
                def export_to_gltf(obj,dest,options,selected):
                    u.exports.append(options.fields.copy());Path(dest).write_bytes(glb(doc,img))
                    return NS(errors=[],warnings=[])
            u.GLTFExporter=Exporter
            with self.assertRaises(ValueError):
                export_level(Path(tmp)/"bake_without_export",api=u,bake_materials=True)
            no=approvals();del no["/Game/Original/Texture"]
            export_level(Path(tmp)/"denied",no,True,u,bake_materials=True)
            self.assertEqual(u.exports,[])
            result=export_level(Path(tmp)/"good",approvals(),True,u,bake_materials=True)
            self.assertEqual(len(u.exports),3)
            self.assertEqual({x["bake_material_inputs"] for x in u.exports},{2})
            self.assertTrue(all(not x["use_importer_material_mapping"] for x in u.exports))
            mesh=next(x for x in result["assets"] if x["kind"]=="static_mesh")
            self.assertEqual(len(mesh["lods"]),3)
            self.assertEqual(len(list((Path(tmp)/"good/textures").iterdir())),1)
            self.assertTrue(all(x["pbr_receipt"]["unique_images"]==1 for x in mesh["lods"]))
    def test_default_does_not_bake_or_extract(self):
        a,r=make_fixture(1,0)
        with tempfile.TemporaryDirectory() as tmp:
            u=api(a,r)
            result=export_level(Path(tmp)/"ordinary",approvals(),True,u)
            self.assertEqual({x[1]["bake_material_inputs"] for x in u.exports},{0})
            self.assertFalse((Path(tmp)/"ordinary/textures").exists())
if __name__=="__main__":unittest.main(verbosity=2)
