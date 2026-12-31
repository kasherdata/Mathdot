function experiment(){
let seed=0x9f17cb12;const rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),signed=()=>2*rand()-1;
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),norm=v=>Math.sqrt(dot(v,v)),normalize=v=>v.map(x=>x/norm(v));const axis=[[1,0,0],[0,1,0],[0,0,1]],p=(1+Math.sqrt(5))/2;
const ico=[[0,1,p],[0,1,-p],[1,p,0],[1,-p,0],[p,0,1],[p,0,-1]].map(normalize),diag=[[1,1,0],[1,0,1],[0,1,1]].map(normalize);
const outer=(v,w)=>v.flatMap(x=>w.map(y=>x*y)),zero=()=>Array(9).fill(0),add=(a,b,s=1)=>{for(let i=0;i<9;i++)a[i]+=b[i]*s},id=[1,0,0,0,1,0,0,0,1];
function estimate(f,h,kind){let calls=0;function sample(d,k=1){calls++;return f(d.map(x=>x*h*k))}let f0=sample([0,0,0]),Q=d=>(sample(d)+sample(d,-1)-2*f0)/(h*h),H=zero();if(kind==="ico"){let q=ico.map(Q);for(let i=0;i<6;i++)add(H,outer(ico[i],ico[i]),1.25*q[i]);add(H,id,-.25*q.reduce((a,b)=>a+b,0))}
else {let q=axis.map(Q);for(let i=0;i<3;i++)H[i*4]=q[i];for(let k=0;k<3;k++){let [i,j]=[[0,1],[0,2],[1,2]][k];let v;if(kind==="six"){v=Q(diag[k])-.5*(q[i]+q[j])}else {let d=[0,0,0];d[i]=d[j]=Math.SQRT1_2;let e=d.slice();e[j]*=-1;v=(sample(d)+sample(d,-1)-sample(e)-sample(e,-1))/(2*h*h)}H[i*3+j]=H[j*3+i]=v}}
return {H,calls}}
const report={momentError:0,families:{}};for(let i=0;i<3;i++)for(let j=0;j<3;j++)for(let k=0;k<3;k++)for(let l=0;l<3;l++){let actual=ico.reduce((s,u)=>s+u[i]*u[j]*u[k]*u[l],0),target=.4*((i===j&&k===l)+(i===k&&j===l)+(i===l&&j===k));report.momentError=Math.max(report.momentError,Math.abs(actual-target))}
for(let family of ["quadratic","waves_small","waves_large","waves_quantized","sphere","near_kink"]){let summary={n:1200,ico:{ss:0,winSix:0,win19:0,max:0},six:{ss:0,max:0},cross19:{ss:0,max:0}};for(let q=0;q<summary.n;q++){
let h=family==="waves_large"?.25:.05,truth=zero(),f;
if(family==="quadratic"){let m=Array.from({length:3},()=>Array.from({length:3},signed)),v=Array.from({length:3},signed);for(let i=0;i<3;i++)for(let j=0;j<3;j++)truth[3*i+j]=.5*(m[i][j]+m[j][i]);f=x=>.25+dot(v,x)+.5*dot(x,[dot(truth.slice(0,3),x),dot(truth.slice(3,6),x),dot(truth.slice(6,9),x)])}
else if(family.startsWith("waves")){let waves=Array.from({length:5},()=>({w:normalize(Array.from({length:3},signed)).map(x=>x*(.5+4*rand())),a:signed(),phase:6*rand()}));for(let t of waves)add(truth,outer(t.w,t.w),-t.a*Math.sin(t.phase));f=x=>{let r=waves.reduce((s,t)=>s+t.a*Math.sin(t.phase+dot(t.w,x)),0);return family==="waves_quantized"?Math.round(r*4096)/4096:r}}
else{let d=normalize(Array.from({length:3},signed)).map(x=>x*(family==="sphere"?1:0.01)),r=norm(d);let M=outer(d,d);for(let i=0;i<9;i++)truth[i]=(id[i]-M[i]/(r*r))/r;f=x=>norm(x.map((v,i)=>v+d[i]))-1;}
let errors={};for(let kind of ["ico","six","cross19"]){let est=estimate(f,h,kind);if(est.calls!==(kind==="cross19"?19:13))throw Error("calls");let e=norm(est.H.map((v,i)=>v-truth[i]));summary[kind].ss+=e*e;summary[kind].max=Math.max(summary[kind].max,e);errors[kind]=e;}summary.ico.winSix+=errors.ico<errors.six;summary.ico.win19+=errors.ico<errors.cross19;
}for(let kind of ["ico","six","cross19"]){summary[kind].rms=Math.sqrt(summary[kind].ss/summary.n);delete summary[kind].ss}report.families[family]=summary;}
return report}
console.log(JSON.stringify(experiment(),null,2));
