import fs from 'node:fs';
const F=Math.fround,N=128;
const code=(x,y,l)=>l===0?160+(x+2*y)%32-16+((3*x-y)%64+64)%64-32:l===1?((Math.floor(x/2)+Math.floor(y/3))&1)?235:20:l===2?(x%17===0||y%23===0)?15:240:l===3?(x*73+y*151+x*y*19)&255:l===4?x===0&&y===0?80:x===1&&y===0||x===0&&y===1?112:x===1&&y===1?207:255:26;
const wrap=x=>((x%N)+N)%N;
const v=new DataView(new ArrayBuffer(4));
function halfbits(x,rn){v.setFloat32(0,x);const u=v.getUint32(0),e=(u>>>23)&255,m=u&0x7fffff;if(x===0)return 0;if(e<113||e>=143)throw Error('fixture range');let b=((e-112)<<10)|(m>>>13);const r=m&8191;if(rn&&(r>4096||r===4096&&(b&1)))b++;return b}
function decode(b){return b===0?0:2**((b>>10)-15)*(1+(b&1023)/1024)}
function h(x,y,l,rn){x=wrap(x);y=wrap(y);if(l===4)return x===0&&y===0?.3125:x===1&&y===0||x===0&&y===1?.4375:x===1&&y===1?.8125:1;let c=code(x,y,l);return rn===null?F(c/255):decode(halfbits(F(c/255),rn))}
function value(q,t,rn){const [x,y,dx,dy,l]=q;const X=x+dx*t,Y=y+dy*t,i=Math.floor(X),j=Math.floor(Y),u=X-i,w=Y-j,a=h(i,j,l,rn),b=h(i+1,j,l,rn),c=h(i,j+1,l,rn),d=h(i+1,j+1,l,rn);return a*(1-u)*(1-w)+b*u*(1-w)+c*(1-u)*w+d*u*w-t}
function root(q,rn){const [x,y,dx,dy]=q,ts=[0,1];for(const [a,d] of [[x,dx],[y,dy]])if(d)for(let k=Math.ceil(Math.min(a,a+d));k<=Math.floor(Math.max(a,a+d));k++){const t=(k-a)/d;if(t>0&&t<1)ts.push(t)}ts.sort((a,b)=>a-b);for(let k=1;k<ts.length;k++){let t0=ts[k-1],t1=ts[k];if(t0===t1)continue;let C=value(q,t0,rn),M=value(q,(t0+t1)/2,rn),E=value(q,t1,rn),A=2*(E+C-2*M),B=E-C-A;if(C<=0)return t0;const s=-B/(2*A),cuts=s>0&&s<1?[0,s,1]:[0,1];for(let z=1;z<cuts.length;z++){let a=cuts[z-1],b=cuts[z],f=s=>(A*s+B)*s+C;if(f(b)>0)continue;if(f(b)===0)return t0+(t1-t0)*b;for(let n=0;n<64;n++){const m=(a+b)/2;if(f(m)>0)a=m;else b=m}return t0+(t1-t0)*(a+b)/2}}return 1}
function evaluate(fixture){let byteDiff=0,maxDepth=0;for(let i=0;i<256;i++){const a=decode(halfbits(F(i/255),true)),b=decode(halfbits(F(i/255),false));if(a!==b)byteDiff++;maxDepth=Math.max(maxDepth,a-b)}
let maxRN=0,maxTrunc=0,diffs=[],frozenComparison=[];for(let i=0;i<fixture.rows.length;i++){let r=fixture.rows[i];if(r.expected[1].status!==1)continue;let a=root(r.input,true),b=root(r.input,false),err=Math.abs(a-r.expected[1].t),delta=Math.abs(b-r.expected[1].t);maxRN=Math.max(maxRN,err);maxTrunc=Math.max(maxTrunc,delta);if(delta>=2e-5)diffs.push(i);frozenComparison.push({i,a,b,delta,err})}return {byteDiff,maxDepth,maxRN,maxTrunc,count:diffs.length,diffs,seam:[197,204,211,218].map(i=>({i,input:fixture.rows[i].input,exactR8:root(fixture.rows[i].input,null),exactRN:root(fixture.rows[i].input,true),exactTrunc:root(fixture.rows[i].input,false),ref:fixture.rows[i].expected}))}}

const fixture=JSON.parse(fs.readFileSync(new URL('../gpu-fixture/fixture.json', import.meta.url), 'utf8'));
const result=evaluate(fixture);
if(result.byteDiff!==123 || result.maxRN>1e-10 || result.count!==111 || !result.diffs.includes(211) || result.diffs.filter(i=>i!==211).length!==110) throw Error('unexpected frozen witness');
console.log(JSON.stringify(result,null,2));
