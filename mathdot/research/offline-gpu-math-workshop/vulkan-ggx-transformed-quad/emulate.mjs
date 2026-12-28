import {readFileSync} from 'node:fs';import {join} from 'node:path';
const dir=process.argv[2];if(!dir)throw Error('fixture dir');const get=n=>readFileSync(join(dir,n));
const h=get('case_headers.bin'),o=get('outer_nodes.bin'),g=get('inner_nodes.bin'),f=get('finite_ref64.bin'),q=get('converged_ref64.bin'),cases=JSON.parse(get('cases.json'));
const N=1165;if(cases.length!==N||h.length!==32*N||f.length!==16*N||q.length!==16*N||o.length%32||g.length%8)throw Error('bad fixed files');
const OH=o.length/32,IG=g.length/8,F=Math.fround,add=(a,b)=>F(a+b),sub=(a,b)=>F(a-b),mul=(a,b)=>F(a*b),div=(a,b)=>F(a/b),sq=x=>mul(x,x),mad=(a,b,c,ff)=>ff?F(a*b+c):add(mul(a,b),c);
const nodeData=new Float32Array(8*OH),innerData=new Float32Array(2*IG);for(let i=0;i<nodeData.length;i++)nodeData[i]=o.readFloatLE(i*4);for(let i=0;i<innerData.length;i++)innerData[i]=g.readFloatLE(i*4);
for(let i=0;i<OH;i++){let k=8*i,a=Array.from(nodeData.subarray(k,k+8));if(!a.every(Number.isFinite)||a[0]<0||a[1]<0||a[3]<0||a[4]<0||a[4]>Math.PI+2e-7||a[5]<0||a[6]!==0||a[7]!==0)throw Error('bad outer node');}
for(let i=0;i<IG;i++)if(!(innerData[2*i]>0&&innerData[2*i]<1&&innerData[2*i+1]>0&&Number.isFinite(innerData[2*i+1])))throw Error('bad inner node');
function simulate(ci,lanes,fused,kahan){let base=ci*32,of=h.readUInt32LE(base),on=h.readUInt32LE(base+4),gf=h.readUInt32LE(base+8),gn=h.readUInt32LE(base+12),v=h.readFloatLE(base+16),a2=h.readFloatLE(base+20),gv=h.readFloatLE(base+24);
 if(!on||!gn||on*gn>4096||of+on>OH||gf+gn>IG||!(v>0&&v<=1&&a2>0&&a2<=1&&gv>0&&gv<=1)||h.readFloatLE(base+28)!==0)throw Error('bad case header');
 const A=new Float32Array(lanes),B=new Float32Array(lanes),ca=new Float32Array(lanes),cb=new Float32Array(lanes);let rejected=0;
 for(let j=0;j<on;j++){
   const ix=(of+j)*8,hv0=nodeData[ix],hv1=nodeData[ix+1],nl0=nodeData[ix+2],nl1=nodeData[ix+3],phi=nodeData[ix+4],K=nodeData[ix+5],lane=j%lanes;
   if(!(phi>0&&K>0))continue;
   for(let k=0;k<gn;k++){
    const qi=2*(gf+k),t=innerData[qi],w=innerData[qi+1],cp=F(Math.cos(mul(phi,t))),hv=mad(hv1,cp,hv0,fused),nl=mad(nl1,cp,nl0,fused);
    if(!(hv>0&&nl>0)){rejected++;continue;}
    const gl=F(Math.sqrt(Math.max(0,mad(F(1-a2),sq(nl),a2,fused)))),den=mad(nl,gv,mul(v,gl),fused),wt=mul(mul(K,w),div(mul(nl,hv),den));
    const fres=F(1-Math.min(1,hv)),f2=sq(fres),fc=mul(sq(f2),fres),aa=mul(wt,sub(1,fc)),bb=mul(wt,fc);
    if(!(aa>=0&&bb>=0&&Number.isFinite(aa+bb)))throw Error('bad contribution');
    if(kahan){let ya=sub(aa,ca[lane]),ta=add(A[lane],ya);ca[lane]=sub(sub(ta,A[lane]),ya);A[lane]=ta;let yb=sub(bb,cb[lane]),tb=add(B[lane],yb);cb[lane]=sub(sub(tb,B[lane]),yb);B[lane]=tb;}
    else{A[lane]=add(A[lane],aa);B[lane]=add(B[lane],bb);}
   }
 }
 for(let d=lanes/2;d>=1;d/=2)for(let i=0;i<d;i++){A[i]=add(A[i],A[i+d]);B[i]=add(B[i],B[i+d]);}
 return {value:[A[0],B[0]],rejected};
}
const modes=[['treeFMA',64,true,false],['treeNoFMA',64,false,false],['treeKahan',64,true,true],['serialFMA',1,true,false]],summary={};
for(let [name,...args] of modes){let maxFinite=0,maxTruth=0,sumTruth=0,sumSqTruth=0,peakEnergy=0,rejected=0,worstTruth=null,worstFinite=null;const start=Date.now();for(let i=0;i<N;i++){
 let r=simulate(i,...args);rejected+=r.rejected;peakEnergy=Math.max(peakEnergy,r.value[0]+r.value[1]);let e1=0,e2=0;
 for(let k=0;k<2;k++){let kf=Math.abs(r.value[k]-f.readDoubleLE(16*i+8*k)),kq=Math.abs(r.value[k]-q.readDoubleLE(16*i+8*k));e1=Math.max(e1,kf);e2=Math.max(e2,kq);sumSqTruth+=kq*kq;}
 if(e1>maxFinite){maxFinite=e1;worstFinite=cases[i];}if(e2>maxTruth){maxTruth=e2;worstTruth=cases[i];}sumTruth+=e2;
 }summary[name]={maxFinite,maxTruth,meanCaseMaxTruth:sumTruth/N,rmsTruth:Math.sqrt(sumSqTruth/(2*N)),peakEnergy,rejected,worstTruth,worstFinite,emulationWallMs:Date.now()-start};}
if(summary.treeFMA.maxFinite>1e-6||summary.treeFMA.maxTruth>2e-6||summary.treeFMA.peakEnergy>1.00001)throw Error('emulated parity failed');console.log(JSON.stringify({caseCount:N,summary},null,2));
