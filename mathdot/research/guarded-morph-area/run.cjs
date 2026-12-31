"use strict";

const add=(a,b)=>a.map((v,i)=>v+b[i]), mul=(a,k)=>a.map(v=>v*k), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], sq=a=>dot(a,a);
const cmp=(a,b)=>a<b?-1:a>b?1:0;
function solve(E,F,num,den,budget=2048,limit=24,method="hybrid"){
  const m=E.length;
  if(m<2||m>8||F.length!==m||!Number.isInteger(budget)||budget<0||budget>8192||!Number.isInteger(limit)||limit<0||limit>32||typeof num!=="bigint"||typeof den!=="bigint"||num<0n||den<=0n||!["hybrid","directional","quartic"].includes(method)||[...E,...F].some(v=>!Array.isArray(v)||v.length!==3||v.some(x=>typeof x!=="bigint"||x<=-(1n<<512n)||x>=(1n<<512n))))return{status:"UNSUPPORTED"};
  const B=sq(cross(E[0],F[0])); if(!B)return{status:"BASE_DEGENERATE"};
  const I=Array.from({length:m},(_,i)=>Array.from({length:m},(_,j)=>BigInt(i===j)));
  const stack=[{E,F,W:I,D:1n,depth:0}];let nodes=0,directional=0,quartic=0,unresolved=false,minBound=null;
  function lower(n,d){if(!minBound||n*minBound[1]<minBound[0]*d)minBound=[n,d]}
  while(stack.length){
    if(nodes>=budget){unresolved=true;break;}
    const {E,F,W,D,depth}=stack.pop(); nodes++;
    const threshold=num*B*D**4n;
    const C=E.map(e=>F.map(f=>cross(e,f)));
    for(let i=0;i<m;i++){let n=sq(C[i][i]);if(n*den<=threshold)return{status:"WITNESS",nodes,weights:W[i].map(String),D:String(D),area2ratio:[String(n),String(B*D**4n)]}}
    let certified=false;
    if(method!=="quartic"){
      let controls=[],d=[0n,0n,0n];
      for(let i=0;i<m;i++)for(let j=i;j<m;j++){let z=add(C[i][j],C[j][i]);controls.push(z);d=add(d,z);}
      let s=sq(d), l=controls.map(z=>dot(d,z)).sort(cmp)[0];
      if(l>0n&&l*l*den>4n*s*threshold){directional++;certified=true;lower(l*l,4n*s*B*D**4n)}
    }
    if(!certified&&method!=="directional"){
      let groups=new Map();for(let i=0;i<m;i++)for(let j=0;j<m;j++)for(let k=0;k<m;k++)for(let l=0;l<m;l++){
        let key=[i,j,k,l].sort((a,b)=>a-b).join(",");let p=groups.get(key)||[0n,0n];p[0]+=dot(C[i][j],C[k][l]);p[1]++;groups.set(key,p);
      }
      let q=[...groups.values()].sort((a,b)=>cmp(a[0]*b[1],b[0]*a[1]))[0];
      if(q[0]*den>q[1]*threshold){quartic++;certified=true;lower(q[0],q[1]*B*D**4n)}
    }
    if(certified)continue;if(depth>=limit){unresolved=true;continue;}
    let a=0,b=1,best=-1n;for(let i=0;i<m;i++)for(let j=i+1;j<m;j++){let r=sq(W[i].map((v,k)=>v-W[j][k]));if(r>best){best=r;a=i;b=j;}}
    function child(replace){let e=E.map(v=>mul(v,2n)),f=F.map(v=>mul(v,2n)),w=W.map(v=>mul(v,2n));e[replace]=add(E[a],E[b]);f[replace]=add(F[a],F[b]);w[replace]=add(W[a],W[b]);return{E:e,F:f,W:w,D:D*2n,depth:depth+1}}
    stack.push(child(a),child(b))
  }
  return{status:unresolved?"UNKNOWN":"CERTIFIED",nodes,directional,quartic,lower:!unresolved&&minBound?minBound.map(String):null}
}

