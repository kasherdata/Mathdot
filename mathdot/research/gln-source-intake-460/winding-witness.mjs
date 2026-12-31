"use strict";
// Independent exact integer oriented boundary chain / planar winding witness.
// No native or generic 3D topology claim.
function orient(a,b,c){return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])}
function key(a){return a.join(",")}function edge(a,b){return key(a)+"|"+key(b)}function eq(a,b){return key(a)===key(b)}function gcd(a,b){a=Math.abs(a);b=Math.abs(b);while(b){let r=a%b;a=b;b=r}return a}
function add(m,a,b){if(eq(a,b))return;let x=edge(a,b),y=edge(b,a),k=x<y?x:y,v=x<y?1:-1;m.set(k,(m.get(k)||0)+v);if(!m.get(k))m.delete(k)}
function splitAdd(m,a,b){let n=gcd(b[0]-a[0],b[1]-a[1]);if(!n)return;let dx=(b[0]-a[0])/n,dy=(b[1]-a[1])/n;for(let i=0;i<n;i++)add(m,[a[0]+i*dx,a[1]+i*dy],[a[0]+(i+1)*dx,a[1]+(i+1)*dy])}
function chain(loops,split=true){let m=new Map();for(let l of loops)for(let i=0;i<l.length;i++)(split?splitAdd:add)(m,l[i],l[(i+1)%l.length]);return m}
function same(a,b){return a.size===b.size&&[...a].every(([k,v])=>b.get(k)===v)}
function area2(l){return l.reduce((s,a,i)=>{let b=l[(i+1)%l.length];return s+a[0]*b[1]-a[1]*b[0]},0)}
function grid(w,h,ok,seed){let t=[];for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(ok(x,y)){let a=[x,y],b=[x+1,y],c=[x+1,y+1],d=[x,y+1];if((Math.imul(x+1,17431)^Math.imul(y+7,41257)^seed)&1)t.push([a,b,d],[b,c,d]);else t.push([a,b,c],[a,c,d])}return t}
function rect(x,y,w,h,flip=false){let v=[[x,y],[x+w,y],[x+w,y+h],[x,y+h]];return flip?v.reverse():v}
function triRect(x,y,w,h){let [a,b,c,d]=rect(x,y,w,h);return [[a,b,c],[a,c,d]]}
const DEN=7;
function loc(a,b,p){let A=[a[0]*DEN,a[1]*DEN],B=[b[0]*DEN,b[1]*DEN];return orient(A,B,p)}
function on(a,b,p){return loc(a,b,p)===0&&p[0]>=Math.min(a[0],b[0])*DEN&&p[0]<=Math.max(a[0],b[0])*DEN&&p[1]>=Math.min(a[1],b[1])*DEN&&p[1]<=Math.max(a[1],b[1])*DEN}
function winding(loop,p){let w=0;for(let i=0;i<loop.length;i++){let a=loop[i],b=loop[(i+1)%loop.length];if(on(a,b,p))return null;let py=p[1],ya=a[1]*DEN,yb=b[1]*DEN,s=loc(a,b,p);if(ya<=py&&yb>py&&s>0)w++;if(yb<=py&&ya>py&&s<0)w--}return w}
function audit(name,border,tri){let c=chain(tri),t=chain(border),valid=same(c,t),positive=tri.every(x=>area2(x)>0),T=tri.reduce((s,x)=>s+area2(x),0),B=border.reduce((s,x)=>s+area2(x),0),v=new Set(),e=new Set();
for(let l of tri)for(let i=0;i<3;i++){let a=l[i],b=l[(i+1)%3];v.add(key(a));let q=edge(a,b),r=edge(b,a);e.add(q<r?q:r)}
let chi=v.size-e.size+tri.length,raw=same(chain(tri,false),chain(border,false)),counts={q:0,skipped:0,windingDisagree:0,coverageDisagree:0,overlap:0,missing:0,extra:0};let all=[...border.flat(),...tri.flat()],X=all.map(p=>p[0]),Y=all.map(p=>p[1]);
for(let y=Math.min(...Y)-1;y<=Math.max(...Y)+1;y++)for(let x=Math.min(...X)-1;x<=Math.max(...X)+1;x++)for(let [ox,oy]of [[2,3],[4,1],[1,5],[5,6]]){let p=[x*DEN+ox,y*DEN+oy],w=border.map(l=>winding(l,p)),s=tri.map(l=>winding(l,p));if([...w,...s].includes(null)){counts.skipped++;continue}let expected=w.reduce((a,b)=>a+b,0),signed=s.reduce((a,b)=>a+b,0),physical=s.reduce((a,b)=>a+Math.abs(b),0);counts.q++;if(signed!==expected)counts.windingDisagree++;if(physical!==Number(expected===1))counts.coverageDisagree++;if(physical>1)counts.overlap++;if(expected===1&&physical===0)counts.missing++;if(expected===0&&physical!==0)counts.extra++}
if(valid&&counts.windingDisagree)throw Error("chain/winding violation");if(valid&&positive&&counts.coverageDisagree&&name!=="wrong-winding-hole")throw Error("positive coverage violation");
return {name,triangles:tri.length,chainMatch:valid,rawEdgeChainMatch:raw,allPositive:positive,signedAreaMatch:T===B,chi,counts}}
function main(){let cases=[];for(let i=0;i<10;i++){let w=5+i%4,h=5+(i*3)%4;cases.push(audit("rectangle-"+i,[rect(0,0,w,h)],grid(w,h,()=>true,i)));if(i<6){let border=[rect(0,0,w,h),rect(1,1,2,2,true)];cases.push(audit("hole-"+i,border,grid(w,h,(x,y)=>!(x>=1&&x<3&&y>=1&&y<3),i)))}}
let L=[[0,0],[6,0],[6,2],[2,2],[2,6],[0,6]];cases.push(audit("concave-L",[L],grid(6,6,(x,y)=>x<2||y<2,9)));
let B=[rect(0,0,6,6)],good=grid(6,6,()=>true,4),bad=good.slice(2);bad.push(good[10],good[11]);cases.push(audit("area-equal-missing-duplicate",B,bad));
let ring=[[2,0],[0,2],[-2,0],[0,-2],[4,0],[0,4],[-4,0],[0,-4]],fan=ring.map((v,i)=>[[0,0],v,ring[(i+1)%ring.length]]);cases.push(audit("Euler-one-area-equal-overlap-fan",[rect(-4,-4,2,19)],fan));
let extra=[[1,1],[4,1],[1,4]],cancel=good.concat([extra,[...extra].reverse()]);cases.push(audit("inverted-pair-cancels-boundary",B,cancel));
cases.push(audit("T-junction-valid-coverage-not-shared-edges",[rect(0,0,4,4)],triRect(0,0,2,4).concat(triRect(2,0,2,2),triRect(2,2,2,2))));
cases.push(audit("wrong-winding-hole",[rect(0,0,6,6),rect(2,2,2,2)],grid(6,6,(x,y)=>!(x>=2&&x<4&&y>=2&&y<4),2)));
return cases}
if(typeof process!=="undefined") console.log(JSON.stringify(main(),null,2));
