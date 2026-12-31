"""One scalar BC7 coefficient for constant-pigment authored matte roughness.
Exact mixture if rho=1; gated effective diffuse roughness for other uniform pigment."""
from bc7 import *
def run(engine):
 R=maps()[-1][0]
 A=1/(1+AL*R);B=R*A
 P={'rough':[],'B':[]};inputs={}
 scale=1/(1+AL)
 for n,arr in [('rough',R),('B',B/scale)]:
  arr=np.repeat(arr[...,None],3,axis=-1)
  for k in range(LEVELS):
   inputs[n+str(k)]=to_rgba(arr,np.ones(3))
   P[n].append(arr[...,0,None].copy())
   if k<LEVELS-1:arr=mip(arr)
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);(root/'project.godot').write_text('[application]\nconfig/name="One scalar BC7"\n')
  shutil.copyfile(Path(__file__).with_name('codec.gd'),root/'codec.gd')
  raw,bits=encode_pass(root,inputs,engine,'scalar')
 D={n:[raw[n+str(k)][...,:1].astype(float)/255 for k in range(LEVELS)] for n in P}
 rng=np.random.default_rng(57)
 for rho in [np.array([1.,1.,1.]),np.array([.98,.99,.995]),np.array([.85,.85,.85]),np.array([.6,.3,.1]),np.array([.12,.08,.04])]:
  M=components(R,np.broadcast_to(rho,(SIZE,SIZE,3)))['T'];T=[M]
  for k in range(1,LEVELS):T.append(mip(T[-1]))
  mmax=rho*B.max();mmin=rho*B.min();bound=np.max((1-rho)*2/(1-D0*mmax)**3*(mmax-mmin)**2/8)*AL*AL/PI
  print('SCALAR rho',rho.tolist(),'all footprint komp bound',bound,'admit .001',bound<=.001)
  data=[]
  for lod in [0.,.4,1.2,2.5,4.1,6.5,7.,-1.]:
   ref=[];ors=[];sc=[];ideal=[]
   for i in range(64 if lod>=0 else 256):
    t=i/64*2*PI;uv=np.array([.44+.63*np.sin(.45*t+.1),.32+.71*np.cos(.51*t+.24)])
    V=direction(np.array(.04+.91*(.5+.5*np.sin(t+.2))),np.array(.6+t*.8));L=direction(np.array(.03+.94*(.5+.5*np.cos(t*.9))),np.array(t*.6));z=lod
    if lod<0:
     uv=rng.uniform(-2,3,2);z=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
    S,hi,ho=angular_model(V,L,h_exact);H=hi*ho;mu=L[1]/PI
    b=sample(P['B'],uv,z)[0]*scale;m=rho*b
    ref.append((rho-AL*m+m*S+sample(T,uv,z)*H)*mu)
    ideal.append((rho-AL*m+m*S+K(rho,m)*H)*mu)
    rb=sample(D['rough'],uv,z)[0];mb=rho*rb/(1+AL*rb)
    ors.append((rho-AL*mb+mb*S+K(rho,mb)*H)*mu)
    mb=rho*sample(D['B'],uv,z)[0]*scale
    sc.append((rho-AL*mb+mb*S+K(rho,mb)*H)*mu)
   ref,ors,sc,ideal=map(np.array,(ref,ors,sc,ideal));n=lambda a,b:np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
   print('SCALAR_PROFILE',rho.tolist(),lod,'ordinary/coef/ideal',n(ors,ref),n(sc,ref),n(ideal,ref),'motion ordinary/coef',n(np.diff(ors,axis=0),np.diff(ref,axis=0)),n(np.diff(sc,axis=0),np.diff(ref,axis=0)),flush=True)
 print('scalar compressed bytes each map',sum(len(x) for k,x in bits.items() if k.startswith('B')),flush=True)
D0=AL-BE
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--godot',default='godot');a=p.parse_args();run(a.godot)
