function experiment(){
const N=24000, WIDTH=27, CAP=6;
function rand(seed){let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return x>>>0}}
function row(pos,variant,r){let a=[pos%1000,(pos/1000)|0,pos%31];for(let i=3;i<WIDTH;i++)a.push((i===3?variant:r()%20001)-10000);return a}
function gen(family,n,seed){
  let r=rand(seed),out=[],representatives=[];
  if(family==="late6"||family==="late100") {let count=family==="late6"?6:100; for(let p=0;representatives.length<Math.ceil(n*.6);p++){let base=row(p,0,r);for(let v=0;v<count&&representatives.length<Math.ceil(n*.6);v++){let c=base.slice();c[c.length-1]=v;representatives.push(c)}} for(let i=0;i<n;i++)out.push(representatives[i<representatives.length?i:r()%representatives.length]);return out}
  if(family==="unique"){for(let i=0;i<n;i++)out.push(row(i,0,r));return out}
  if(family==="duplicate"){for(let i=0;i<Math.ceil(n*.35);i++)representatives.push(row(i,0,r));for(let i=0;i<n;i++)out.push(representatives[i<representatives.length?i:r()%representatives.length]);return out}
  let variants=family==="seam6"?6:family==="seam64"?64:family==="one_position"?n:family==="mixed"?0:1;
  if(family==="mixed"){let m=0;for(let p=0;m<n && p<Math.ceil(n/2);p++){let s=p%7===0?18:1;for(let v=0;v<s&&m<n;v++,m++)representatives.push(row(p,v,r))}}
  else{for(let p=0;representatives.length<Math.ceil(n*.6);p++){for(let v=0;v<variants&&representatives.length<Math.ceil(n*.6);v++)representatives.push(row(p,v,r))}}
  for(let i=0;i<n;i++)out.push(representatives[i<representatives.length?i:r()%representatives.length]);return out
}
function baseline(rows){let ids=new Int32Array(rows.length),map=new Map;let representatives=[],keyfields=0;
 for(let i=0;i<rows.length;i++){let k=rows[i].join(",");keyfields+=rows[i].length;let j=map.get(k);if(j===undefined){j=representatives.length;map.set(k,j);representatives.push(rows[i])}ids[i]=j}return{ids,representatives,keyfields,cmpfields:0,promoted:0}}
function hybrid(rows){let ids=new Int32Array(rows.length),map=new Map;let representatives=[],keyfields=0,cmpfields=0,promoted=0;
 function promote(b){b.large=new Map;promoted++;for(let k of b.small){let a=representatives[k];b.large.set(a.slice(3).join(","),k);keyfields+=a.length-3}b.small=null}
 function largeLookup(b,r){let key=r.slice(3).join(",");keyfields+=r.length-3;let idx=b.large.get(key);if(idx===undefined){idx=representatives.length;representatives.push(r);b.large.set(key,idx)}return idx}
 for(let i=0;i<rows.length;i++){const r=rows[i];let p=r[0]+","+r[1]+","+r[2];keyfields+=3;let b=map.get(p),idx;
  if(b===undefined){idx=representatives.length;representatives.push(r);map.set(p,{small:[idx],large:null});ids[i]=idx;continue}
  if(b.large){ids[i]=largeLookup(b,r);continue}
  let work=0;
  for(let j of b.small){let a=representatives[j],eq=true;for(let q=3;q<r.length;q++){cmpfields++;work++;if(r[q]!==a[q]){eq=false;break}}if(eq){idx=j;break}if(work>=r.length-3&&b.small.length>1){promote(b);idx=largeLookup(b,r);break}}
  if(idx===undefined){if(b.small.length<CAP){idx=representatives.length;representatives.push(r);b.small.push(idx)}else{promote(b);idx=largeLookup(b,r)}}
  ids[i]=idx
 }return{ids,representatives,keyfields,cmpfields,promoted}}
function brute(rows){let refs=[],ids=[];for(let r of rows){let j=refs.findIndex(a=>a.every((x,q)=>x===r[q]));if(j<0){j=refs.length;refs.push(r)}ids.push(j)}return ids}
function check(rows,a,b){if(a.representatives.length!==b.representatives.length)throw Error("count");for(let i=0;i<rows.length;i++)if(a.ids[i]!==b.ids[i])throw Error("mapping");for(let j=0;j<a.representatives.length;j++)if(a.representatives[j]!==b.representatives[j])throw Error("first occurrence")}
let results=[],families=["unique","duplicate","seam6","seam64","one_position","mixed","late6","late100"];for(let fi=0;fi<families.length;fi++){let family=families[fi],aMs=[],bMs=[],last;for(let t=0;t<6;t++){let r=gen(family,N,0x7e213fe+fi*133+t);let a,b;let st=Date.now();if(t%2===0){a=baseline(r);aMs.push(Date.now()-st);st=Date.now();b=hybrid(r);bMs.push(Date.now()-st)}else{b=hybrid(r);bMs.push(Date.now()-st);st=Date.now();a=baseline(r);aMs.push(Date.now()-st)}check(r,a,b);last={family,n:r.length,unique:a.representatives.length,baselineFields:a.keyfields,hybridKeyFields:b.keyfields,hybridCompareFields:b.cmpfields,promoted:b.promoted,ratio:(b.keyfields+b.cmpfields)/a.keyfields};}
 aMs.sort((a,b)=>a-b);bMs.sort((a,b)=>a-b);last.baselineMs=(aMs[2]+aMs[3])/2;last.hybridMs=(bMs[2]+bMs[3])/2;results.push(last)}
let exhaustive=0,checksum=0;for(let f=0;f<families.length;f++)for(let seed=0;seed<125;seed++){let rows=gen(families[f],17+(seed%51),0xc74520+seed*17+f);let a=baseline(rows),b=hybrid(rows),c=brute(rows);check(rows,a,b);if(c.some((x,i)=>x!==b.ids[i]))throw Error("brute");checksum+=c.reduce((a,b)=>a+b,0);exhaustive++}
return{N,WIDTH,CAP,results,exhaustive,checksum,largeRows:families.length*6*N}
}
console.log(JSON.stringify(experiment(), null, 2));
