"use strict";
const fd=(a,b)=>{if(b<=0n)throw Error("denominator");let q=a/b,r=a%b;return q-(r<0n?1n:0n)};
const cd=(a,b)=>-fd(-a,b), min=(a,b)=>a<b?a:b,max=(a,b)=>a>b?a:b;
const cross=(p,q,r)=>(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
function prep(v,Q,off,rect){
 if(Q<=0n||off.some(t=>t<0n||t>=Q)||rect[0]>rect[1]||rect[2]>rect[3])return null;
 let area=cross(v[0],v[1],v[2]);if(!area)return {empty:true};
 if(area<0n)v=[v[0],v[2],v[1]];
 // y-up convention: edge is included when direction is downward or horizontal right.
 // Reverse direction complements edge inclusion. No hardware top-left claim.
 let lo=rect[2],hi=rect[3],L=[[0n,rect[0],1n]],U=[[0n,rect[1],1n]],E=[];
 for(let i=0;i<3;i++){let p=v[i],q=v[(i+1)%3],dx=q[0]-p[0],dy=q[1]-p[1],bias=dy<0n||(dy===0n&&dx>0n)?0n:1n;let A=-dy*Q,B=dx*Q,C=dx*(off[1]-p[1])-dy*(off[0]-p[0])-bias;E.push([A,B,C]);if(A>0n)L.push([-B,-C,A]);else if(A<0n)U.push([B,C,-A]);else if(B>0n)lo=max(lo,cd(-C,B));else if(B<0n)hi=min(hi,fd(C,-B));else if(C<0n)return {empty:true};}
 // exact y-domain from triangle bbox (strong row scan)
 lo=max(lo,cd(v.reduce((a,p)=>min(a,p[1]),v[0][1])-off[1],Q));hi=min(hi,fd(v.reduce((a,p)=>max(a,p[1]),v[0][1])-off[1],Q));
 return {L,U,E,lo,hi,rect,empty:lo>hi};
}
const val=(l,y)=>l[0]*y+l[1];
function cmp(l,u,y){return val(l,y)*u[2]-val(u,y)*l[2];}
function bound(L,U,y,w){let l=L[0],u=U[0];for(let z of L.slice(1)){w.cmp++;if(cmp(z,l,y)>0n)l=z;}for(let z of U.slice(1)){w.cmp++;if(cmp(z,u,y)<0n)u=z;}return [l,u];}
function row(p){let w={cmp:0,div:0,rows:0},count=0n;if(p.empty)return {count,w};for(let y=p.lo;y<=p.hi;y++){w.rows++;let [l,u]=bound(p.L,p.U,y,w);w.div+=2;count+=max(0n,fd(val(u,y),u[2])-cd(val(l,y),l[2])+1n);}return {count,w};}
function bruteRaw(v,Q,o,rect){let area=cross(v[0],v[1],v[2]);if(area===0n)return 0n;let count=0n;for(let y=rect[2];y<=rect[3];y++)for(let x=rect[0];x<=rect[1];x++){let a=[Q*x+o[0],Q*y+o[1]],inside=true;for(let i=0;i<3;i++){let p=v[i],q=v[(i+1)%3];if(area<0n)[p,q]=[q,p];let z=cross(p,q,a),dy=q[1]-p[1],dx=q[0]-p[0];if(z<0n||(z===0n&&!(dy<0n||(dy===0n&&dx>0n)))){inside=false;break;}}if(inside)count++;}return count;}
function brute(p){let count=0n;if(p.empty)return count;for(let y=p.lo;y<=p.hi;y++)for(let x=p.rect[0];x<=p.rect[1];x++)if(p.E.every(([a,b,c])=>a*x+b*y+c>=0n))count++;return count;}
function floors(n,m,a,b,w){let qa=fd(a,m),qb=fd(b,m),ans=qa*n*(n-1n)/2n+qb*n;a-=qa*m;b-=qb*m;w.div+=2;while(true){if(a>=m){ans+=(n-1n)*n*(a/m)/2n;a%=m;w.div+=2}if(b>=m){ans+=n*(b/m);b%=m;w.div+=2}let top=a*n+b;if(top<m)return ans;n=top/m;b=top%m;w.div+=2;[m,a]=[a,m];if(m===0n)throw Error("bad euclid")}}
function dda(p){let w={updates:0,div:0,rows:0},count=0n;if(p.empty)return {count,w};function start(l,neg){let [a,b,m]=l;if(neg){a=-a;b=-b}let q=fd(a*p.lo+b,m),r=a*p.lo+b-q*m,step=fd(a,m),rem=a-step*m;w.div+=2;return {q,r,step,rem,m};}let lower=p.L.map(l=>start(l,true)),upper=p.U.map(l=>start(l,false));for(let y=p.lo;y<=p.hi;y++){w.rows++;let l=lower[0].q,u=upper[0].q;for(let z of lower)l=min(l,z.q);for(let z of upper)u=min(u,z.q);count+=max(0n,l+u+1n);for(let z of [...lower,...upper]){z.q+=z.step;z.r+=z.rem;if(z.r>=z.m){z.r-=z.m;z.q++}w.updates++;}}return {count,w};}
function envelope(p){let w={cmp:0,div:0,segments:0,cuts:0}, count=0n;if(p.empty)return {count,w};let all=[...p.L,...p.U],ends=new Set([p.lo,p.hi+1n]);for(let i=0;i<all.length;i++)for(let j=0;j<i;j++){let [a,b,m]=all[i],[c,d,n]=all[j];let A=a*n-c*m,B=b*n-d*m;if(A===0n)continue;if(A<0n){A=-A;B=-B}let t=fd(-B,A);w.div++;for(let q of [t,t+1n])if(q>p.lo&&q<=p.hi){ends.add(q)}}let sorted=[...ends].sort((a,b)=>a<b?-1:a>b?1:0);w.cuts=sorted.length;for(let i=0;i<sorted.length-1;i++){let y=sorted[i],n=sorted[i+1]-y;let [l,u]=bound(p.L,p.U,y,w);w.cmp++;if(cmp(l,u,y)>0n)continue;w.segments++;let t=floors(n,u[2],u[0],val(u,y),w)+floors(n,l[2],-l[0],-val(l,y),w)+n;if(t<0n)throw Error("negative");count+=t;}return {count,w};}

function i1(n){return n*(n-1n)/2n}
function i2(n){return n*(n-1n)*(2n*n-1n)/6n}
function momentFloor(n,m,a,b,w,depth=0){
 if(n<0n||m<=0n)throw Error("bad moment inputs");
 w.calls++;w.depth=Math.max(w.depth,depth);if(!n)return [0n,0n,0n];
 let A=fd(a,m),B=fd(b,m),ar=a-A*m,br=b-B*m;
 let Y=fd(ar*(n-1n)+br,m),S=0n,T=0n,V=0n;w.div+=3;
 if(Y>0n){if(ar<=0n)throw Error("positive threshold requires positive slope");
   let [p,q,r]=momentFloor(Y,ar,m,m-br+ar-1n,w,depth+1);
   S=n*Y-p;T=i1(n)*Y-(r-p)/2n;V=n*Y*Y-(2n*q+p);
 }
 return [S+A*i1(n)+B*n,T+A*i2(n)+B*i1(n),V+2n*A*T+2n*B*S+A*A*i2(n)+2n*A*B*i1(n)+B*B*n];
}
const zero=()=>[0n,0n,0n], plus=(a,b)=>a.map((x,i)=>x+b[i]);
function weightedEnvelope(p){let w={cmp:0,div:0,segments:0,cuts:0,calls:0,depth:0}, out=zero();if(p.empty)return {out,w};let all=[...p.L,...p.U],ends=new Set([p.lo,p.hi+1n]);for(let i=0;i<all.length;i++)for(let j=0;j<i;j++){let [a,b,m]=all[i],[c,d,n]=all[j];let A=a*n-c*m,B=b*n-d*m;if(A===0n)continue;if(A<0n){A=-A;B=-B}let t=fd(-B,A);w.div++;for(let q of [t,t+1n])if(q>p.lo&&q<=p.hi)ends.add(q)}let sorted=[...ends].sort((a,b)=>a<b?-1:a>b?1:0);w.cuts=sorted.length;for(let i=0;i<sorted.length-1;i++){let y=sorted[i],n=sorted[i+1]-y;let [l,u]=bound(p.L,p.U,y,w);w.cmp++;if(cmp(l,u,y)>0n)continue;w.segments++;let [U,UIT,U2]=momentFloor(n,u[2],u[0],val(u,y),w),[L,LIT,L2]=momentFloor(n,l[2],-l[0],-val(l,y),w);
 let count=U+L+n,sx=(U2+U-L2-L)/2n,sy=y*count+UIT+LIT+i1(n);if(count<0n)throw Error("negative count");out=plus(out,[count,sx,sy]);}return {out,w};}
function weightedDDA(p){let w={updates:0,div:0,rows:0},out=zero();if(p.empty)return {out,w};function start(l,neg){let [a,b,m]=l;if(neg){a=-a;b=-b}let q=fd(a*p.lo+b,m),r=a*p.lo+b-q*m,step=fd(a,m),rem=a-step*m;w.div+=2;return {q,r,step,rem,m};}let lower=p.L.map(l=>start(l,true)),upper=p.U.map(l=>start(l,false));let all=[...lower,...upper];for(let y=p.lo;y<=p.hi;y++){w.rows++;let l=lower[0].q,u=upper[0].q;for(let z of lower)l=min(l,z.q);for(let z of upper)u=min(u,z.q);let c=max(0n,l+u+1n);if(c){out[0]+=c;out[1]+=(u-l)*c/2n;out[2]+=y*c;}for(let z of all){z.q+=z.step;z.r+=z.rem;if(z.r>=z.m){z.r-=z.m;z.q++}w.updates++;}}return {out,w};}
function weightedBrute(v,Q,o,rect){let area=cross(v[0],v[1],v[2]),out=zero();if(!area)return out;for(let y=rect[2];y<=rect[3];y++)for(let x=rect[0];x<=rect[1];x++){let a=[Q*x+o[0],Q*y+o[1]],inside=true;for(let i=0;i<3;i++){let p=v[i],q=v[(i+1)%3];if(area<0n)[p,q]=[q,p];let z=cross(p,q,a),dy=q[1]-p[1],dx=q[0]-p[0];if(z<0n||(z===0n&&!(dy<0n||(dy===0n&&dx>0n)))){inside=false;break;}}if(inside){out[0]++;out[1]+=x;out[2]+=y;}}return out;}
let seed=928771;const rnd=(n)=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};const R=(a,b)=>BigInt(a+rnd(b-a+1));
let stats={floorCases:0,small:0,large:0,giant:0,maxDepth:0,largeDdaUpdates:0,largeMomentCalls:0,smallDdaMs:0,smallMomentMs:0,largeDdaMs:0,largeMomentMs:0,negativeNonaffine:0,negativeOverlap:0};
function eq(a,b,label){if(a.length!==b.length||a.some((x,i)=>x!==b[i]))throw Error(label+" "+a+" != "+b)}
for(let j=0;j<5000;j++){
 let n=R(0,96),m=R(1,257),a=R(-1000,1000),b=R(-1000,1000),w={calls:0,depth:0,div:0},ref=zero();for(let i=0n;i<n;i++){let f=fd(a*i+b,m);ref[0]+=f;ref[1]+=i*f;ref[2]+=f*f}eq(momentFloor(n,m,a,b,w),ref,"floor oracle");stats.floorCases++;stats.maxDepth=Math.max(stats.maxDepth,w.depth);
}
for(let j=0;j<1400;j++){
 let Q=[1n,4n,16n,256n][j%4],o=[BigInt(rnd(Number(Q))),BigInt(rnd(Number(Q)))],rect=[-8n,8n,-8n,8n],v=Array.from({length:3},()=>[R(-12,12)*Q+R(0,Number(Q)-1),R(-12,12)*Q+R(0,Number(Q)-1)]);if(j%11===0)v[2]=v[0].slice();
 let p=prep(v,Q,o,rect),t=Date.now(),d=weightedDDA(p);stats.smallDdaMs+=Date.now()-t;t=Date.now();let f=weightedEnvelope(p);stats.smallMomentMs+=Date.now()-t;
 eq(f.out,d.out,"small DDA");eq(f.out,weightedBrute(v,Q,o,rect),"independent weighted brute");eq(f.out,weightedEnvelope(prep([v[0],v[2],v[1]],Q,o,rect)).out,"winding");
 let c=R(-100,100),dx=R(-10,10),dy=R(-10,10);let affine=f.out[0]*(c+dx*o[0]+dy*o[1])+dx*Q*f.out[1]+dy*Q*f.out[2];
 // independent direct affine color summation: one sample with exact integer color per actual covered point
 let q=zero();let area=cross(v[0],v[1],v[2]),sum=0n;if(area)for(let yy=rect[2];yy<=rect[3];yy++)for(let xx=rect[0];xx<=rect[1];xx++){let sub=[xx,xx,yy,yy];if(weightedBrute(v,Q,o,sub)[0])sum+=c+dx*(Q*xx+o[0])+dy*(Q*yy+o[1]);}if(affine!==sum)throw Error("affine mismatch");stats.small++;
}
for(let j=0;j<90;j++){
 let Q=16n,h=BigInt(64+rnd(12000)),w=BigInt(64+rnd(10000)),rect=[-w,w,-h,h],o=[R(0,15),R(0,15)],v=Array.from({length:3},()=>[BigInt(rnd(2*Number(w)+1)-Number(w))*Q+R(0,15),BigInt(rnd(2*Number(h)+1)-Number(h))*Q+R(0,15)]);
 let p=prep(v,Q,o,rect),t=Date.now(),d=weightedDDA(p);stats.largeDdaMs+=Date.now()-t;t=Date.now();let f=weightedEnvelope(p);stats.largeMomentMs+=Date.now()-t;eq(f.out,d.out,"large DDA");stats.large++;stats.largeDdaUpdates+=d.w.updates;stats.largeMomentCalls+=f.w.calls;stats.maxDepth=Math.max(stats.maxDepth,f.w.depth);
}
for(let j=0;j<200;j++){
 let Q=16n,w=BigInt(1+rnd(2000000000)),h=BigInt(1+rnd(2000000000)),o=[R(0,15),R(0,15)],v=[[0n,0n],[w*Q,0n],[w*Q,h*Q],[0n,h*Q]],x0=BigInt(rnd(Number(w)+1)),x1=BigInt(rnd(Number(w)+1)),y0=BigInt(rnd(Number(h)+1)),y1=BigInt(rnd(Number(h)+1)),clip=[min(x0,x1),max(x0,x1),min(y0,y1),max(y0,y1)];
 let xl=max(clip[0],0n),xh=min(clip[1],w-1n),yl=max(clip[2],0n),yh=min(clip[3],h-1n),nx=max(0n,xh-xl+1n),ny=max(0n,yh-yl+1n),N=nx*ny,expected=[N,(xl+xh)*N/2n,(yl+yh)*N/2n];
 let a=plus(weightedEnvelope(prep([v[0],v[1],v[2]],Q,o,clip)).out,weightedEnvelope(prep([v[0],v[2],v[3]],Q,o,clip)).out),b=plus(weightedEnvelope(prep([v[0],v[1],v[3]],Q,o,clip)).out,weightedEnvelope(prep([v[1],v[2],v[3]],Q,o,clip)).out);eq(a,expected,"giant rect");eq(b,expected,"giant alt diagonal");stats.giant++;
}
let a=[[-1n,0n],[1n,0n]],b=[[0n,-1n],[0n,1n]],mom=v=>v.reduce((m,[x,y])=>plus(m,[1n,x,y]),zero());eq(mom(a),mom(b),"same moments");if(a.reduce((s,[x])=>s+x*x,0n)!==b.reduce((s,[x])=>s+x*x,0n))stats.negativeNonaffine++;
const v=[[0n,0n],[8n,0n],[0n,8n]],p=prep(v,1n,[0n,0n],[0n,8n,0n,8n]),M=weightedEnvelope(p).out;if(plus(M,M)[0]!==M[0])stats.negativeOverlap++;

