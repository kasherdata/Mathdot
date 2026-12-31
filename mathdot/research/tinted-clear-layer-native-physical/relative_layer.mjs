// Original Mathdot tinted clear-layer CPU model. No engine source or GPU.
// Run node tinted_layer.mjs (output JSON and PPM); also returns arrays in hosted JS.
const PI=Math.PI,clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,b)=>a.map((x,i)=>x*(typeof b==="number"?b:b[i])),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),norm=a=>mul(a,1/Math.max(1e-20,Math.sqrt(dot(a,a))));
const pow5=x=>x*x*x*x*x,sch=(f,x)=>f+(1-f)*pow5(1-clamp(x)),D=(nh,a)=>{let k=a/(1-nh*nh+nh*nh*a*a);return k*k/PI},G=(nl,nv,a)=>.5/Math.max(1e-8,2*nl*nv*(1-a)+(nl+nv)*a);
const coatF0=x=>clamp(x*(x*(.941892-.263008*x)+.346479)-.0285998);
const eta=1.5;
function fresnel(mu,ni=1,nt=eta){mu=clamp(mu);let m=1-(ni/nt)**2*(1-mu*mu);if(m<=0)return 1;let mt=Math.sqrt(m);let rs=(ni*mu-nt*mt)/(ni*mu+nt*mt),rp=(nt*mu-ni*mt)/(nt*mu+ni*mt);return (rs*rs+rp*rp)/2;}
function q(mu){return 1/Math.sqrt(1-(1-clamp(mu)**2)/(eta*eta));}
function refractToInside(v,N){let mu=dot(v,N),mt=1/q(mu);return add(mul(add(v,mul(N,-mu)),1/eta),mul(N,mt));}
const transmission=(tau,muL,muV)=>tau.map(t=>Math.exp(-t*(q(muL)+q(muV))));
function directNative(m,c,N,L,V,energy=1){
 let nl=dot(N,L),nv=dot(N,V);if(nl<=0||nv<=0)return {base:[0,0,0],top:[0,0,0]};
 let H=norm(add(L,V)),lh=clamp(dot(L,H)),nh=clamp(dot(N,H)),a=m.rough*m.rough,
   fr=sch(.04,lh)*m.coat,cc=D(nh,.001+.099*m.coatR)*(.25/(lh*lh+1e-4))*fr*nl;
 let f0=c.map(x=>coatF0(.04*(1-m.met)+m.met*x)),f90=clamp((f0[0]+f0[1]+f0[2])*16.5,m.met,1);
 // Explicit ordinary Lambert diffuse, native direct spec; no AO/SSS/rim/F82.
 let scale=nl*D(nh,a)*G(nl,nv,a)*(1-fr)*energy;
 let base=f0.map((f,k)=>(f+(f90-f)*pow5(1-lh))*scale+c[k]*(1-m.met)*nl/PI*(1-fr));
 return {base,top:[cc,cc,cc]};
}
function returnFraction(t,n=256){let s=0;for(let j=0;j<n;j++){let mu=(j+.5)/n;s+=2*mu*fresnel(mu,eta,1)*Math.exp(-2*t/mu)}return s/n;}
function exactPhysical(m,c,tau,N,L,V,n=512){let nl=dot(N,L),nv=dot(N,V);if(nl<=0||nv<=0)return [0,0,0];let A=transmission(tau,nl,nv),fr=(1-fresnel(nl))*(1-fresnel(nv))/(eta*eta),native=directNative(m,c,N,L,V);if(m.met===0){let base=c.map((rho,i)=>rho*nl/PI*fr*A[i]/Math.max(1e-10,1-rho*returnFraction(tau[i],n)));return add(native.top,base);}
 // Restricted rough-metal single substrate bounce in smooth parallel layer, native-shaped
 // internal GGX and remapped F0. No repeated specular internal returns/microgeometry.
 let lt=refractToInside(L,N),vt=refractToInside(V,N),nl2=dot(N,lt),nv2=dot(N,vt),h=norm(add(lt,vt)),nh=clamp(dot(N,h)),lh=clamp(dot(lt,h)),a=m.rough*m.rough;
 let f0=c.map(coatF0),base=f0.map((f,i)=>sch(f,lh)*D(nh,a)*G(nl2,nv2,a)*nl*fr*A[i]);
 return add(native.top,base);
}
function modeColor(mode,m,c,tau,N,L,V,fit,ret){let a=directNative(m,c,N,L,V),nl=dot(N,L),nv=dot(N,V);if(nl<=0||nv<=0)return [0,0,0];
 let A=transmission(tau,nl,nv);
 if(mode==="ordinary") {let f=directNative(m,fit,N,L,V);return add(f.base,f.top);}
 if(mode==="native_absorption")return add(a.top,mul(a.base,A));
 if(mode==="view_only")return add(a.top,mul(a.base,tau.map(t=>Math.exp(-2*t*q(nv)))));
 if(mode==="native_recycle"&&m.met===0)return add(a.top,a.base.map((v,i)=>v*A[i]*(1-c[i]*ret.zero)/(1-c[i]*ret.val[i])));
 if(mode==="native_recycle")return add(a.top,mul(a.base,A));
 if(mode==="ref"){if(m.met===0)return add(a.top,a.base.map((v,i)=>v*A[i]*(1-c[i]*ret.zero)/(1-c[i]*ret.val[i])));return add(a.top,mul(a.base,A));} if(mode==="physical_absolute"){if(m.met===0){let F=(1-fresnel(nl))*(1-fresnel(nv))/(eta*eta);return add(a.top,c.map((rho,i)=>rho*nl/PI*F*A[i]/(1-rho*ret.val[i])));}return exactPhysical(m,c,tau,N,L,V);}
 throw Error(mode);
}
const materials=[
 {name:"wood",color:[.68,.35,.16],tau:[.10,.38,1.1],rough:.62,coat:1,coatR:.30,met:0},
 {name:"blue enamel",color:[.54,.58,.63],tau:[1.0,.55,.08],rough:.48,coat:1,coatR:.25,met:1},
 {name:"red lacquer",color:[.54,.48,.44],tau:[.05,.65,1.25],rough:.56,coat:1,coatR:.36,met:0}
];
const dirs=(mu,ph)=>[Math.sqrt(1-mu*mu)*Math.cos(ph),Math.sqrt(1-mu*mu)*Math.sin(ph),mu];
const training=[];for(let nl of [.25,.55,.85])for(let nv of [.35,.7,1])for(let phi of [0,1.5,3.0])training.push([dirs(nl,0),dirs(nv,phi)]);
const hold=[];for(let nl of [.08,.4,.72,.96])for(let nv of [.13,.53,.9])for(let phi of [.7,2.2,3.1])hold.push([dirs(nl,0),dirs(nv,phi)]);
const thickness=[0,.35,.70,1.05,1.4,1.75,2.1],N0=[0,0,1],modes=["ordinary","native_absorption","view_only","native_recycle","ref"];
function display(x){x=Math.max(0,x);x=x/(1+x);return x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055;}
function colorErr(a,b){return a.reduce((s,x,i)=>s+(display(x*3)-display(b[i]*3))**2,0)/3;}
function getRet(tau,n=2048){return {zero:returnFraction(0,n),val:tau.map(t=>returnFraction(t,n))}}
function fitColor(m,tau,ret){if(tau.every(t=>t===0))return m.color.slice();let targets=training.map(([L,V])=>modeColor("ref",m,m.color,tau,N0,L,V,null,ret));let score=c=>training.reduce((s,[L,V],i)=>s+colorErr(add(directNative(m,c,N0,L,V).base,directNative(m,c,N0,L,V).top),targets[i]),0);
 let c=m.color.map((x,i)=>x*Math.exp(-2*tau[i])),best=score(c);
 // Independent channel coordinate search, constrained artist base tint [0,1], exact native F0 polynomial.
 for(let step of [.25,.125,.0625,.03125,.015625,.0078125])for(let sweep=0;sweep<3;sweep++)for(let k=0;k<3;k++)for(let sign of [-1,1]){let v=c.slice();v[k]=clamp(v[k]+sign*step);let e=score(v);if(e<best){best=e;c=v;}}
 return c;
}
function evalAll(){let results=[],fits=materials.map(m=>thickness.map(d=>{let t=mul(m.tau,d),r=getRet(t);return {d,t,r,fit:fitColor(m,t,r)}}));
 for(let mi=0;mi<materials.length;mi++){let m=materials[mi],row=[];for(let f of fits[mi]){let sums={},sq={},num=0;for(let mode of modes.slice(0,-1)){sums[mode]=0;sq[mode]=0;}for(let [L,V] of hold){let ref=modeColor("ref",m,m.color,f.t,N0,L,V,null,f.r);for(let mode of modes.slice(0,-1)){let x=modeColor(mode,m,m.color,f.t,N0,L,V,f.fit,f.r);sums[mode]+=colorErr(x,ref);sq[mode]+=x.reduce((s,v,i)=>s+(v-ref[i])**2,0)/3;}num++;}row.push({thickness:f.d,fit:f.fit,returnFraction:f.r.val,displayRMS:Object.fromEntries(Object.entries(sums).map(([k,v])=>[k,255*Math.sqrt(v/num)])),linearRMS:Object.fromEntries(Object.entries(sq).map(([k,v])=>[k,Math.sqrt(v/num)]))});}results.push({material:m.name,rows:row});}
 let maxReturn=0;for(let d of thickness)for(let m of materials)for(let t of mul(m.tau,d)) maxReturn=Math.max(maxReturn,Math.abs(returnFraction(t,2048)-returnFraction(t,8192)));
 // IBL constant irradiance: known cosine measure positive entry attenuation, not arbitrary environment.
 let env=[];for(let m of materials)for(let d of [0,.7,1.4]){let tau=mul(m.tau,d);for(let nv of [.15,.5,.9]){let A=tau.map(t=>{let s=0;for(let j=0;j<2048;j++){let mu=(j+.5)/2048;s+=2*mu*Math.exp(-t*q(mu));}return s/2048*Math.exp(-t*q(nv));});env.push({material:m.name,d,nv,constantDiffuseEntry:A,viewOnly:tau.map(t=>Math.exp(-2*t*q(nv))),hardReflected:tau.map(t=>Math.exp(-2*t*q(nv)))});}}
 return {results,fits,maxReturn,env,controls:{training:training.length,hold:hold.length,ordinaryNative:"Lambert explicit + source GGX, black env for primary direct; base tint independently fit per thickness",ref:"Relative to the same native zero-absorption lobes: ideal Lambert return ratio, metal restricted single-path Beer; not absolute physical response",zeroControl:"native modes identical at tau=0; physical reference itself different from native",env:"constant irradiance attenuation factor only; no actual native IBL texture readback"}};
}
// Render same camera/object at 48px diameter (72px panels); no zoom/stretch.
// Lighting varies relative to camera, thickness bands are authored broad decal-like pattern.
function render(results){const W=72*5,H=72*9,im=new Uint8Array(W*H*3);im.fill(34);const lights=[norm([-.5,.7,.9]),norm([.9,.2,.5]),norm([-.5,-.3,.75])],views=[norm([0,0,1]),norm([.35,0,.94]),norm([-.4,.1,.9])];
 let sm=[["ordinary","native_absorption","native_recycle","ref","view_only"]];
 for(let mi=0;mi<3;mi++)for(let si=0;si<3;si++){let m=materials[mi],V=views[si],L=lights[si];let tangent=norm([V[2],0,-V[0]]),up=norm([V[1]*tangent[2]-V[2]*tangent[1],V[2]*tangent[0]-V[0]*tangent[2],V[0]*tangent[1]-V[1]*tangent[0]]);for(let col=0;col<5;col++){let mode=sm[0][col];for(let y=0;y<72;y++)for(let x=0;x<72;x++){let accum=[0,0,0];for(let oy of [.25,.75])for(let ox of [.25,.75]){let u=(x+ox-36)/24,v=(36-y-oy)/24,rr=u*u+v*v;if(rr>1){accum=add(accum,[.015,.018,.024]);continue;}let n=add(add(mul(tangent,u),mul(up,v)),mul(V,Math.sqrt(1-rr)));let pattern=clamp((.5+.5*Math.sin(2.8*u+2*v))*5,0,5.999);let idx=1+Math.floor(pattern);let f=results.fits[mi][idx];let color=modeColor(mode,m,m.color,f.t,n,L,V,f.fit,f.r);
 // very weak second actual light from a different direction for readable dark shadow control.
 let L2=norm([.2,.6,1]);let secondary=modeColor(mode,m,m.color,f.t,n,L2,V,f.fit,f.r);
 accum=add(accum,add(mul(color,3.0),mul(secondary,.35)));
 }let off=((mi*3*72+si*72+y)*W+col*72+x)*3;for(let i=0;i<3;i++)im[off+i]=Math.round(clamp(display(accum[i]/4))*255);}}}
 return {w:W,h:H,im};
}
function png(w,h,im){let raw=new Uint8Array(h*(w*3+1));for(let y=0;y<h;y++)raw.set(im.subarray(y*w*3,(y+1)*w*3),y*(w*3+1)+1);let z=[0x78,1],a=1,b=0;for(let i=0;i<raw.length;i+=65535){let n=Math.min(65535,raw.length-i),last=i+n===raw.length;z.push(last?1:0,n&255,n>>8,(~n)&255,((~n)>>8)&255);for(let j=0;j<n;j++){let v=raw[i+j];z.push(v);a=(a+v)%65521;b=(b+a)%65521;}}let be=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255];z.push(...be((b<<16)|a));let out=[137,80,78,71,13,10,26,10],crc=(arr)=>{let c=-1;for(let x of arr){c^=x;for(let k=0;k<8;k++)c=(c>>>1)^((c&1)?0xedb88320:0);}return(c^-1)>>>0;};function chunk(name,data){let t=name.split("").map(x=>x.charCodeAt(0)),buf=t.concat(data);out.push(...be(data.length),...t);for(let x of data)out.push(x);out.push(...be(crc(buf)));}chunk("IHDR",[...be(w),...be(h),8,2,0,0,0]);chunk("IDAT",z);chunk("IEND",[]);return Uint8Array.from(out);}
function b64(a){let abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",s="";for(let i=0;i<a.length;i+=3){let x=(a[i]<<16)|((a[i+1]??0)<<8)|(a[i+2]??0);s+=abc[(x>>18)&63]+abc[(x>>12)&63]+(i+1<a.length?abc[(x>>6)&63]:"=")+(i+2<a.length?abc[x&63]:"=");}return s;}
function run(){let result=evalAll(),r=render(result);return {result:{...result,fits:undefined},png:b64(png(r.w,r.h,r.im)),width:r.w,height:r.h};}
if(typeof process!=="undefined"&&process.versions?.node){let r=run();import("node:fs").then(fs=>{fs.writeFileSync("relative-results.json",JSON.stringify(r.result,null,2));fs.writeFileSync("relative-sheet.png",Buffer.from(r.png,"base64"));});}
