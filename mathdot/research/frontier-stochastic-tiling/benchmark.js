// Original CPU experiment; no game assets or external source code.
const N=32, GRID=Number(process.argv[2]||48), OUT=192;
const hash=(x,y,s)=>{let h=Math.imul(x,0x9e3779b1)^Math.imul(y,0x85ebca77)^s;h^=h>>>16;h=Math.imul(h,0x7feb352d);h^=h>>>15;h=Math.imul(h,0x846ca68b);return (h^(h>>>16))>>>0};
const rnd=(x,y,s)=>hash(x,y,s)/4294967296;
const mod=(x,n)=>((x%n)+n)%n;
const smooth=t=>t*t*(3-2*t);
const clamp=x=>Math.max(0,Math.min(1,x));
function sampleArray(arr,x,y,n=N){let ix=Math.floor(x),iy=Math.floor(y),u=x-ix,v=y-iy;const get=(i,j)=>arr[mod(j,n)*n+mod(i,n)];let a=get(ix,iy),b=get(ix+1,iy),c=get(ix,iy+1),d=get(ix+1,iy+1);return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v;}
function gen(f,seed){
 let a=Array(N*N),r=Array(N*N);for(let y=0;y<N;y++)for(let x=0;x<N;x++)r[y*N+x]=rnd(x,y,seed);
 for(let y=0;y<N;y++)for(let x=0;x<N;x++){
  let b=(dx,dy)=>r[mod(y+dy,N)*N+mod(x+dx,N)],v;
  if(f==='sand')v=.48+.31*(b(0,0)-.5)+.10*(b(1,0)+b(0,1)-1);
  else if(f==='grain')v=.50+.37*(b(0,0)*.30+b(0,1)*.25+b(0,-1)*.25+b(0,2)*.10+b(0,-2)*.10-.5)+.10*Math.sin(2*Math.PI*x/8);
  else if(f==='moss')v=.49+.42*((b(0,0)+b(1,0)+b(-1,0)+b(0,1)+b(0,-1))/5-.5)+.10*(b(0,0)-.5);
  else if(f==='brick'){let row=Math.floor(y/8),mortar=mod(y,8)===0||mod(x+(row%2)*8,16)===0;v=mortar?.18:.70+.09*(b(0,0)-.5);}
  else {let mark=(x>=8&&x<=10&&y>=6&&y<=25)||(y>=23&&y<=25&&x>=8&&x<=23);v=mark?.06:.78+.07*(b(0,0)-.5);}
  a[y*N+x]=v;
 }
 let mean=a.reduce((s,x)=>s+x,0)/a.length;
 return {a,mean};
}
function evaluate(ex,x,y,seed,method){
 if(method===0)return sampleArray(ex.a,x,y);
 let gx=Math.floor(x/GRID),gy=Math.floor(y/GRID),u=smooth(x/GRID-gx),v=smooth(y/GRID-gy),w=[(1-u)*(1-v),u*(1-v),(1-u)*v,u*v],total=0,n=0;
 for(let k=0;k<4;k++){let i=gx+(k&1),j=gy+(k>>1),h=hash(i,j,seed);let dx=h%N,dy=(h>>>16)%N;let z=sampleArray(ex.a,x+dx,y+dy)-ex.mean;total+=w[k]*z;n+=w[k]*w[k];}
 return ex.mean+total/(method===1?1:Math.sqrt(n));
}
function stats(a){let n=a.length,m=a.reduce((s,x)=>s+x,0)/n;return {mean:m,sd:Math.sqrt(a.reduce((s,x)=>s+(x-m)**2,0)/n),clip:a.filter(v=>v<0||v>1).length/n,dark:a.filter(v=>v<.3).length/n}}
function corr(a,n,d,axis){let sa=0,sb=0,saa=0,sbb=0,sab=0,l=0;for(let y=0;y<n-(axis?d:0);y++)for(let x=0;x<n-(!axis?d:0);x++){let v=a[y*n+x],w=a[(y+(axis?d:0))*n+x+(!axis?d:0)];sa+=v;sb+=w;saa+=v*v;sbb+=w*w;sab+=v*w;l++}return (sab-sa*sb/l)/Math.sqrt((saa-sa*sa/l)*(sbb-sb*sb/l))}
function footprint(ex,x,y,seed,m,scale,angle,n){let sum=0,c=Math.cos(angle),s=Math.sin(angle);for(let i=0;i<n;i++)for(let j=0;j<n;j++){let u=(i+.5-n/2)/n*scale,v=(j+.5-n/2)/n*scale*.33;sum+=evaluate(ex,x+c*u-s*v,y+s*u+c*v,seed,m)}return sum/(n*n);}
function trial(seed,f){
 let ex=gen(f,seed),source=[];for(let y=0;y<N*2;y++)for(let x=0;x<N*2;x++)source.push(sampleArray(ex.a,x/2+.25,y/2+.25));let src=stats(source),rows=[];
 for(let m=0;m<3;m++){let out=[],seam=0,off=0,seamMax=0,offMax=0,n=0,edge=0;
  for(let y=0;y<OUT;y++)for(let x=0;x<OUT;x++)out.push(evaluate(ex,x+.25,y+.25,seed^0x12ab,m));
  for(let i=0;i<600;i++){let y=rnd(i,10,seed)*OUT,xx=(1+i%3)*GRID;let a=Math.abs(evaluate(ex,xx-.001,y,seed^0x12ab,m)-evaluate(ex,xx+.001,y,seed^0x12ab,m));let b=Math.abs(evaluate(ex,xx+17.4-.001,y,seed^0x12ab,m)-evaluate(ex,xx+17.4+.001,y,seed^0x12ab,m));seam+=a*a;off+=b*b;seamMax=Math.max(seamMax,a);offMax=Math.max(offMax,b)}
  for(let y=0;y<OUT;y++)for(let x=0;x<OUT-1;x++){let a=out[y*OUT+x],b=out[y*OUT+x+1];edge+=(a-b)**2;n++;}
  let inter=0,union=0; for(let y=0;y<OUT;y++)for(let x=0;x<OUT;x++){let a=out[y*OUT+x]<.3,b=evaluate(ex,x+.25,y+.25,seed^0x12ab,0)<.3;inter+=a&&b;union+=a||b;}
  let e0=0,e4=0,t0=0,t4=0,conv=0,errNorm=0,nt=0;
  for(let k=0;k<20;k++){let x=rnd(k,11,seed)*OUT,y=rnd(k,12,seed)*OUT,angle=rnd(k,13,seed)*Math.PI*2,scale=1+7*rnd(k,14,seed),prev=null;
   for(let j=0;j<8;j++){let px=x+j*.29,py=y+j*.11,rr=footprint(ex,px,py,seed^0x12ab,m,scale,angle,16),r2=footprint(ex,px,py,seed^0x12ab,m,scale,angle,24),a=evaluate(ex,px,py,seed^0x12ab,m),b=footprint(ex,px,py,seed^0x12ab,m,scale,angle,4);conv=Math.max(conv,Math.abs(rr-r2));rr=r2;e0+=(a-rr)**2;e4+=(b-rr)**2;errNorm+=rr*rr;nt++;
    if(prev){t0+=(a-prev[0]-rr+prev[2])**2;t4+=(b-prev[1]-rr+prev[2])**2;}prev=[a,b,rr];
   }
  }
  rows.push({method:m,maskIoU:union?inter/union:null,...stats(out),repeat:[corr(out,OUT,N,0),corr(out,OUT,N,1)],gridRepeat:[corr(out,OUT,GRID,0),corr(out,OUT,GRID,1)],edgeRMS:Math.sqrt(edge/n),seamRMS:Math.sqrt(seam/600),interiorRMS:Math.sqrt(off/600),seamMax,offMax,footprint:{n:nt,refConv:conv,pointRMS:Math.sqrt(e0/nt),grid4RMS:Math.sqrt(e4/nt),pointTemporal:Math.sqrt(t0/140),grid4Temporal:Math.sqrt(t4/140)}});
 }
 return {seed,f,source:src,rows};
}
const families=['sand','grain','moss','brick','mark'],seeds=process.argv[3]==='heldout'?[572653,123993,872164,512419]:[57241,72863,99172,143091];let results=seeds.flatMap(seed=>families.map(f=>trial(seed,f)));
console.log(JSON.stringify({N,GRID,OUT,results},null,2));
