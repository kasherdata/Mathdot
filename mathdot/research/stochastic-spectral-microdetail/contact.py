import numpy as np
from PIL import Image,ImageDraw
import microdetail_corrected as M
names=['wood_floor','fabric_leather_01','denim_fabric','rock_04']
cols=['source','low base','normal noise','RPN exemplar','exemplar16','wave128 full','wave128 height']
S=128;scale=2;tile=S*scale;left=170;top=38
im=Image.new('RGB',(left+len(cols)*tile,top+len(names)*(tile+12)),(28,28,30));draw=ImageDraw.Draw(im)
for j,c in enumerate(cols):draw.text((left+j*tile+5,10),c,fill='white')
y,x=np.mgrid[:S,:S];xy=np.stack((x,y),-1)
for i,name in enumerate(names):
 a=M.R.public(name);train=[M.residual(a[y0:y0+S,x0:x0+S]) for x0,y0 in [(0,0),(512,0),(0,512),(512,512)]];Q=a[256:384,256:384];base=M.R.resize(M.R.astc(M.R.mip(M.R.mip(Q)),6,True)[0],S)
 W,_=M.fit(train,128,rank=3,physical=False);W,_=M.wave_pack(W);H,_=M.fit(train,128,rank=3,physical=True);H,_=M.wave_pack(H)
 mats=[Q,base,M.compose(base,M.normal_noise(train,601)),M.compose(base,M.rpn(train[0],603)),M.compose(base,M.small_exemplar(train[0],16,605)[0]),M.compose(base,M.wave_discrete(W,xy,607)),M.compose(base,M.wave_discrete(H,xy,607))]
 draw.text((4,top+i*(tile+12)+30),name,fill='white')
 for j,m in enumerate(mats):
  rgb=M.R.shade(m,.68);rgb=M.R.srgb(np.clip(rgb,0,1));img=Image.fromarray(np.rint(rgb*255).astype(np.uint8)).resize((tile,tile),Image.Resampling.NEAREST)
  im.paste(img,(left+j*tile,top+i*(tile+12)))
im.save('contact.png')
