// Node 18+. Positive two-component separable diffusion profiles; synthetic data.
let state=1;const U=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)+.5)/4294967296;
const G=()=>Math.sqrt(-2*Math.log(U()))*Math.cos(2*Math.PI*U());
const normal=(x,s)=>Math.exp(-.5*(x/s)**2)/s; // omitted common sqrt(2pi)
const sq=x=>x*x;
function evalProfile(x,c){return c.reduce((t,[w,s])=>t+w*normal(x,s),0)}
function fit(X,Y,a,b){let aa=0,ab=0,bb=0,ay=0,by=0,yy=0;for(let i=0;i<X.length;i++){let u=normal(X[i],a),v=normal(X[i],b),y=Y[i];aa+=u*u;ab+=u*v;bb+=v*v;ay+=u*y;by+=v*y;yy+=y*y}let best=[0,0,yy],d=aa*bb-ab*ab;function test(x,y){if(x<0||y<0)return;let e=0;for(let i=0;i<X.length;i++)e+=sq(Y[i]-x*normal(X[i],a)-y*normal(X[i],b));if(e<best[2])best=[x,y,e];}test(Math.max(0,ay/aa),0);test(0,Math.max(0,by/bb));if(d>1e-12*aa*bb)test((ay*bb-by*ab)/d,(by*aa-ay*ab)/d);return best}
const widths=Array.from({length:25},(_,i)=>.12*(1.27**i));
function grid(D, shared=true, fixed=false) {let calls=0, best=Infinity,models=null;function solve(a,b,records){calls+=records.length;const z=records.map(d=>{const [x,y,e]=fit(d.X,d.Y,a,b);return {model:[[x,a],[y,b]],e}});return {e:z.reduce((s,x)=>s+x.e,0),models:z.map(x=>x.model)}}
function run(records){let e=Infinity,M=null,aa=0,bb=0;function consider(a,b){if(!(b>a*1.03)||a<.10||b>40)return;const z=solve(a,b,records);if(z.e<e){e=z.e;M=z.models;aa=a;bb=b}}
if(fixed)consider(.7,3);else{for(let i=0;i<widths.length;i++)for(let j=i+1;j<widths.length;j++)consider(widths[i],widths[j]);for(let step of [.12,.04,.013,.004]){const a=aa,b=bb;for(let p=-2;p<=2;p++)for(let q=-2;q<=2;q++)consider(a*Math.exp(p*step),b*Math.exp(q*step));}}return M}
models=shared?run(D):D.flatMap(d=>run([d]));return {models,calls};}
function errors(M,D,key){let e=0,y2=0,worst=0;for(let c=0;c<3;c++){const d=D[c];for(let i=0;i<d[key+'X'].length;i++){let y=d[key+'Y'][i],v=evalProfile(d[key+'X'][i],M[c]);e+=sq(v-y);y2+=y*y;worst=Math.max(worst,Math.abs(v-y));}}return {nrmse:Math.sqrt(e/y2),worst}}
const modes=['shared','varying_widths','third_lobe','sparse_noisy','near_coincident'];const results={seedCount:60,profilesPerCase:3,methods:{}};
for(const mode of modes){const st={};let admitted=0,falseAdmit=0,refusedGood=0,independentAdmitted=0,refusedAll=0,selectedErrors=[],hybridCost=0;
for(let s=0;s<60;s++){state=19517*(s+1)+mode.length*31;let a=.2+U()*.8,b=a*(2+U()*6);if(mode==='near_coincident')b=a*(1.005+.03*U());const D=[];
for(let c=0;c<3;c++){let A=a,B=b;if(mode==='varying_widths'){A*=.55+.9*c;B*=1.7-.55*c;}let w=.15+.75*U(),truth=[[w,A],[1-w,B]];if(mode==='third_lobe')truth.push([.5,.09+.05*c]);
let N=mode==='sparse_noisy'?9:28;let X=Array.from({length:N},(_,i)=>i/(N-1)*(5+2*c)),Y=X.map(x=>Math.max(0,evalProfile(x,truth)+(mode==='sparse_noisy'?.035:.003)*G()/A));
let calX=Array.from({length:16},(_,i)=>(i+.4+U()*.2)/16*8),testX=Array.from({length:100},(_,i)=>(i+U())/100*8);
D.push({X,Y,calX,calY:calX.map(x=>Math.max(0,evalProfile(x,truth)+(mode==='sparse_noisy'?.035:.003)*G()/A)),testX,testY:testX.map(x=>evalProfile(x,truth))});}
const shared=grid(D),independent=grid(D,false),fixed=grid(D,true,true);
const cal=errors(shared.models,D,'cal').nrmse,indcal=errors(independent.models,D,'cal').nrmse;
const use=cal<=.035&&cal<=indcal+.012,onlyIndependent=!use&&indcal<=.035,hybrid=use?shared:independent;const all={shared,independent,fixed};if(use||onlyIndependent){selectedErrors.push(errors(hybrid.models,D,'test').nrmse);if(onlyIndependent)independentAdmitted++;}else refusedAll++;
const sh=errors(shared.models,D,'test').nrmse,ind=errors(independent.models,D,'test').nrmse;
if(use){admitted++;if(sh>.05||sh>ind+.02)falseAdmit++;}else if(sh<=.035&&sh<=ind+.012)refusedGood++;
for(const [k,m] of Object.entries(all)){let z=errors(m.models,D,'test'),t=st[k]??={err:[],worst:[],calls:0};t.err.push(z.nrmse);t.worst.push(z.worst);t.calls+=m.calls;}
hybridCost+=shared.calls+independent.calls;
}
results.methods[mode]={admitted,falseAdmit,refusedGood,independentAdmitted,refusedAll,selectedMean: selectedErrors.length?selectedErrors.reduce((a,b)=>a+b,0)/selectedErrors.length:null,selectedWorst:selectedErrors.length?Math.max(...selectedErrors):null,hybridCost:hybridCost/60,stats:Object.fromEntries(Object.entries(st).map(([k,v])=>[k,{meanNRMSE:v.err.reduce((a,b)=>a+b)/60,worstNRMSE:Math.max(...v.err),meanCalls:v.calls/60}]))};
}
console.log(JSON.stringify(results,null,2));