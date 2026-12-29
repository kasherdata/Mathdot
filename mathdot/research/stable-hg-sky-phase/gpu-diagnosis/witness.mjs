import fs from 'node:fs';
const F=Math.fround;
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const crossRaw=(a,b)=>[F(F(a[1]*b[2])-F(a[2]*b[1])),F(F(a[2]*b[0])-F(a[0]*b[2])),F(F(a[0]*b[1])-F(a[1]*b[0]))];
const theta=(r,raw)=>{const u=r.s.map(x=>r.g<0?-x:x);return Math.atan2(Math.hypot(...(raw?crossRaw(u,r.v):cross(u,r.v))),dot(u,r.v))};
function lookup(r,L,model){let t=theta(r,model.raw);if(model.f32)t=F(t);if(model.bias)t+=model.bias;const z=Math.asinh((t-r.alpha)/(1-Math.abs(r.g))),x=Math.max(0,Math.min(1,(z-L.edge_lo)/(L.edge_hi-L.edge_lo))),tex=x*511,j=Math.min(Math.floor(tex),510),w=tex-j;
const at=i=>parseInt(L.hex.slice(i*4+2,i*4+4)+L.hex.slice(i*4,i*4+2),16)/65535;
const raw=at(j)*(1-w)+at(j+1)*w;
return Math.exp(L.lo+L.span*raw)}
function point(r,raw){const a=Math.abs(r.g),u=r.s.map(x=>r.g<0?-x:x),v=r.v,c=(raw?crossRaw(u,v):cross(u,v)),m=Math.sqrt(dot(u,u)*dot(v,v)),D=dot(u,v),term=D>=0?2*dot(c,c)/(m*(m+D)):2*(1-D/m),d=1-a;return (1/(4*Math.PI))*d*(1+a)/Math.pow(d*d+a*term,1.5)}
function evaluate(fixture){const cap=[];for(const model of [{},{f32:true},{raw:true},{raw:true,f32:true},{bias:2e-8},{bias:-2e-8},{bias:1e-7},{bias:-1e-7},{bias:2e-7},{bias:-2e-7}]){let fails=[],max=0,counts={};fixture.rows.forEach((r,i)=>{if(r.valid&&r.mode===1){const got=lookup(r,fixture.layers[r.layer],model),e=Math.abs(got-r.ref)/r.ref;max=Math.max(max,e);if(e>=.01){fails.push(i);counts[r.layer]=(counts[r.layer]||0)+1}}});cap.push({model,fails,max,counts})}
const pp=[];for(const raw of [false,true]){let fails=[],max=0;fixture.rows.forEach((r,i)=>{if(r.valid&&r.mode===0){const got=point(r,raw),e=Math.abs(got-r.ref)/r.ref;max=Math.max(max,e);if(e>=3e-5)fails.push(i)}});pp.push({raw,fails,max})}return {cap,pp}}

function dot32(a,b){return F(F(F(a[0]*b[0])+F(a[1]*b[1]))+F(a[2]*b[2]))}
function comp(a,b,c,d){const cd=F(c*d);return F(F(a*b-cd)+F(-c*d+cd))}
function cross32(a,b){return [comp(a[1],b[2],a[2],b[1]),comp(a[2],b[0],a[0],b[2]),comp(a[0],b[1],a[1],b[0])]}
function thetaModel(r,poly){const u=r.s.map(x=>r.g<0?-x:x),c=cross32(u,r.v),den=dot32(u,r.v),num=F(Math.sqrt(dot32(c,c)));const x=F(num/den);if(poly&&den>0&&x<=0.125){const z=F(x*x),p=F(-1/7);const p2=F(F(p*z)+F(1/5)),p3=F(F(p2*z)+F(-1/3));return F(x+F(F(x*z)*p3));}return F(Math.atan2(num,den));}
function lookupModel(r,L,poly){const t=thetaModel(r,poly),z=F(Math.asinh(F(F(t-r.alpha)/F(1-Math.abs(r.g))))),x=Math.max(0,Math.min(1,F(F(z-L.edge_lo)/F(L.edge_hi-L.edge_lo)))),tex=F(x*511),j=Math.min(Math.floor(tex),510),w=F(tex-j);const at=i=>F(parseInt(L.hex.slice(i*4+2,i*4+4)+L.hex.slice(i*4,i*4+2),16)/65535);const raw=F(F(at(j)*F(1-w))+F(at(j+1)*w));return F(Math.exp(F(L.lo+F(L.span*raw))))}
function testModel(fixture){return [false,true].map(poly=>{let fails=[],max=0,eligible=0,maxEligible=0;fixture.rows.forEach((r,i)=>{if(r.valid&&r.mode===1){const use=theta(r,false)<=Math.atan(.125);if(use)eligible++;const got=lookupModel(r,fixture.layers[r.layer],poly),e=Math.abs(got-r.ref)/r.ref;max=Math.max(max,e);if(use)maxEligible=Math.max(maxEligible,e);if(e>=.01)fails.push(i)}});return {poly,fails,max,eligible,maxEligible}})}

function point32(r,mode){const a=Math.abs(r.g),u=r.s.map(x=>r.g<0?-x:x),v=r.v,c=cross32(u,v),m=F(Math.sqrt(F(dot32(u,u)*dot32(v,v)))),D=dot32(u,v),term=D>=0?F(F(2*dot32(c,c))/F(m*F(m+D))):F(2*F(1-F(D/m))),d=F(1-a),den=F(F(d*d)+F(a*term)),num=F(F(F(.0795774715459)*d)*F(1+a));return mode===0?F(num/F(Math.pow(den,1.5))):F(num/F(den*F(Math.sqrt(den))))}
function testPoint(fixture){return [0,1].map(mode=>{let max=0,fails=[];fixture.rows.forEach((r,i)=>{if(r.valid&&r.mode===0){const val=point32(r,mode),er=Math.abs(val-r.ref)/r.ref;max=Math.max(max,er);if(!Number.isFinite(val)||er>=3e-5)fails.push(i)}});return {mode,max,fails}})}

const fixture=JSON.parse(fs.readFileSync(new URL('../gpu-fixture/fixture.json',import.meta.url),'utf8'));
const result={ideal:evaluate(fixture),capF32:testModel(fixture),pointF32:testPoint(fixture)};
if(result.ideal.cap[0].fails.length||result.capF32.some(x=>x.fails.length)||result.pointF32.some(x=>x.fails.length))throw Error('unexpected failure in represented model');
console.log(JSON.stringify(result,null,2));
