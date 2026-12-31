// Original standalone numerical research; exact source-style odd-size max mip construction.
const rng=(()=>{let s=0x73dc980f;return()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/4294967296)})();
const visitCap=typeof process!=="undefined"&&process.argv.includes("--visit-cap");
const f=Math.fround, clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
function box(r,w,h){return [clamp(Math.trunc(f(f(r[0]*w)-1)),0,w-1),clamp(Math.trunc(f(f(r[1]*h)-1)),0,h-1),clamp(Math.trunc(f(f(r[2]*w)+1)),0,w-1),clamp(Math.trunc(f(f(r[3]*h)+1)),0,h-1)];}
function levels(base,W,H){let out=[{w:W,h:H,d:base}];let w=W,h=H;do{let p=out.at(-1),nw=Math.max(1,w>>1),nh=Math.max(1,h>>1),d=new Float32Array(nw*nh);
 for(let y=0;y<nh;y++)for(let x=0;x<nw;x++){let z=-Infinity;for(let j=0;j<=1+(h%2);j++)for(let i=0;i<=1+(w%2);i++)z=Math.max(z,p.d[Math.min(h-1,2*y+j)*w+Math.min(w-1,2*x+i)]);d[y*nw+x]=z;}
 out.push({w:nw,h:nh,d});w=nw;h=nh;
 }while(w!==1||h!==1);return out;}
function lod(a,r){let {w,h}=a[0],size=Math.max(f(f(r[2]-r[0])*w),f(f(r[3]-r[1])*h));return clamp(Math.ceil(Math.log2(size)),0,a.length-1);}
function legacy(a,r,D){let reads=0,charge=0;for(let l=lod(a,r);l>=0;l--){let {w,h,d}=a[l],[x0,y0,x1,y1]=box(r,w,h);charge+=(x1-x0+1)*(y1-y0+1);if(charge>512)return{oc:false,cap:true,reads,work:reads};let vis=false;outer:for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){reads++;if(d[y*w+x]>D){vis=true;break outer;}}if(!vis)return {oc:true,cap:false,reads,work:reads};}return {oc:false,cap:false,reads,work:reads};}
function baseQuery(a,r,D,cap=Infinity){let {w,h,d}=a[0],[x0,y0,x1,y1]=box(r,w,h),reads=0;for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){if(reads===cap)return{oc:false,cap:true,reads,work:reads};reads++;if(d[y*w+x]>D)return{oc:false,cap:false,reads,work:reads};}return {oc:true,cap:false,reads,work:reads};}
function mixed(a,r,D,probe){let {w:W,h:H,d}=a[0],[qx0,qy0,qx1,qy1]=box(r,W,H),l=lod(a,r), reads=0,work=0,cap=false,seen=-1;
 if(probe){seen=((qy0+qy1)>>1)*W+((qx0+qx1)>>1);reads++;work++;if(d[seen]>D)return{oc:false,cap,reads,work};}
 // Clip canonical disjoint base coverage, not full overlapping mip footprint.
 function visit(x,y,k){if(visitCap&&work===512){cap=true;return false;}work++;let {w,h,d}=a[k],u=2**k,bx0=x*u,by0=y*u,bx1=x===w-1?W-1:(x+1)*u-1,by1=y===h-1?H-1:(y+1)*u-1;
 if(bx0>qx1||by0>qy1||bx1<qx0||by1<qy0)return true;
 if(k===0&&y*W+x===seen)return true;
 if(reads===512){cap=true;return false;}reads++;
 if(d[y*w+x]<=D)return true;if(!k)return false;
 let prev=a[k-1],xx0=2*x,yy0=2*y,xx1=x===w-1?prev.w-1:Math.min(prev.w-1,xx0+1),yy1=y===h-1?prev.h-1:Math.min(prev.h-1,yy0+1);
 for(let yy=yy0;yy<=yy1;yy++)for(let xx=xx0;xx<=xx1;xx++)if(!visit(xx,yy,k-1))return false;
 return true;}
 let {w,h}=a[l],u=2**l,x0=Math.min(w-1,Math.floor(qx0/u)),x1=Math.min(w-1,Math.floor(qx1/u)),y0=Math.min(h-1,Math.floor(qy0/u)),y1=Math.min(h-1,Math.floor(qy1/u));
 for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++)if(!visit(x,y,l))return{oc:false,cap,reads,work};
 return {oc:true,cap,reads,work};}
