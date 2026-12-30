const {generate,gate,native,angular}=require('./model.js');
function run(seed,count=1200,tol=.0002){
 let out={cost:{zero:0,poly:0,fall:0,saved:0,err:0,max:0,viol:0},quality:{zero:0,poly:0,fall:0,saved:0,err:0,max:0,viol:0}},calls=0;
 for(let i=0;i<count;i++){let k=['close','asymmetric','aligned','rest'][i%4],n=3+i%13,sp=[.005,.02,.05,.1,.2,.35,.5][Math.floor(i/4)%7],G=generate(seed+i*41,k,n,sp),b=native(G.inputs,G.twoNoRest);calls+=b.calls;
 for(const policy of ['cost','quality']){let a=gate(G.inputs,tol,2,G.twoNoRest,policy==='quality'),o=out[policy],e=a.q?angular(a.q,b.q):0;if(a.kind==='fallback')o.fall++;else{o[a.kind]++;o.saved+=b.calls;if(e>a.bound+1e-9)o.viol++;}o.err+=e*e;o.max=Math.max(o.max,e);}
 }for(const o of Object.values(out)){o.rmse=Math.sqrt(o.err/count);delete o.err;}return {seed,count,tol,calls,out};
}
if(typeof module!=='undefined')module.exports={run};
