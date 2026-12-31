const V={far:{D:14,pitch:40},near:{D:10,pitch:35}};
require('./run.js')(async(g,shot)=>{const fs=require('fs'),log={};
for(const v in V)for(const H of [1080,2160]){const k=H/1080*(v=='near'?1.5:1),b={...V[v],H,ss:8,cw:Math.round(400*k/8)*8,ch:Math.round(220*k/8)*8,az:75,el:42,sm:2.5,sres:2048,sr:1.5,ty:.75,tx:.1};if(b.cw*8>7000)b.ss=4;
 const P=`o/${v}${H}_`;await shot(b,P+'ref.png');
 for(const tex of[1024,512,256,128,64])await shot({...b,tex},P+'tex'+tex+'.png');
 for(const tri of[.5,.25,.12,.06])log[v+H+'tri'+tri]=await shot({...b,tri},P+'tri'+tri+'.png');}
console.log(JSON.stringify(log));});
