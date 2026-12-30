// Numeric moving-view derivative check on the exact committed fixture bytes.
import {readFileSync} from 'node:fs';
const read=f=>readFileSync(new URL(f,import.meta.url),'utf8').trim();
const d=JSON.parse(read('fixture_header.json'));
const bytes=Buffer.from(Array.from({length:d.chunks.expected_f32},(_,i)=>read('expected_f32.'+i+'.b64')).join(''),'base64');
const E=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.byteLength/4);
let metrics=[];
for(let g=0;g<3;g++){
 let num=[0,0],den=[0,0],n=[0,0];
 for(let p=0;p<5;p++)for(let j=0;j<48;j++){
  let i=(g*920+(112+j)*5+p)*22,ii=(g*920+(112+(j+1)%48)*5+p)*22;
  for(let k=0;k<2;k++){
   if(E[i+4*k+3]!==1||E[ii+4*k+3]!==1)continue;
   n[k]++;
   for(let c=0;c<3;c++){
    let ref=E[ii+12+c]-E[i+12+c],pred=E[ii+4*k+c]-E[i+4*k+c];
    num[k]+=(pred-ref)**2;den[k]+=ref**2;
   }
  }
 }
 metrics.push({k:[30,120,300][g],validAdjacent:n,relativeDifferenceL2:num.map((a,j)=>Math.sqrt(a/den[j]))});
}
console.log(JSON.stringify(metrics,null,2));
