function generate(perMode=128){
let seed=418239233;const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),ri=n=>Math.floor(rnd()*(2*n+1))-n,f=Math.fround;
let buf=new DataView(new ArrayBuffer(4));function z(x){buf.setFloat32(0,x);let b=buf.getUint32(0),n=b&0x7fffff,e=(b>>>23)&255;if(e===255)throw Error('nonfinite');return (b>>>31?-1n:1n)*BigInt(e?n+0x800000:n)<<BigInt(e?e-1:0);}
function rawF(){let x;do{buf.setUint32(0,Math.floor(rnd()*4294967296));x=buf.getFloat32(0);}while(!Number.isFinite(x));return x;}function oracle(q){let lo=[0n,1n],hi=[1n,1n];const gt=(a,b)=>a[0]*b[1]>b[0]*a[1];for(let i=0;i<3;i++){let a=z(q.a[i]),b=z(q.b[i]),l=z(q.p[i]),h=z(f(q.p[i]+q.s[i]));if(a>b){[a,b,l,h]=[-a,-b,-h,-l];}if(a>h||b<l)return false;if(a===b)continue;let L=[l-a,b-a],U=[h-a,b-a];if(gt(L,lo))lo=L;if(gt(hi,U))hi=U;if(gt(lo,hi))return false;}return true;}
function native(q,fp){let lo=0,hi=1,div=0;for(let i=0;i<3;i++){let a=q.a[i],b=q.b[i],l=q.p[i],h=f(l+q.s[i]);if(a>b){[a,b,l,h]=[-a,-b,-h,-l];}if(a>h||b<l)return {hit:false,div};if(a===b)continue;let d=fp(b-a),L=0,U=1;if(a<l){L=fp(fp(l-a)/d);div++;}if(b>h){U=fp(fp(h-a)/d);div++;}if(L>lo)lo=L;if(U<hi)hi=U;if(hi<lo)return {hit:false,div};}return {hit:true,div};}
function diffExact(a,b){let x=a-b,bv=a-x,av=x+bv;return (a-av)+(bv-b)===0;}function filtered(q){let L=[],U=[],products=0,uncertain=false;for(let i=0;i<3;i++){let a=q.a[i],b=q.b[i],l=q.p[i],h=f(l+q.s[i]);if(a>b)[a,b,l,h]=[-a,-b,-h,-l];if(a>h||b<l)return {hit:false,products};if(a===b)continue;let d=b-a;if(a<l)L.push([l-a,d,i,l,a,b]);if(b>h)U.push([h-a,d,i,h,a,b]);}
for(let [a,b,i,al,aa,ab] of L)for(let [c,d,j,ch,ca,cb] of U){if(i===j)continue;let x=a*d,y=c*b;products+=2;let gap=x-y,E=8*Number.EPSILON*(x+y);if(gap>E)return {hit:false,products};if(gap>=-E){if(gap===0&&a===c&&b===d&&diffExact(al,aa)&&diffExact(ab,aa)&&diffExact(ch,ca)&&diffExact(cb,ca))continue;uncertain=true;}}
return {hit:uncertain?null:true,products};}
function rawProducts(q){let L=[],U=[];for(let i=0;i<3;i++){let a=q.a[i],b=q.b[i],l=q.p[i],h=f(l+q.s[i]);if(a>b)[a,b,l,h]=[-a,-b,-h,-l];if(a>h||b<l)return false;if(a===b)continue;let d=b-a;if(a<l)L.push([l-a,d]);if(b>h)U.push([h-a,d]);}return L.every(([a,b])=>U.every(([c,d])=>a*d<=c*b));}
let cases=[];function bits(x){buf.setFloat32(0,x);return buf.getUint32(0);}let out={seed:418239233,queries:0,accepted:0,fallback:0,falseAccept:0,baseline32Wrong:0,baseline64Wrong:0,unguardedWrong:0,baseline32Divisions:0,filterProducts:0,rows:[]};
for(let mode of ['random','coherent-hit','farey-near-miss','farey-near-hit','huge-endpoint','tie-degenerate','raw-f32']){let row={mode,queries:0,accepted:0,fallback:0,falseAccept:0,baseline32Wrong:0,baseline64Wrong:0,unguardedWrong:0,divisions:0,products:0,hits:0};for(let k=0;k<perMode;k++){let q;let b=2**(15+(k%8))+ri(300),d=b+1;if(mode==='raw-f32'){do{q={p:Array.from({length:3},rawF),s:Array.from({length:3},()=>Math.abs(rawF())),a:Array.from({length:3},rawF),b:Array.from({length:3},rawF)};}while(q.p.some((x,i)=>!Number.isFinite(f(x+q.s[i]))));}else if(mode==='random'||mode==='coherent-hit'){let sc=2**ri(20),p=Array.from({length:3},()=>f(ri(1000)*sc)),s=Array.from({length:3},()=>f(Math.abs(ri(2000))*sc)),a=p.map((x,i)=>f(x+ri(2000)*sc)),bb=mode==='coherent-hit'?p.map((x,i)=>f(x+s[i]*rnd())):p.map(x=>f(x+ri(2000)*sc));q={p,s,a,b:bb};}else if(mode.startsWith('farey')||mode==='tie-degenerate'){let a0=b-1,c=d-1;if(mode==='farey-near-miss')[b,d,a0,c]=[d,b,c,a0];if(mode==='tie-degenerate'){d=b;c=a0;}q={p:[a0,0,0],s:[b-a0,c,0],a:[0,0,0],b:[b,d,0]};}else{let N=2**(60+k%60),x=k%2?1:2,y=k%2?2:1;q={p:[0,-N,0],s:[x,N,0],a:[-N,-N,0],b:[x,y,0]};}
if(k%3===0)[q.a,q.b]=[q.b,q.a];if(k%5===0&&mode!=='raw-f32'){for(let name of ['a','b'])q[name]=q[name].map(x=>-x);q.p=q.p.map((x,i)=>-f(x+q.s[i]));}
for(let name of ['p','s','a','b'])q[name]=q[name].map(f);
let o=oracle(q),a=native(q,f),d64=native(q,x=>x),h=filtered(q),g=rawProducts(q);cases.push({mode,id:k,p:q.p.map(bits),s:q.s.map(bits),a:q.a.map(bits),b:q.b.map(bits),end:q.p.map((x,i)=>bits(f(x+q.s[i]))),exact:o?1:0,legacy:a.hit?1:0,filter:h.hit===null?-1:h.hit?1:0});row.queries++;if(o)row.hits++;if(h.hit===null)row.fallback++;else {row.accepted++;if(h.hit!==o)row.falseAccept++;}if(a.hit!==o)row.baseline32Wrong++;if(d64.hit!==o)row.baseline64Wrong++;if(g!==o)row.unguardedWrong++;row.divisions+=a.div;row.products+=h.products;}
out.queries+=row.queries;out.accepted+=row.accepted;out.fallback+=row.fallback;out.falseAccept+=row.falseAccept;out.baseline32Wrong+=row.baseline32Wrong;out.baseline64Wrong+=row.baseline64Wrong;out.unguardedWrong+=row.unguardedWrong;out.baseline32Divisions+=row.divisions;out.filterProducts+=row.products;out.rows.push(row);}return {schema:1,per_mode:perMode,summary:out,cases};}
function compact(perMode=128) {
 const full=generate(5000), modes=[...new Set(full.cases.map(c=>c.mode))], rows=[];
 for(const mode of modes){const list=full.cases.filter(c=>c.mode===mode), picked=new Map();
  for(const c of list.slice(0,Math.floor(perMode/2)))picked.set(c.id,c);
  for(const c of list)if(picked.size<perMode&&(c.filter===-1||c.legacy!==c.exact))picked.set(c.id,c);
  for(const c of list)if(picked.size<perMode)picked.set(c.id,c);
  for(const c of picked.values())rows.push([c.mode,c.id,...c.p,...c.s,...c.a,...c.b,...c.end,c.exact,c.legacy,c.filter]);
 }
 const counts={queries:rows.length,exact_hits:rows.filter(r=>r[17]===1).length,legacy_exact_mismatch:rows.filter(r=>r[17]!==r[18]).length,filter_accept:rows.filter(r=>r[19]!==-1).length,filter_refuse:rows.filter(r=>r[19]===-1).length};
 return {schema:1,encoding:"uint32 binary32 bit patterns",columns:["family","id","p0","p1","p2","s0","s1","s2","a0","a1","a2","b0","b1","b2","end0","end1","end2","exact","legacy_f32","filter"],summary:counts,rows};
}

const n=Number(process.argv[2]??128);
if(!Number.isInteger(n)||n<1||n>5000)throw Error("per-mode must be integer 1..5000");
console.log(JSON.stringify(compact(n)));
