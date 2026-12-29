import sys
for fn in sys.argv[1:]:
 A=[]
 for l in open(fn):
  if not l.startswith('row '):print(l.strip());continue
  _,RC,B,T,M,P,W,*v=l.split();A.append(((int(RC),int(B),float(T),int(M),int(P),int(W)),list(map(int,v))))
 print(fn,'rows',len(A),'total n',sum(v[0] for k,v in A),'bad',sum(v[-1] for k,v in A))
 for rc in [2,3,4]:
  for mode in range(6):
   a=[v for k,v in A if k[0]==rc and k[1]==8 and k[3]==mode and k[2]==.01 and k[5]==32];s=list(map(sum,zip(*a)));n,base,read,blocks,omit,hard,hr,w,wb,wm,wr,wh,gl,cl,gw,cw,bad=s
   print(rc,mode,'global lanes/waves%',round(100*gl/n,2),round(100*gw/w,2),'chunk lanes/waves%',round(100*cl/n,2),round(100*cw/w,2),'block lane/wave load savings%',round(100*(base-read)/base,2),round(100*(wb-wr)/wb,2),'hard lanes%',round(100*hard/n,2))
