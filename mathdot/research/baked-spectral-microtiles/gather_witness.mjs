let st=0x9e13a1;function r(){st=(Math.imul(st,1664525)+1013904223)>>>0;return st/4294967296}
function cw(t){return [-.5*t+t*t-.5*t*t*t,1-2.5*t*t+1.5*t*t*t,.5*t+2*t*t-1.5*t*t*t,-.5*t*t+.5*t*t*t]}
function dw(t){return [-.5+2*t-1.5*t*t,-5*t+4.5*t*t,.5+4*t-4.5*t*t,-t+1.5*t*t]}
let total=0,max=0,wrong=0;
for(let n of [2,4,8,16,32,64]){let a=Array.from({length:n*n},r);let at=(x,y)=>a[((y%n+n)%n)*n+(x%n+n)%n],g=(x,y)=>[at(x,y+1),at(x+1,y+1),at(x+1,y),at(x,y)];
 for(let z=0;z<20000;z++){let p=(r()*4-2)*n,q=(r()*4-2)*n,x=Math.floor(p)-1,y=Math.floor(q)-1,fx=p-Math.floor(p),fy=q-Math.floor(q),wx=cw(fx),wy=cw(fy),dx=dw(fx),dy=dw(fy),g0=g(x,y),g1=g(x+2,y),g2=g(x,y+2),g3=g(x+2,y+2),rows=[[g0[3],g0[2],g1[3],g1[2]],[g0[0],g0[1],g1[0],g1[1]],[g2[3],g2[2],g3[3],g3[2]],[g2[0],g2[1],g3[0],g3[1]]];
  let a0=[0,0,0],a1=[0,0,0];for(let j=0;j<4;j++)for(let i=0;i<4;i++){let v=at(x+i,y+j),u=rows[j][i],t=[wx[i]*wy[j],dx[i]*wy[j],wx[i]*dy[j]];for(let k=0;k<3;k++){a0[k]+=v*t[k];a1[k]+=u*t[k]}}
  let e=Math.max(...a0.map((v,k)=>Math.abs(v-a1[k])));max=Math.max(max,e);total++;if(e>1e-12)wrong++;
 }
}
console.log(JSON.stringify({total,max,wrong}))
