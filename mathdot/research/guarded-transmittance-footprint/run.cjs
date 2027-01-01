/* Research-only synthetic fixture; no engine integration. */
const run = ()=>{
const R=seed=>{let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}};
const F=['constant','narrow','binary','bimodal','continuous','outlier','zero_holes','high_opacity'], anchors=[0,.25,1,3,8], EPS=.0025,SLACK=1e-12;
function fixture(fam,seed){let rng=R(seed+7907*(F.indexOf(fam)+1)),n=64,base=.1+2*rng(),span=.2+5*rng(),mix=.15+.7*rng(),p=[];for(let i=0;i<n;i++){let x;switch(fam){case'constant':x=base;break;case'narrow':x=base+(2*rng()-1)*Math.min(.08+.08*span,base*.8);break;case'binary':x=rng()<mix?base:base+span;break;case'bimodal':x=base+(rng()<mix?0:span)+.05*span*rng();break;case'continuous':x=base+span*rng();break;case'outlier':x=base+(rng()<.06?2+8*rng():.1*rng());break;case'zero_holes':x=rng()<mix?0:.1+8*rng();break;case'high_opacity':x=6+10*rng();break;}p.push([x,.2+rng()])}let sw=p.reduce((s,e)=>s+e[1],0);return p.map(([x,w])=>[x,w/sw])}
function exact(p,s){return p.reduce((z,[x,w])=>z+w*Math.exp(-s*x),0)}
function encode(p){let a=Math.min(...p.map(x=>x[0])),b=Math.max(...p.map(x=>x[0])),mu=a===b?a:p.reduce((z,[x,w])=>z+w*x,0),v=a===b?0:p.reduce((z,[x,w])=>z+w*(x-mu)**2,0);return {mom:{a,b,mu,v},lut:[0,...anchors.slice(1).map(s=>Math.log(exact(p,s)))]}}
function finish(lo,hi){if(!Number.isFinite(lo)||!Number.isFinite(hi)||lo>hi+2*SLACK)return null;lo=Math.max(0,Math.min(lo,hi)-SLACK);hi=Math.min(1,Math.max(lo,hi)+SLACK);if(lo>hi)return null;return{lo,hi,mid:(lo+hi)*.5,rad:(hi-lo)*.5}}
function radau(m,s){let{a,b,mu,v}=m;if(![a,b,mu,v,s].every(Number.isFinite)||a<0||b<a||mu<a||mu>b||v<0||s<0||s>8)return null;if(v===0)return finish(Math.exp(-s*mu),Math.exp(-s*mu));let l=mu-a,r=b-mu,maxv=l*r;if(!(l>0&&r>0)||v>maxv+SLACK*Math.max(1,maxv))return null;
let c=mu+v/l,d=mu-v/r;if(c>b+SLACK*Math.max(1,b)||d<a-SLACK*Math.max(1,a))return null;
let pa=v/(l*l+v),pb=v/(r*r+v),up=pa*Math.exp(-s*a)+(1-pa)*Math.exp(-s*c),lo=pb*Math.exp(-s*b)+(1-pb)*Math.exp(-s*d);return finish(lo,up)}
function lutBounds(logs,s){if(!Number.isFinite(s)||s<0||s>8||logs.length!==5||logs.some(x=>!Number.isFinite(x)))return null;let j=0;while(j+1<4&&s>anchors[j+1])j++;let l=anchors[j],r=anchors[j+1],u=(s-l)/(r-l),up=logs[j]*(1-u)+logs[j+1]*u,lo=logs[j+1];if(j>0)lo=Math.max(lo,logs[j]+(s-l)*(logs[j]-logs[j-1])/(l-anchors[j-1]));if(j+2<anchors.length)lo=Math.max(lo,logs[j+1]+(s-r)*(logs[j+2]-logs[j+1])/(anchors[j+2]-r));return finish(Math.exp(lo),Math.exp(up))}
function taylor(m,s){let {a,b,mu,v}=m,e=Math.exp(-s*mu),val=e*(1+.5*s*s*v),br=s**3*Math.exp(-s*a)*Math.max(mu-a,b-mu)*v/6;return{mid:Math.max(0,Math.min(1,val)),rad:br}}
function chooser(m){let ms=0,ls=0,mr=0,lr=0;for(let i=0;i<34;i++){let s=i<17?8*(i+.5)/17:.1*80**((i-17+.5)/17),a=radau(m.mom,s),b=lutBounds(m.lut,s),ar=a?.rad??1,br=b?.rad??1;mr+=ar;lr+=br;ms+=ar<=EPS;ls+=br<=EPS}return ms>ls||(ms===ls&&mr<=lr)?'mom':'lut'}
let rows={},violations=0,maxExcess=0,invalidRefused=0,maxWide=0;
for(let fam of F){let metrics={};for(let k of ['jensen','taylor','radau','lut','importHybrid','bothOracle'])metrics[k]={n:0,meanAbs:0,maxAbs:0,accepted:0,acceptedAbs:0,acceptedMaxAbs:0,refused:0,bad:0,guardViolations:0,meanRadius:0};
let chooseMom=0,chooseLut=0;
for(let seed=1;seed<=120;seed++){let p=fixture(fam,seed),m=encode(p),mode=chooser(m),rng=R(seed*617+3);chooseMom+=mode==='mom';chooseLut+=mode==='lut';
for(let j=0;j<36;j++){let s=j%2===0?8*rng():.1*80**rng(),v=exact(p,s),a=radau(m.mom,s),b=lutBounds(m.lut,s),t=taylor(m.mom,s);let variants={jensen:{mid:Math.exp(-s*m.mom.mu),rad:Infinity},taylor:t,radau:a,lut:b,importHybrid:mode==='mom'?a:b,bothOracle:!a?b:!b?a:a.rad<=b.rad?a:b};
for(let[k,x]of Object.entries(variants)){let q=metrics[k];q.n++;if(!x){q.refused++;continue}let e=Math.abs(x.mid-v);q.meanAbs+=e;q.maxAbs=Math.max(q.maxAbs,e);q.bad+=e>EPS;if(k!=='jensen'){q.meanRadius+=x.rad;if(e>x.rad+1e-10){q.guardViolations++;violations++}maxExcess=Math.max(maxExcess,e-x.rad);if(x.rad<=EPS){q.accepted++;q.acceptedAbs+=e;q.acceptedMaxAbs=Math.max(q.acceptedMaxAbs,e);if(e>EPS+1e-10)violations++}else q.refused++}if(x.lo!==undefined&&(v<x.lo-1e-10||v>x.hi+1e-10))violations++;if(k==='radau')maxWide=Math.max(maxWide,x.rad)}
}}
rows[fam]={chooseMom,chooseLut,metrics:Object.fromEntries(Object.entries(metrics).map(([k,q])=>[k,{...q,meanAbs:q.meanAbs/q.n,meanRadius:k==='jensen'?null:q.meanRadius/q.n,acceptedMeanAbs:q.acceptedAbs/q.accepted}]))}}
const pa=[[0,.2*.99+.005],[2.5,.8*.99],[4,.005]],pb=[[0,.005],[1.5,.8*.99],[4,.2*.99+.005]], ma=encode(pa),mb=encode(pb),s=2;
let control={aMeta:ma.mom,bMeta:mb.mom,exactA:exact(pa,s),exactB:exact(pb,s),bound:radau(ma.mom,s),difference:Math.abs(exact(pa,s)-exact(pb,s)),tolerance:EPS};
let malformed=radau({a:0,b:1,mu:.5,v:1},1)===null,extrapolation=lutBounds([0,-.1,-.3,-1,-2],10)===null;
let quant={mom:{queries:0,invalid:0,violations:0,maxExcess:0,acceptedViolations:0},lut:{queries:0,invalid:0,violations:0,maxExcess:0,acceptedViolations:0}};for(let fam of F)for(let seed=1;seed<=120;seed++){let p=fixture(fam,seed),m=encode(p),qmom=Object.fromEntries(Object.entries(m.mom).map(([k,v])=>[k,Math.fround(v)])),qlut=m.lut.map(Math.fround),rng=R(seed*617+3);for(let j=0;j<36;j++){let s=j%2===0?8*rng():.1*80**rng(),v=exact(p,s);for(let[k,b]of [['mom',radau(qmom,s)],['lut',lutBounds(qlut,s)]]){let z=quant[k];z.queries++;if(!b){z.invalid++;continue}let excess=Math.max(b.lo-v,v-b.hi);z.maxExcess=Math.max(z.maxExcess,excess);if(excess>1e-10){z.violations++;if(b.rad<=EPS)z.acceptedViolations++}}}}return {summary:{violations,maxExcess,maxWide,control,malformedRefused:malformed,extrapolationRefused:extrapolation,naiveFP32:quant},rows}
};
const report = run();
console.log(JSON.stringify(report, null, 2));
if (report.summary.violations!==0 || !report.summary.malformedRefused || !report.summary.extrapolationRefused) process.exitCode = 1;
