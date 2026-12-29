import struct,collections
p=open('fixture.spv','rb').read();w=struct.unpack('<%dI'%(len(p)//4),p);types={};counts=collections.Counter();i=5
while i<len(w):
 n,op=w[i]>>16,w[i]&65535;a=w[i+1:i+n]
 if op==22:types[a[0]]=a[1]
 if op in (129,131,133,136,115):counts[op,types.get(a[0],str(a[0]))]+=1
 i+=n
print(types,counts)
