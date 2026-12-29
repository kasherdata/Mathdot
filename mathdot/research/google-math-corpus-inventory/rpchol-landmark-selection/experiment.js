// Node >=18. PSD kernel landmark selection, exact residual diagonal trace.
let state=999134;const rng=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;},dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function gram(f){return f.map(a=>f.map(b=>dot(a,b)));}
function features(family,n){let F=[];for(let i=0;i<n;i++){let x=Array(12+n).fill(0);
if(family==='outlier'){if(i<12)x[12+i]=1.08+.03*rng();else{x[Math.floor((i-12)/13)]=.95+.02*rng();x[12+i]=.025;}}
else if(family==='imbalanced'){x[i<36?0:1+Math.floor((i-36)/4)]=.7+.5*rng();x[12+i]=.15;}
else if(family==='balanced'){x[i%8]=.85+.3*rng();x[12+i]=.05;}
else if(family==='correlated'){let t=2*Math.PI*i/n;x[0]=1;x[1]=Math.cos(t);x[2]=Math.sin(t);x[3]=.3*Math.cos(3*t);x[4]=.3*Math.sin(3*t);x[12+i]=.1;}
else if(family==='diagonal'){x[12+i]=.1+rng();}
else{for(let j=0;j<12;j++)x[j]=(rng()-.5)/Math.sqrt(12);x[12+i]=.2+.2*rng();}
F.push(x);}return F;}
function reduce(A,k,mode){let n=A.length,cols=[],d=A.map((r,i)=>r[i]),initial=d.reduce((a,b)=>a+b,0),work=0;let R=(i,j)=>{work++;let v=A[i][j];for(let q of cols)v-=q[i]*q[j];return v;};for(let t=0;t<k;t++){let eligible=d.map((v,i)=>v>1e-13?i:-1).filter(i=>i>=0);if(!eligible.length)break;let p=eligible[0];if(mode==='diag')p=eligible.reduce((a,b)=>d[b]>d[a]?b:a,p);else if(mode==='uniform')p=eligible[Math.floor(rng()*eligible.length)];else if(mode==='random'){let z=rng()*eligible.reduce((s,i)=>s+d[i],0);for(let i of eligible){p=i;z-=d[i];if(z<=0)break;}}else{let score=-Infinity;for(let j of eligible){let s=0;for(let i=0;i<n;i++)s+=R(i,j)**2;let z=s/d[j];if(z>score){score=z;p=j;}}}
let q=Array.from({length:n},(_,i)=>R(i,p)/Math.sqrt(d[p]));cols.push(q);for(let i=0;i<n;i++)d[i]=Math.max(0,d[i]-q[i]**2);}
let residual=A.map((row,i)=>row.map((v,j)=>v-cols.reduce((s,q)=>s+q[i]*q[j],0)));let trace=residual.reduce((s,row,i)=>s+row[i],0),diagError=Math.abs(trace-d.reduce((a,b)=>a+b,0));let frob=Math.sqrt(residual.flat().reduce((s,x)=>s+x*x,0)/A.flat().reduce((s,x)=>s+x*x,0));return {ratio:trace/initial,frob,work,diagError,minDiag:Math.min(...residual.map((r,i)=>r[i]))};}
let result={},maxDiagError=0,minDiag=0;for(let f of ['outlier','imbalanced','balanced','correlated','diagonal','dense']){let M={};for(let mode of ['diag','uniform','random','trace']) M[mode]={sum:0,rms:0,cost:0,worst:0,count:0};for(let trial=0;trial<24;trial++){let A=gram(features(f,64));for(let mode of Object.keys(M)){let repeat=mode==='uniform'||mode==='random'?12:1;for(let r=0;r<repeat;r++){let x=reduce(A,8,mode),s=M[mode];s.sum+=x.ratio;s.rms+=x.frob;s.cost+=x.work;s.worst=Math.max(s.worst,x.ratio);s.count++;maxDiagError=Math.max(maxDiagError,x.diagError);minDiag=Math.min(minDiag,x.minDiag);}}}for(let m of Object.values(M)){m.meanTrace=m.sum/m.count;m.meanFrob=m.rms/m.count;m.meanEntries=m.cost/m.count;delete m.sum;delete m.rms;delete m.cost;}result[f]=M;}console.log(JSON.stringify({result,maxDiagError,minDiag},null,2));
