// Independent reproduction/diagnostic of Mathdot's existing synthetic model.
// Original source anchors: frontier-stochastic-tiling/benchmark.js @bf6c9467
// (blob7952dee4b04c4d4af03faacbdbb8ec9ead48030f).
// No engine, GPU, or external data. Node.js.
const seeds=[57241,72863,99172,143091,572653,123993,872164,512419],N=32;
const hash=(x,y,s)=>{let h=Math.imul(x,0x9e3779b1)^Math.imul(y,0x85ebca77)^s;h^=h>>>16;h=Math.imul(h,0x7feb352d);h^=h>>>15;h=Math.imul(h,0x846ca68b);return(h^(h>>>16))>>>0};
const rnd=(x,y,s)=>hash(x,y,s)/4294967296,mod=x=>(x%32+32)%32,smooth=t=>t*t*(3-2*t);
function offsets(x,y,s){return Array.from({length:4},(_,k)=>{let h=hash(x+(k&1),y+(k>>1),s^0x12ab);return[h%N,(h>>>16)%N]})}
function dist(v){v=mod(v);return Math.min(v,N-v)}
const hashCounts=[];
for(const n of [4,12,128]){
  let p=0,dup=0,near1=0,near2=0,cd=0,c1=0,c2=0,cells=0;
  const hist=new Uint32Array(1024);
  for(const s of seeds)for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    cells++;const ts=offsets(x,y,s);let d=false,f=false,g=false;
    for(let i=0;i<4;i++)for(let j=i+1;j<4;j++){
      const vx=mod(ts[j][0]-ts[i][0]),vy=mod(ts[j][1]-ts[i][1]),r=Math.max(dist(vx),dist(vy));
      hist[vy*N+vx]++;p++;
      if(r===0){dup++;d=true}if(r<=1){near1++;f=true}if(r<=2){near2++;g=true}
    }cd+=d;c1+=f;c2+=g;
  }
  hashCounts.push({n,cells,p,dup,near1,near2,cd,c1,c2,histMin:Math.min(...hist),histMax:Math.max(...hist),uniqueShift:hist.filter(x=>x>0).length});
}
// Exactly the original three stochastic-family formulas, then the
// actual output's .25 bilinear phase. No brick/mark; known invalid.
function make(f,s){
  const r=Array.from({length:N*N},(_,i)=>rnd(i%N,Math.floor(i/N),s)),a=Array(N*N);
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
    const b=(dx,dy)=>r[mod(y+dy)*N+mod(x+dx)];let v;
    if(f==='sand')v=.48+.31*(b(0,0)-.5)+.10*(b(1,0)+b(0,1)-1);
    else if(f==='grain')v=.50+.37*(b(0,0)*.30+b(0,1)*.25+b(0,-1)*.25+b(0,2)*.10+b(0,-2)*.10-.5)+.10*Math.sin(2*Math.PI*x/8);
    else v=.49+.42*((b(0,0)+b(1,0)+b(-1,0)+b(0,1)+b(0,-1))/5-.5)+.10*(b(0,0)-.5);
    a[y*N+x]=v;
  }
  const mean=a.reduce((s,x)=>s+x,0)/a.length,get=(x,y)=>a[mod(y)*N+mod(x)];
  const v=Array.from({length:N*N},(_,i)=>{let x=i%N,y=Math.floor(i/N);return (.75*get(x,y)+.25*get(x+1,y))*.75+(.75*get(x,y+1)+.25*get(x+1,y+1))*.25-mean});
  const C=new Float64Array(1024);
  for(let dy=0;dy<N;dy++)for(let dx=0;dx<N;dx++){
    let sum=0;
    for(let y=0;y<N;y++)for(let x=0;x<N;x++)sum+=v[y*N+x]*v[mod(y+dy)*N+mod(x+dx)];
    C[dy*N+dx]=sum/1024;
  }return{C,v,mean};
}
const out=[];
for(const f of ['sand','grain','moss']){
  const rows=[];
  for(const s of seeds){
    const {C,v,mean}=make(f,s);
    let cnt=0,deviate10=0,deviate25=0,deviate50=0,refuse=0,pairs=0,pairAbove25=0,pairAbove50=0,absSum=0,min=Infinity,max=-Infinity,meanRatio=0;
    const powers=[0,0,0],at=[0,0,0],clips=[0,0,0];
    for(let gy=0;gy<12;gy++)for(let gx=0;gx<12;gx++){
      const ts=offsets(gx,gy,s),ks=[];
      for(let i=0;i<4;i++)for(let j=i+1;j<4;j++){
        const rho=C[mod(ts[j][1]-ts[i][1])*N+mod(ts[j][0]-ts[i][0])]/C[0];
        ks.push([i,j,rho]);pairs++;pairAbove25+=Math.abs(rho)>.25;pairAbove50+=Math.abs(rho)>.5;
      }
      for(let iy=0;iy<16;iy++)for(let ix=0;ix<16;ix++){
        const u=smooth((ix+.25)/16),w=smooth((iy+.25)/16),W=[(1-u)*(1-w),u*(1-w),(1-u)*w,u*w],sq=W.reduce((a,z)=>a+z*z,0);
        let V=sq;
        for(const [i,j,r]of ks)V+=2*W[i]*W[j]*r;
        const ratio=V/sq;
        min=Math.min(min,ratio);max=Math.max(max,ratio);meanRatio+=ratio;absSum+=Math.abs(1-ratio);
        deviate10+=Math.abs(1-ratio)>.10;deviate25+=Math.abs(1-ratio)>.25;deviate50+=Math.abs(1-ratio)>.50;refuse+=V<.25;cnt++;
        let z=0;
        for(let k=0;k<4;k++)z+=W[k]*v[mod(gy*16+iy+ts[k][1])*N+mod(gx*16+ix+ts[k][0])];
        // Candidate guard: Gmax=2; refusal falls back to existing method.
        const vv=[z,z/Math.sqrt(sq),V<.25?z/Math.sqrt(sq):z/Math.sqrt(V)];
        for(let k=0;k<3;k++){at[k]+=vv[k];powers[k]+=vv[k]*vv[k];clips[k]+=vv[k]+mean<0||vv[k]+mean>1}
      }
    }
    rows.push({s,cnt,pairs,pairAbove25,pairAbove50,deviate10,deviate25,deviate50,refuse,min,max,meanRatio:meanRatio/cnt,meanAbs:absSum/cnt,sourceSD:Math.sqrt(C[0]),observedSdRat:powers.map((z,i)=>Math.sqrt(z/cnt-(at[i]/cnt)**2)/Math.sqrt(C[0])),clips});
  }
  out.push({f,rows});
}
console.log(JSON.stringify({hashCounts,out},null,2));
