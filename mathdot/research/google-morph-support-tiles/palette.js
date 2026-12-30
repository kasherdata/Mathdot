const {data}=require('./model.js');
const pop=x=>{x=x>>>0;x-=((x>>>1)&0x55555555);x=(x&0x33333333)+((x>>>2)&0x33333333);return (((x+(x>>>4))&0x0f0f0f0f)*0x01010101)>>>24;}, lo=j=>j===0?0:(2**j-1)>>>0;
function run(seed,kind,N=512){
 const M=data(seed,kind,N),patterns=[],map=new Map(),rows=[],payload=[];
 for(const row of M.rows){let mask=[0,0],offset=payload.length;for(let i=0;i<64;i++)if(row[i]){mask[i>>>5]=(mask[i>>>5]|(1<<(i&31)))>>>0;payload.push(row[i]);}
 let k=mask.join(','),ix=map.get(k);if(ix===undefined){ix=patterns.length;map.set(k,ix);patterns.push(mask);}
 rows.push({ix,offset});}
 let bad=0;for(let i=0;i<N;i++)for(let j=0;j<64;j++){let {ix,offset}=rows[i],mask=patterns[ix],part=j>>>5,b=j&31;
 let v=((mask[part]>>>b)&1)?payload[offset+(part?pop(mask[0]):0)+pop(mask[part]&lo(b))]:null;
 if(v!==M.rows[i][j])bad++;}
 const indexBytes=patterns.length<=256?1:2;
 // offsets are 32-bit record indices; actual GPU alignment might pad row record to 8 B
 const compactBytes=20*payload.length+8*patterns.length+(4+indexBytes)*N,alignedBytes=20*payload.length+8*patterns.length+8*N;
 return {kind,N,patterns:patterns.length,records:payload.length,indexBytes,compactBytes,alignedBytes,bad};
}
if(typeof module!=='undefined')module.exports={run};