function visibleProbeLegacy(a,r,D,old){let {w:W,h:H,d}=a[0],[x0,y0,x1,y1]=box(r,W,H),x=(x0+x1)>>1,y=(y0+y1)>>1;
 if(d[y*W+x]<=D)return {...old,reads:old.reads+1,guard:0,early:false};
 let guard=0;for(let l=lod(a,r);l>=0;l--){let {w,h}=a[l],u=2**l,X=Math.min(w-1,Math.floor(x/u)),Y=Math.min(h-1,Math.floor(y/u)),[lx,ly,hx,hy]=box(r,w,h);guard++;if(X<lx||X>hx||Y<ly||Y>hy)return {...old,reads:old.reads+1,guard,early:false};}
 return{oc:false,cap:false,reads:1,work:1,guard,early:true};}
const stats={};function add(label,base,o,b,m,p,v){let s=stats[label]??={N:0,oracle:0,legacy:0,mixed:0,probe:0,base512:0,legacyReads:0,mixedReads:0,probeReads:0,base512Reads:0,mixedVisits:0,probeVisits:0,legacyCap:0,mixedCap:0,probeCap:0,wrongLegacy:0,wrongMixed:0,wrongProbe:0,lostLegacy:0,lostLegacyProbe:0,earlyLegacyReads:0,earlyLegacyGuardSteps:0,earlyLegacyHits:0,earlyLegacyMismatch:0};
 s.N++;s.oracle+=base.oc;s.legacy+=o.oc;s.mixed+=m.oc;s.probe+=p.oc;s.base512+=b.oc;s.legacyReads+=o.reads;s.mixedReads+=m.reads;s.probeReads+=p.reads;s.base512Reads+=b.reads;s.mixedVisits+=m.work;s.probeVisits+=p.work;s.legacyCap+=o.cap;s.mixedCap+=m.cap;s.probeCap+=p.cap;
 s.wrongLegacy+=o.oc&&!base.oc;s.wrongMixed+=m.oc&&!base.oc;s.wrongProbe+=p.oc&&!base.oc;s.lostLegacy+=o.oc&&!m.oc;s.lostLegacyProbe+=o.oc&&!p.oc;s.earlyLegacyReads+=v.reads;s.earlyLegacyGuardSteps+=v.guard;s.earlyLegacyHits+=v.early;s.earlyLegacyMismatch+=v.oc!==o.oc;}
const types=["solid_occluder","solid_visible","rectangle_wall","wall_with_holes","depth_gradient","crowded_walls","dense_noise","thin_slits","small_objects","large_objects"];
const dims=[[1,23],[17,1],[31,47],[53,29],[64,64],[91,57],[107,61],[159,91],[181,102],[227,127],[320,181],[511,287],[512,256]];
for(let typ of types)for(let [W,H]of dims)for(let scene=0;scene<3;scene++){
 let base=new Float32Array(W*H), x0=Math.floor(W*(.15+.1*rng())),x1=Math.floor(W*(.75+.1*rng())),y0=Math.floor(H*(.15+.1*rng())),y1=Math.floor(H*(.75+.1*rng()));
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){let wall=x>=x0&&x<=x1&&y>=y0&&y<=y1,z=wall?2:100;if(typ==="solid_occluder")z=2;if(typ==="solid_visible")z=100;
 if(typ==="wall_with_holes"&&wall&&rng()<.006)z=100;
 if(typ==="depth_gradient")z=2+18*x/W+3*y/H;if(typ==="dense_noise")z=rng()<.95?2:100;
 if(typ==="crowded_walls")z=(Math.floor(x/Math.max(1,W/13))+Math.floor(y/Math.max(1,H/7)))%4===0?100:2;
 if(typ==="thin_slits"&&wall&&x%41===0)z=100;base[y*W+x]=z;}
 let a=levels(base,W,H);for(let i=0;i<300;i++){let w=Math.min(W,typ==="small_objects"?2+8*rng():typ==="large_objects"?W*(.22+.35*rng()):1+rng()*W*.45),h=Math.min(H,typ==="small_objects"?2+8*rng():typ==="large_objects"?H*(.22+.35*rng()):1+rng()*H*.45),X=(W-w)*rng(),Y=(H-h)*rng();
 if(i%4===0){w=Math.min(w,Math.max(1,(x1-x0)/2));h=Math.min(h,Math.max(1,(y1-y0)/2));X=x0+(x1-x0-w)*rng();Y=y0+(y1-y0-h)*rng();}
 let r=[f(clamp(X/W,0,1)),f(clamp(Y/H,0,1)),f(clamp((X+w)/W,0,1)),f(clamp((Y+h)/H,0,1))],D=typ==="depth_gradient"?f(2+20*rng()):10;
 let o=legacy(a,r,D);add(typ,baseQuery(a,r,D),o,baseQuery(a,r,D,512),mixed(a,r,D,false),mixed(a,r,D,true),visibleProbeLegacy(a,r,D,o));}
}
console.log(JSON.stringify(stats,null,2));