from cmp import *
for v in('far','near'):
  for H in(1080,2160):
    P=f'o/{v}{H}_';ss=4 if v=='near' and H==2160 else 8
    r=load(P+'ref.png',ss);h,w,_=r.shape
    # object mask: all three things by diff against heavy change is messy; use boxes = whole crop, normalised to object pixels ~
    lo=load(P+'tri0.06.png',ss)
    print(v,H,w,h)
    for n in['tex1024','tex512','tex256','tex128','tex64','tri0.5','tri0.25','tri0.12','tri0.06']:
      d=np.abs(load(P+n+'.png',ss)-r).max(-1);print('  %-8s changed>8: %6d px  >20: %6d px  worst %.0f'%(n,(d>8).sum(),(d>20).sum(),d.max()))
