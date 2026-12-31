// Finite Fourier projection DPP variance witness. Pure arithmetic, no renderer or PRNG modifications.
const pi=Math.PI;
function grid(m){return Array.from({length:m*m},(_,i)=>[i%m,Math.floor(i/m)])}
function canon(x,m){return (x%m+m)%m}
function key(x,y,m){return canon(x,m)+m*canon(y,m)}
function modeSquare(q,m){return Array.from({length:q*q},(_,i)=>[i%q,Math.floor(i/q)])}
function modeDisk(k,m){return grid(m).sort((a,b)=>{let r=([x,y])=>Math.min(x,m-x)**2+Math.min(y,m-y)**2;return r(a)-r(b)||a[1]-b[1]||a[0]-b[0]}).slice(0,k)}
function varDPP(S,s,m){let set=new Set(S.map(([x,y])=>key(x,y,m)));let n=S.filter(([x,y])=>set.has(key(x+s[0],y+s[1],m))).length;return (S.length-n)/S.length**2}
function varStrata(s,m,q){let n=m/q;function abs2(f){let x=0,y=0;for(let j=0;j<n;j++){x+=Math.cos(2*pi*f*j/m);y+=Math.sin(2*pi*f*j/m)}return (x*x+y*y)/n**2}return (1-abs2(s[0])*abs2(s[1]))/(q*q)}
function varGrid(s,q){return s.every(x=>x%q===0)?1:0}
function varianceGrid(m,q){let k=q*q,N=m*m, S=modeSquare(q,m),D=modeDisk(k,m),bins={};let methods=["dppSquare","dppDisk","stratified","shiftedGrid","uniformSubset"];for(let [x,y]of grid(m)){if(x===0&&y===0)continue;let r=Math.hypot(Math.min(x,m-x),Math.min(y,m-y));let group=r<=q/2?"low":r<=q?"mid":"high", a=bins[group]??={n:0,means:Object.fromEntries(methods.map(k=>[k,0])),maxs:Object.fromEntries(methods.map(k=>[k,0])),diskBetterStrat:0,squareBetterStrat:0};let vals=[varDPP(S,[x,y],m),varDPP(D,[x,y],m),varStrata([x,y],m,q),varGrid([x,y],q),(N-k)/(k*(N-1))];a.n++;for(let i=0;i<methods.length;i++){a.means[methods[i]]+=vals[i];a.maxs[methods[i]]=Math.max(a.maxs[methods[i]],vals[i])}a.diskBetterStrat+=vals[1]<vals[2]-1e-12;a.squareBetterStrat+=vals[0]<vals[2]-1e-12}for(let a of Object.values(bins))for(let m of methods)a.means[m]/=a.n;return{m,q,bins}}
const add=(a,b)=>[a[0]+b[0],a[1]+b[1]],mul=(a,b)=>[a[0]*b[0]-a[1]*b[1],a[0]*b[1]+a[1]*b[0]],neg=a=>[-a[0],-a[1]],norm=a=>a[0]**2n+a[1]**2n;
const roots=[[1n,0n],[0n,1n],[-1n,0n],[0n,-1n]];
function root(p,s){return roots[canon(p[0]*s[0]+p[1]*s[1],4)]}
function det(M){if(M.length===1)return M[0][0];let z=[0n,0n];for(let j=0;j<M.length;j++){let v=mul(M[0][j],det(M.slice(1).map(r=>r.filter((_,i)=>i!==j))));z=add(z,j%2?neg(v):v)}return z}
function* choose(n,k,st=0,a=[]){if(k===0){yield a;return}for(let i=st;i<=n-k;i++)yield*choose(n,k-1,i+1,a.concat(i))}
const modes=[modeSquare(2,4),[[0,0],[1,0],[2,0],[3,0]],[[0,0],[1,1],[0,2],[3,0]]],X=grid(4);let exact=[];
for(let S of modes){let denom=16n**4n,total=0n,point=Array(16).fill(0n),pair=Array.from({length:16},()=>Array(16).fill(0n)),freq=Array(16).fill(0n),nonzero=0;for(let A of choose(16,4)){let w=norm(det(A.map(i=>S.map(s=>root(X[i],s)))));total+=w;if(w)nonzero++;for(let i of A){point[i]+=w;for(let j of A)pair[i][j]+=w}for(let j=0;j<16;j++)freq[j]+=w*norm(A.map(i=>root(X[i],X[j])).reduce(add,[0n,0n]))}if(total!==denom)throw Error("probability");for(let i=0;i<16;i++){if(point[i]*4n!==denom)throw Error("inclusion");for(let j=0;j<16;j++)if(i!==j){let d=X[i].map((x,k)=>x-X[j][k]),z=S.map(s=>root(d,s)).reduce(add,[0n,0n]);if(pair[i][j]*256n!==denom*(16n-norm(z)))throw Error("pair")}}let set=new Set(S.map(p=>key(...p,4)));for(let j=1;j<16;j++){let [x,y]=X[j],cursor=S.filter(([u,v])=>set.has(key(u+x,v+y,4))).length;if(freq[j]!==denom*BigInt(4-cursor))throw Error("frequency")}exact.push({S,total:total.toString(),subsets:1820,nonzero,pointChecks:16,pairChecks:240,frequencyChecks:15})}
console.log(JSON.stringify({exact,large:[varianceGrid(16,2),varianceGrid(16,4),varianceGrid(16,8),varianceGrid(32,4),varianceGrid(32,8)]},null,2));

