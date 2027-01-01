import bpy,sys
p=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
c=bpy.data.curves.new("Original invented hair","CURVE"); c.dimensions="3D"
for i in range(8):
    spline=c.splines.new("POLY");spline.points.add(3)
    for j in range(4): spline.points[j].co=(i*0.012,j*0.015,0.2-j*0.02,1)
o=bpy.data.objects.new("SyntheticStrands",c);bpy.context.collection.objects.link(o)
bpy.ops.wm.alembic_export(filepath=p,start=1,end=1,as_background_job=False)

