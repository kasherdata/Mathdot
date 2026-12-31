import json,math,numpy as np,bpy
P=dict(cam=dict(yaw=-38,pitch=3,dist=.92,fov=25,t=[0.0,0.03,1.595]),
 day=dict(sun=2.6,suncol=[1,.93,.82],sundir=[-.62,-.55,.62],sky=.7,lamps=[]),
 lamp=dict(sun=0,suncol=[1,1,1],sundir=[0,0,1],sky=.05,lamps=[dict(p=[-.75,-.65,1.85],e=1.5,c=[1,.62,.33],r=.05),dict(p=[.02,.75,1.72],e=1.1,c=[1,.62,.33],r=.05)]))
json.dump(P,open('/tmp/w/params.json','w'),indent=1)
H,W=128,256; y=(np.arange(H)+.5)/H; e=np.sin((y-.5)*math.pi); z=np.array([.35,.55,1.0]);h=np.array([1.0,1.05,1.1]);g=np.array([.25,.23,.2])
t=np.clip(e,0,1)[:,None]**.5; c=np.where(e[:,None]>0,h*(1-t)+z*t,g); im=bpy.data.images.new('s',W,H,float_buffer=True); a=np.ones((H,W,4),'f'); a[...,:3]=c[:,None]; im.pixels.foreach_set(a.ravel()); im.filepath_raw='/tmp/w/sky.exr'; im.file_format='OPEN_EXR'; im.save()
