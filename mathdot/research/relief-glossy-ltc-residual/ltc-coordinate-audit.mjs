import {readFileSync} from 'node:fs';
const readDDS=name=>{const b=readFileSync(new URL('../../../servers/rendering/storage/ltc/'+name,import.meta.url));if(b.length!==65684)throw new Error('Unexpected DDS size');return Array.from({length:16384},(_,i)=>b.readFloatLE(148+i*4));};
const LUT1=readDDS('ltc_lut1.dds'),LUT2=readDDS('ltc_lut2.dds');

const PI=Math.PI;
function audit(col){let rows=[],R={col,linearSq:0,sqrtSq:0,linearMax:0,sqrtMax:0};for(let j=0;j<63;j++){let i=(j*64+col)*4,d=LUT1[i+3],e=LUT2[i],axis=Math.atan2(-d,e),t=j/63,lin=t*PI/2,sq=Math.acos(1-t*t);R.linearSq+=(axis-lin)**2;R.sqrtSq+=(axis-sq)**2;R.linearMax=Math.max(R.linearMax,Math.abs(axis-lin));R.sqrtMax=Math.max(R.sqrtMax,Math.abs(axis-sq));rows.push({j,axis,linear:lin,sqrt:sq});}return {...R,linearRms:Math.sqrt(R.linearSq/63),sqrtRms:Math.sqrt(R.sqrtSq/63),rows};}
console.log(JSON.stringify([0,1,2,3,4,8,16,32].map(audit)));