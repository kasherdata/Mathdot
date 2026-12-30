import fs from 'node:fs';
const F=Math.fround;
const v=new DataView(new ArrayBuffer(4));
function round(x,ftz=false){if(!Number.isFinite(x))return x;const a=Math.abs(F(x)),s=x<0?-1:1;if(a===0)return 0;if(a>=65520)return s*Infinity;let e=Math.floor(Math.log2(a));let step=e<-14?2**-24:2**(e-10);let n=a/step,k=Math.floor(n),r=n-k,j=r>.5||r===.5&&(k&1)?k+1:k,p=step*j;if(ftz&&p<2**-14)return 0;return s*p}
function evalRow(row,model){const q=row.input;const h=x=>round(x,model.ftz);const M=(a,b)=>h(a*b),D=(a,b)=>h(a/b),A=(a,b)=>h(a+b),S=(a,b)=>h(a-b);
let [r,a,Fres,energy,Hx,Hy,Hz,,Vx,Vy,Vz,,Lx,Ly,Lz,,light,atten,coat,spec,acc]=q.map(h);let ar=M(r,r),aspect=h(Math.sqrt(S(1,M(a,h(.9))))),ax=D(ar,aspect),ay=M(ar,aspect),alpha2=M(ax,ay);
let vals=[M(ay,Hx),M(ax,Hy),M(alpha2,Hz)];let v2=F(vals[0]*vals[0]+vals[1]*vals[1]+vals[2]*vals[2]);
if(model.dotHalf)v2=h(v2);
if(model.dotTermHalf)v2=A(A(M(vals[0],vals[0]),M(vals[1],vals[1])),M(vals[2],vals[2]));
let w2=h(F(alpha2/v2));
let d=model.reassoc?M(M(alpha2,M(w2,w2)),h(1/Math.PI)):M(M(M(alpha2,w2),w2),h(1/Math.PI));
let len=(x,y,z)=>h(Math.hypot(x,y,z));
let Nv=Math.max(Vz,h(.0001)),Nl=Lz;
let lv=M(Nl,len(M(ax,Vx),M(ay,Vy),Nv)),ll=M(Nv,len(M(ax,Lx),M(ay,Ly),Nl)),g=Math.min(D(h(.5),A(lv,ll)),65504);
let brdf=M(M(M(M(energy,Nl),d),Fres),g);let raw=A(acc,M(M(M(M(brdf,light),atten),coat),spec));if(r<=0)raw=acc;
return {d,g,raw,alpha2,w2,v2}}
function evaluate(fixture){const expected=[...Array.from({length:36},(_,i)=>144+i),245,248,255,264,269,280,289,290,300,306,320,323,327];return [{},{ftz:true},{reassoc:true},{ftz:true,reassoc:true},{dotHalf:true},{ftz:true,dotHalf:true},{dotTermHalf:true},{ftz:true,dotTermHalf:true}].map(model=>{let failed=[],invalidD=0;for(let i=0;i<fixture.rows.length;i++){const row=fixture.rows[i],v=evalRow(row,model);if(!Number.isFinite(v.d))invalidD++;if(row.status===2&&!row.diagnostic&&(!Number.isFinite(v.raw)||Math.abs(v.raw-row.wide)/Math.max(row.wide,1e-6)>=.015))failed.push(i)}
return {model,failed,invalidD,n:failed.length,exact:failed.filter(i=>expected.includes(i)).length,extra:failed.filter(i=>!expected.includes(i)),missing:expected.filter(i=>!failed.includes(i)),example144:evalRow(fixture.rows[144],model)}})}

const fixture=JSON.parse(fs.readFileSync(new URL('../gpu-fixture/fixture.json',import.meta.url),'utf8'));
const results=evaluate(fixture);
const best=results.find(x=>x.model.reassoc&&!x.model.ftz);
if(best.n!==49||best.exact!==49||best.extra.length||best.missing.length||best.invalidD!==305)throw Error('receipt signature not reproduced');
console.log(JSON.stringify(results,null,2));
