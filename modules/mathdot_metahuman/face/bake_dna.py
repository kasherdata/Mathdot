"""Bake explicit ARKit control tracks through an installed public OpenRigLogic build.
No asset files, sample DNA, binaries, or upstream source are included."""
import argparse
import json
import math
from pathlib import Path

ARKIT = frozenset("""
browDownLeft browDownRight browInnerUp browOuterUpLeft browOuterUpRight
cheekPuff cheekSquintLeft cheekSquintRight eyeBlinkLeft eyeBlinkRight
eyeLookDownLeft eyeLookDownRight eyeLookInLeft eyeLookInRight eyeLookOutLeft eyeLookOutRight
eyeLookUpLeft eyeLookUpRight eyeSquintLeft eyeSquintRight eyeWideLeft eyeWideRight
jawForward jawLeft jawOpen jawRight mouthClose mouthDimpleLeft mouthDimpleRight
mouthFrownLeft mouthFrownRight mouthFunnel mouthLeft mouthLowerDownLeft mouthLowerDownRight
mouthPressLeft mouthPressRight mouthPucker mouthRight mouthRollLower mouthRollUpper
mouthShrugLower mouthShrugUpper mouthSmileLeft mouthSmileRight mouthStretchLeft
mouthStretchRight mouthUpperUpLeft mouthUpperUpRight noseSneerLeft noseSneerRight tongueOut
""".split())

def values(sequence):
    result = [float(v) for v in sequence]
    if not all(map(math.isfinite,result)):
        raise ValueError("Nonfinite rig output")
    return result

def bake(reader, evaluator, instance, mapping, frames, lod):
    names = [str(reader.getRawControlName(i)) for i in range(reader.getRawControlCount())]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate raw control names")
    if lod < 0 or lod >= evaluator.getLODCount():
        raise ValueError("LOD unavailable")
    for target, coefficients in mapping.items():
        if target not in names or not isinstance(coefficients,dict):
            raise ValueError("Unknown raw control "+str(target))
        if not set(coefficients) <= ARKIT:
            raise ValueError("Unknown ARKit control")
        if not all(math.isfinite(float(v)) for v in coefficients.values()):
            raise ValueError("Invalid coefficient")
    instance.setLOD(lod)
    neutral=values(evaluator.getNeutralJointValues())
    joints = [str(reader.getJointName(i)) for i in range(reader.getJointCount())]
    if len(neutral) != 10*len(joints):
        raise ValueError("This adapter requires explicitly configured 10-value quaternion joint output")
    shape_names=[str(reader.getBlendShapeChannelName(i)) for i in range(reader.getBlendShapeChannelCount())]
    map_names=[str(reader.getAnimatedMapName(i)) for i in range(reader.getAnimatedMapCount())]
    outputs=[]
    for frame in frames:
        if not set(frame) <= ARKIT:
            raise ValueError("Unknown frame controls")
        if any(not math.isfinite(float(v)) or not 0 <= float(v) <= 1 for v in frame.values()):
            raise ValueError("ARKit input out of 0..1")
        for i,n in enumerate(names):
            v=sum(float(frame.get(k,0.0))*float(w) for k,w in mapping.get(n,{}).items())
            instance.setRawControl(i,max(0.0,min(1.0,v)))
        evaluator.calculate(instance)
        j,b,a=values(instance.getJointOutputs()),values(instance.getBlendShapeOutputs()),values(instance.getAnimatedMapOutputs())
        if (len(j),len(b),len(a)) != (len(neutral),len(shape_names),len(map_names)):
            raise ValueError("DNA output channel count changed; resolve LOD mapping explicitly")
        outputs.append({"joint_deltas":j,"shape_values":b,"map_values":a})
    return {"schema":"mathdot.face.raw.v1","lod":lod,"joint_layout":"tx ty tz qx qy qz qw sx sy sz",
            "neutral":neutral,"joints":joints,"shape_names":shape_names,"map_names":map_names,"frames":outputs,
            "unmapped_arkit":sorted(ARKIT-set(k for coefficients in mapping.values() for k in coefficients)),
            "unmapped_raw":sorted(set(names)-set(mapping)),
            "note":"Raw source conventions. Actual unit/axis and per-LOD neutral/delta composition must be verified on that DNA."}

def open_dna(path):
    try:
        import dna
        import riglogic
    except ImportError as exc:
        raise RuntimeError("Install/build the public OpenRigLogic Python bindings first") from exc
    stream=dna.FileStream(str(path),dna.FileStream.AccessMode_Read,dna.FileStream.OpenMode_Binary)
    # The public bindings differ between release branches. Refuse unsupported API rather than silently select a mode.
    if hasattr(dna,"Configuration"):
        config=dna.Configuration()
        config.layer=dna.DataLayer_All
        reader=dna.BinaryStreamReader(stream,config)
    else:
        reader=dna.BinaryStreamReader(stream,dna.DataLayer_All)
    reader.read()
    if not dna.Status.isOk():
        raise RuntimeError("DNA read failed")
    config=riglogic.Configuration()
    if not hasattr(riglogic,"RotationType_Quaternions"):
        raise RuntimeError("Required quaternion output option unavailable in this OpenRigLogic binding")
    config.rotationType=riglogic.RotationType_Quaternions
    engine=riglogic.RigLogic(reader,config)
    return stream,reader,engine,riglogic.RigInstance(engine)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("dna",type=Path)
    parser.add_argument("controls",type=Path,help="JSON object containing mapping, frames, sample_rate")
    parser.add_argument("output",type=Path)
    parser.add_argument("--lod",type=int,default=0)
    args=parser.parse_args()
    config=json.loads(args.controls.read_text(encoding="utf8"))
    stream,reader,engine,instance=open_dna(args.dna)
    result=bake(reader,engine,instance,config["mapping"],config["frames"],args.lod)
    rate=float(config["sample_rate"])
    if not math.isfinite(rate) or rate <= 0: raise ValueError("Invalid sample rate")
    result["sample_rate"]=rate
    with args.output.open("x",encoding="utf8") as file:
        json.dump(result,file,separators=(",",":"),allow_nan=False)
if __name__=="__main__":main()

