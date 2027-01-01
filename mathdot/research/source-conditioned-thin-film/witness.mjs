const L=Array.from({length:401},(_,i)=>380+i);
const bell=(l,m,a,b)=>Math.exp(-.5*((l-m)*(l<m?a:b))**2);
const xyz=L.map(l=>[1.056*bell(l,599.8,.0264,.0323)+.362*bell(l,442,.0624,.0374)-.065*bell(l,501.1,.049,.0382),.821*bell(l,568.8,.0213,.0247)+.286*bell(l,530.9,.0613,.0322),1.217*bell(l,437,.0845,.0278)+.681*bell(l,459,.0385,.0725)]);
const matrix=[[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.204,1.057]];
const rgb=matrix.map(row=>xyz.map(v=>v.reduce((s,x,i)=>s+x*row[i],0)));
for(let c=0;c<3;c++){const sum=rgb[c].reduce((a,b)=>a+b,0);rgb[c]=rgb[c].map(x=>x/sum)}
const white=new Array(L.length).fill(1);
const integ=(p,r=white)=>rgb.map(c=>c.reduce((s,x,i)=>s+x*p[i]*r[i],0));
const clamp=x=>Math.max(0,Math.min(1,x));
const srgb=x=>{x=clamp(x);return x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;};
// Authored Planckian spectrum, scale by max incident RGB channel (same peak channel exposure).
const planck=T=>{const p=L.map(l=>1/((l/550)**5*Math.expm1(14387768.77/(l*T))));const max=Math.max(...integ(p));return p.map(x=>x/max)};
const pairs=[["bubble",1.33,1.0],["oil-water",1.46,1.33],["oxide-dielectric-proxy",2.10,1.55],["lacquer-dielectric-proxy",1.65,2.15]];
const reference=(th,n1,n2,c)=>{const s2=1-c*c,cf=Math.sqrt(1-s2/(n1*n1)),cb=Math.sqrt(1-s2/(n2*n2));const ap=(n1*c-cf)/(n1*c+cf),bp=(n2*cf-n1*cb)/(n2*cf+n1*cb),as=(c-n1*cf)/(c+n1*cf),bs=(n1*cf-n2*cb)/(n1*cf+n2*cb);return L.map(l=>{const phase=Math.cos(4*Math.PI*n1*th*cf/l);const r=(a,b)=>(a*a+b*b+2*a*b*phase)/(1+a*a*b*b+2*a*b*phase);return .5*(r(ap,bp)+r(as,bs))});};
const temps=[1900,2150,2600,3200,3600,4500,5500,6200,8000,10000];
// Established lookup in reciprocal temperature with five explicit blackbody nodes. This averages linear radiance, not an inferred SPD.
const bakeTemps=[1800,2600,4000,6500,11000], bake=bakeTemps.map(T=>planck(T));
const seq=temps.map(T=>{let k=0;while(k<bakeTemps.length-2&&T>bakeTemps[k+1])k++;const a=(1/T-1/bakeTemps[k])/(1/bakeTemps[k+1]-1/bakeTemps[k]);return {T,p:planck(T),k,a}});
const r_weights=spec=>rgb.map(c=>c.map((w,i)=>w*spec[i]));
const weights=[r_weights(white),...bake.map(r_weights),...seq.map(x=>r_weights(x.p))];
const lights=seq.map(x=>integ(x.p));const bakedlights=bake.map(x=>integ(x));
function sum(w,r){let x=0;for(let i=0;i<r.length;i++)x+=w[i]*r[i];return x}
const per=[];for(const [name,n1,n2] of pairs){
 const stats=seq.map(()=>({n:0,rms:[0,0,0,0],display:[0,0,0,0],max:[0,0,0,0],s8:[0,0,0,0],s32:[0,0,0,0]}));
 for(let frame=0;frame<6;frame++)for(let y=0;y<16;y++)for(let x=0;x<16;x++){
   const refs=Array.from({length:seq.length},()=>Array(3).fill(0)), ords=Array.from({length:seq.length},()=>Array(3).fill(0)), raw=Array.from({length:seq.length},()=>Array(3).fill(0)), corr=Array.from({length:seq.length},()=>Array(3).fill(0)), texture=Array.from({length:seq.length},()=>Array(3).fill(0));
   for(let yi=0;yi<2;yi++)for(let xi=0;xi<2;xi++){
    const u=(x+(xi+.5)/2)/16,v=(y+(yi+.5)/2)/16;
    const th=450+260*Math.sin(2*Math.PI*(u+.37*v))+90*Math.cos(2*Math.PI*(2*v-u));
    const c=Math.max(.08,Math.min(.995,.52+.43*Math.cos(Math.PI*(u+.26*v+frame*.09))));
    const r=reference(th,n1,n2,c), rtext=reference(th,n1,n2,.75);
    for(let j=0;j<3;j++){
      const whiteR=sum(weights[0][j],r), bs=bake.map((v,k)=>sum(weights[k+1][j],r));
      for(let q=0;q<seq.length;q++){const {T,k,a}=seq[q],b0=bs[k],b1=bs[k+1],mixed=(1-a)*b0+a*b1;
       const incident=(1-a)*bakedlights[k][j]+a*bakedlights[k+1][j];
       refs[q][j]+=sum(weights[1+bake.length+q][j],r)/4;
       ords[q][j]+=clamp(whiteR)*lights[q][j]/4;
       raw[q][j]+=mixed/4;
       // Normalize modeled incident RGB to the same exact authored light; refuse if tiny/negative denominator.
       corr[q][j]+=(incident>1e-4?mixed*lights[q][j]/incident:clamp(whiteR)*lights[q][j])/4;
       texture[q][j]+=sum(weights[1+bake.length+q][j],rtext)/4;
      }
    }
   }
   for(let q=0;q<seq.length;q++){
    const truth=refs[q], pred=[texture[q],ords[q],raw[q],corr[q]], ss=stats[q];ss.n++;
    for(let i=0;i<4;i++)for(let c=0;c<3;c++){
      const err=clamp(pred[i][c])-clamp(truth[c]), code=(srgb(pred[i][c])-srgb(truth[c]))*255;
      ss.rms[i]+=err*err;ss.display[i]+=code*code;ss.max[i]=Math.max(ss.max[i],Math.abs(code));ss.s8[i]+=Math.abs(code)>8;ss.s32[i]+=Math.abs(code)>32;
    }
   }
 }
 for(let i=0;i<seq.length;i++){const ss=stats[i];per.push({name,T:seq[i].T,count:ss.n,linearRms:ss.rms.map(x=>Math.sqrt(x/(3*ss.n))),codeRms:ss.display.map(x=>Math.sqrt(x/(3*ss.n))),maxCode:ss.max,channelFractionGt8:ss.s8.map(x=>x/(3*ss.n)),channelFractionGt32:ss.s32.map(x=>x/(3*ss.n))});}
}
console.log(JSON.stringify(per,null,2));
