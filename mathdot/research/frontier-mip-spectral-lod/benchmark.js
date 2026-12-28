const TAU=2*Math.PI;
function rng(seed){return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)}
function sinc(x){return Math.abs(x)<1e-4?1-x*x/6+x**4/120:Math.sin(x)/x}
function modes(r,f){return Array.from({length:12},(_,i)=>{let angle=f===0?TAU*r():f===1?.24*(r()-.5):(i%2)*Math.PI/2+.18*(r()-.5),freq=TAU*[2,8,24][i%3]*(.75+.5*r());return [freq*Math.cos(angle),freq*Math.sin(angle),[.035,.028,.018][i%3]]})}
function transfer(k,l,w,ratio,theta){let c=Math.cos(theta),s=Math.sin(theta);return sinc(w*(k*c+l*s)/2)*sinc(w*(-k*s+l*c)/(2*ratio))}
function footprint(r,w,ratio,theta){let u=(r()-.5)*w,v=(r()-.5)*w/ratio,c=Math.cos(theta),s=Math.sin(theta);return [c*u-s*v,s*u+c*v]}
function norm(a){return Math.hypot(a[0],Math.SQRT2*a[1],a[2])}
function addM(out,k,l,weight){out[0]+=weight*k*k;out[1]+=weight*k*l;out[2]+=weight*l*l}
function analytic(m,w,ratio,theta,t){let target=w*2**t,W=m.map(([k,l,a])=>{let p=transfer(k,l,w,ratio,theta),q=transfer(k,l,2*w,ratio,theta),z=(1-t)*p+t*q,h=transfer(k,l,target,ratio,theta);return {p,q,z,h}});
let mix=[0,0,0],naive=[0,0,0],physical=[0,0,0],ideal=[0,0,0],gap=[0,0,0],independent=[0,0,0];
let height=[0,0,0,0];
for(let i=0;i<m.length;i++){let [k,l,a]=m[i],{p,q,z,h}=W[i],s=a*a/2,delta=t*(1-t)*(p-q)**2;
addM(mix,k,l,s*(1-z*z));addM(naive,k,l,s*(1-(1-t)*p*p-t*q*q));addM(physical,k,l,s*(1-2*h*z+z*z));addM(ideal,k,l,s*(1-h*h));addM(gap,k,l,s*delta);
addM(independent,k,l,s*(1-(1-t)**2*p*p-t*t*q*q));height[0]+=s*(1-z*z);height[1]+=s*(1-(1-t)*p*p-t*q*q);height[2]+=s*(1-2*h*z+z*z);height[3]+=s*(h-z)**2;
}return {mix,naive,physical,ideal,gap,independent,W,height,target};}
function outer(out,x,y){out[0]+=x*x;out[1]+=x*y;out[2]+=y*y}
function mc(seed){let r=rng(seed),rows=[];for(let f=0;f<3;f++)for(let ratio of [1,8,24])for(let t of [.12,.5,.87]){
let m=modes(r,f),w=.02+.16*r(),theta=TAU*r(),a=analytic(m,w,ratio,theta,t),mix=[0,0,0],physical=[0,0,0],height=[0,0],n=18000;
for(let j=0;j<n;j++){let [x,y]=footprint(r,r()<t?2*w:w,ratio,theta),[u,v]=footprint(r,a.target,ratio,theta),mx=0,my=0,px=0,py=0,h0=0,h1=0;for(let i=0;i<m.length;i++){let [k,l,h]=m[i],ph=TAU*r(),z=a.W[i].z,dm=-h*(Math.sin(ph+k*x+l*y)-z*Math.sin(ph)),dp=-h*(Math.sin(ph+k*u+l*v)-z*Math.sin(ph));mx+=dm*k;my+=dm*l;px+=dp*k;py+=dp*l;h0+=h*(Math.cos(ph+k*x+l*y)-z*Math.cos(ph));h1+=h*(Math.cos(ph+k*u+l*v)-z*Math.cos(ph));}outer(mix,mx,my);outer(physical,px,py);height[0]+=h0*h0;height[1]+=h1*h1;}
mix=mix.map(x=>x/n);physical=physical.map(x=>x/n);height=height.map(x=>x/n);let diff=a.mix.map((x,i)=>x-a.naive[i]-a.gap[i]);rows.push({f,ratio,t,n,w,theta,mixRel: norm(mix.map((x,i)=>x-a.mix[i]))/norm(a.mix),physicalRel:norm(physical.map((x,i)=>x-a.physical[i]))/norm(a.physical),naiveRel:norm(a.naive.map((x,i)=>x-a.mix[i]))/norm(a.mix),independentRel:norm(a.independent.map((x,i)=>x-a.mix[i]))/norm(a.mix),identityMax:Math.max(...diff.map(Math.abs)),heightRel:[Math.abs(height[0]-a.height[0])/a.height[0],Math.abs(height[1]-a.height[2])/a.height[2]],gapDet:a.gap[0]*a.gap[2]-a.gap[1]**2});
}return rows}
function motion(seed){let r=rng(seed),rows=[];for(let f=0;f<3;f++)for(let ratio of [1,8,24]){let n=0,tn=0,pointSq=0,linearSq=0,pointTSq=0,linearTSq=0,maxEndpoint=0,maxJensen=0,mismatchSq=0,maxMismatchIdentity=0;
for(let j=0;j<24;j++){let m=modes(r,f),phase=m.map(()=>TAU*r()),theta=TAU*r(),base=.025+.12*r(),prev=null,pref=0;for(let k=0;k<43;k++){let t=(k%22)/21,w=base*(k>=22?2:1),x=.007*k,y=.004*k;let a=analytic(m,w,ratio,theta,t),truth=0,blend=0,point=0;for(let i=0;i<m.length;i++){let [fx,fy,h]=m[i],val=h*Math.cos(fx*x+fy*y+phase[i]);point+=val;truth+=val*a.W[i].h;blend+=val*a.W[i].z;}n++;pointSq+=(point-truth)**2;linearSq+=(blend-truth)**2;if(prev){tn++;pointTSq+=(point-prev[0]-truth+pref)**2;linearTSq+=(blend-prev[1]-truth+pref)**2;}prev=[point,blend];pref=truth;maxEndpoint=Math.max(maxEndpoint,t===0||t===1?Math.abs(blend-truth):0);maxJensen=Math.max(maxJensen,Math.abs(a.mix[0]-a.naive[0]-a.gap[0]),Math.abs(a.mix[2]-a.naive[2]-a.gap[2]));let residual=a.physical.map((v,i)=>v-a.ideal[i]);let expected=[0,0,0];for(let i=0;i<m.length;i++){let [kx,ky,h]=m[i];addM(expected,kx,ky,h*h*(a.W[i].h-a.W[i].z)**2/2)}maxMismatchIdentity=Math.max(maxMismatchIdentity,norm(residual.map((v,i)=>v-expected[i])));mismatchSq+=a.height[3];}}
rows.push({f,ratio,n,tn,rms:[Math.sqrt(pointSq/n),Math.sqrt(linearSq/n)],temporal:[Math.sqrt(pointTSq/tn),Math.sqrt(linearTSq/tn)],maxEndpoint,maxJensen,maxMismatchIdentity,meanExpectedHeightMismatch:mismatchSq/n});}return rows}
function stress(){let maxGap={relative:0},maxNaive={relative:0};for(let j=0;j<=50000;j++){let x=j/2000,p=sinc(x),q=sinc(2*x);for(let k=1;k<100;k++){let t=k/100,z=(1-t)*p+t*q,m=1-z*z,n=1-(1-t)*p*p-t*q*q;if(m-n>maxGap.relative)maxGap={relative:m-n,x,t,p,q};if(m>1e-6&&(m-n)/m>maxNaive.relative)maxNaive={relative:(m-n)/m,x,t,p,q};}}return {grid:50001*99,maxGap,maxNaive,identicalLevelHalfBlend:{trueUnresolved:0,naiveIndependent:0.5}}}
let results={stress:stress(),mc:mc(9981457),train:motion(417125),holdout:motion(9947121)};
console.log(JSON.stringify(results,null,2));
if(results.mc.some(r=>r.mixRel>.06||r.physicalRel>.06||Math.max(...r.heightRel)>.06||r.identityMax>1e-10||r.gapDet< -1e-10)||[...results.train,...results.holdout].some(r=>r.maxEndpoint>1e-12||r.maxJensen>1e-10||r.maxMismatchIdentity>1e-10))process.exitCode=1;
