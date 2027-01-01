"""Run in Blender: blender -b --factory-startup -t 1 -P extract_curves.py -- input.abc output.json.
Only user-selected path is imported; output is a new file. No proprietary fixture.
"""
import bpy
import json
import sys
from pathlib import Path

def extract(input_path, output_path):
    if Path(output_path).exists(): raise FileExistsError(output_path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.alembic_import(filepath=str(input_path), as_background_job=False)
    points=[]
    refusal=[]
    for obj in bpy.context.scene.objects:
        obj_eval=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if obj.type=="CURVE":
            for spline in obj_eval.data.splines:
                if spline.type!="POLY":
                    refusal.append(obj.name+": non-poly curve requires explicit sampling")
                    continue
                curve=[]
                for p in spline.points:
                    v=obj_eval.matrix_world @ p.co.xyz
                    curve.append([v.x,v.z,-v.y])
                if len(curve)>1: points.append(curve)
        elif obj.type=="CURVES":
            data=obj_eval.data
            for curve in data.curves:
                poly=[]
                for index in range(curve.first_point_index,curve.first_point_index+curve.points_length):
                    v=obj_eval.matrix_world @ data.points[index].position
                    poly.append([v.x,v.z,-v.y])
                if len(poly)>1: points.append(poly)
        else:
            refusal.append(obj.name+": unsupported "+obj.type)
    result={"schema":"mathdot.hair.curves.v1","curves":points,"refused":refusal,
            "convention":"Blender world X,Y,Z to Godot X,Z,-Y; verify source scale/origin"}
    with open(output_path,"x",encoding="utf8") as out: json.dump(result,out,allow_nan=False)
    return result

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    print(extract(*args)["refused"])

