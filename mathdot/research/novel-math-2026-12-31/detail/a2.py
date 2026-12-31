from cmp import *
def sv(a,f,z=1):Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8)).resize((a.shape[1]*z,a.shape[0]*z),Image.NEAREST).save(f)
for v in('far','near'):
  for H in(1080,2160):
    P=f'o/{v}{H}_';ss=4 if v=='near' and H==2160 else 8;r=load(P+'ref.png',ss);print(v,H)
    for n in['tri0.7','tri0.5','tri0.25','tri0.12']:
      d=np.abs(load(P+n+'.png',ss)-r).max(-1);print('  %-8s changed>8: %6d px  >20: %6d px'%(n,(d>8).sum(),(d>20).sum()))
    s=0
    for i in range(24):
      a=load(P+f'sun{i}.png',4)/255;s=s+np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
    s/=24;s=255*np.where(s<.0031308,s*12.92,1.055*s**(1/2.4)-.055);np.save(P+'sunref.npy',s);sv(s,P+'S_ref.png')
    for m in(2,8,15,38):
      a=load(P+f'sh{m}.png',4);sv(a,P+f'S_{m}.png');d=np.abs(a-s).max(-1);print('  shadow %2d mm changed>8: %6d px  >20: %6d px'%(m,(d>8).sum(),(d>20).sum()))
