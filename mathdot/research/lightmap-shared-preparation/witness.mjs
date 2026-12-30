const F=Math.fround,H=Math.f16round,cl=(x,a,b)=>Math.min(Math.max(x,a),b);
let state=0x123490;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)/16777216;};
function ops(fused){const add=(a,b)=>F(a+b),sub=(a,b)=>F(a-b),mul=(a,b)=>F(a*b),div=(a,b)=>F(a/b),mad=(a,b,c)=>fused?F(a*b+c):add(mul(a,b),c);return {add,sub,mul,div,mad};}
function footprint(uv,size,mode){let {add,sub,mul,div,mad}=ops(mode),w0=a=>mul(F(1/6),mad(a,mad(a,add(-a,3),-3),1)),w1=a=>mul(F(1/6),mad(mul(a,a),mad(3,a,-6),4)),w2=a=>mul(F(1/6),mad(a,mad(a,mad(-3,a,3),3),1)),w3=a=>mul(F(1/6),mul(mul(a,a),a));
 let v=uv.map((x,i)=>mad(x,size[i],.5)),iu=v.map(Math.floor),fu=v.map((x,i)=>sub(x,iu[i]));
 let g0=a=>add(w0(a),w1(a)),g1=a=>add(w2(a),w3(a)),h0=a=>add(-1,div(w1(a),g0(a))),h1=a=>add(1,div(w3(a),g1(a)));
 let gx=[g0(fu[0]),g1(fu[0])],gy=[g0(fu[1]),g1(fu[1])],hx=[h0(fu[0]),h1(fu[0])],hy=[h0(fu[1]),h1(fu[1])],tex=size.map(x=>div(1,x));
 let p=[];for(let j=0;j<2;j++)for(let i=0;i<2;i++)p.push([mul(sub(add(iu[0],hx[i]),.5),tex[0]),mul(sub(add(iu[1],hy[j]),.5),tex[1])]);
 return {p,gx,gy};
}
function sample(p,layer,chan){return F(Math.sin(p[0]*20+p[1]*17+layer*.71+chan*.9)*5+7);}
function interpolate(q,layer,mode){let {add,mul,mad}=ops(mode),out=[];for(let c=0;c<4;c++){let s=q.p.map(p=>sample(p,layer,c));out.push(add(mul(q.gy[0],add(mul(q.gx[0],s[0]),mul(q.gx[1],s[1]))),mul(q.gy[1],add(mul(q.gx[0],s[2]),mul(q.gx[1],s[3])))));}return out;}
function eq(a,b){return a.length===b.length&&a.every((v,i)=>Object.is(v,b[i]));}
let bic=[];
for(let mode=0;mode<2;mode++){let s={mode,queries:0,coordinates:0,weights:0,output:0,mismatch:0};for(let i=0;i<100000;i++){
 let size=i%2===0?[1+Math.floor(rnd()*4096),1+Math.floor(rnd()*4096)]:[1024,2048],uv=[F((rnd()*1.4)-.2),F((rnd()*1.4)-.2),F(Math.floor(rnd()*128)*4)];
 if(i%17===0){uv[0]=F(Math.floor(rnd()*size[0])/size[0]);uv[1]=F(Math.floor(rnd()*size[1])/size[1]);}
 if(i%19===0)uv[0]=-0;
 let u=uv.slice(0,2).map(v=>F(v+0)),p=footprint(u,size,mode);s.queries++;
 for(let j=0;j<4;j++){let a=[F(uv[0]+0),F(uv[1]+0)],layer=F(uv[2]+j),r=footprint(a,size,mode);for(let k=0;k<4;k++){s.coordinates+=2;if(!eq(p.p[k],r.p[k]))s.mismatch++;}s.weights+=4;if(!eq(p.gx,r.gx)||!eq(p.gy,r.gy))s.mismatch++;let x=interpolate(r,layer,mode),y=interpolate(p,layer,mode);s.output+=4;if(!eq(x,y))s.mismatch++;}
 }bic.push(s);}
function momentOps(mode){
 let {add,sub,mul,div,mad}=ops(mode);
 let dot=(a,b)=>add(add(mul(a[0],b[0]),mul(a[1],b[1])),mul(a[2],b[2]));
 let norm=a=>{let l=F(Math.sqrt(dot(a,a)));return a.map(x=>div(x,l));};
 function response(k,mu){let k2=mul(k,k),mu2=mul(mu,mu),d=Math.max(add(sub(1,k2),mul(k2,mu2)),F(1e-6)),d3=mul(d,F(Math.sqrt(d)));
 let sum=add(add(3,mul(mul(6,k2),sub(mul(2,mu2),1))),mul(mul(k2,k2),add(sub(3,mul(12,mu2)),mul(mul(8,mu2),mu2))));
 return div(add(sum,mul(mul(mul(8,k),mu),d3)),mul(mul(4,add(3,k2)),d3));}
 function prep(r,s){let len=F(Math.sqrt(dot(r,r))),inv=div(1,Math.max(len,F(1e-5))),rho=Math.min(len,F(.99)),k=div(mul(3,rho),add(2,F(Math.sqrt(sub(4,mul(mul(3,rho),rho))))));
 let flat=dot(r,s),fr=response(k,cl(mul(flat,inv),-1,1)),corr=div(Math.max(flat,0),Math.max(fr,F(1e-4)));return {inv,k,corr};}
 function evaluate(r,l,n,s,p){let b=response(p.k,cl(mul(dot(r,n),p.inv),-1,1)),fade=Math.max(dot(n,s),0);fade=mul(fade,fade);fade=mul(fade,fade);let m=mode?mad(sub(p.corr,1),fade,1):add(mul(1,sub(1,fade)),mul(p.corr,fade));return mul(mul(mul(4,l),b),m);}
 return {norm,prep,evaluate};
}
let moments=[];
for(let mode=0;mode<2;mode++)for(let halfInput of [false,true]){let R=halfInput?H:F,o=momentOps(mode),s={mode,halfInput,queries:0,components:0,halfOutputs:0,mismatch:0,halfMismatch:0,nonfiniteRefused:0,normalEqualsSurface:0};
for(let i=0;i<100000;i++){let r=[R(rnd()*2-1),R(rnd()*2-1),R(rnd()*2-1)],l=R(rnd()*30);
 if(i%11===0)r=[0,0,0];if(i%17===0)r=[R(rnd()*1e-5),R(rnd()*1e-5),R(rnd()*1e-5)];if(i%19===0)r=[R(.99),0,0];
 let surface=o.norm([F(rnd()*2-1),F(rnd()*2-1),F(rnd()*2-1)]),n=i%3===0?surface:o.norm([F(rnd()*2-1),F(rnd()*2-1),F(rnd()*2-1)]),sp=o.norm([F(rnd()*2-1),F(rnd()*2-1),F(rnd()*2-1)]);
 let p=o.prep(r,surface);s.queries++;if(n===surface)s.normalEqualsSurface++;
 for(let u of [n,sp]){let a=o.evaluate(r,l,u,surface,o.prep(r,surface)),b=o.evaluate(r,l,u,surface,p);if(!Number.isFinite(a)||!Number.isFinite(b)){s.nonfiniteRefused++;continue;}s.components++;if(!Object.is(a,b))s.mismatch++;let aa=H(a),bb=H(b);if(Number.isFinite(aa)&&Number.isFinite(bb)){s.halfOutputs++;if(!Object.is(aa,bb))s.halfMismatch++;}}
 }moments.push(s);}
console.log(JSON.stringify({bic,moments}));
