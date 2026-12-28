function heldout(){
const B=BigInt,D=(a,b)=>a[0]*b[1]-a[1]*b[0],dets=A=>A.length===1?A[0][0]:A[0].reduce((z,x,j)=>z+(j%2?-1n:1n)*x*dets(A.slice(1).map(row=>row.filter((_,k)=>k!==j))),0n);
function direct(M,w){let e=[0n,0n],f=[0n,0n];for(let i=0;i<3;i++)for(let j=0;j<2;j++){e[j]+=M[i][0][j]*w[i];f[j]+=M[i][1][j]*w[i]}return D(e,f)}
function Q(M){return M.map(([e,f],i)=>M.map(([g,h],j)=>D(e,h)+D(g,f)))}
function kktOracle(M){let Qm=Q(M);for(let mask=1;mask<8;mask++){let I=[0,1,2].filter(i=>mask&(1<<i)),n=I.length;let A=I.map(i=>I.map(j=>Qm[i][j]).concat([-1n]));A.push(Array(n).fill(1n).concat([0n]));let rhs=Array(n).fill(0n).concat([1n]),den=dets(A);if(!den)continue;let num=I.map((_,i)=>dets(A.map((row,j)=>row.map((x,k)=>k===i?rhs[j]:x))));if(den<0n){den=-den;num=num.map(x=>-x)}if(num.some(x=>x<0n))continue;let w=[0n,0n,0n];I.forEach((i,k)=>w[i]=num[k]);if(w.reduce((a,b)=>a+b,0n)!==den)throw Error('KKT sum');if(direct(M,w)<=0n)return false}return true}
function fast(M){let m=Q(M),v=[0,1,2].map(i=>m[i][i]/2n);if(v.some(z=>z<=0n))return false;if([m[0][1],m[0][2],m[1][2]].every(x=>x>0n))return true;
for(let i=0;i<3;i++)for(let j=i+1;j<3;j++){let a=v[i]+v[j]-m[i][j],b=m[i][j]-2n*v[i];if(a>0n&&b<0n&&-b<2n*a&&4n*a*v[i]<=b*b)return false}
let a=v[0]+v[1]-m[0][1],c=v[0]+v[2]-m[0][2],b=2n*v[0]-m[0][1]-m[0][2]+m[1][2],d=m[0][1]-2n*v[0],e=m[0][2]-2n*v[0],den=4n*a*c-b*b,S=b*e-2n*c*d,T=b*d-2n*a*e;if(den<0n){den=-den;S=-S;T=-T}return !(den>0n&&S>0n&&T>0n&&S+T<den&&direct(M,[den-S-T,S,T])<=0n)}
let seed=0xc3a55f79;function ri(a,b){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return a+((seed>>>0)%(b-a+1))}
let n=2000,safe=0,unsafe=0,transforms=0,floatWrong=0;
for(let k=0;k<n;k++){let M=Array.from({length:3},()=>Array.from({length:2},()=>[B(ri(-1000,1000)),B(ri(-1000,1000))]));if(k%3===0)for(let i=0;i<3;i++)if(D(...M[i])<0n)M[i].reverse();if(k%5===0)M[2]=M[1].map(p=>p.slice());if(k%7===0)M[0]=[[1n,0n],[0n,1n]];let a=fast(M),b=kktOracle(M);if(a!==b)throw Error('KKT mismatch');a?safe++:unsafe++;
let s=BigInt(ri(1,1000000)),h=BigInt(ri(1,1000000000))*1000000000n;let N=M.map(([u,v])=>[u,v].map(([x,y])=>[s*(x+h*y),s*y]));N=[N[2],N[0],N[1]];
if(fast(N)!==a||kktOracle(N)!==a)throw Error('orientation invariance');transforms++;
for(let i=0;i<3;i++){let exact=D(...N[i]),f=N[i].map(v=>v.map(Number)),approx=f[0][0]*f[1][1]-f[0][1]*f[1][0];if((exact>0n?1:exact<0n?-1:0)!==Math.sign(approx))floatWrong++}
}
return {seed:'0xc3a55f79',cases:n,safe,unsafe,transforms,floatWrong}
}
console.log(JSON.stringify(heldout(),null,2));
