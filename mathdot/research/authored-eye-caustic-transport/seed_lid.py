from seed import *
def lid_seed():
 E=eye();n=96
 for size in [16,32]:
  maps={a:seedmap(E,a,size) for a in [30,40,50,60,70,80,85]}
  for th,az,lid in [(35,0,(-5,2.)),(55,30,(-4,1.5)),(65,-20,(-3,2.)),(75,0,(-4,1.))]:
   a=max(x for x in maps if x<th);b=min(x for x in maps if x>th);t=(th-a)/(b-a);pm=(1-t)*maps[a]+t*maps[b]
   ref,flux=image(E,th,n=n,pow2=20,seed=919,soft=0.,lid=lid,az=az);m=mask(E,n)
   no,_=image(E,th,n=n,pow2=20,seed=919,soft=0.,az=az);dim=no*ref[m].sum()/max(1e-20,no[m].sum())
   for steps in [1,2]:
    out,stat=seed_inverse(E,th,pm,n=n,ss=2,tol=.004,steps=steps,lid=lid,az=az)
    print('seed lid',size,th,az,steps,'oracle dim',rel(dim,ref,m),'packed inverse',rel(out,ref,m),'flux error',abs(out[m].sum()/max(1e-20,ref[m].sum())-1),'true flux',flux,flush=True)
if __name__=='__main__':lid_seed()
