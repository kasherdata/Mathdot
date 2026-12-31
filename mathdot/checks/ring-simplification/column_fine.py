import sys;src=open('column.py').read().split("if __name__")[0];exec(src)
names=['Dots\' column: 65,536 triangles','Godot today: 65,536','Points may move: 65,536','Points may move + normal map: 16,384','Plain column + normal map: 2,048','Very fine column: 2.1 million']
for m in (0,1):
 lib.set_motif(m);s=A.seam_bank(m,256);fine=[A.chart(k,m,256,seams=s) for k in range(4)];VF=weld(fine)
 M=512;sb=A.seam_bank(m,M);tri=[]
 for k in range(4):
  c=A.chart(k,m,M,seams=sb);tri.append(c[0][c[1],:6].astype(np.float32));del c
 a=np.concatenate(tri);del tri;z=np.zeros(len(a),np.int32);assert lib.set_mesh(5,a.ctypes.data,z.ctypes.data,len(a))>0;print('true',len(a));del a
 refs=[render(5,p,256) for p in views]
 c=weld([A.chart(k,m,16,0,A.seam_bank(m,16,0)) for k in range(4)])
 L=[(weld(dots(fine,16384)),1),(sel(*VF,65536,GW),1),(upd(*VF,65536),1),(upd(*VF,16384),0),(c,0)]
 show('Dots source 524k itself',VF,refs)
 for n,(q,k) in zip(names,L):show(n,q,refs,k)
 show('Dots + normal map',L[0][0],refs,0)
 if m==0:
  p=views[1];S=480;ims=[]
  for q,k in L:
   put(k,q);ims.append(render(k,p,S)[0])
  ims.append(render(5,p,S)[0])
  O=Image.new('RGB',(3*S+16,2*(S+34)),(22,25,29));dr=ImageDraw.Draw(O);f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19)
  for i,(im,n) in enumerate(zip(ims,names)):
   x=(i%3)*(S+8);y=(i//3)*(S+34);O.paste(Image.fromarray(np.uint8(np.clip(display(im)*255+.5,0,255))),(x,y+30));dr.text((x+6,y+4),n,fill='white',font=f)
  O.save('column-comparison.jpg',quality=92)
