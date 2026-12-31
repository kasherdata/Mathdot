import numpy as np,sys
D=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4);En=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
rd=lambda p,s:np.fromfile('/tmp/m18/o/'+p,np.uint8).reshape(360*s,640*s,3)/255
def tr(m,s,k):a=D(rd('truth_%s_%s_%d.rgb'%(m,s,k),4));return En(a.reshape(360,4,640,4,3).mean((1,3)))
if __name__=='__main__':
  for s in '01':
    for m in('slide','walk','turn','still'):
        o={};T=[tr(m,s,k) for k in(42,43,44)]
        for a in('old','new'):
            for x in('box','fit'):
                E=[rd('%s_%s_%s_%s_%d.rgb'%(a,m,s,x,k),1)-t for k,t in zip((42,43,44),T)];h=lambda e:-10*np.log10((e[8:-8,8:-8]**2).mean());o[a,x]=(round(np.mean([h(e) for e in E]),2),round(np.mean([h(E[i+1]-E[i]) for i in(0,1)]),2))
        print('shadows' if s=='1' else 'plain  ',m,o)
