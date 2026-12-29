function trial(){
let seed=428831,rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296),key=(a,b)=>a<b?a+","+b:b+","+a,pk=(a,b)=>a<b?a+","+b:b+","+a;
let reports=[];
for(let size of [4,8,16,32]){
 let nv=size+1,xy=v=>[v%nv,Math.floor(v/nv)],cross=(a,b,c)=>{let A=xy(a),B=xy(b),C=xy(c);return (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])},faces=[],map=new Map(),edges=[];
 let eid=(a,b)=>{let q=key(a,b);if(!map.has(q)){map.set(q,edges.length);edges.push([a,b])}return map.get(q)};
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){let a=y*nv+x,b=a+1,c=a+nv,d=c+1;faces.push([a,b,d],[a,d,c]);}
 function pairs(f){let es=f.map((a,i)=>eid(a,f[(i+1)%3]));return es.map((a,i)=>[a,es[(i+1)%3]])}
 function add(M,a,b,v){if(a===b)throw Error("self");let k=pk(a,b),x=(M.get(k)||0)+(a<b?v:-v);if(x)M.set(k,x);else M.delete(k)}
 function get(M,a,b){if(a===b)return 0;return (M.get(pk(a,b))||0)*(a<b?1:-1)}
 function build(){let M=new Map();for(let f of faces)for(let [a,b] of pairs(f))add(M,a,b,1);return M}
 let M=build(),ordinary=new Map(M),checks=0,rejected=0,rowMiss=0,directOps=0,mutationOps=0,fullOps=0,adverse=0;
 for(let t=0;t<2000;t++){
 let k=Math.floor(rand()*edges.length),[a,b]=edges[k],inc=[];for(let i=0;i<faces.length;i++)if(faces[i].includes(a)&&faces[i].includes(b))inc.push(i);
 if(inc.length!==2){rejected++;continue}
 let f=faces[inc[0]],g=faces[inc[1]],c=f.find(v=>v!==a&&v!==b),d=g.find(v=>v!==a&&v!==b);
 if(c===d || map.has(key(c,d)) || cross(a,b,c)*cross(a,b,d)>=0 || cross(c,d,a)*cross(c,d,b)>=0){rejected++;continue}
 let oldPairs=[...pairs(f),...pairs(g)],nbr=new Set(oldPairs.flat().filter(e=>e!==k)),row=[...nbr].map(j=>[j,get(M,j,k)]);
 if(row.length!==4||row.some(([j,x])=>Math.abs(x)!==1)){rowMiss++;continue}
 
 for(let [i,x] of row){add(M,i,k,-2*x);mutationOps++}
 for(let u=0;u<row.length;u++)for(let v=u+1;v<row.length;v++){let [i,x]=row[u],[j,y]=row[v];let delta=Math.max(0,x)*Math.max(0,-y)-Math.max(0,-x)*Math.max(0,y);if(delta){add(M,i,j,delta);mutationOps++}}
 let newF=cross(c,d,a)>0?[c,d,a]:[d,c,a],newG=cross(d,c,b)>0?[d,c,b]:[c,d,b];
 map.delete(key(a,b));map.set(key(c,d),k);edges[k]=[c,d];faces[inc[0]]=newF;faces[inc[1]]=newG;
 let newPairs=[...pairs(newF),...pairs(newG)],net=new Map();
 for(let [i,j] of oldPairs)add(net,i,j,-1);
 for(let [i,j] of newPairs)add(net,i,j,1);
 for(let [ij,val] of net){let [i,j]=ij.split(",").map(Number);add(ordinary,i,j,val);directOps++}
 let oracle=build();fullOps+=faces.length*3;checks++;
 const same=(x,y)=>x.size===y.size&&[...x].every(([k,v])=>y.get(k)===v);
 if(!same(M,oracle)||!same(ordinary,oracle))throw Error("mismatch "+size+" "+t)
 // A wrong row sign necessarily should be detected at an incident flipped edge.
 let check=new Map(M),[i,x]=row[0];add(check,i,k,2*x);if(!same(check,oracle))adverse++;
 }
 reports.push({size,triangles:faces.length,checks,rejected,rowMiss,directOps,mutationOps,fullOps,adverse})
}
return reports
}
console.log(JSON.stringify(trial(),null,2));