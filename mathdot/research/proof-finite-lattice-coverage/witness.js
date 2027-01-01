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
let seed=1239821;const rnd=(n)=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};const R=(a,b)=>BigInt(a+rnd(b-a+1));let stats={small:0,large:0,giant:0,edge:0,mismatch:0,smallRowDiv:0,smallFastDiv:0,largeRowDiv:0,largeFastDiv:0,largeRows:0,largeSegments:0,giantMaxSegments:0,giantClipped:0,smallFastWins:0,largeFastWins:0,smallDdaUpdates:0,largeDdaUpdates:0,smallDdaDiv:0,largeDdaDiv:0,smallDdaMs:0,largeDdaMs:0,smallEnvelopeMs:0,largeEnvelopeMs:0,smallHybridDiv:0,largeHybridDiv:0};
function assert(a,b,label){if(a!==b)throw Error(label+" "+a+" != "+b)}
for(let j=0;j<1400;j++){
 let Q=[1n,4n,16n,256n][j%4],o=[BigInt(rnd(Number(Q))),BigInt(rnd(Number(Q)))],rect=[-8n,8n,-8n,8n],v=Array.from({length:3},()=>[R(-12,12)*Q+R(0,Number(Q)-1),R(-12,12)*Q+R(0,Number(Q)-1)]);
 if(j%11===0)v[2]=v[0].slice();let p=prep(v,Q,o,rect),a=row(p),t=Date.now(),d=dda(p);stats.smallDdaMs+=Date.now()-t;t=Date.now();let b=envelope(p);stats.smallEnvelopeMs+=Date.now()-t;assert(a.count,d.count,"small DDA");assert(a.count,b.count,"small row");stats.smallDdaUpdates+=d.w.updates;stats.smallDdaDiv+=d.w.div;stats.smallHybridDiv+=(p.empty||p.hi-p.lo<64n?d.w.div:b.w.div);assert(b.count,bruteRaw(v,Q,o,rect),"independent raw edge brute");assert(b.count,envelope(prep([v[0],v[2],v[1]],Q,o,rect)).count,"winding reverse");stats.small++;stats.smallRowDiv+=a.w.div;stats.smallFastDiv+=b.w.div;stats.smallFastWins+=b.w.div<a.w.div?1:0;
}
for(let j=0;j<80;j++){
 let Q=16n,h=BigInt(64+rnd(12000)),w=BigInt(64+rnd(10000)),rect=[-w,w,-h,h],o=[R(0,15),R(0,15)],v=Array.from({length:3},()=>[BigInt(rnd(2*Number(w)+1)-Number(w))*Q+R(0,15),BigInt(rnd(2*Number(h)+1)-Number(h))*Q+R(0,15)]);
 let p=prep(v,Q,o,rect),a=row(p),t=Date.now(),d=dda(p);stats.largeDdaMs+=Date.now()-t;t=Date.now();let b=envelope(p);stats.largeEnvelopeMs+=Date.now()-t;assert(a.count,d.count,"large DDA");assert(a.count,b.count,"large row");stats.largeDdaUpdates+=d.w.updates;stats.largeDdaDiv+=d.w.div;stats.largeHybridDiv+=(p.empty||p.hi-p.lo<64n?d.w.div:b.w.div);stats.large++;stats.largeRowDiv+=a.w.div;stats.largeFastDiv+=b.w.div;stats.largeRows+=a.w.rows;stats.largeSegments+=b.w.segments;stats.largeFastWins+=b.w.div<a.w.div?1:0;
}
for(let j=0;j<180;j++){
 let Q=16n,w=BigInt(1+rnd(2000000000)),h=BigInt(1+rnd(2000000000)),o=[R(0,15),R(0,15)],rect=[0n,w,0n,h],v=[[0n,0n],[w*Q,0n],[w*Q,h*Q],[0n,h*Q]];
 let p=prep([v[0],v[1],v[2]],Q,o,rect),q=prep([v[0],v[2],v[3]],Q,o,rect),a=envelope(p),b=envelope(q);assert(a.count+b.count,w*h,"giant split");stats.giant++;let x0=BigInt(rnd(Number(w)+1)),x1=BigInt(rnd(Number(w)+1)),y0=BigInt(rnd(Number(h)+1)),y1=BigInt(rnd(Number(h)+1));let clip=[min(x0,x1),max(x0,x1),min(y0,y1),max(y0,y1)];// Chosen y-up inclusion: left/bottom included, right/top excluded.
let expected=max(0n,min(clip[1],w-1n)-max(clip[0],0n)+1n)*max(0n,min(clip[3],h-1n)-max(clip[2],0n)+1n);
assert(envelope(prep([v[0],v[1],v[3]],Q,o,clip)).count+envelope(prep([v[1],v[2],v[3]],Q,o,clip)).count,expected,"giant clip alternate diagonal");stats.giantClipped++;
stats.giantMaxSegments=Math.max(stats.giantMaxSegments,a.w.segments,b.w.segments);
}
for(let j=0;j<32;j++){
 let Q=16n,w=BigInt(j+1),h=BigInt(32-j),o=[0n,0n],rect=[-2n,w+2n,-2n,h+2n],v=[[0n,0n],[w*Q,0n],[w*Q,h*Q],[0n,h*Q]];let p=prep([v[0],v[1],v[2]],Q,o,rect),q=prep([v[0],v[2],v[3]],Q,o,rect);assert(envelope(p).count+envelope(q).count,w*h,"edge split");assert(envelope(p).count,brute(p),"edge brute");stats.edge++;
}
assert(prep([[0n,0n],[1n,0n],[0n,1n]],0n,[0n,0n],[0n,1n,0n,1n]),null,"invalid quantization");assert(prep([[0n,0n],[1n,0n],[0n,1n]],1n,[1n,0n],[0n,1n,0n,1n]),null,"invalid offset");assert(prep([[0n,0n],[1n,0n],[0n,1n]],1n,[0n,0n],[1n,0n,0n,1n]),null,"invalid rectangle");stats.invalid=3;const RESULT=stats;
console.log(JSON.stringify(RESULT,null,2));
