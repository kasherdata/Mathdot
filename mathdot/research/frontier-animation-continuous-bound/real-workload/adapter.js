const fs=require('fs');
const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
if(!Array.isArray(input)||input.length>10000)throw Error('bounded array required');
const out=[];
for(const tr of input){
 const T=tr.times,Q=tr.quaternions;
 const row={id:tr.id,bin:tr.bin};
 if(!Array.isArray(T)||!Array.isArray(Q)||T.length!==Q.length||T.length<2||T.length>100000||Q.some(q=>!Array.isArray(q)||q.length!==4||q.some(v=>!Number.isFinite(v)))){
  out.push({...row,refused:true,reason:'malformed',keep:Array.isArray(T)?T.map((_,i)=>i):[]});continue;
 }
 const normErr=Q.reduce((m,q)=>Math.max(m,Math.abs(norm(q)-1)),0);
 if(normErr>1e-5){out.push({...row,refused:true,reason:'norm',normErr,keep:T.map((_,i)=>i)});continue;}
 const q=Q.map(normalize);
 const got=scoped(T,q,TOL,{interpolation:'linear',transitions:T.map(()=>1),length:T[T.length-1],loopWrap:false,loopMode:'none'});
 out.push({...row,...got,normErr,original:T.length});
}
fs.writeFileSync(process.argv[3],JSON.stringify(out));