const results=(()=>{const out={fixtures:(()=>{
const V=(...v)=>v.map(BigInt), X=V(1,0,0), Z=V(0,0,1);
const fixtures=[
["stable", [X,X,X,X],[V(0,1,0),V(0,1,0),V(0,1,0),V(0,1,0)],1n,2n],
["positive area with 90deg projection zero",[X,X],[V(0,1,0),V(0,0,1)],49n,100n],
["normal flips signed dot while stays nonzero",[X,X],[V(0,1,0),V(0,-1,1)],19n,100n],
["same above threshold known violated",[X,X],[V(0,1,0),V(0,-1,1)],21n,100n],
["exact dyadic collapse",[X,X],[V(0,1,0),V(0,-1,0)],0n,1n],
["exact nondyadic collapse",[X,X],[V(0,1,0),V(0,-2,0)],0n,1n],
["near nondyadic collapse positive threshold",[X,X],[V(0,1,0),V(0,-2,0)],1n,1000000n],
["four-corner collapse (witness on a diagonal)",[V(-1,-1,0),V(3,-1,0),V(-1,3,0),V(3,3,0)],[Z,Z,Z,Z],0n,1n],
["three-corner interior-only collapse",[V(-1,-1,0),V(3,-1,0),V(-1,3,0)],[Z,Z,Z],0n,1n],
["thin but nondegenerate",[X,X],[V(0,10000,1),V(0,-10000,1)],0n,1n],
["endpoint degenerate",[X,X],[V(0,1,0),V(0,0,0)],0n,1n],
["degenerate base",[X,X],[V(0,0,0),V(0,1,0)],0n,1n]
];
const outputs=fixtures.map(([name,E,F,n,d])=>({name,hybrid:solve(E,F,n,d),quartic:solve(E,F,n,d,2048,24,"quartic"),directional:solve(E,F,n,d,2048,24,"directional")}));
return outputs;
})(),random:(()=>{
let seed=428629;function r(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed}
function rand(n){return r()%n}
function vec(k){return Array.from({length:3},()=>BigInt(rand(2*k+1)-k))}
function grid(m,den){let list=[];function rec(a,left){if(a.length===m-1){list.push([...a,BigInt(left)]);return}for(let x=0;x<=left;x++)rec([...a,BigInt(x)],left-x)}rec([],den);return list}
function weighted(es,w){return es.reduce((s,e,i)=>add(s,mul(e,w[i])),[0n,0n,0n])}
let counts={},checks=0, witnessChecks=0, lowerChecks=0, discord=0, stats={h:0,q:0,d:0}, first={h:0,q:0,d:0};
for(let t=0;t<400;t++){
 let m=2+(t%3),E=[],F=[];
 if(t%2){for(let j=0;j<m;j++){E.push(add([8n,0n,0n], vec(3)));F.push(add([0n,8n,0n],vec(3)))}}
 else {for(let j=0;j<m;j++){E.push(vec(4));F.push(vec(4))}}
 let B=sq(cross(E[0],F[0]));if(!B){t--;continue;}
 let n=1n,d=25n;
 let res=solve(E,F,n,d,128,18),q=solve(E,F,n,d,128,18,"quartic"),a=solve(E,F,n,d,128,18,"directional");
 for(let [k,v]of [["h",res],["q",q],["d",a]]){stats[k]+=v.nodes;if(v.nodes===1)first[k]++;counts[k+v.status]=(counts[k+v.status]||0)+1}
 if((res.status==="CERTIFIED"&&q.status==="WITNESS")||(res.status==="WITNESS"&&q.status==="CERTIFIED"))discord++;
 for(let w of grid(m,12)){let v=sq(cross(weighted(E,w),weighted(F,w)));checks++;if(res.status==="CERTIFIED"&&v*d<=n*B*12n**4n)throw Error("false certificate");
 if(res.lower){let [l,k]=res.lower.map(BigInt);lowerChecks++;if(v*k<l*B*12n**4n)throw Error("false lower bound");}}
 if(res.status==="WITNESS"){let w=res.weights.map(BigInt),D=BigInt(res.D),[a,b]=res.area2ratio.map(BigInt);let c=sq(cross(weighted(E,w),weighted(F,w)));if(w.some(x=>x<0n)||w.reduce((s,x)=>s+x,0n)!==D||a!==c||b!==B*D**4n||a*d>b*n)throw Error("false witness");witnessChecks++;}
}
return{counts,checks,witnessChecks,lowerChecks,discord,stats,first};
})(),budget:solve([[1n,0n,0n],[1n,0n,0n]],[[0n,1n,0n],[0n,-1n,1n]],19n,100n,0),oversize:solve(Array(9).fill([1n,0n,0n]),Array(9).fill([0n,1n,0n]),0n,1n)};
const expected=["CERTIFIED","CERTIFIED","CERTIFIED","WITNESS","WITNESS","UNKNOWN","WITNESS","WITNESS","WITNESS","CERTIFIED","WITNESS","BASE_DEGENERATE"];
if(out.fixtures.some((f,i)=>f.hybrid.status!==expected[i])||out.budget.status!=="UNKNOWN"||out.oversize.status!=="UNSUPPORTED"||out.random.discord)throw Error("unexpected outcome");return out;})();
console.log(JSON.stringify(results,null,2));
