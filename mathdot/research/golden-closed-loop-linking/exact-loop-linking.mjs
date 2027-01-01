// node exact-loop-linking.mjs
let rng=0xa2e44f91;function rnd(n){rng=(Math.imul(rng,1664525)+1013904223)>>>0;return(rng>>>12)%n}
const subv=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a);
function triangle(a,b,c){let la=norm(a),lb=norm(b),lc=norm(c);if(!la||!lb||!lc)return NaN;return 2*Math.atan2(dot(a,cross(b,c)),la*lb*lc+dot(a,b)*lc+dot(b,c)*la+dot(c,a)*lb)}
function gauss(A,B){let s=0;for(let i=0;i<A.length;i++)for(let j=0;j<B.length;j++){let a=A[i],b=A[(i+1)%A.length],c=B[j],d=B[(j+1)%B.length],p=subv(a,c),q=subv(b,c),r=subv(b,d),t=subv(a,d);s+=triangle(p,q,r)+triangle(p,r,t)}return -s/(4*Math.PI)}
function det(a,b){return BigInt(a[0])*BigInt(b[1])-BigInt(a[1])*BigInt(b[0])}
function pair(A,B){let a=A.a,b=B.a,u=subv(A.b,a),v=subv(B.b,b),w=subv(b,a),den=det(u,v),tn=det(w,v),sn=det(w,u);
if(den===0n){if(det(w,u)===0n||det(w,v)===0n)return null;return 0}
let sign=den>0n?1:-1;if(sign<0){den=-den;tn=-tn;sn=-sn}
if(tn<0n||tn>den||sn<0n||sn>den)return 0;
if(tn===0n||tn===den||sn===0n||sn===den)return null;
let depth=BigInt(a[2]-b[2])*den+BigInt(u[2])*tn-BigInt(v[2])*sn;if(depth===0n)return null;return sign*(depth>0n?1:-1)}
function project(P,k,l){return P.map(([x,y,z])=>[x+k*z,y+l*z,z])}
function edges(P){return P.map((a,i)=>{let b=P[(i+1)%P.length];return{a,b,x0:Math.min(a[0],b[0]),x1:Math.max(a[0],b[0]),y0:Math.min(a[1],b[1]),y1:Math.max(a[1],b[1])}})}
function exactProjection(A,B,k,l){let aa=edges(project(A,k,l)),bb=edges(project(B,k,l)).sort((a,b)=>a.x0-b.x0);if(aa.some(e=>e.x0===e.x1&&e.y0===e.y1)||bb.some(e=>e.x0===e.x1&&e.y0===e.y1))return null;let sum=0,calls=0,visits=0;for(let a of aa)for(let b of bb){visits++;if(b.x0>a.x1)break;if(b.x1<a.x0||b.y1<a.y0||b.y0>a.y1)continue;calls++;let c=pair(a,b);if(c===null)return null;sum+=c}
return sum%2===0?{link:sum/2,calls,visits}:null}
function preflight(P){return Array.isArray(P)&&P.length>=3&&P.every((p,i)=>p.length===3&&p.every(x=>Number.isSafeInteger(x)&&Math.abs(x)<=10000000)&&p.some((x,j)=>x!==P[(i+1)%P.length][j]))}
function checked(A,B,closed){if(!closed||!preflight(A)||!preflight(B))return null;let views=[[0,0],[1,2],[2,-1],[-3,2],[5,7],[-7,4],[11,-3],[3,13]];for(let i=0;i<views.length;i++){let p=exactProjection(A,B,...views[i]);if(p)return {...p,view:i}}return null}
function loop(n,R,center,plane){return Array.from({length:n},(_,i)=>{let t=2*Math.PI*i/n,x=Math.round(R*Math.cos(t)),y=Math.round(R*Math.sin(t));return plane===0?[center+x,y,0]:[center+x,0,y]})}
function transform(P,kind){let a=kind===0?0:rnd(9)-4,b=kind===0?0:rnd(9)-4,c=kind===0?0:rnd(9)-4,tx=rnd(2000000)-1000000,ty=rnd(2000000)-1000000,tz=rnd(2000000)-1000000;return p=>p.map(([x,y,z])=>[x+a*y+tx,y+b*z+ty,z+c*(x+a*y)+tz])}
let results={};for(let kind of ["linked","unlinked","near_linked","near_unlinked","touch","reversed"]){let r={cases:0,accepted:0,refused:0,gaussFinite:0,gaussMaxDiff:0,exactWrong:0,determinantCalls:0,pairBrute:0,viewRetries:0};for(let i=0;i<300;i++){let R=1000+rnd(10000),r2=Math.floor(R/2),n=(4+rnd(13))*4,m=(4+rnd(13))*4,center=kind==="unlinked"?R*3:kind==="near_linked"?R+r2-1:kind==="near_unlinked"?R+r2+1:kind==="touch"?R+r2:R;let a=loop(n,R,0,0),b=loop(m,r2,center,1);if(kind==="reversed")b.reverse();let tr=transform(a,i%3),A=tr(a),B=tr(b),q=checked(A,B,true),g=gauss(A,B);r.cases++;r.pairBrute+=n*m;if(Number.isFinite(g))r.gaussFinite++;if(!q){r.refused++;continue}r.accepted++;r.determinantCalls+=q.calls;r.viewRetries+=q.view;let expected=kind==="unlinked"||kind==="near_unlinked"?0:kind==="touch"?NaN:1;
if(Math.abs(q.link)!==expected){r.exactWrong++;throw Error("unexpected link "+kind+" "+q.link)}
if(Number.isFinite(g))r.gaussMaxDiff=Math.max(r.gaussMaxDiff,Math.abs(q.link-g));if(Math.abs(q.link-g)>1e-6)throw Error("independent mismatch "+kind+" "+q.link+" "+g)
}results[kind]=r}
let controls={open:checked(loop(16,1000,0,0),loop(16,500,1000,1),false)===null,duplicate:checked([[0,0,0],[0,0,0],[1,1,1]],loop(16,500,1000,1),true)===null};if(!controls.open||!controls.duplicate)throw Error("invalid control");let signControls=0;for(let i=0;i<100;i++){let tr=transform([],i%3),A=tr(loop(32,3000,0,0)),B=tr(loop(40,1500,3000,1)),x=checked(A,B,true),y=checked(B,A,true),z=checked(A,[...B].reverse(),true);if(!x||!y||!z||x.link!==y.link||x.link!==-z.link)throw Error('orientation control');signControls++}console.log(JSON.stringify({families:results,controls,signControls},null,2));