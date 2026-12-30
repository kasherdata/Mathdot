const {make,target}=require('./model.js');
const mod=(x,n)=>(x%n+n)%n,nodes=[-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526],weights=[.3478548451374539,.6521451548625461,.6521451548625461,.3478548451374539];
function independent(x,w,n){let sigma=w/Math.sqrt(12),a=x-8*sigma,b=x+8*sigma,vec=Array(n).fill(0),total=0;
 const steps=Math.ceil((b-a)*32),delta=(b-a)/steps;
 // Split further at hat knots: independent uniform intervals plus knot boundaries.
 let t=a;while(t<b-1e-14){let i=Math.floor(t-.5+1e-13),e=Math.min(b,t+delta,i+1.5);if(e<=t)throw Error('partition');let d=(e-t)/2,c=(e+t)/2;for(let k=0;k<4;k++){let p=c+d*nodes[k],u=p-(i+.5),m=d*weights[k]*Math.exp(-.5*((p-x)/sigma)**2);vec[mod(i,n)]+=m*(1-u);vec[mod(i+1,n)]+=m*u;total+=m;}t=e;}
 return vec.map(v=>v/total);
}
function run(){let max=0,count=0;for(let n of [16,32])for(const kind of ['noise','stripe','checker','edge']){let base=make(123,n===16?kind:kind,n);for(let i=0;i<16;i++){let x=mod(i*5.123+.41,n),y=mod(i*2.023+.63,n),w=1+7*i/15,a=independent(x,w,n),b=independent(y,w,n),ref=0;for(let j=0;j<n;j++)for(let k=0;k<n;k++)ref+=a[k]*b[j]*base[j*n+k];let v=target(base,x,y,w,n,'gauss');max=Math.max(max,Math.abs(v-ref));count++;}}return {count,max};}if(typeof module!=='undefined')module.exports={run};
