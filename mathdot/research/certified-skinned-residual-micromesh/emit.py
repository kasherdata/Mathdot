from analyze import *
def pack_file(q,bits,allowed,lo,sc):
 Qall=q[:(N+1)**2].reshape(N+1,N+1,3);caps=q[-2:];step=B//2 if 2 in allowed else B
 control=Qall[::step,::step].astype('<u2');metadata=bytearray();data=bytearray()
 for a in range(0,N,B):
  for b in range(0,N,B):
   uu=B+int(a+B==N);vv=B+int(b+B==N);Q=Qall[a:a+B+1,b:b+B+1]
   opts=[(0,[bits if np.any(Q[:uu,:vv,k]) else 0 for k in range(3)],Q[:uu,:vv])]
   for mode in allowed:
    r=(Q-predictor(Q,mode))[:uu,:vv];opts.append((mode,sw(r),r))
   mode,width,r=min(opts,key=lambda x:((uu*vv*sum(x[1])+31)//32*4,x[0]))
   data.extend(b'') # data aligned by payload
   metadata.extend(struct.pack('<IBBBB',len(data),*width,mode));data.extend(payload(r,width))
 lo=np.pad(np.ravel(lo),(0,3-np.size(lo))).astype('<f4');sc=np.pad(np.ravel(sc),(0,3-np.size(sc)),constant_values=1).astype('<f4')
 return struct.pack('<IIII',N,B,step,bits)+lo.tobytes()+sc.tobytes()+control.tobytes()+bytes(metadata)+bytes(data)+b'\0'*4+caps.astype('<u2').tobytes()
jobs=open('stream_jobs.txt','w')
for r in map(json.loads,open('guard_anchor.jsonl')):
 if r['tier']!='high':continue
 k,s=r['kind'],r['seed'];d=generate(k,s);data=[]
 qp,_,lp,sp=quant(d['P'],14);qm,_,lm,sm=quant(d['D'],12);qw=np.rint(d['W']*((1<<14)-1)).astype(np.int64)
 data=[('position',qp,14,3,lp,sp),('morph',qm,12,3,lm,sm),('weight',qw,14,1,np.array([0]),np.array([1]))]
 for name in ['N','T','N1','T1']:
  q,_=octencode(d[name]);data.append((name,q,16,2,np.array([-1,-1]),np.array([2,2])))
 total=0;details=[]
 for name,q,bits,channels,lo,sc in data:
  info=stream(q,bits,channels);total+=info['selected'];details.append(dict(name=name,**info))
  if info['mode']!='patch':continue
  b=min(info['options'],key=lambda x:x['bytes']);qq=q.reshape(len(q),channels);qq=np.column_stack([qq,np.zeros((len(q),3-channels),int)])
  p=pack_file(qq,bits,b['allowed'],lo,sc);assert len(p)==info['selected']
  base=f'{k}_{s}_{name}'
  open(base+'.pack','wb').write(p);open(base+'.q','wb').write(struct.pack('<II',bits,channels)+qq.astype('<u2').tobytes())
  print(base+'.pack',base+'.q',file=jobs)
 print(json.dumps(dict(kind=k,seed=s,stream_bytes=total,expected=r['total']-(4*len(qp)+(2*len(qp)+7)//8),details=details)),flush=True)
