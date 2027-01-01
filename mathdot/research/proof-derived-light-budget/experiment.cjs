function experiment(){
let s=0x927523ab;const rnd=()=>((s=Math.imul(s,1664525)+1013904223>>>0)/2**32),ri=n=>Math.floor(rnd()*n);
const out={},eps=.125,Q=65536,units=eps*Q;
const dmin=(n,T)=>{let dx=Math.max(n.x0-T[2],T[0]-n.x1,0),dy=Math.max(n.y0-T[3],T[1]-n.y1,0);return 1+dx*dx+dy*dy};
function leafNode(l){return{x0:l[0],x1:l[0],y0:l[1],y1:l[1],I:l[2]}}
function build(L){let x0=Math.min(...L.map(x=>x[0])),x1=Math.max(...L.map(x=>x[0])),y0=Math.min(...L.map(x=>x[1])),y1=Math.max(...L.map(x=>x[1])),I=L.reduce((a,x)=>a+x[2],0),n={x0,x1,y0,y1,I};if(L.length<=4)n.L=L;else{let ax=x1-x0>=y1-y0?0:1;L.sort((a,b)=>a[ax]-b[ax]);let m=L.length>>1;n.a=build(L.slice(0,m));n.b=build(L.slice(m));}return n}
function bnd(n,T,dy){let d=dmin(n,T),den=dy?2**(31-Math.clz32(d)):d;return Math.ceil(n.I*Q/den)}
const value=(l,p)=>l[2]/(1+(p[0]-l[0])**2+(p[1]-l[1])**2);
for(let type of ["uniform","clustered","near","mixed"]){let z={queries:0,exactLights:0,leafOnly:0,leafVisits:0,linearKept:0,linearNodes:0,dyKept:0,dyNodes:0,certificates:0,violations:0,negativeNaive:0,maxError:0};for(let rep=0;rep<50;rep++){let L=Array.from({length:256},()=>type==="clustered"?[180+ri(60),180+ri(60),1+ri(8)]:type==="near"?[ri(28),ri(28),1+ri(8)]:type==="mixed"&&rnd()<.75?[180+ri(60),180+ri(60),1+ri(8)]:[ri(256),ri(256),1+ri(8)]),tree=build(L.slice());
for(let q=0;q<16;q++){let x=type==="uniform"?ri(250):ri(20),y=type==="uniform"?ri(250):ri(20),T=[x,y,x+4,y+4],P=[[x,y],[x+4,y],[x,y+4],[x+4,y+4],[x+2,y+2]];
function choose(kind){let left=units,drop=[],kept=[],vis=0;
function charge(n,b){z.certificates++;if(BigInt(b)*BigInt(dmin(n,T))<BigInt(n.I)*BigInt(Q))z.violations++;left-=b}
function leaf(l){vis++;let n=leafNode(l),b=bnd(n,T,false);if(b<=left){charge(n,b);drop.push(l)}else kept.push(l)}
function visit(n){vis++;let b=bnd(n,T,kind==="dy");if(b<=left){charge(n,b);function collect(k){if(k.L)drop.push(...k.L);else{collect(k.a);collect(k.b)}}collect(n);return}if(n.L)n.L.forEach(leaf);else{let [a,b]=[n.a,n.b].sort((a,b)=>dmin(b,T)-dmin(a,T));visit(a);visit(b)}}
if(kind==="leaf")L.forEach(leaf);else visit(tree);
let max=Math.max(...P.map(p=>drop.reduce((v,l)=>v+value(l,p),0)));if(max>eps+1e-12||max>(units-left)/Q+1e-12||drop.length+kept.length!==L.length)z.violations++;z.maxError=Math.max(z.maxError,max);return[kept.length,vis]}
let a=choose("leaf"),b=choose("linear"),c=choose("dy");z.queries++;z.exactLights+=256;z.leafOnly+=a[0];z.leafVisits+=a[1];z.linearKept+=b[0];z.linearNodes+=b[1];z.dyKept+=c[0];z.dyNodes+=c[1];let naive=L.filter(l=>bnd(leafNode(l),T,false)<=units);if(P.some(p=>naive.reduce((a,l)=>a+value(l,p),0)>eps))z.negativeNaive++;
}}out[type]=z}return out}
console.log(JSON.stringify(experiment(),null,2));
