// Run: node fixture.mjs > results-new.json
// No dependencies, engine APIs, external files, or network. Max stress may take minutes.
// Integer exact authored fractional linear coverage pyramid research.
const HUNIT=2**24,MAX_SHIFT=24,MAX_N=255*HUNIT;
function roundQ(n,d){const q=Math.floor(n/d),r=n-q*d;return q+Number(r>d-r||(r===d-r&&(q%2===1)));}
// n,d exact integer inputs 0<=n<=d<=2^32-1 (coarse mip sum or half-unit sum).
function halfRNE(n,d){if(!Number.isSafeInteger(n)||!Number.isSafeInteger(d)||n<0||d<1||n>d||d>2**32-1)throw Error("invalid ratio");
 if(n===0)return 0;
 // Compare integer scaled numerator with denominator until normalized, or subnormal cutoff.
 let e=0,m=n;while(m<d&&e>-14){m*=2;e--;}
 if(m<d)return roundQ(n*HUNIT,d);
 let q=roundQ(m*1024,d);
 if(q===2048){q=1024;e++;}
 return ((e+15)*1024)+(q-1024);
}
function bytesHalf(n,s){if(!Number.isInteger(s)||s<0||s>MAX_SHIFT||!Number.isInteger(n)||n<0||n>255*2**s)throw Error("invalid coverage");return halfRNE(n,255*2**s);}
function units(h){let e=h>>10,m=h&1023;return e===0?m:(1024+m)*2**(e-1);}
const hu=Array.from({length:15361},(_,h)=>BigInt(units(h))),BUNIT=1n<<24n;
function oracle(n,d){const num=BigInt(n)*BUNIT,den=BigInt(d);let lo=0,hi=15360;while(lo<hi){let m=(lo+hi+1)>>1;if(hu[m]*den<=num)lo=m;else hi=m-1;}
 if(lo===15360)return lo;
 const dl=num-hu[lo]*den,dh=hu[lo+1]*den-num;return dl<dh?lo:dh<dl?lo+1:(lo%2===0?lo:lo+1);}
function checkConverter(){let n=0,ties=0,counts={base:0,exhaustive:0,boundaries:0,random:0,recursive:0},baseMax=0,baseSSE=0,changed=0,worst=null,seed=0x6bff099d;
 const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
 function one(x,d,k){let a=halfRNE(x,d),b=oracle(x,d);if(a!==b)throw Error(JSON.stringify({x,d,a,b,k}));n++;counts[k]++;
 // Check exact tie via nearest code neighbor. All exact integer products use BigInt.
 const v=BigInt(x)*BUNIT,D=BigInt(d);if(a>0 && (hu[a]+hu[a-1])*D===2n*v || a<15360 && (hu[a]+hu[a+1])*D===2n*v)ties++;
 return a;}
 for(let x=0;x<256;x++){let h=one(x,255,"base"),err=Math.abs(units(h)/HUNIT-x/255);if(err>0)changed++;baseSSE+=err*err;if(err>baseMax){baseMax=err;worst=x;}}
 for(let s=0;s<=7;s++){let d=255*2**s;for(let x=0;x<=d;x++)one(x,d,"exhaustive");}
 for(let s=0;s<=24;s++){let d=255*2**s,D=BigInt(d),xs=new Set([0,d,1,d-1]);for(let h=0;h<15360;h++){let m=Number((hu[h]+hu[h+1])*D/(2n*BUNIT));for(let k=-1;k<=2;k++)if(m+k>=0&&m+k<=d)xs.add(m+k);}for(let x of xs)one(x,d,"boundaries");for(let i=0;i<2000;i++)one(Math.floor(random()*(d+1)),d,"random");}
 for(let shift of [1,2]){let d=HUNIT*2**shift;for(let i=0;i<20000;i++)one(Math.floor(random()*(d+1)),d,"recursive");}
 return {checks:n,ties,counts,base:{nonzeroErrors:changed,maxAbs:baseMax,rms:Math.sqrt(baseSSE/256),worstByte:worst},maxSum:MAX_N,maxSumHex:MAX_N.toString(16),maxRatio:bytesHalf(MAX_N,24),minRatio:bytesHalf(1,24)};}
