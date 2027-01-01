// Independent synthetic QA witness, no engine or asset dependencies.
// Reference: Cigolle et al., JCGT 2014, https://jcgt.org/published/0003/02/01/ .
function run(seed=0x6512da9b){
 const TAU=2*Math.PI, DEG=180/Math.PI;let st=seed>>>0;
 function R(){st^=st<<13;st^=st>>>17;st^=st<<5;return ((st>>>0)+.5)/4294967296}
 const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],sign=x=>x<0?-1:1,
 cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 function norm(v){if(v.length!==3||!v.every(Number.isFinite))throw Error("invalid vector");let m=Math.max(...v.map(Math.abs));if(m===0)throw Error("zero vector");let w=v.map(x=>x/m),l=Math.hypot(...w);return w.map(x=>x/l)}
 const angle=(a,b)=>Math.atan2(Math.hypot(...cross(a,b)),dot(a,b))*DEG;
 const chordAngle=(a,b)=>2*Math.asin(Math.min(1,Math.hypot(...a.map((x,i)=>x-b[i]))/2))*DEG;
 function oct(v,bad=false){let d=Math.abs(v[0])+Math.abs(v[1])+Math.abs(v[2]),x=v[0]/d,y=v[1]/d;if(v[2]>=0)return [x,y];let s=bad?Math.sign:sign;return [s(x)*(1-Math.abs(y)),s(y)*(1-Math.abs(x))]}
 function unOct(e){let [x,y]=e,z=1-Math.abs(x)-Math.abs(y);if(z<0){let a=x;x=sign(x)*(1-Math.abs(y));y=sign(y)*(1-Math.abs(a))}return norm([x,y,z])}
 function grid(x,b){let k=2**(b-1)-1;return Math.round(x*k)/k}
 function octQuant(v,b,precise=false,bad=false){let e=oct(v,bad),k=2**(b-1)-1;if(!precise)return unOct(e.map(x=>grid(x,b)));
 let best=null,score=-Infinity;for(let a of [Math.floor(e[0]*k),Math.ceil(e[0]*k)])for(let c of [Math.floor(e[1]*k),Math.ceil(e[1]*k)]){let n=unOct([a/k,c/k]),d=dot(v,n);if(d>score){score=d;best=n}}
 return best
 }
 function xyz(v,total){let a=total===16?[6,5,5]:[8,8,8];return norm(v.map((x,i)=>grid(x,a[i])))}
 function sphere(v,b){let k=2**b,phi=Math.atan2(v[1],v[0]),theta=Math.atan2(Math.hypot(v[0],v[1]),v[2]);let p=((Math.round(phi*k/TAU)%k+k)%k)*TAU/k,t=Math.round(theta*(k-1)/Math.PI)*Math.PI/(k-1);return norm([Math.sin(t)*Math.cos(p),Math.sin(t)*Math.sin(p),Math.cos(t)])}
 const fixtures={uniform:[],seams:[],scale:[]};
 for(let i=0;i<20000;i++){let z=2*R()-1,a=TAU*R(),s=Math.sqrt(Math.max(0,1-z*z));fixtures.uniform.push([s*Math.cos(a),s*Math.sin(a),z])}
 for(let i=0;i<800;i++){let e=10**(-15+14*R()),a=TAU*R(),q=Math.sqrt(1-e*e),p=2*R()-1,z=-Math.sqrt(Math.max(0,1-p*p));
  fixtures.seams.push([q*Math.cos(a),q*Math.sin(a),e],[q*Math.cos(a),q*Math.sin(a),-e],
   [e,p,z],[-e,p,z],[p,e,z],[p,-e,z],
   [e*Math.cos(a),e*Math.sin(a),-1]);
 }
 fixtures.seams.push([0,0,-1],[-0,+0,-1],[0,0,1],[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,1,-1],[0,-1,-1],[1,0,-1],[-1,0,-1]);
 const scales=[Number.MIN_VALUE,2**-1070,2**-1022,1e-200,1e-100,1e100,1e200,Number.MAX_VALUE];
 for(let m of scales)for(let v of [[1,0,0],[0,0,-1],[1,-1,1],[.25,.5,-1],[1,1e-8,-1]])fixtures.scale.push(v.map(x=>x*m));
 let result={seed,invalidReject:0,groups:{},pointwise:{},scaleLoss:[],badControl:{},interpolation:[]};
 for(let v of [[0,0,0],[-0,0,-0],[NaN,1,0],[Infinity,1,0],[1,0]])try{norm(v)}catch(e){result.invalidReject++}
 for(let m of scales)for(let v of [[.25,.5,-1],[1,1e-8,-1]]){let actual=v.map(x=>x*m),e=angle(norm(v),norm(actual));if(e>1e-12)result.scaleLoss.push({m,v,actual,representationError:e});}
 for(let [group,arr] of Object.entries(fixtures)){
  let g={n:arr.length,referenceMaxDelta:0};for(let bits of [16,24]){let b=bits/2,methods={oct:v=>octQuant(v,b),precise:v=>octQuant(v,b,true),xyz:v=>xyz(v,bits),spherical:v=>sphere(v,b)};let z={};
  for(let [key,fn] of Object.entries(methods)){let errors=[],invalid=0,flip=0,above=0,maxUnit=0,worst=null;
    for(let v0 of arr){let v=norm(v0),n=fn(v),e=angle(v,n),c=chordAngle(v,n);if(!Number.isFinite(e)||n.some(x=>!Number.isFinite(x)))invalid++;let u=Math.abs(Math.hypot(...n)-1);maxUnit=Math.max(maxUnit,u);g.referenceMaxDelta=Math.max(g.referenceMaxDelta,Math.abs(c-e));if(dot(v,n)<0)flip++;if(e>1)above++;if(!worst||e>worst.e)worst={v,n,e};errors.push(e)}
   errors.sort((a,b)=>a-b);const N=errors.length;z[key]={mean:errors.reduce((s,x)=>s+x,0)/N,p95:errors[Math.ceil(.95*N)-1],p99:errors[Math.ceil(.99*N)-1],max:errors[N-1],invalid,flip,above1deg:above,maxUnit,worst};
  }g[bits]=z;
  }result.groups[group]=g;
 let checks={};for(let bits of [16,24]){let n=0,worst=0;for(let v0 of arr){let v=norm(v0),d=angle(v,octQuant(v,bits/2,true))-angle(v,octQuant(v,bits/2));n+=d>1e-10;worst=Math.max(worst,d)}checks[bits]={regression:n,maxDelta:worst}}result.pointwise[group]=checks
 }
 // Sign-zero negative control: sign(0)==0 collapses folded axes.
 for(let v of [[0,0,-1],[-0,0,-1],[0,1,-1],[1,0,-1]]){let n=norm(v);result.badControl[JSON.stringify(v)]=angle(n,octQuant(n,8,false,true))}
 // Lower hemisphere square-edge seam: bilinear interpolation of encoded pairs,
 // versus interpolation in decoded unit-vector space. No filtering claim.
 for(let eps of [1e-3,1e-8]){let a=norm([eps,.3,-1]),b=norm([-eps,.3,-1]),ea=oct(a),eb=oct(b),m=norm(a.map((x,i)=>x+b[i])),em=unOct(ea.map((x,i)=>(x+eb[i])/2));
  result.interpolation.push({eps,encodedA:ea,encodedB:eb,sourceSeparation:angle(a,b),encodedMidError:angle(m,em),quantizedEncodedMidError:angle(m,unOct(ea.map((x,i)=>(grid(x,8)+grid(eb[i],8))/2))),decodedMidError:angle(m,norm(octQuant(a,8).map((x,i)=>x+octQuant(b,8)[i])))})
 }
 return result;
}
console.log(JSON.stringify([run(),run(0x2c3db7e1)],null,2));
