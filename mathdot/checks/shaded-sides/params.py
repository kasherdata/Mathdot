import json,math,numpy as np,bpy
el,az=math.radians(62),math.radians(300)
P=dict(cams=dict(play=[14.2,40.2],close=[9.5,34.2]),az=180,tx=0,ty=.5,tz=.8,
 sundir=[math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)],
 day=dict(sun=6,suncol=[1,.94,.84],sky=1.0,lamps=[]),
 night=dict(sun=.0,suncol=[1,1,1],sky=.05,lamps=[
  dict(p=[1.2,2.2,2.05],e=5,c=[1,.55,.22],r=.06),
  dict(p=[-3.2,-2.1,2.05],e=5,c=[1,.55,.22],r=.06),
  dict(p=[7.5,4.6,2.6],e=10,c=[1,.5,.18],r=.06),
  dict(p=[5.5,-4.6,2.6],e=10,c=[1,.5,.18],r=.06),
  dict(p=[.8,0.05,1.35],e=2.5,c=[.3,.55,1],r=.08)]))
P['hall']=dict(P['night'],floor=.12,lamps=[P['night']['lamps'][i] for i in range(4)]+[dict(p=[-.9,-1.1,.55],e=3,c=[.15,.9,1],r=.35,mesh=True)])
e2,a2=math.radians(34),math.radians(8); P['low']=dict(P['day'],suncol=[1,.8,.58],sundir=[math.cos(e2)*math.cos(a2),math.cos(e2)*math.sin(a2),math.sin(e2)])
P['floormat']='Material_9'
json.dump(P,open('/tmp/w/params.json','w'),indent=1)
H,W=128,256; y=(np.arange(H)+.5)/H; e=np.sin((y-.5)*math.pi) # bottom row first
z=np.array([.35,.55,1.0]);h=np.array([1.0,1.05,1.1]);g=np.array([.25,.23,.2])
t=np.clip(e,0,1)[:,None]**.5; c=np.where(e[:,None]>0,h*(1-t)+z*t,g)
im=bpy.data.images.new('s',W,H,float_buffer=True); a=np.ones((H,W,4),'f'); a[...,:3]=c[:,None]; im.pixels.foreach_set(a.ravel()); im.filepath_raw='/tmp/w/sky.exr'; im.file_format='OPEN_EXR'; im.save()
for k in('low','day'):
    P[k+'_sun']=dict(P[k],sky=0.0); P[k+'_sky']=dict(P[k],sun=0.0)
json.dump(P,open('/tmp/w/params.json','w'),indent=1)
