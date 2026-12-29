import sys
for fn in sys.argv[1:]:
 A=[]
 for l in open(fn):
  if not l.startswith('row '):print(l.strip());continue
  _,N,S,B,T,C,*v=l.split();A.append(((int(N),int(S),float(B),int(T),int(C)),list(map(float,v))))
 print(fn)
 for lab, test in [('default face>=64',lambda k:k[0]>=64 and k[2]==1 and k[3]==0),('strong blur face>=64',lambda k:k[0]>=64 and k[2]>=4 and k[3]==0),('all seam',lambda k:k[3]==0)]:
  for c in range(3):
   a=[v for k,v in A if test(k) and k[4]==c];s=[sum(v[i] for v in a) for i in range(len(a[0]))];m=[max(v[i] for v in a) for i in range(len(s))];print(lab,c,'MAE',s[10]/s[3],s[11]/s[3], 'rel %',100*(s[10]-s[11])/s[10], 'temporal rel %',100*(s[20]-s[21])/s[20],'uv max',m[6],m[7],'wins/ties/losses',s[16:19])
 print('all rows tests',sum(v[3] for k,v in A), 'taps',sum(v[0] for k,v in A), 'cross',sum(v[1] for k,v in A), 'branch mismatch',sum(v[2] for k,v in A))
 for border in range(3):
  rows=[(k,v) for k,v in A if k[3]==0 and k[4]==border];q=sum(v[3] for k,v in rows);o=sum(v[10] for k,v in rows);f=sum(v[11] for k,v in rows);selected=0;h=0;dsel=0;dtotal=0;tO=tF=tH=0
  for (N,S,B,T,C),v in rows:
   s=2*B*(4 if S==32 else 2)/N;bound=N/2*s*s/(1+s)
   use=bound>=.5;selected+=use;dsel+=bool(use and B==1);dtotal+=B==1;h+=v[11 if use else 10];tO+=v[20];tF+=v[21];tH+=v[21 if use else 20]
  print(border,selected,'of',len(rows),'default selected',dsel,dtotal,'old exact hybrid',o/q,f/q,h/q,'improvement',100*(o-h)/o,'temporal improvement',100*(tO-tH)/tO)
