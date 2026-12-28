const R=4,B=16,S=4096,methods=['hard','linear','cosine','quintic','gauss-.35','gauss-1'];
function cdf(sg){let l=[0],z=0;for(let i=1;i<=S;i++){let a=-1+2*(i-1)/S,b=-1+2*i/S;z+=(Math.exp(-a*a/(2*sg*sg))+Math.exp(-b*b/(2*sg*sg)))/2;l.push(z)}return l.map(x=>x/z)}
const lut={'gauss-.35':cdf(.35),'gauss-1':cdf(1)};
function w(m,t){if(m==='linear')return t;if(m==='cosine')return .5-.5*Math.cos(Math.PI*t);if(m==='quintic')return t*t*t*(10+t*(-15+6*t));let i=t*S,k=Math.floor(i);return k===S?1:lut[m][k]*(1-(i-k))+lut[m][k+1]*(i-k)}
function axes(m,x){let i=Math.floor(x/B),p=x-i*B;if(m==='hard')return [[i,1]];if(p<R){let u=w(m,(p+R)/(2*R));return [[i-1,1-u],[i,u]]}if(p>B-R){let u=w(m,(p-B+R)/(2*R));return [[i,1-u],[i+1,u]]}return [[i,1]]}
const hash=(i,j)=>Math.sin(71.35*i+19.7*j+.35)*.7+Math.cos(23.98*i-91.3*j)*.3;
function truth(x,y){return Math.sin(x*.11)*Math.cos(y*.09)+.35*Math.cos(x*.51+y*.19)}
function error(f,i,j,x,y){let edge=Math.max(Math.abs(x-(i+.5)*B),Math.abs(y-(j+.5)*B))/(B/2),a=hash(i,j);return [.05*a,.10*a*Math.max(0,edge-.55)**2,.03*a+.04*Math.cos(i*9)*Math.sin(x*.25+j*3),.1*Math.sin(i*2+j*5)*Math.exp(-(((edge-.93)/.17)**2)),.04*((i+j)%2===0?1:-1)*(1+.3*Math.cos(x*.31+y*.37))][f]}
function res(m,f,x,y){let v=0,z=truth(x,y);for(let [i,u] of axes(m,x))for(let [j,t] of axes(m,y))v+=u*t*(z+error(f,i,j,x,y));return v-z}
let out={};
for(let m of methods){out[m]=[];for(let f=0;f<5;f++){let sq=0,grad=0,peak=0,n=0;for(let iy=8;iy<120;iy++)for(let ix=8;ix<120;ix++){for(let phase of [.137,.887]){let x=ix+phase,y=iy+.321,e=res(m,f,x,y),d=res(m,f,x+.25,y)-e;sq+=e*e;grad+=d*d;peak=Math.max(peak,Math.abs(d));n++}}out[m].push([Math.sqrt(sq/n),Math.sqrt(grad/n),peak].map(x=>+x.toFixed(7)))}}
let pou={};
for(let m of methods){let max=0,sum=0,n=0;for(let iy=8;iy<120;iy++)for(let ix=8;ix<120;ix++)for(let phase of [.137,.887]){let a=axes(m,ix+phase),b=axes(m,iy+.321),v=0;for(let u of a)for(let t of b)v+=u[1]*t[1];max=Math.max(max,Math.abs(v-1));sum+=a.length*b.length;n++;}if(max>1e-12)throw Error('weight conservation');pou[m]={max,average_estimates:sum/n}}
console.log(JSON.stringify({out,pou,tests:methods.length*5*12544*2,endpointDerivativePerPixel:{linear:1/(2*R),cosine:0,quintic:0,'gauss-.35':(lut['gauss-.35'][1]*S)/(2*R),'gauss-1':(lut['gauss-1'][1]*S)/(2*R)}},null,2));
