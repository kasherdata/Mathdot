function run(){
const B=BigInt,det=(a,b)=>a[0]*b[1]-a[1]*b[0],scale=(p,k)=>p.map(x=>x*k),add=(a,b)=>a.map((x,i)=>x+b[i]),P=(x,y)=>[B(x),B(y)];
function coeff(M){const v=M.map(([e,f])=>det(e,f)),n=[[0n,0n,0n],[0n,0n,0n],[0n,0n,0n]];for(let i=0;i<3;i++)for(let j=i+1;j<3;j++)n[i][j]=n[j][i]=det(M[i][0],M[j][1])+det(M[j][0],M[i][1]);return {v,n}}
function actual(M,w){let e=[0n,0n],f=[0n,0n];for(let i=0;i<3;i++){e=add(e,scale(M[i][0],w[i]));f=add(f,scale(M[i][1],w[i]))}return det(e,f)}
function exact(M,gate=true){let {v,n}=coeff(M);for(let i=0;i<3;i++)if(v[i]<=0n){let w=[0n,0n,0n];w[i]=1n;return {ok:false,w,where:'vertex'}}
if(gate&&[n[0][1],n[0][2],n[1][2]].every(x=>x>0n))return {ok:true,where:'gate'};
for(let i=0;i<3;i++)for(let j=i+1;j<3;j++){let a=v[i]+v[j]-n[i][j],b=n[i][j]-2n*v[i];if(a>0n&&b<0n&&-b<2n*a&&4n*a*v[i]-b*b<=0n){let w=[0n,0n,0n];w[i]=2n*a+b;w[j]=-b;return {ok:false,w,where:'edge'}}}
let a=v[0]+v[1]-n[0][1],c=v[0]+v[2]-n[0][2],b=2n*v[0]-n[0][1]-n[0][2]+n[1][2],d=n[0][1]-2n*v[0],e=n[0][2]-2n*v[0],D=4n*a*c-b*b,S=b*e-2n*c*d,T=b*d-2n*a*e;if(D<0n){D=-D;S=-S;T=-T}
if(D>0n&&S>0n&&T>0n&&S+T<D){let w=[D-S-T,S,T];if(actual(M,w)<=0n)return {ok:false,w,where:'interior'}}
return {ok:true,where:'fallback'}}
let seed=0xa26b37ed;function ri(a,b){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return a+(seed%(b-a+1))}
function complex(x,y,h=0){return [P(x+h,y),P(-y,x-h)]}
function make(f){if(f==='mild')return Array.from({length:3},()=>[P(100+ri(-20,20),ri(-20,20)),P(ri(-20,20),100+ri(-20,20))]);if(f==='spread_rotations')return Array.from({length:3},()=>{let x=ri(-100,100),y=ri(-100,100);if(!x&&!y)x=1;return complex(x,y,ri(-25,25))});if(f==='random_positive')return Array.from({length:3},()=>{let a=P(ri(-100,100),ri(-100,100)),b=P(ri(-100,100),ri(-100,100));if(det(a,b)<0n)[a,b]=[b,a];return [a,b]});if(f==='tiny_island'){let K=ri(1000,100000),y=ri(K,2*K),z=ri(K,2*K);return [complex(K,0,1),complex(-K,y,1),complex(-K,-z,1)]}return Array.from({length:3},()=>[P(ri(-100,100),ri(-100,100)),P(ri(-100,100),ri(-100,100))])}
let stats={},n=0,witness=0,falseGate=0,checked=0;for(const fam of ['mild','spread_rotations','random_positive','tiny_island','random_unrestricted']){let rec={n:0,safeGate:0,safeFallback:0,vertexFail:0,edgeFail:0,interiorFail:0,vertexOnlyMiss:0,pairOnlyMiss:0,gridMiss:0};for(let k=0;k<400;k++){let M=make(fam),a=exact(M),b=exact(M,false);if(a.ok!==b.ok)throw Error('gate mismatch');if(a.ok)rec[a.where==='gate'?'safeGate':'safeFallback']++;else{rec[a.where+'Fail']++;if(actual(M,a.w)>0n)throw Error('bad witness');witness++;if(a.where!=='vertex')rec.vertexOnlyMiss++;if(a.where==='interior')rec.pairOnlyMiss++}
let observed=false;for(let i=0;i<=16;i++)for(let j=0;j<=16-i;j++){checked++;let q=actual(M,[B(i),B(j),B(16-i-j)]);if(q<=0n)observed=true;if(a.ok&&q<=0n)throw Error('sample contradicts cert')}if(!a.ok&&!observed)rec.gridMiss++;rec.n++;n++}stats[fam]=rec}
const examples=[['hidden-interior',[complex(10000,0,1),complex(-10000,10000,1),complex(-10000,-11000,1)]],['touch',[complex(20,0),complex(-10,20),complex(-10,-20)]],['rotating-edge',[complex(10,0),complex(-10,0),complex(10,0)]],['positive-fallback',[complex(20,0),complex(1,20),complex(-1,20)]]].map(([name,M])=>{let a=exact(M);return {name,ok:a.ok,where:a.where,w:a.w?.map(String),witness:a.w?String(actual(M,a.w)):null}})
return {seed:'0xa26b37ed',n,witness,checked,stats,examples}
}
console.log(JSON.stringify(run(),null,2));