function classifyRect(v,Q,o,rect){let area=cross(v[0],v[1],v[2]);if(!area)return "empty";if(area<0n)v=[v[0],v[2],v[1]];
 let corners=[[rect[0],rect[2]],[rect[0],rect[3]],[rect[1],rect[2]],[rect[1],rect[3]]].map(([x,y])=>[Q*x+o[0],Q*y+o[1]]),full=true;
 for(let i=0;i<3;i++){let p=v[i],q=v[(i+1)%3],dx=q[0]-p[0],dy=q[1]-p[1],bias=dy<0n||(dy===0n&&dx>0n)?0n:1n;
 let z=corners.map(c=>cross(p,q,c)-bias);if(z.every(t=>t<0n))return "empty";if(z.some(t=>t<0n))full=false;}return full?"full":"mixed";}
function rectMom(r){let n=(r[1]-r[0]+1n)*(r[3]-r[2]+1n);return [n,(r[0]+r[1])*n/2n,(r[2]+r[3])*n/2n];}
stats.tiled={};
for(let size of [128,1024,8192]){
 let tiles=16,Q=16n,d=BigInt(size/tiles),z={full:0,empty:0,mixed:0,ddaUpdates:0,hybridDdaUpdates:0,hybridCalls:0,ddaMs:0,hybridMs:0};stats.tiled[size]=z;
 for(let j=0;j<12;j++){let N=BigInt(size)*Q,o=[R(0,15),R(0,15)],v;if(j%3===0)v=[[0n,0n],[N,0n],[N/2n,N]];else if(j%3===1)v=[[N/2n,N/2n],[N/2n+Q*3n,N/2n],[N/2n,N/2n+Q*2n]];else v=Array.from({length:3},()=>[R(-size,2*size)*Q+R(0,15),R(-size,2*size)*Q+R(0,15)]);
 let total=zero();
 for(let yy=0;yy<tiles;yy++)for(let xx=0;xx<tiles;xx++){
 let r=[BigInt(xx)*d,BigInt(xx+1)*d-1n,BigInt(yy)*d,BigInt(yy+1)*d-1n],cl=classifyRect(v,Q,o,r);z[cl]++;let p=prep(v,Q,o,r),exact=weightedDDA(p);let t=Date.now(),base;if(cl==="empty")base=zero();else if(cl==="full")base=rectMom(r);else {let b=weightedDDA(p);base=b.out;z.ddaUpdates+=b.w.updates}z.ddaMs+=Date.now()-t;
 t=Date.now();let cand;if(cl==="empty")cand=zero();else if(cl==="full")cand=rectMom(r);else if(p.empty||p.hi-p.lo<64n){let q=weightedDDA(p);cand=q.out;z.hybridDdaUpdates+=q.w.updates;}else{let q=weightedEnvelope(p);cand=q.out;z.hybridCalls+=q.w.calls}z.hybridMs+=Date.now()-t;eq(base,exact.out,"full-empty classifier");eq(cand,exact.out,"tiled hybrid");total=plus(total,cand);
 }
 eq(total,weightedEnvelope(prep(v,Q,o,[0n,BigInt(size)-1n,0n,BigInt(size)-1n])).out,"tile additivity");
 }
}
const RESULT=stats;
console.log(JSON.stringify(RESULT,null,2));