function make(w,h,kind){let a=new Uint8Array(w*h),seed=0x2ad19af2;for(let y=0;y<h;y++)for(let x=0;x<w;x++){let i=y*w+x,v;
 if(kind.startsWith("constant"))v=+kind.slice(8);
 else if(kind==="gradient")v=Math.round(255*(.7*x/Math.max(1,w-1)+.3*y/Math.max(1,h-1)));
 else if(kind==="sparse"){v=(i%257===0?1:(i%1031===0?255:0));}
 else if(kind==="checker")v=(x+y)%2?31:223;
 else if(kind==="all_codes")v=i%256;
 else if(kind==="impulse_one")v=i===0?1:0;
 else if(kind==="impulse_255")v=i===0?255:0;
 else if(kind==="stripes")v=([0,1,2,3,127,128,129,254,255][Math.floor(x/3+y/5)%9]);
 else if(kind==="random"){seed=(Math.imul(seed,1664525)+1013904223)>>>0;v=seed>>>24;}
 else throw Error(kind);
 a[i]=v;}return a;}
const methods=["exactRH","recursiveRH","exactR8","recursiveR8"];
function pyramid(w,h,kind){if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||w>4096||h>4096||(w&(w-1))||(h&(h-1)))throw Error("dimensions");
 let src=make(w,h,kind),N=w*h,levels=[],shift=0,sum=new Uint32Array(N),prevH=new Uint16Array(N),prevR=src,baseH=Uint16Array.from({length:256},(_,n)=>bytesHalf(n,0));let totals=Object.fromEntries(methods.map(k=>[k,{sse:0,max:0,meanBias:0,nonzeroLost:0,winsVsExactRH:0,lossesVsExactRH:0,tiesVsExactRH:0}])),texels=0,baseSum=0;
 function addStat(M,k,code,n,shift,eH){let s=M[k],target=n*2**(24-shift),dec=k.endsWith("RH")?units(code)*255:code*HUNIT,diff=dec-target,absInt=Math.abs(diff),rhErr=Math.abs(units(eH)*255-target),err=diff/MAX_N,abs=Math.abs(err);s.sse+=err*err;s.meanBias+=err;s.max=Math.max(s.max,abs);if(n>0&&code===0)s.nonzeroLost++;if(absInt===rhErr)s.tiesVsExactRH++;else if(absInt<rhErr)s.winsVsExactRH++;else s.lossesVsExactRH++;}
 const baseStats={n:N,shift:0,w,h,methods:{}};
 for(let k of methods)baseStats.methods[k]={sse:0,max:0,meanBias:0,nonzeroLost:0,winsVsExactRH:0,lossesVsExactRH:0,tiesVsExactRH:0};
 for(let i=0;i<N;i++){let n=src[i],h=baseH[n],v=units(h)/HUNIT;sum[i]=n;prevH[i]=h;baseSum+=n;for(let k of methods)addStat(baseStats.methods,k,k.endsWith("RH")?h:n,n,0,h);}
 function finish(level){for(let k of methods){const s=level.methods[k],t=totals[k];for(let key of Object.keys(t))t[key]=key==="max"?Math.max(t[key],s[key]):t[key]+s[key];s.rms=Math.sqrt(s.sse/level.n);s.bias=s.meanBias/level.n;}}
 finish(baseStats);levels.push(baseStats);texels+=N;
 while(w>1||h>1){let nx=w>1?2:1,ny=h>1?2:1,nw=w/nx,nh=h/ny,arity=nx*ny;shift+=arity===4?2:1;let count=nw*nh,d=255*2**shift,nextS=new Uint32Array(count),nextH=new Uint16Array(count),nextR=new Uint8Array(count),level={n:count,shift,w:nw,h:nh,methods:Object.fromEntries(methods.map(k=>[k,{sse:0,max:0,meanBias:0,nonzeroLost:0,winsVsExactRH:0,lossesVsExactRH:0,tiesVsExactRH:0}]))};let checkSum=0,oracleChecks=0,strictRH=0;
 for(let y=0;y<nh;y++)for(let x=0;x<nw;x++){let i=y*nw+x,n=0,hv=0,rv=0;for(let dy=0;dy<ny;dy++)for(let dx=0;dx<nx;dx++){let j=(y*ny+dy)*w+x*nx+dx;n+=sum[j];hv+=units(prevH[j]);rv+=prevR[j];}
 if(n>MAX_N||n>d)throw Error("sum overflow");nextS[i]=n;checkSum+=n;
 let eH=bytesHalf(n,shift),rH=halfRNE(hv,HUNIT*arity),eR=roundQ(n,2**shift),rR=roundQ(rv,arity);nextH[i]=rH;nextR[i]=rR;
 // Exact integer comparison of errors after rescaling by 2^shift.
 // hi-unit terms product 255*units() <= 4.28e9; n*2^(24-shift) <= 4.28e9.
 let exactErr=Math.abs(units(eH)*255-n*2**(24-shift)),recErr=Math.abs(units(rH)*255-n*2**(24-shift));
 if(exactErr>recErr)throw Error("recursive RH beats optimum");
 if(exactErr<recErr)strictRH++;
 if(count<=4096||i%7919===0){if(oracle(n,d)!==eH||oracle(hv,HUNIT*arity)!==rH)throw Error("pyramid oracle");oracleChecks++;}
 addStat(level.methods,"exactRH",eH,n,shift,eH);addStat(level.methods,"recursiveRH",rH,n,shift,eH);addStat(level.methods,"exactR8",eR,n,shift,eH);addStat(level.methods,"recursiveR8",rR,n,shift,eH);}
 if(checkSum!==baseSum)throw Error("pyramid mass mismatch");level.oracleChecks=oracleChecks;level.strictRHBetter=strictRH;finish(level);levels.push(level);texels+=count;sum=nextS;prevH=nextH;prevR=nextR;w=nw;h=nh;
 }
 for(let k of methods){let s=totals[k];s.rms=Math.sqrt(s.sse/texels);s.bias=s.meanBias/texels;}
 return {w0:levels[0].w,h0:levels[0].h,kind,baseSum,topExact:baseSum/(255*N),texels,storage:{R8:texels,RH:2*texels},levels,totals};}
