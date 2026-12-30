from spectral import *
def stripe_eval(S,M,lam,kidx,k,params,am,ab,phase0,phase1,B=8):
 mel,blood,oxygen=params;cm,co,cd=pigments(lam);cb=oxygen*co+(1-oxygen)*cd
 aa=absorption(lam,*params);W0=scattering_weights(S,M,lam);L=M['L'];x=M['p'][:,0]
 # Path integral of cosine concentration along every straight segment, exact at fixed wavelength and scattering paths.
 e0=M['C'][:,0,kidx]*np.cos(phase0)-M['D'][:,0,kidx]*np.sin(phase0)
 e1=M['C'][:,1,kidx]*np.cos(phase1)-M['D'][:,1,kidx]*np.sin(phase1)
 exactA=L@aa+mel*cm*am*e0+blood*cb*ab*e1
 entry=L@aa+mel*cm*am*np.cos(phase0)*L[:,0]+blood*cb*ab*np.cos(phase1)*L[:,1]
 exitA=L@aa+mel*cm*am*np.cos(phase0+k*x)*L[:,0]+blood*cb*ab*np.cos(phase1+k*x)*L[:,1]
 uniform=L@aa
 amin=L@np.array([.10+mel*cm*(1-abs(am)),.035+blood*cb*(1-abs(ab))])
 em=mel*cm*abs(am)*k;eb=blood*cb*abs(ab)*k
 delta0=em*M['Z'][:,0]+eb*M['Z'][:,1]
 # Distance from exit is bounded by distance from entry + absolute exit displacement.
 r=np.linalg.norm(M['p'][:,:2],axis=1);delta1=delta0+r*(em*L[:,0]+eb*L[:,1])
 # Gradient bound uses only authored concentration Lipschitz; known positive layer minimum improves exponential Lipschitz.
 b0=W0*np.exp(-amin)*np.minimum(1,delta0);b1=W0*np.exp(-amin)*np.minimum(1,delta1)
 ib=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int))
 def hist(x):return np.bincount(ib,x,minlength=B)
 return [hist(W0*np.exp(-q)) for q in [exactA,entry,exitA,uniform]]+[hist(b0),hist(b1)],min(exactA)
def run_local():
 ks=[.25,1.,4.,16.];S=Skin()
 M=make_mis(S,.7,35000,stripe=ks)
 totals=np.zeros(4,int);maxv=0.;allstats=[]
 for lam in [435,555,650]:
  for p in [(.3,.5,.8),(3.,1.3,.6)]:
   for j,k in enumerate(ks):
    for am,ab in [(.10,.10),(.4,.4),(.8,.8)]:
     for phase in [0.,PI/2]:
      D,mn=stripe_eval(S,M,lam,j,k,p,am,ab,phase,phase+PI/4);E,L,X,A,B0,B1=D
      e=lambda Q:np.linalg.norm(Q-E)/max(1e-20,np.linalg.norm(E))
      accept0=B0<=.05/1.05*L;accept1=B1<=.05/1.05*X
      v0=abs(L-E)>B0+1e-12;v1=abs(X-E)>B1+1e-12
      totals+=np.array([v0.sum()+v1.sum(),accept0.sum()+accept1.sum(),(accept0&(abs(L-E)>.05*E)).sum()+(accept1&(abs(X-E)>.05*E)).sum(),2*len(E)])
      stats=[e(L),e(X),e(A),np.mean(B0/E),np.mean(B1/E)]
      allstats.append(stats)
      print('stripe',lam,p,k,am,phase,'entry/exit/mean L2',np.round(stats[:3],5),'entry/exit bound rel',np.round(stats[3:],5),'5% permit',accept0.sum(),accept1.sum(),'viols',v0.sum(),v1.sum(),'min path absorption',mn,flush=True)
 print('stripe aggregate violation/admitted/false/admission total',totals,'mean/max metrics',np.mean(allstats,0),np.max(allstats,0),flush=True)
 # Authored translational lighting/pigment comparison: data for one small neutral spectral display.
 p=(2.,1.,.6);kidx=2;k=ks[kidx];x=np.linspace(0,2*PI,32,endpoint=False)
 cols=[[],[],[]]
 for ph in x:
  V=np.zeros((3,len(LAM)))
  for j,l in enumerate(LAM):
   D,_=stripe_eval(S,M,l,kidx,k,p,.6,.6,ph,ph+PI/4)
   for q in range(3):V[q,j]=D[q].sum()
  for idx in range(3):cols[idx].append(color(V[idx],{'white':normalize_light(np.ones_like(LAM))})[0])
 img=Image.new('RGB',(900,280),(20,22,28));dr=ImageDraw.Draw(img)
 dr.text((8,8),'Synthetic spatial pigment stripes, exact along-path absorption vs local substitutes',fill=(240,240,240))
 for j,name in enumerate(['Path-integrated pigment','Local entry pigment','Local exit pigment']):
  dr.text((8,35+j*76),name,fill=(230,230,230))
  for i,xyz in enumerate(cols[j]):
   rgb=np.clip(XYZ_TO_RGB@xyz,0,1)**(1/2.2);dr.rectangle([8+i*27,52+j*76,8+i*27+26,101+j*76],fill=tuple(np.uint8(rgb*255)))
 buf=io.BytesIO();img.save(buf,format='PNG');print('IMAGE '+base64.b64encode(buf.getvalue()).decode(),flush=True)
if __name__=='__main__':run_local()
