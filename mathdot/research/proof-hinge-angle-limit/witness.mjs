function run(){
let state=11398319,r=()=>((state=Math.imul(state,1664525)+1013904223>>>0)/4294967296),f=Math.fround;
let view=new DataView(new ArrayBuffer(4));function word(x){view.setFloat32(0,x);return view.getUint32(0);}function val(x){view.setUint32(0,x);return view.getFloat32(0);}function up(x){if(x===0)return val(1);let b=word(x);return val(x>0?b+1:b-1);}function down(x){return -up(-x);}
const Q=1n<<160n;function dy(x){let b=word(x),e=(b>>>23)&255,n=b&0x7fffff;return ((b>>>31?-1n:1n)*BigInt(e?n+0x800000:n))<<BigInt(e?e-1:0);}
const floor=(a,b)=>a>=0n?a/b:-((-a+b-1n)/b),ceil=(a,b)=>-floor(-a,b);
function exactTrig(x){let p=dy(x)<<11n; // 2^-149 to 2^-160
let sl=0n,sh=0n,cl=0n,ch=0n,pow=1n,den=1n,fact=1n;for(let n=0;n<=60;n++){if(n){pow*=p;den*=Q;fact*=BigInt(n);}let sign=((n>>1)&1)?-1n:1n,num=sign*pow*Q,d=den*fact,lo=floor(num,d),hi=ceil(num,d);if(n&1){sl+=lo;sh+=hi;}else{cl+=lo;ch+=hi;}}// abs omitted terms bounded by 2 Q units for |x|<=pi at this order.
return {sl:sl-2n,sh:sh+2n,cl:cl-2n,ch:ch+2n};}
function trig(x){let s=x,c=1,ts=x,tc=1;for(let k=1;k<=24;k++){ts*=-x*x/((2*k)*(2*k+1));tc*=-x*x/((2*k-1)*(2*k));s+=ts;c+=tc;}return {s,c};}
function limit(x){return {x,...trig(x),exact:exactTrig(f(x))};} // exact oracle only original F32 limits
function cmp(y,x,b){if(y===0){if(x>0)return Math.sign(-b.x);if(x<0)return 1;return null;}if(y>0&&b.x<=0)return 1;if(y<0&&b.x>=0)return -1;let Y=dy(y),X=dy(x),a=b.exact,lo=(Y>=0n?Y*a.cl:Y*a.ch)-(X>=0n?X*a.sh:X*a.sl),hi=(Y>=0n?Y*a.ch:Y*a.cl)-(X>=0n?X*a.sl:X*a.sh);return lo>0n?1:hi<0n?-1:null;}
function cmpGuard(y,x,b){if(y===0)return null;if(y>0&&b.x<=0)return 1;if(y<0&&b.x>=0)return -1;let d=y*b.c-x*b.s,E=1e-12*(Math.abs(x)+Math.abs(y));return d>E?1:d<-E?-1:null;}
function inside(y,x,l,h){return l.x<h.x&&cmpGuard(y,x,l)===1&&cmpGuard(y,x,h)===-1;}
function legacy(y,x){let a=f(Math.PI/4),b=f(3*a),ay=Math.abs(y),z=x>=0?f(f(x-ay)/f(x+ay)):f(f(x+ay)/f(ay-x)),theta=f((x>=0?a:b)-f(a*z));return y<0?-theta:theta;}
function mode(a,l,h){return a<=l?1:a>=h?-1:0;}
let out={seed:11398319,queries:0,exactUnknown:0,legacyWrong:0,legacyFalseActive:0,legacyMissActive:0,legacyWrongSide:0,roundedAtanWrong:0,naiveFalseSkip:0,naiveFalseRefuse:0,naiveOneBoundWrong:0,fastExactWrong:0,legacyLargeError:0,legacyMaxAngle:0,fastCorrected:0,fastPreserving:0,correctedFalseSkip:0,preservingFalseSkip:0,degenerate:0,rows:[]};
for(let type of ['wide','narrow','asymmetric','wrap-side']){let row={type,queries:0,legacyWrong:0,roundedAtanWrong:0,fastCorrected:0,fastPreserving:0,correctedFalseSkip:0,preservingFalseSkip:0};for(let j=0;j<32;j++){let c=(r()*2-1)*2,low,high;if(type==='wide'){low=f(-.7-r()*2);high=f(.7+r()*2);}else if(type==='narrow'){low=f(c);high=f(c+.02+r()*.15);}else if(type==='asymmetric'){low=f(c);high=f(Math.min(3.05,c+.3+r()*1.2));}else{low=f(j%2?-3.1:2.7);high=f(j%2?-2.7:3.1);}
let l=limit(low),h=limit(high),L=limit(up(up(low))),H=limit(down(down(high))),PL={x:low+.073,...trig(low+.073)},PH={x:high-.073,...trig(high-.073)};
for(let k=0;k<320;k++){let theta=k<80?(r()*2-1)*Math.PI:k<160?low+(high-low)*r():k<240?low+(r()*2-1)*2**(-5-pickExp()):high+(r()*2-1)*2**(-5-pickExp());function pickExp(){return Math.floor(r()*18);}let scale=k%37===0?2**-30:.2+.8*r();let x=f(Math.cos(theta)*scale),y=f(Math.sin(theta)*scale);if(k%157===0){x=0;y=0;}if(k%149===0&&k%157!==0)y=0;
out.queries++;row.queries++;if(x===0&&y===0){out.degenerate++;continue;}let A=legacy(y,x),R=y===0&&x<0?f(Math.PI):f(Math.atan2(y,x)),truth=y===0&&x<0?Math.PI:Math.atan2(y,x),m=mode(A,low,high),n=mode(R,low,high),c1=cmp(y,x,l),c2=cmp(y,x,h);if(c1===null||c2===null)out.exactUnknown++;else{let exact=c1<=0?1:c2>=0?-1:0;if(m!==exact){out.legacyWrong++;row.legacyWrong++;if(m!==0&&exact===0)out.legacyFalseActive++;else if(m===0&&exact!==0)out.legacyMissActive++;else out.legacyWrongSide++;}let naive=y*l.c-x*l.s>0&&y*h.c-x*h.s<0;if(naive&&exact!==0)out.naiveFalseSkip++;if(!naive&&exact===0)out.naiveFalseRefuse++;if(Math.sign(y*l.c-x*l.s)!==c1||Math.sign(y*h.c-x*h.s)!==c2)out.naiveOneBoundWrong++;if(n!==exact){out.roundedAtanWrong++;row.roundedAtanWrong++;}}
let er=Math.abs(A-truth);out.legacyMaxAngle=Math.max(out.legacyMaxAngle,er);if(er>.073)out.legacyLargeError++;
let eligible=Math.max(Math.abs(x),Math.abs(y))>=2**-20&&Math.max(Math.abs(x),Math.abs(y))<=2;
if(eligible&&inside(y,x,L,H)){out.fastCorrected++;row.fastCorrected++;if(n!==0){out.correctedFalseSkip++;row.correctedFalseSkip++;}if(c1!==null&&c2!==null&&(c1<=0||c2>=0))out.fastExactWrong++;}
if(eligible&&inside(y,x,PL,PH)){out.fastPreserving++;row.fastPreserving++;if(m!==0){out.preservingFalseSkip++;row.preservingFalseSkip++;}}
}}out.rows.push(row);}return out;}
console.log(JSON.stringify(run(),null,2));