function run(){const converter=checkConverter(),spec=[[256,256,"all_codes"],[256,256,"constant1"],[128,64,"constant128"],[128,256,"constant254"],[128,128,"constant0"],[128,128,"constant255"],[512,128,"gradient"],[128,512,"gradient"],[512,512,"sparse"],[256,256,"checker"],[512,128,"stripes"],[256,256,"random"],[4096,1,"sparse"],[1,4096,"gradient"],[4096,4096,"impulse_one"],[4096,4096,"constant255"],[4096,2048,"sparse"]];
 const cases=[];for(let [w,h,k] of spec){let t=Date.now(),r=pyramid(w,h,k);cases.push({...r,wallMs:Date.now()-t});}
 return {schema:1,converter,cases};}
const r=run(),ms=["exactRH","recursiveRH","exactR8","recursiveR8"];
function agg(cases,mip){let levels=cases.flatMap(c=>mip?c.levels.slice(1):c.levels),n=levels.reduce((s,l)=>s+l.n,0),metrics={};for(let k of ms){let arr=levels.map(l=>l.methods[k]);metrics[k]={rms:Math.sqrt(arr.reduce((s,x)=>s+x.sse,0)/n),max:Math.max(...arr.map(x=>x.max)),wins:arr.reduce((s,x)=>s+x.winsVsExactRH,0),losses:arr.reduce((s,x)=>s+x.lossesVsExactRH,0),ties:arr.reduce((s,x)=>s+x.tiesVsExactRH,0),nonzeroLost:arr.reduce((s,x)=>s+x.nonzeroLost,0)}}return {n,metrics,oracleChecks:levels.reduce((s,l)=>s+(l.oracleChecks||0),0),strictRHBetter:levels.reduce((s,l)=>s+(l.strictRHBetter||0),0)}}
r.summary={all:agg(r.cases,false),mips:agg(r.cases,true),nonExtremeMips:agg(r.cases.slice(0,14),true),sizes:r.cases.length,wallMs:r.cases.reduce((s,c)=>s+c.wallMs,0)};
console.log(JSON.stringify(r));
