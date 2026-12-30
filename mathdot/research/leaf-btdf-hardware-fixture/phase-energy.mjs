import {readFileSync} from 'node:fs';
const d=JSON.parse(readFileSync(new URL('./cases.json',import.meta.url),'utf8'));
function h(b){let e=(b>>10)&31,m=b&1023;return e?2**(e-15)*(1+m/1024):m*2**-24;}
const cl=x=>Math.max(0,Math.min(1,x));
let rows=[];
for(let [key,guard] of [["tables33","guard33"],["tables9","guard9"]])for(let [c,z] of d[key].entries()){let N=z.N,A=z.T.map((x,i)=>h(x)+h(z.R[i])),E=d[guard][c],t=d.profiles.ts[c],upper=Array.from({length:N},(_,i)=>{let delta=0;for(let j=0;j<N-1;j++){let a=j/(N-1),b=(j+1)/(N-1);delta+=(b**4-a**4)*Math.abs(A[(j+1)*N+i]-A[j*N+i])/32;}return E.rows[i]+delta;});let max=0;for(let i=0;i<N-1;i++)for(let j=0;j<128;j++){let a=cl((j/128)-1/32),b=cl((j+1)/128+1/32),ub=(i+(j+1)/128)/(N-1),x=upper[i]*(1-a)+upper[i+1]*a,y=upper[i]*(1-b)+upper[i+1]*b;max=Math.max(max,E.gamma*Math.max(x,y)+Math.exp(-t/(ub*ub)));}rows.push({N,c,upperPhase4Energy:max});}
console.log(JSON.stringify(rows));