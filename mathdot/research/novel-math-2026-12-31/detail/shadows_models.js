const V={far:{D:14,pitch:40},near:{D:10,pitch:35}};
require('./run.js')(async(g,shot)=>{const log={};
for(const v in V)for(const H of [1080,2160]){const k=H/1080*(v=='near'?1.5:1),b={...V[v],H,ss:8,cw:Math.round(400*k/8)*8,ch:Math.round(220*k/8)*8,az:75,el:42,sm:2.5,sres:2048,sr:1.5,ty:.75,tx:.1};if(b.cw*8>7000)b.ss=4;const P=`o/${v}${H}_`;
 for(const tri of[.7,.5,.25,.12])log[v+H+'tri'+tri]=await shot({...b,tri},P+'tri'+tri+'.png');
 // sun as a disc: 24 directions
 for(let i=0;i<24;i++){const r=.00465*Math.sqrt((i+.5)/24),a=i*2.39996;await shot({...b,ss:4,sj:[r*Math.cos(a),r*Math.sin(a)],sm:2,sr:1},P+'sun'+i+'.png');}
 for(const sm of[2,8,15,38])await shot({...b,ss:4,sm,sres:sm<4?2048:sm<10?1024:512,sr:1.5},P+'sh'+sm+'.png');}
console.log(JSON.stringify(log));});
