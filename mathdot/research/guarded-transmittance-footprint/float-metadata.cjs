/* Research-only synthetic fixture; no engine integration. */
const run = ()=>{
const R=seed=>{let x=seed|0;return()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return(x>>>0)/4294967296}};
const F=['constant','narrow','binary','bimodal','continuous','outlier','zero_holes','high_opacity','near_constant','tiny_depth'],anchors=[0,.25,1,3,8],EPS=.0025,MAXY=200;
const db=new DataView(new ArrayBuffer(8)),fb=new DataView(new ArrayBuffer(4));
function up(x){if(x===Infinity)return x;if(x===0)return Number.MIN_VALUE;db.setFloat64(0,x);let h=db.getUint32(0),l=db.getUint32(4);if(x>0){if(l===0xffffffff){h++;l=0}else l++}else{if(l===0){h--;l=0xffffffff}else l--}db.setUint32(0,h);db.setUint32(4,l);return db.getFloat64(0)}
const down=x=>-up(-x),P=x=>[x,x],A=(x,y)=>[down(x[0]+y[0]),up(x[1]+y[1])],S=(x,y)=>[down(x[0]-y[1]),up(x[1]-y[0])],neg=x=>[-x[1],-x[0]];
function M(x,y){let a=x[0]*y[0],b=x[0]*y[1],c=x[1]*y[0],d=x[1]*y[1];return[down(Math.min(a,b,c,d)),up(Math.max(a,b,c,d))]}
function D(x,y){if(y[0]<=0&&y[1]>=0)throw Error('division interval crosses zero');return M(x,[down(1/y[1]),up(1/y[0])])}
function sq(x){let a=x[0]*x[0],b=x[1]*x[1];return[x[0]<=0&&x[1]>=0?0:Math.max(0,down(Math.min(a,b))),up(Math.max(a,b))]}
function inter(x,a,b){let l=Math.max(x[0],a),h=Math.min(x[1],b);return l<=h?[l,h]:null}
function good(x){return x&&x.every(Number.isFinite)&&x[0]<=x[1]}
function expPoint(y){if(!Number.isFinite(y)||y<0||y>MAXY)return null;if(y===0)return P(1);let t=y,k=0;while(t>.5){t*=.5;k++}let term=P(1),sum=P(1),lo=0,hi=1;for(let j=1;j<=18;j++){term=D(M(term,P(t)),P(j));sum=j%2?S(sum,term):A(sum,term);if(j===17)lo=sum[0];if(j===18)hi=sum[1]}let w=inter([lo,hi],0,1);if(!w)return null;while(k--){w=inter(sq(w),0,1);if(!w)return null}return w}
function expNeg(y){if(!good(y)||y[1]>MAXY||y[1]<0)return null;let lo=expPoint(Math.max(0,y[1])),hi=expPoint(Math.max(0,y[0]));return lo&&hi?[lo[0],hi[1]]:null}
function logSeries(z){if(!good(z))return null;z=inter(z,0,.334);if(!z)return null;let x=sq(z),pow=z,sum=P(0);for(let j=0;j<22;j++){sum=A(sum,D(pow,P(2*j+1)));pow=M(pow,x)}let tail=D(pow,M(P(45),S(P(1),x)));return[down(2*sum[0]),up(2*A(sum,tail)[1])]}
const LOG2=logSeries(D(P(1),P(3)));
function logPoint(x){if(!(x>0&&x<=1&&Number.isFinite(x)))return null;if(x===1)return P(0);let m=x,k=0;while(m<1){m*=2;k--;if(k< -1100)return null}while(m>=2){m*=.5;k++}let ln=logSeries(D(S(P(m),P(1)),A(P(m),P(1))));return ln?A(ln,M(P(k),LOG2)):null}
function logI(x){if(!good(x)||!(x[0]>0))return null;let lo=logPoint(Math.min(1,x[0])),hi=logPoint(Math.min(1,x[1]));return lo&&hi?[lo[0],hi[1]]:null}
function up32(x){if(x===Infinity)return x;if(x===0)return 2**-149;fb.setFloat32(0,x);let n=fb.getUint32(0);fb.setUint32(0,x>0?n+1:n-1);return fb.getFloat32(0)}
const dn32=x=>-up32(-x),bin=x=>Number.isFinite(x)?[dn32(x),up32(x)]:null;
function pack(x){if(!good(x))return null;let f=Math.fround(x[0]*.5+x[1]*.5),b=bin(f);return b&&good(b)&&b[0]<=x[0]&&b[1]>=x[1]?f:null}
function fixture(fam,seed){let rng=R(seed+7907*(F.indexOf(fam)+1)),n=64,base=.1+2*rng(),span=.2+5*rng(),mix=.15+.7*rng(),p=[];for(let i=0;i<n;i++){let x;switch(fam){case'constant':x=base;break;case'narrow':x=base+(2*rng()-1)*Math.min(.08+.08*span,base*.8);break;case'binary':x=rng()<mix?base:base+span;break;case'bimodal':x=base+(rng()<mix?0:span)+.05*span*rng();break;case'continuous':x=base+span*rng();break;case'outlier':x=base+(rng()<.06?2+8*rng():.1*rng());break;case'zero_holes':x=rng()<mix?0:.1+8*rng();break;case'high_opacity':x=6+10*rng();break;case'near_constant':x=base+(rng()<mix?0:1e-7*rng());break;case'tiny_depth':x=1e-12*(1+10*rng());break;}p.push([x,.2+rng()])}return p}
function weighted(p,fn,sw){let sum=P(0);for(let[x,w]of p){let y=fn(x);if(!y)return null;sum=A(sum,M(P(w),y))}return D(sum,sw)}
function swsum(p){let w=P(0);for(let[x,v]of p){if(!Number.isFinite(x)||!Number.isFinite(v)||x<0||v<0)return null;w=A(w,P(v))}return w[0]>0?w:null}
function trueT(p,s,sw){return weighted(p,x=>expNeg(inter(M(P(s),P(x)),0,Infinity)),sw)}
function encodeRaw(p){let sw=swsum(p);if(!sw)return {mom:null,lut:null};let a=Math.min(...p.map(q=>q[0])),b=Math.max(...p.map(q=>q[0])),mu=a===b?P(a):weighted(p,x=>P(x),sw),v=a===b?P(0):weighted(p,x=>sq(S(P(x),mu)),sw);let fm=[P(a),P(b),mu,v].map(pack),fl=[];for(let s of anchors.slice(1)){let t=trueT(p,s,sw),l=t&&logI(t),f=l&&pack(l);fl.push(f)}return{mom:fm.some(x=>x===null)?null:fm,lut:fl.some(x=>x===null)?null:fl}}
function finish(lo,hi){lo=Math.max(0,lo);hi=Math.min(1,hi);if(!Number.isFinite(lo)||!Number.isFinite(hi)||lo>hi)return null;let mid=lo*.5+hi*.5,rad=Math.max(up(mid-lo),up(hi-mid));return{lo,hi,mid,rad}}
function momRaw(f,s){if(!f||s<0||s>8||!Number.isFinite(s))return null;let z=f.map(bin);if(z.some(x=>!good(x)))return null;let a=Math.max(0,z[0][0]),b=z[1][1],mu=inter(z[2],a,b),v=inter(z[3],0,Infinity);if(!mu||!v||!(a<=b))return null;let elo=expNeg(inter(M(P(s),P(b)),0,Infinity)),ehi=expNeg(inter(M(P(s),P(a)),0,Infinity));if(!elo||!ehi)return null;let lo=elo[0],hi=ehi[1],l=S(mu,P(a)),r=S(P(b),mu);if(l[0]>0&&r[0]>0){let c=inter(A(mu,D(v,l)),a,b),d=inter(S(mu,D(v,r)),a,b),pa=inter(D(v,A(sq(l),v)),0,1),pb=inter(D(v,A(sq(r),v)),0,1);if(c&&d&&pa&&pb){let fc=expNeg(inter(M(P(s),c),0,Infinity)),fd=expNeg(inter(M(P(s),d),0,Infinity));if(fc&&fd){let upper=A(M(pa,ehi),M(S(P(1),pa),fc)),lower=A(M(pb,elo),M(S(P(1),pb),fd));lo=Math.max(lo,lower[0]);hi=Math.min(hi,upper[1])}}}return finish(lo,hi)}
function lutRaw(f,s){if(!f||s<0||s>8||!Number.isFinite(s))return null;let z=[P(0),...f.map(bin)];if(z.some(x=>!good(x)))return null;let j=0;while(j+1<4&&s>anchors[j+1])j++;let l=anchors[j],r=anchors[j+1],u=D(S(P(s),P(l)),S(P(r),P(l))),hi=A(M(z[j],S(P(1),u)),M(z[j+1],u))[1],lo=z[j+1][0];if(j>0)lo=Math.max(lo,A(z[j],M(S(P(s),P(l)),D(S(z[j],z[j-1]),S(P(l),P(anchors[j-1])))))[0]);if(j+2<anchors.length)lo=Math.max(lo,A(z[j+1],M(S(P(s),P(r)),D(S(z[j+2],z[j+1]),S(P(anchors[j+2]),P(r)))))[0]);let e1=expNeg(P(Math.max(0,-lo))),e2=expNeg(P(Math.max(0,-hi)));return e1&&e2?finish(e1[0],e2[1]):null}
function encode(p){if(!Array.isArray(p)||p.length<1||p.length>4096||p.some(q=>!Array.isArray(q)||q.length!==2))return{mom:null,lut:null};try{return encodeRaw(p)}catch{return{mom:null,lut:null}}}
function momBound(f,s){if(!Array.isArray(f)||f.length!==4||!f.every(Number.isFinite))return null;try{return momRaw(f,s)}catch{return null}}
function lutBound(f,s){if(!Array.isArray(f)||f.length!==4||!f.every(Number.isFinite))return null;try{return lutRaw(f,s)}catch{return null}}
function chooser(m){let ms=0,ls=0,mr=0,lr=0;for(let i=0;i<34;i++){let s=i<17?8*(i+.5)/17:.1*80**((i-17+.5)/17),a=momBound(m.mom,s),b=lutBound(m.lut,s),ar=a?.rad??1,br=b?.rad??1;ms+=ar<=EPS;ls+=br<=EPS;mr+=ar;lr+=br}return ms>ls||(ms===ls&&mr<=lr)?'mom':'lut'}
let rows={},viol=0,maxOracleGap=0,maxBoundExcess=0,oracleChecked=0,maxOracleWidth=0;
for(let fam of F){let m={momEncoded:0,lutEncoded:0,chooseMom:0,chooseLut:0,queries:0,accepted:0,refused:0,momAccepted:0,lutAccepted:0,momInvalid:0,lutInvalid:0,hybridMaxErr:0,hybridSumErr:0,exactEnclosureChecks:0,oracleMismatch:0};
for(let seed=1;seed<=24;seed++){let p=fixture(fam,seed),sw=swsum(p),f=encode(p),mode=chooser(f),rng=R(seed*881+13);m.momEncoded+=!!f.mom;m.lutEncoded+=!!f.lut;m.chooseMom+=mode==='mom';m.chooseLut+=mode==='lut';for(let j=0;j<24;j++){let s=j%2===0?8*rng():.1*80**rng(),v=p.reduce((z,[x,w])=>z+w*Math.exp(-s*x),0)/p.reduce((z,[x,w])=>z+w,0),a=momBound(f.mom,s),b=lutBound(f.lut,s);m.queries++;m.momAccepted+=!!a&&a.rad<=EPS;m.lutAccepted+=!!b&&b.rad<=EPS;m.momInvalid+=!a;m.lutInvalid+=!b;for(let q of [a,b])if(q){let e=Math.max(q.lo-v,v-q.hi);maxBoundExcess=Math.max(maxBoundExcess,e);if(e>1e-12)viol++}
if(j===0||j===17){let o=trueT(p,s,sw);if(!o)throw Error('oracle refusal');oracleChecked++;m.exactEnclosureChecks++;maxOracleWidth=Math.max(maxOracleWidth,o[1]-o[0]);if(v<o[0]||v>o[1])m.oracleMismatch++;for(let q of[a,b])if(q){let excess=Math.max(q.lo-o[0],o[1]-q.hi);maxOracleGap=Math.max(maxOracleGap,excess);if(excess>1e-10)viol++}}
let q=mode==='mom'?a:b;if(q&&q.rad<=EPS){m.accepted++;let e=Math.abs(q.mid-v);m.hybridMaxErr=Math.max(m.hybridMaxErr,e);m.hybridSumErr+=e;if(e>EPS+1e-12)viol++}else m.refused++}}
rows[fam]={...m,hybridMeanErr:m.hybridSumErr/m.accepted}}
let invalid=encode([[1,-1]]),large=encode([[1e6,1]]),summary={viol,maxOracleGap,maxBoundExcess,oracleChecked,maxOracleWidth,invalidRejected:invalid.mom===null&&invalid.lut===null,invalidMetadataRejected:momBound([0,1],1)===null&&momBound([0,1,.5,NaN],1)===null&&lutBound([0,0,0],1)===null,largeQueryRefused:momBound(large.mom,8)===null&&lutBound(large.lut,8)===null,LOG2};
return{summary,rows}
};
const report = run();
console.log(JSON.stringify(report, null, 2));
if (report.summary.viol!==0 || !report.summary.invalidRejected || !report.summary.invalidMetadataRejected || !report.summary.largeQueryRefused) process.exitCode = 1;
