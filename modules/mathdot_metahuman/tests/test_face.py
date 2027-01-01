import sys, pathlib, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"face"))
from bake_dna import bake, ARKIT
class Reader:
    def getRawControlCount(self): return 2
    def getRawControlName(self,i): return ["jaw","lid"][i]
    def getJointCount(self): return 1
    def getJointName(self,i): return "jaw"
    def getBlendShapeChannelCount(self): return 1
    def getBlendShapeChannelName(self,i): return "s"
    def getAnimatedMapCount(self): return 1
    def getAnimatedMapName(self,i): return "w"
class Evaluator:
    def getLODCount(self): return 2
    def getNeutralJointValues(self): return [0,0,0,0,0,0,1,1,1,1]
    def calculate(self,i): i.last=list(i.controls)
class Instance:
    def __init__(self): self.controls=[0,0]
    def setLOD(self,lod): self.lod=lod
    def setRawControl(self,i,v): self.controls[i]=v
    def getJointOutputs(self): return [self.last[0],0,0,0,0,0,1,0,0,0]
    def getBlendShapeOutputs(self): return [self.last[1]]
    def getAnimatedMapOutputs(self): return [self.last[0]*self.last[1]]
class Tests(unittest.TestCase):
    def test_adapter(self):
        i=Instance()
        r=bake(Reader(),Evaluator(),i,{"jaw":{"jawOpen":1},"lid":{"eyeBlinkLeft":1}},[{"jawOpen":.7,"eyeBlinkLeft":.5},{}],1)
        self.assertEqual(len(ARKIT),52)
        self.assertEqual(i.lod,1)
        self.assertAlmostEqual(r["frames"][0]["map_values"][0],.35)
        self.assertEqual(r["frames"][1]["shape_values"],[0.0])
        self.assertEqual(len(r["unmapped_arkit"]),50)
        with self.assertRaises(ValueError): bake(Reader(),Evaluator(),i,{},[{"jawOpen":2}],0)
        with self.assertRaises(ValueError): bake(Reader(),Evaluator(),i,{},[{}],2)
if __name__=="__main__": unittest.main()

