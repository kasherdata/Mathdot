// Independent conservative source-aligned split/F32 control reconstruction model.
// Does not exercise native Curve3D, tilt, orientation, or utility script.
const F=Math.fround,dist=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i])),mid=(a,b)=>a.map((x,i)=>(x+b[i])/2),sub=(a,b)=>a.map((x,i)=>F(x-b[i])),add=(a,b)=>a.map((x,i)=>F(x+b[i]));
function test(p){let leaves=[];function rec(p,t0,t1,d){let chord=dist(p[0],p[3]),upper=dist(p[0],p[1])+dist(p[1],p[2])+dist(p[2],p[3]);if(upper<=.2*(1-1e-6)&&upper-chord<=.001*(t1-t0)){leaves.push({p,chord,upper});return true}if(d===10)return false;let a=mid(p[0],p[1]),b=mid(p[1],p[2]),c=mid(p[2],p[3]),x=mid(a,b),y=mid(b,c),m=mid(x,y);return rec([p[0],a,x,m],t0,(t0+t1)/2,d+1)&&rec([m,y,c,p[3]],(t0+t1)/2,t1,d+1)}
let ok=rec(p,0,1,0),max=0,min=1,neg=0,total=0,lo=0,hi=0,wide=0,geom=0;
for(let l of leaves){let t=l.p,a=t[0].map(F),d=t[3].map(F),b=add(a,sub(t[1].map(F),a)),c=add(d,sub(t[2].map(F),d)),actual=[a,b,c,d],axis=d.map((v,j)=>v-a[j]),chord=dist(a,d);for(let j=0;j<4;j++)max=Math.max(max,dist(t[j],actual[j]));for(let j=0;j<3;j++)if(actual[j+1].reduce((s,v,i)=>s+(v-actual[j][i])*axis[i],0)<0)neg++;min=Math.min(min,chord);lo+=l.chord;hi+=l.upper;wide+=chord;geom+=Math.abs(chord-l.chord);let vF=sub(d,a),dF=F(Math.sqrt(F(F(F(vF[0]*vF[0])+F(vF[1]*vF[1]))+F(vF[2]*vF[2]))));total=F(total+dF)}
return {ok,points:leaves.length+1,max_control_deviation:max,min_chord:min,negative_edge_projections:neg,total,lo,hi,rounding_budget_model:geom+Math.abs(wide-total)+1e-9*Math.max(1,wide)}}
const p=[[[0,0,0],[7643,3781,781],[-7643,3781,-781],[16,0,0]],[[0,0,0],[8148,2412,620],[-8148,2412,-620],[0,0,0]],[[0,0,0],[1024,10,0],[2048,-10,0],[3072,0,0]]];
console.log(JSON.stringify(p.map(a=>test(a.map(v=>v.map(x=>x/1024)))),null,2));
