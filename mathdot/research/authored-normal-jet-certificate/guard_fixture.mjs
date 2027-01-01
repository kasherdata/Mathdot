import {exactRing} from './selector.mjs';

const scope='authored-smooth-height-chart-with-bound',xy=[[.25,0],[.125,.125],[0,.3125],[-.1875,.125],[-.25,-.0625],[-.0625,-.25],[.1875,-.1875]],g0=[.25,-.125],F=(x,y)=>g0[0]*x+g0[1]*y+1.5*x*x-.5*x*y+.7*y*y;
let points=xy.map(([x,y])=>[x,y,F(x,y)]),input={scope,points,center:[0,0,0],thirdBound:0,error:2**-45},q=exactRing(input);if(q.status!=='accept')throw Error(JSON.stringify(q));let bg=[-q.baseline[0]/q.baseline[2],-q.baseline[1]/q.baseline[2]],delta=[bg[0]-g0[0],bg[1]-g0[1]];
function bump(x,y){let p=1;for(let [a,b] of xy)p*=((x-a)**2+(y-b)**2)/(a*a+b*b);return (delta[0]*x+delta[1]*y)*p;}
let alt=xy.map(([x,y])=>[x,y,F(x,y)+bump(x,y)]),same=alt.every((p,i)=>p.every((x,k)=>x===points[i][k]));
const angle=(a,b)=>{let cr=[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dp=a.reduce((s,x,i)=>s+x*b[i],0);return Math.atan2(Math.hypot(...cr),dp)*180/Math.PI;};
let witness={sameSamples:same,baseGradient:g0,alternateGradient:bg,certificate:q.status,baseOld:angle(q.baseline,[-g0[0],-g0[1],1]),baseNew:angle(q.candidate,[-g0[0],-g0[1],1]),alternateOld:angle(q.baseline,[-bg[0],-bg[1],1]),alternateNew:angle(q.candidate,[-bg[0],-bg[1],1])};
let controls=[exactRing({...input,scope:'unknown'}),exactRing({...input,thirdBound:-1}),exactRing({...input,error:NaN}),exactRing({...input,points:[...points.slice(0,6),points[0]]}),exactRing({...input,points:points.slice().reverse()}),exactRing({...input,points:points.map(p=>[p[0],0,p[2]])}),exactRing({...input,points:points.concat(points.map(p=>[p[0]*.5,p[1]*.5,p[2]]))})];
console.log(JSON.stringify({witness,controls},null,2));
