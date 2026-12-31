"""Display-space moving camera/light diagnostic of actual small Cycles frames."""
from compare import *
def motion(p):
 names=['skin','sheen_0.3','straight','curved']
 for n in names:
  R=np.array([comp(rgba(p/('motion_%d_curved.png'%k))) for k in range(5)])
  A=np.array([comp(rgba(p/('motion_%d_'%k+n+'.png'))) for k in range(5)])
  print('MOTION',n,'sequence rms',norm(A,R),'adjacent error',norm(np.diff(A,axis=0),np.diff(R,axis=0)))
 out=Image.new('RGB',(5*192,4*192+4*22),(24,26,30));d=ImageDraw.Draw(out)
 for i,n in enumerate(names):
  y=i*214;d.text((6,y+4),n,fill='white')
  for k in range(5):
   A=comp(rgba(p/('motion_%d_'%k+n+'.png')));out.paste(Image.fromarray(encode(A)),(k*192,y+22))
 b=io.BytesIO();out.save(b,format='JPEG',quality=84,subsampling=0,optimize=True);print('MOTION_SHEET',base64.b64encode(b.getvalue()).decode())
if __name__=='__main__':motion(Path(sys.argv[1]))
