// pictures, what each part changes, and what pops in when only the zone moves
require('./runz.js')(async(g,shot)=>{for(const[n,o]of[['usual',{mode:0}],['z8',{mode:1,R:8,f:4}],['z12',{mode:1,R:12,f:4}],['all',{mode:2}]]){await shot({...o,t:2,ss:2},`o/F_${n}.png`);await shot({...o,t:2,ss:4,cw:480,ch:270,oy:40},`o/C_${n}.png`);}
for(const[n,k]of[['ground',[1,0,0,0]],['grass',[0,1,0,0]],['debris',[0,0,1,0]],['shadow',[0,0,0,1]]])await shot({mode:2,k,t:2,ss:2},`o/K_${n}.png`);
for(const R of[4,6,8,12])for(const f of[.25,2,4])for(const k of[0,1])await shot({mode:1,t:1.6,R,f,zs:k*.1,ss:1},`pop/${R}_${f}_${k}.png`);
for(const m of[0,2])await shot({mode:m,t:1.6,ss:1},`pop/m${m}.png`);});
