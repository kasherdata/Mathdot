// Original synthetic alpha-cutout mip coverage experiment v1.0.
function run(seed=0x73a58c19){
 let st=seed>>>0;function R(n){st^=st<<13;st^=st>>>17;st^=st<<5;return (st>>>0)%n}
 const N=64,T=.5,clamp=x=>Math.max(0,Math.min(1,x)),mix=(a,b,t)=>a+(b-a)*t;
 function make(name){let p=R(63),v=R(63);return Array.from({length:N},(_,y)=>Array.from({length:N},(_,x)=>{
  if(name==="kelp"){let on=false;for(let j=0;j<5;j++){let a=8+12*j+3*Math.sin((y+p)*.14+j),h=8+(j*7)%14;on||=y>=h&&Math.abs(x-a)<.65+(y>48?.6:0);let l=Math.floor((y+h)/9);if(y>=h&&y<58&&(y+h)%9<2)on||=Math.abs(x-a-(l%2?2.2:-2.2))<2.7}return +on}
  if(name==="fence"){let a=((x+y+p)%16+16)%16,b=((x-y+v)%16+16)%16;return +(a<2||b<2)}
  if(name==="dense"){let on=x>3&&x<60&&y>3&&y<60;for(let j=0;j<5;j++)for(let k=0;k<4;k++)if((x-(9+11*j))**2+(y-(10+13*k))**2<9+(p%4))on=false;return +on}
  if(name==="islands"){let xx=(x+p)%16-8,yy=(y+v)%16-8;return +(xx*xx+yy*yy<6)}
  if(name==="checker")return (x+y)%2;
  return name==="full"?1:0
 }))}
 function down(a){let n=a.length/2;return Array.from({length:n},(_,y)=>Array.from({length:n},(_,x)=>(a[2*y][2*x]+a[2*y+1][2*x]+a[2*y][2*x+1]+a[2*y+1][2*x+1])/4))}
 function encode(a,s){return a.map(row=>row.map(x=>Math.round(255*clamp(x*s))/255))}
 function cells(a,f){let n=a.length,s=0;for(let y=0;y<n;y++)for(let x=0;x<n;x++)s+=f(a[y][x],a[y][(x+1)%n],a[(y+1)%n][x],a[(y+1)%n][(x+1)%n]);return s/(n*n)}
 const center=a=>a.reduce((s,r)=>s+r.filter(x=>x>=T).length,0)/(a.length*a.length);
 let trainEvals=0;function filtered(a){return cells(a,(a,b,c,d)=>{if(Math.min(a,b,c,d)>=T)return 1;if(Math.max(a,b,c,d)<T)return 0;let n=0;for(let ix=0;ix<8;ix++){let x=(ix+.37)/8,l=mix(a,b,x),h=mix(c,d,x);for(let iy=0;iy<8;iy++){trainEvals++;n+=mix(l,h,(iy+.61)/8)>=T}}return n/64})}
 // Independent integration: exact vertical slice fraction of a bilinear cell.
 // Split horizontal domain where either endpoint crosses cutoff, then adaptive
 // Gauss 8/16 on each piece. Constant/step cells are treated explicitly.
 const x8=[.1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363],w8=[.3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763];
 const x16=[.09501250983763744,.2816035507792589,.4580167776572274,.6178762444026438,.7554044083550030,.8656312023878318,.9445750230732326,.9894009349916499],w16=[.1894506104550685,.1826034150449236,.1691565193950025,.1495959888165767,.1246289712555339,.09515851168249278,.06225352393864789,.02715245941175409];
 let oracleEvals=0,oracleCaps=0;function cellArea(a,b,c,d,eps){if(Math.min(a,b,c,d)>=T)return 1;if(Math.max(a,b,c,d)<T)return 0;
  function fraction(x){oracleEvals++;let l=mix(a,b,x),h=mix(c,d,x);if(l>=T&&h>=T)return 1;if(l<T&&h<T)return 0;return l<h?(h-T)/(h-l):(l-T)/(l-h)}
  function gauss(l,r,x,w){let m=(l+r)/2,h=(r-l)/2;return h*x.reduce((s,z,i)=>s+w[i]*(fraction(m-h*z)+fraction(m+h*z)),0)}
  function adapt(l,r,eps,depth=0){let x=gauss(l,r,x8,w8),y=gauss(l,r,x16,w16);if(Math.abs(x-y)<=eps)return y;if(depth===14){oracleCaps++;return y}let m=(l+r)/2;return adapt(l,m,eps/2,depth+1)+adapt(m,r,eps/2,depth+1)}
  let cuts=[0,1];for(let [u,v] of [[a,b],[c,d]])if(v!==u){let x=(T-u)/(v-u);if(x>0&&x<1)cuts.push(x)}cuts.sort((x,y)=>x-y);let total=0;for(let i=1;i<cuts.length;i++)if(cuts[i]>cuts[i-1])total+=adapt(cuts[i-1],cuts[i],eps);return total
 }
 const oracle=(a,eps=1e-11)=>cells(a,(...v)=>cellArea(...v,eps));
 function fit(raw,target,measure){let l=0,h=16,best=null;function tryS(s){let a=encode(raw,s),c=measure(a),err=Math.abs(c-target);if(!best||err<best.err-1e-15||(Math.abs(err-best.err)<=1e-15&&Math.abs(s-1)<Math.abs(best.s-1)))best={a,s,c,err};return c}
  tryS(1);tryS(0);tryS(16);for(let i=0;i<20;i++){let s=(l+h)/2,c=tryS(s);if(c<target)l=s;else h=s}return best
 }
 function at(a,u,v){let n=a.length,x=u*n-.5,y=v*n-.5,i=Math.floor(x),j=Math.floor(y);const wrap=i=>(i%n+n)%n;return mix(mix(a[wrap(j)][wrap(i)],a[wrap(j)][wrap(i+1)],x-i),mix(a[wrap(j+1)][wrap(i)],a[wrap(j+1)][wrap(i+1)],x-i),y-j)}
 function overlap(a,b){let n=96,I=0,U=0;for(let y=0;y<n;y++)for(let x=0;x<n;x++){let u=(x+.173)/n,v=(y+.827)/n,p=at(a,u,v)>=T,q=at(b,u,v)>=T;I+=p&&q;U+=p||q}return U?I/U:1}
 function ascii(a,n=24){let q=[];for(let y=0;y<n;y++){let row="";for(let x=0;x<n;x++)row+=at(a,(x+.5)/n,(y+.5)/n)>=T?"#":".";q.push(row)}return q}
 let out={seed,controls:{vertical:cellArea(0,1,0,1,1e-11),horizontal:cellArea(0,0,1,1,1e-11),checker:cellArea(0,1,1,0,1e-11),constantEqual:cellArea(.5,.5,.5,.5,1e-11),empty:cellArea(0,0,0,0,1e-11)},masks:{},preview:{},maxOracleDelta:0};
 for(let name of ["kelp","fence","dense","islands","checker","empty","full"]){let base=make(name),ref=oracle(base),training=filtered(base),targetCenter=center(base),raw=base,records=[];if(name==="kelp"||name==="fence")out.preview[name]={base:ascii(base)};
  for(let level=1;level<=6;level++){raw=down(raw);let normal=encode(raw,1),C=fit(raw,targetCenter,center),F=fit(raw,training,filtered),meth={box:{a:normal,s:1},center:{a:C.a,s:C.s},filtered:{a:F.a,s:F.s}},row={level,size:raw.length};
   for(let [k,m] of Object.entries(meth)){let c=oracle(m.a),coarse=oracle(m.a,1e-8);out.maxOracleDelta=Math.max(out.maxOracleDelta,Math.abs(c-coarse));row[k]={coverage:c,error:Math.abs(c-ref),center:center(m.a),scale:m.s,iou:overlap(base,m.a)}}
   row.sampleTargetResidual=F.err;row.possibleUnderScaleCap=F.err<=.01;records.push(row);
   if((name==="kelp"||name==="fence")&&level===2)for(let [k,m] of Object.entries(meth))out.preview[name][k]=ascii(m.a);
  }out.masks[name]={ref,training,targetCenter,records}
 }
 out.trainEvals=trainEvals;out.oracleEvals=oracleEvals;out.oracleCaps=oracleCaps;return out
}
console.log(JSON.stringify([run(),run(0x8f3c12a7)],null,2));
