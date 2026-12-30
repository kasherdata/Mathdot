// Atlas same-native-tile filter geometry witness. Mathematical bilinear model, not GPU sampler.
let st=0x4173bdac;function rnd(){st=(Math.imul(st,1664525)+1013904223)>>>0;return st/4294967296}
function mix(a,b,t){return a+(b-a)*t}
let out={};
for(let N of [1,2,4,8,16,32,64,128])for(let B of [4,8]){
 const s=Math.min(N,16),S=Math.max(s,B),n=N/s,grid=n*n,arr=Array.from({length:N*N},rnd);
 let atlas=new Float64Array(S*grid*S);
 for(let gy=0;gy<n;gy++)for(let gx=0;gx<n;gx++){let j=gy*n+gx;for(let y=0;y<S;y++)for(let x=0;x<S;x++)atlas[y*S*grid+j*S+x]=arr[(gy*s+Math.min(y,s-1))*N+gx*s+Math.min(x,s-1)]}
 function address(x,y){x=((x%N)+N)%N;y=((y%N)+N)%N;return {idx:Math.floor(y/s)*n+Math.floor(x/s),lx:x%s,ly:y%s,v:arr[y*N+x]}}
 function at(x,y){x=Math.min(S*grid-1,Math.max(0,x));y=Math.min(S-1,Math.max(0,y));return atlas[y*S*grid+x]}
 let accepted=0,same=0,unsafe=0,maxerr=0,wrong=0;
 for(let i=0;i<10000;i++){
  const u=rnd()*6-3,v=rnd()*6-3,p=u*N-.5,q=v*N-.5,x=Math.floor(p),y=Math.floor(q),fx=p-x,fy=q-y;
  let a=address(x,y),b=address(x+1,y),c=address(x,y+1),d=address(x+1,y+1),ref=mix(mix(a.v,b.v,fx),mix(c.v,d.v,fx),fy);
  if(a.idx!==b.idx||a.idx!==c.idx||a.idx!==d.idx)continue;same++;
  let contiguous=b.lx===a.lx+1&&b.ly===a.ly&&c.lx===a.lx&&c.ly===a.ly+1&&d.lx===a.lx+1&&d.ly===a.ly+1;
  let ax=a.idx*S+a.lx,ay=a.ly,actual=mix(mix(at(ax,ay),at(ax+1,ay),fx),mix(at(ax,ay+1),at(ax+1,ay+1),fx),fy),e=Math.abs(actual-ref);
  if(contiguous){accepted++;maxerr=Math.max(maxerr,e)}else{unsafe++;if(e>1e-12)wrong++}
 }
 out[N+'-'+B]={tests:10000,same,accepted,noncontiguous_refused:unsafe,maxerr,unguarded_wrong:wrong}
}
console.log(JSON.stringify(out))
