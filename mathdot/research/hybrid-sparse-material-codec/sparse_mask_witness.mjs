// Exact 4x4-group sparse coordinate stream, no file/network access.
let rng=0x94ddce21;function rnd(){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/4294967296}
function pop(x){x>>>=0;let c=0;while(x){x&=x-1;c++}return c}
function pack(q,b){let a=new Uint32Array(Math.ceil(q.length*b/32));for(let i=0;i<q.length;i++){let p=i*b,j=p>>>5,k=p&31;a[j]|=q[i]<<k;if(k+b>32)a[j+1]|=q[i]>>>(32-k)}return a}
function read(q,p,b){let j=p>>>5,k=p&31,x=q[j]>>>k;if(k+b>32)x|=q[j+1]<<(32-k);return x&((1<<b)-1)}
let results={},tests=0,violations=0;
for(let s of [4,8,16])for(let b of [3,4])for(let type of ['empty','single','cluster','random-6pct','random-15pct','random-30pct','full']){
 let key=s+'-'+b+'-'+type,g=s/4,K=(1<<(b-1))-1,count=0,bytes=0,flat=0,max=0,min=1e9;
 for(let t=0;t<300;t++){
  let q=new Int16Array(s*s),cx=Math.floor(rnd()*s),cy=Math.floor(rnd()*s);
  for(let y=0;y<s;y++)for(let x=0;x<s;x++){
   let i=y*s+x,active=type==='full'||(type==='single'&&x===cx&&y===cy)||(type==='cluster'&&Math.abs(x-cx)<=1&&Math.abs(y-cy)<=2)||(type.startsWith('random')&&rnd()<Number(type.split('-')[1].replace('pct',''))/100);
   if(active){let z=Math.floor(rnd()*2*K);q[i]=z<K?z-K:z-K+1}
  }
  let outer=0,records=[],stream=[];
  for(let gy=0;gy<g;gy++)for(let gx=0;gx<g;gx++){
   let mask=0,vals=[];
   for(let iy=0;iy<4;iy++)for(let ix=0;ix<4;ix++){
    let p=(gy*4+iy)*s+gx*4+ix;if(q[p]!==0){mask|=1<<(iy*4+ix);vals.push(q[p]+K)}
   }
   if(mask){outer|=1<<(gy*g+gx);records.push((mask|(stream.length<<16))>>>0);stream.push(...vals)}
  }
  let packed=pack(stream,b);let meta=4+4*records.length;
  let flatMeta=Math.ceil(s*s/32)*4+Math.ceil(Math.ceil(s*s/32)/4)*4;
  bytes+=meta+packed.byteLength;flat+=flatMeta+packed.byteLength;count+=stream.length;max=Math.max(max,meta);min=Math.min(min,meta);
  for(let p=0;p<q.length;p++){
   let x=p%s,y=Math.floor(p/s),gg=Math.floor(y/4)*g+Math.floor(x/4),u=(y%4)*4+x%4,actual=0;
   if(outer&(1<<gg)){let rec=records[pop(outer&((1<<gg)-1))],mask=rec&65535;if(mask&(1<<u)){let rank=(rec>>>16)+pop(mask&((1<<u)-1));actual=read(packed,rank*b,b)-K}}
   tests++;if(actual!==q[p])violations++;
  }
 }
 results[key]={mean_corrected:count/300,mean_hier_bytes:bytes/300,mean_flat_bytes:flat/300,meta_min:min,meta_max:max}
}
if(violations)throw Error('decode mismatch');
console.log(JSON.stringify({tests,violations,results}))
