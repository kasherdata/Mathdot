// Standalone authored braid word validator, node braid.mjs
let st=0xa43298fe;function rand(n){st=(Math.imul(st,1664525)+1013904223)>>>0;return (st>>>12)%n}
const inv=w=>w.slice().reverse().map(x=>-x),str=a=>a.join(",");
function invariants(n,w){let p=Array.from({length:n},(_,i)=>i),c=Array(n*n).fill(0),s=0;for(let x of w){let i=Math.abs(x)-1,j=p[i],k=p[i+1];c[Math.min(j,k)*n+Math.max(j,k)]+=Math.sign(x);s+=Math.sign(x);[p[i],p[i+1]]=[p[i+1],p[i]]}return {p:str(p),s,c:str(c)}}
function reduce(w){let s=[];for(let x of w){if(s.at(-1)===-x)s.pop();else s.push(x)}return s}
function difference(w,v){w=reduce(w);v=reduce(v);let a=0,b=0;while(a<Math.min(w.length,v.length)&&w[a]===v[a])a++;while(b<Math.min(w.length,v.length)-a&&w[w.length-1-b]===v[v.length-1-b])b++;return reduce([...w.slice(a,w.length-b),...inv(v.slice(a,v.length-b))])}
function identical(n,w,cap=25000){let m=Array.from({length:n},(_,i)=>[i+1]),ops=0;function cat(...a){let s=[];for(let l of a)for(let x of l){if(++ops>cap)return null;if(s.at(-1)===-x)s.pop();else s.push(x)}return s}
for(let x of w){let i=Math.abs(x)-1,A=m[i],B=m[i+1],C=x>0?cat(A,B,inv(A)):cat(inv(B),A,B);if(!C)return {status:"unknown",ops};if(x>0){m[i]=C;m[i+1]=A}else{m[i]=B;m[i+1]=C}}
return {status:m.every((v,i)=>v.length===1&&v[0]===i+1)?"equal":"different",ops}}
function matrix(w){let [a,b,c,d]=[1n,0n,0n,1n];for(let x of w){if(x===1){b+=a;d+=c}else if(x===-1){b-=a;d-=c}else if(x===2){a-=b;c-=d}else if(x===-2){a+=b;c+=d}else throw Error("only B3")}return [a,b,c,d].join(",")}
function rw(n,len){return Array.from({length:len},()=> (1+rand(n-1))*(rand(2)?1:-1))}
let all={};for(let kind of ["equiv_braid","equiv_commute","equiv_cancel","perm_writhe_same_pair_diff","pair_same_commutator","random","long"]){let data={N:0,baseline_reject:0,pair_reject:0,oracle_equal:0,oracle_different:0,oracle_unknown:0,funnel_unknown:0,oracle_ops:0,funnel_ops:0,baseline_funnel_ops:0,matrix_funnel_ops:0,matrix_funnel_unknown:0,matrix_disprove:0,expected_equal:0};for(let i=0;i<1000;i++){let n=kind==="equiv_commute"?4+rand(3):kind==="pair_same_commutator"?3:3+rand(4);let len=kind==="long"?60:2+rand(14),w=rw(n,len),v;let known=false;
if(kind==="equiv_braid"){let a=1+rand(n-2),b=a+1,sg=rand(2)?1:-1;w=[...w,a*sg,b*sg,a*sg];v=[...w.slice(0,-3),b*sg,a*sg,b*sg];known=true}
else if(kind==="equiv_commute"){w=[...w,1,3];v=[...w.slice(0,-2),3,1];known=true}
else if(kind==="equiv_cancel"){v=[...w,1,-1];known=true}
else if(kind==="perm_writhe_same_pair_diff"){v=[...w,1,1,-2,-2]}
else if(kind==="pair_same_commutator"){v=[...w,1,1,2,2,-1,-1,-2,-2]}
else {v=rw(n,len)}
let a=invariants(n,w),b=invariants(n,v),base=a.p!==b.p||a.s!==b.s,pair=base||a.c!==b.c,exact=identical(n,difference(w,v));data.N++;data.expected_equal+=known;data.baseline_reject+=base;data.pair_reject+=pair;data["oracle_"+exact.status]++;data.oracle_ops+=exact.ops;data.funnel_ops+=w.length+v.length+(pair?0:exact.ops);data.funnel_unknown+=!pair&&exact.status==="unknown";data.baseline_funnel_ops+=w.length+v.length+(base?0:exact.ops);let mDiff=n===3&&matrix(w)!==matrix(v);data.matrix_funnel_ops+=w.length+v.length+(pair?0:(n===3?4*(w.length+v.length):0)+(mDiff?0:exact.ops));data.matrix_funnel_unknown+=!pair&&!mDiff&&exact.status==='unknown';
if(known&&(pair||exact.status==="different"))throw Error("relation false rejection");
if(pair&&exact.status==="equal")throw Error("false rejection");
if(n===3&&matrix(w)!==matrix(v)){data.matrix_disprove++;if(exact.status==="equal"||known)throw Error("matrix contradiction")}
if(kind==="pair_same_commutator"&&pair)throw Error("bad control");
}all[kind]=data}console.log(JSON.stringify(all,null,2));
function authored(n,w){let pos=Array.from({length:n},(_,i)=>i*4),frames=[pos.map(x=>[x,0])];for(let g of w){let left=pos.indexOf((Math.abs(g)-1)*4),right=pos.indexOf(Math.abs(g)*4),y=pos.map(()=>0);y[left]=Math.sign(g);y[right]=-Math.sign(g);frames.push(pos.map((x,i)=>[x,y[i]]));[pos[left],pos[right]]=[pos[right],pos[left]];frames.push(pos.map((x,i)=>[x,y[i]]));frames.push(pos.map(x=>[x,0]))}return frames}
function extract(frames){let n=frames[0]?.length;if(n<2||!frames.every(f=>f.length===n&&f.every(p=>p.length===2&&p.every(x=>Number.isSafeInteger(x)&&Math.abs(x)<=1e6))))return null;let word=[];
for(let q=0;q+1<frames.length;q++){let a=frames[q],b=frames[q+1],events=[];let order=Array.from({length:n},(_,i)=>i).sort((i,j)=>a[i][0]-a[j][0]);
for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){let dx=BigInt(a[i][0]-a[j][0]),ex=BigInt(b[i][0]-b[j][0]);if(!dx||!ex)return null;if((dx>0n)===(ex>0n))continue;
let num=dx<0n?-dx:dx,den=num+(ex<0n?-ex:ex),dy=BigInt(a[i][1]-a[j][1])*(den-num)+BigInt(b[i][1]-b[j][1])*num;if(!dy)return null;events.push({i,j,num,den,dy});}
events.sort((u,v)=>{let s=u.num*v.den-v.num*u.den;return s<0n?-1:s>0n?1:0});for(let e=0;e<events.length;e++){let {i,j,num,den,dy}=events[e];if(e&&events[e-1].num*den===num*events[e-1].den)return null;let l=order.indexOf(i),r=order.indexOf(j);if(Math.abs(l-r)!==1)return null;word.push((Math.min(l,r)+1)*((l<r)===(dy>0n)?1:-1));[order[l],order[r]]=[order[r],order[l]]}
if(order.some((i,k)=>k&&b[order[k-1]][0]>=b[i][0]))return null;}
return word}
let geom={valid:0,degenerate_refused:0};for(let i=0;i<1000;i++){let n=3+rand(5),w=rw(n,1+rand(20)),a=authored(n,w),e=extract(a);if(!e||str(e)!==str(w))throw Error("geometry extraction failed");geom.valid++;let b=authored(n,w);let l=b[1].findIndex(p=>p[1]!==0),r=b[1].findIndex((p,j)=>j!==l&&p[1]!==0);b[1][l][1]=b[1][r][1]=b[2][l][1]=b[2][r][1]=0;if(extract(b)!==null)throw Error("intersection not refused");geom.degenerate_refused++}
const controls=[[[[-1,0],[1,1]],[[0,0],[0,1]]],[[[-2,1],[0,0],[2,-1]],[[2,1],[0,0],[-2,-1]]]];for(let f of controls){if(extract(f)!==null)throw Error("ambiguous projection");geom.degenerate_refused++}
console.log(JSON.stringify(geom));