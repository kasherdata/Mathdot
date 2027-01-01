function run(seed){
 let rnd=()=>((seed=Math.imul(seed,1664525)+1013904223|0)>>>0)/4294967296,f=Math.fround,mul=(a,b)=>f(a*b),add=(a,b)=>f(a+b),sub=(a,b)=>f(a-b);
 let rand=(a,b)=>a+rnd()*(b-a),ir=(a,b)=>Math.floor(rand(a,b+1));
 let rows=[];
 for(let fam of ["fade","smooth","narrow","uneven","overshoot","many","near-duplicate"]){for(let j=0;j<100;j++){
 let xs,ys,ts;
 if(fam==="fade"){xs=[0,rand(.05,.3),rand(.7,.95),1];ys=[0,1,1,0];ts=[0,0,0,0]}
 else if(fam==="narrow"){let c=rand(.08,.92),w=rand(.0002,.004);xs=[0,c-w,c,c+w,1];ys=[0,0,1,0,0];ts=[0,0,0,0,0]}
 else if(fam==="uneven"){let c=rand(.1,.8);xs=[0,c,c+.0001,c+.001,c+.01,1];ys=xs.map(()=>rnd());ts=xs.map(()=>rand(-10,10))}
 else if(fam==="near-duplicate"){let c=rand(.1,.8);xs=[0,c,c+2**-20,1];ys=[0,1,.3,0];ts=[0,0,0,0]}
 else {let n=fam==="many"?ir(16,64):ir(3,9);xs=[0];for(let k=1;k<n-1;k++)xs.push((k+rand(-.25,.25))/(n-1));xs.push(1);ys=xs.map(()=>rnd());ts=xs.map(()=>rand(fam==="overshoot"?-30:-4,fam==="overshoot"?30:4))}
 let p=xs.map((x,k)=>({x:f(x),y:f(ys[k]),l:f(ts[k]),r:f(ts[k])}));let q=[];for(let k=0;k<256;k++){if(k%8===0)q.push(p[k%p.length].x);else if(k%8===1){let i=k%(p.length-1);q.push(f((p[i].x+p[i+1].x)/2))}else if(fam==="narrow"&&k%4===0)q.push(f(rand(p[1].x,p[3].x)));else q.push(f(rand(-.03,1.03)))}rows.push({fam,p,q})}}
 function index(p,x){let l=0,h=p.length-1;while(h-l>1){let m=(l+h)>>1;if(p[m].x<x&&p[m+1].x<x)l=m;else if(p[m].x>x)h=m;else return m}return x>p[h].x?h:l}
 function src(p,x){let i=index(p,x);if(i===p.length-1)return p[i].y;let a=p[i],b=p[i+1],local=sub(x,a.x);if(i===0&&local<=0)return a.y;let d=sub(b.x,a.x);if(Math.abs(d)<1e-5)return b.y;let t=f(local/d);d=f(d/3);let c=add(a.y,mul(d,a.r)),e=sub(b.y,mul(d,b.l)),om=sub(1,t),om2=mul(om,om),om3=mul(om2,om),t2=mul(t,t),t3=mul(t2,t);return add(add(add(mul(a.y,om3),mul(mul(mul(c,om2),t),3)),mul(mul(mul(e,om),t2),3)),mul(b.y,t3))}
 function exact(p,x){let i=index(p,x);if(i===p.length-1)return p[i].y;let a=p[i],b=p[i+1];if(i===0&&x<=a.x)return a.y;let d=b.x-a.x;if(d<1e-5)return b.y;let t=(x-a.x)/d,s=1-t,c=a.y+d*a.r/3,e=b.y-d*b.l/3;return a.y*s*s*s+3*c*s*s*t+3*e*s*t*t+b.y*t*t*t}
 function make(p,B=64){if(p.length<2||p.some((a,i)=>i&&a.x-p[i-1].x<=1e-5))return null;let seg=[];for(let i=0;i+1<p.length;i++){let a=p[i],b=p[i+1],d=b.x-a.x,c=a.y+d*a.r/3,e=b.y-d*b.l/3;seg.push([a.x,1/d,a.y,3*(c-a.y),3*(a.y-2*c+e),b.y-a.y+3*(c-e)])}
 let buckets=new Int16Array(B);for(let i=0;i<B;i++){let l=index(p,i/B),r=index(p,(i+1)/B);buckets[i]=l===r?l:-1}
 return {p,seg,buckets,B}}
 function evalcache(c,x){if(!c)return NaN;let p=c.p;if(x<=p[0].x)return p[0].y;if(x>=p.at(-1).x)return p.at(-1).y;let i=c.buckets[Math.min(c.B-1,Math.floor(x*c.B))];if(i<0)i=index(p,x);let [a,iv,d,e,g,h]=c.seg[i],t=(x-a)*iv;return ((h*t+g)*t+e)*t+d}
 function bake(p,N){let t=new Float32Array(N);for(let i=0;i<N;i++)t[i]=i===0?p[0].y:i===N-1?p.at(-1).y:src(p,f(i/(N-1)));return t}
 function evalbake(c,x){let a=f(x*(c.length-1)),i=Math.floor(a);if(i<0)return c[0];if(i>=c.length-1)return c.at(-1);return add(c[i],mul(sub(c[i+1],c[i]),sub(a,i)))}
 // Independent exact quadratic derivative roots locate maximum cubic chord deviation.
 function adaptive(p,tol){let c=make(p);if(!c)return null;let knots=[[p[0].x,p[0].y]],max=0;for(let i=0;i<c.seg.length;i++){let a=p[i].x,b=p[i+1].x,[,iv,d,e,g,h]=c.seg[i];let poly=t=>((h*t+g)*t+e)*t+d;let split=(l,r,dep)=>{let fl=poly(l),fr=poly(r),s=(fr-fl)/(r-l),A=3*h,B=2*g,C=e-s,dev=0;let roots=[];if(Math.abs(A)<1e-30){if(B!==0)roots.push(-C/B)}else {let D=B*B-4*A*C;if(D>=0){let z=Math.sqrt(D),q=-.5*(B+(B>=0?z:-z));roots.push(q/A);if(q!==0)roots.push(C/q)}}for(let t of roots)if(t>l&&t<r)dev=Math.max(dev,Math.abs(poly(t)-(fl+s*(t-l))));if(dev>tol&&dep<24){let m=(l+r)/2;split(l,m,dep+1);split(m,r,dep+1)}else{max=Math.max(max,dev);knots.push([a+(b-a)*r,fr])}};split(0,1,0)}
 return {knots,analyticMax:max}}
 function adap(c,x){let p=c.knots;if(x<=p[0][0])return p[0][1];if(x>=p.at(-1)[0])return p.at(-1)[1];let l=0,h=p.length-1;while(h-l>1){let m=(l+h)>>1;if(p[m][0]<=x)l=m;else h=m}return p[l][1]+(p[h][1]-p[l][1])*(x-p[l][0])/(p[h][0]-p[l][0])}
 let sums={},valid=[];
 for(let r of rows){let s=sums[r.fam]??={curves:0,refused:0,n:0,srcMax:0,cacheMax:0,b100Max:0,b1000Max:0,adaptMax:0,adaptKnots:0,maxAnalytic:0,cacheBytes:0,fast:0};s.curves++;let c=make(r.p),b100=bake(r.p,100),b1000=bake(r.p,1000),ad=adaptive(r.p,1e-3);if(!c){s.refused++;continue}valid.push({...r,c,b100,b1000,ad});s.adaptKnots+=ad.knots.length;s.maxAnalytic=Math.max(s.maxAnalytic,ad.analyticMax);s.cacheBytes+=c.seg.length*6*8+c.buckets.length*2;for(let x of r.q){s.n++;let e=exact(r.p,x);s.srcMax=Math.max(s.srcMax,Math.abs(src(r.p,x)-e));s.cacheMax=Math.max(s.cacheMax,Math.abs(evalcache(c,x)-e));s.b100Max=Math.max(s.b100Max,Math.abs(evalbake(b100,x)-e));s.b1000Max=Math.max(s.b1000Max,Math.abs(evalbake(b1000,x)-e));s.adaptMax=Math.max(s.adaptMax,Math.abs(adap(ad,x)-e));if(x>0&&x<1&&c.buckets[Math.floor(x*c.B)]>=0)s.fast++}}
 let timing={},sink=0;for(let [name,fn] of [["src",(r,x)=>src(r.p,x)],["exact",(r,x)=>exact(r.p,x)],["cache",(r,x)=>evalcache(r.c,x)],["b100",(r,x)=>evalbake(r.b100,x)],["adaptive",(r,x)=>adap(r.ad,x)]]){let ts=[];for(let t=0;t<5;t++){let st=Date.now();for(let k=0;k<8;k++)for(let r of valid)for(let x of r.q)sink+=fn(r,x);ts.push(Date.now()-st)}timing[name]=ts}
 return {sums,timing,sink}
}
console.log(JSON.stringify([run(15821),run(98971)],null,2))