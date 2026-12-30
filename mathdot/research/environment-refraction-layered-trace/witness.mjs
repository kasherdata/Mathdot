import {writeFileSync} from 'node:fs';

const W=96,H=80, f=1.1, N=2, MAXZ=11, TS=4, se=()=>{}, clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),mul=(a,s)=>a.map(x=>x*s),add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),norm=a=>mul(a,1/Math.hypot(...a)),lerp=(a,b,t)=>a+(b-a)*t;
function refract(I,n,eta){let c=-dot(I,n),k=1-eta*eta*(1-c*c);if(k<0)return null;return add(mul(I,eta),mul(n,eta*c-Math.sqrt(k)))}
const proj=p=>[(p[0]*f/p[2]+1)*W/2,(p[1]*f/p[2]+1)*H/2],view=(x,y)=>[(2*x/W-1)/f,(2*y/H-1)/f,1];
function scene(kind,frame){let d=frame*.035,rect=(id,z,sx,sy,x0,x1,y0,y1)=>({id,z,sx,sy,x0,x1,y0,y1});
 let bg=rect(1,8.0,kind==="slant"?.75:.12,kind==="slant"?-.44:.08,-30,30,-30,30);
 if(kind==="plain"||kind==="slant")return [bg];
 if(kind==="pillars")return [bg,rect(2,4.3,.19,.1,-1.15+d,-.72+d,-2.5,2.2),rect(3,5.1,-.22,.25,.12+d,.6+d,-2.2,2.4),rect(4,3.4,.1,-.2,-2.5,2.5,.33+d,.52+d),rect(5,4.8,.2,.1,-.03+d,.03+d,-1.8,2.0)];
 if(kind==="foreground")return [bg,rect(6,1.72,0,0,-.2+d,.28+d,-1.3,1.4),rect(2,3.4,.2,-.2,.35+d,1.0+d,-1.0,1.5),rect(3,5.5,-.3,.2,-1.0,-.35,-1.3,1.1)];
 if(kind==='edge')return [bg,rect(2,3.8,.2,.1,-.7+d,.4+d,-1.8,1.7)]; return [bg,rect(7,3.2,0,0,-.52+d,.48+d,-.7,.8),rect(8,4.6,.2,0,-.7+d,1.05+d,-1.1,1.0),rect(9,6.2,-.25,.12,-.9+d,.9+d,-1.4,1.5)]
}
function trace(s,O,D){let best=null;for(let r of s){let denom=D[2]-r.sx*D[0]-r.sy*D[1];if(Math.abs(denom)<1e-12)continue;let t=(r.z+r.sx*O[0]+r.sy*O[1]-O[2])/denom;if(t<1e-7||best&&t>=best.t)continue;let P=add(O,mul(D,t));if(P[0]>=r.x0&&P[0]<=r.x1&&P[1]>=r.y0&&P[1]<=r.y1)best={P,t,id:r.id,r}}return best}
function color(hit){if(!hit)return [.1,.16,.24];let [x,y]=hit.P,id=hit.id;let a=(Math.floor(x*2.6)+Math.floor(y*2.6)+200)%2,q=.4+.6*a,b=.76+.24*Math.sin(11*x+7*y),c=[[.1,.16,.24],[.76,.78,.78],[.72,.20,.12],[.12,.68,.28],[.12,.3,.78],[.95,.86,.15],[.83,.08,.12],[.08,.68,.78],[.8,.48,.12],[.5,.15,.75]][id];return c.map(v=>v*q*b)}
function buffer(s,cam){let p=[];for(let y=0;y<H;y++)for(let x=0;x<W;x++){let h=trace(s,cam,view(x+.5,y+.5));p.push({id:h?.id||0,z:1/Math.fround(1/(h?.P[2]||MAXZ)),q:Math.fround(1/(h?.P[2]||MAXZ)),c:color(h)})}return p}
const inside=(x,y)=>x>=0&&x<W&&y>=0&&y<H;
const get=(buf,x,y)=>inside(x,y)?buf[Math.floor(y)*W+Math.floor(x)]:null;
function shade(buf,x,y,id=null){if(!inside(x,y))return null;let bx=Math.floor(x-.5),by=Math.floor(y-.5),a=x-.5-bx,b=y-.5-by,c=[0,0,0],sum=0;for(let j=0;j<2;j++)for(let i=0;i<2;i++){let q=get(buf,bx+i,by+j),w=(i?a:1-a)*(j?b:1-b);if(!q||id!==null&&q.id!==id)continue;sum+=w;for(let k=0;k<3;k++)c[k]+=w*q.c[k]}return sum>1e-9?mul(c,1/sum):null}
function rayProject(P,D){let t=(MAXZ-P[2])/D[2];if(t<=0||D[2]<=0)return null;let Q=add(P,mul(D,t)),a=proj(P),b=proj(Q);return {a,b,d:sub(b,a),q0:1/P[2],q1:1/Q[2],dq:1/Q[2]-1/P[2],z0:P[2]}}
function param(ray,t){return [ray.a[0]+ray.d[0]*t,ray.a[1]+ray.d[1]*t]}
function cellIntervals(ray,step){let start=0,out=[];for(let k=0;k<1000&&start<1-1e-12;k++){let p=param(ray,Math.min(1,start+1e-9));if(!inside(p[0],p[1]))break;let i=Math.floor(p[0]/step),j=Math.floor(p[1]/step),end=1;for(let [axis,q] of [[0,i],[1,j]]){let d=ray.d[axis];if(Math.abs(d)<1e-12)continue;let b=(d>0?q+1:q)*step,t=(b-ray.a[axis])/d;if(t>start+1e-12)end=Math.min(end,t)}if(end<=start+1e-12)break;out.push({start,end,i,j});start=end}return out}
function zRay(ray,t){return 1/(ray.q0+t*ray.dq)}
function makeTiles(buf){let tiles=[];for(let j=0;j<Math.ceil(H/TS);j++)for(let i=0;i<Math.ceil(W/TS);i++){let x=i*TS,y=j*TS,a=get(buf,x,y),b=get(buf,x+TS-1,y),c=get(buf,x,y+TS-1),dx=(b.q-a.q)/(TS-1),dy=(c.q-a.q)/(TS-1),q0=a.q-dx*(x+.5)-dy*(y+.5),err=0,same=true,zmin=Infinity,zmax=0;for(let yy=y;yy<Math.min(H,y+TS);yy++)for(let xx=x;xx<Math.min(W,x+TS);xx++){let q=get(buf,xx,yy);same&&=q.id===a.id;err=Math.max(err,Math.abs(q.q-(q0+dx*(xx+.5)+dy*(yy+.5))));zmin=Math.min(zmin,q.z);zmax=Math.max(zmax,q.z)}tiles.push({i,j,id:a.id,dx,dy,q0,err,same:same&&err<2e-7,zmin,zmax})}return tiles}
function tileAt(tiles,i,j){return tiles[j*Math.ceil(W/TS)+i]}
function digital(buf,ray,tiles=null,mode="plain"){
 let reads=0,tileReads=0,edgeReject=0,frontReject=0,hit=null,planeHits=0,planeSkips=0,boundRefuse=0,barrier=0,maxBound=0,maxActualBoundRatio=0;
 function accept(t,id,plane=false){let p=param(ray,clamp(t,0,1));if(!inside(...p))return false;hit={t,id,p,plane};return true}
 const pixels=cellIntervals(ray,1),blocks=tiles?cellIntervals(ray,TS):[{start:0,end:1}];let pi=0;
 for(let bl of blocks){let tile=tiles?tileAt(tiles,bl.i,bl.j):null;if(tile)tileReads++;
  if(tile&&tile.zmax<ray.z0+1e-4){frontReject++;if(mode==='strict'){barrier++;break}continue}
  if(tile&&!(tile.same&&(mode==='plane'||mode==='strict'))&&zRay(ray,bl.end)<tile.zmin-.001){planeSkips++;continue}
  if((mode==="plane"||mode==='strict')&&tile?.same&&tile.id>0&&tile.zmin>=ray.z0-1e-4){
   let C=ray.q0-(tile.q0+tile.dx*ray.a[0]+tile.dy*ray.a[1]),D=ray.dq-tile.dx*ray.d[0]-tile.dy*ray.d[1],a=C+D*bl.start,b=C+D*bl.end;
   const eps=11/3*2**-24,bt=eps/Math.max(1e-30,Math.abs(D)),px=bt*Math.hypot(...ray.d); if(a>=eps&&b<=-eps&&D<0&&px<=.05){let t=-C/D,pt=param(ray,t),q=get(buf,...pt);reads++;if(t-bt>=bl.start&&t+bt<=bl.end&&q?.id===tile.id&&zRay(ray,t)>ray.z0+1e-4){if(accept(t,tile.id,true)){hit.pixelBound=px;maxBound=Math.max(maxBound,px);planeHits++;break}}}else if(a>=-eps&&b<=eps)boundRefuse++;
   if(a>eps&&b>eps){planeSkips++;continue}if(a<-eps&&b<-eps){if(mode==='strict'){barrier++;break}planeSkips++;continue}
  }
  while(pi<pixels.length&&pixels[pi].end<=bl.start+1e-10)pi++;
  for(let k=pi;k<pixels.length;k++){let cell=pixels[k];if(cell.start>=bl.end-1e-10)break;let q=get(buf,cell.i,cell.j);reads++;
   if(!q||q.id===0||q.z<ray.z0+1e-4){frontReject++;if(mode==='strict'){barrier++;break}continue}
   let t=(q.q-ray.q0)/ray.dq;
   if(t>=cell.start-1e-10&&t<=cell.end+1e-10){if(accept(t,q.id))break}
   // Standard finite-thickness crossing: permit an already-behind ray when within 5 cm,
   // but reject large depth jump. This approximates finite voxel thickness.
   if(t<cell.start&&zRay(ray,cell.start)-q.z<=.05){if(mode==='plane'||mode==='strict')edgeReject++;else if(accept(cell.start,q.id))break}if(mode==='strict'&&t<cell.start&&zRay(ray,cell.start)-q.z>.05){barrier++;break}
  }
  if(hit||barrier)break;
 }
 return {hit,reads,tileReads,planeHits,planeSkips,edgeReject,frontReject,boundRefuse,barrier,maxBound}
}
function localPlane(buf,ray,base){if(!base.hit)return base;let [x,y]=base.hit.p,bx=Math.floor(x-.5),by=Math.floor(y-.5),qs=[];for(let j=0;j<2;j++)for(let i=0;i<2;i++)qs.push(get(buf,bx+i,by+j));base.reads+=4;if(qs.some(q=>!q||q.id!==base.hit.id))return base;
 let a=qs[0].q,dx=qs[1].q-a,dy=qs[2].q-a;if(Math.abs(qs[3].q-a-dx-dy)>2e-7)return base;let c=a-dx*(bx+.5)-dy*(by+.5),C=ray.q0-c-dx*ray.a[0]-dy*ray.a[1],D=ray.dq-dx*ray.d[0]-dy*ray.d[1],t=-C/D,p=param(ray,t);if(D<0&&t>=0&&t<=1&&p[0]>=bx+.5&&p[0]<=bx+1.5&&p[1]>=by+.5&&p[1]<=by+1.5&&get(buf,...p)?.id===base.hit.id){base.hit={t,id:base.hit.id,p,plane:true};base.planeHits++}return base}
function native(buf,p,n,scaleUV){let x=p[0]-n[0]*scaleUV*W,y=p[1]-n[1]*scaleUV*H,q=get(buf,clamp(x,0,W-1e-8),clamp(y,0,H-1e-8)),w=clamp(q.z-2,0,1);w=w*w*(3-2*w);return shade(buf,clamp(lerp(p[0],x,w),0,W-1e-8),clamp(lerp(p[1],y,w),0,H-1e-8))}
function one(kind,frame){let s=scene(kind,frame),cam=[frame*.018,0,0],buf=buffer(s,cam),tiles=makeTiles(buf),rows=[];for(let y=1;y<H-1;y+=2)for(let x=1;x<W-1;x+=2){let p=[x+.5,y+.5],v=view(...p),P=mul(v,2),center=get(buf,...p);if(center.z<2.0001)continue;let n=norm([.14*Math.sin(P[0]*4+frame*.11)+.04*Math.cos(P[1]*3),.17*Math.cos(P[1]*3-frame*.09)+.03*Math.sin(P[0]*2),-1]);if(kind==="plain"||kind==="slant")n=[0,0,-1];if(kind==='edge')n=norm([.88*Math.sin(P[0]*2+frame*.11),.72*Math.cos(P[1]*2-frame*.09),-1]);let D=refract(norm(v),n,1/1.333),ray=rayProject(P,D),trueHit=trace(s,add(cam,P),D),targetP=trueHit?proj(sub(trueHit.P,cam)):null,visible=false;
 if(trueHit&&inside(...targetP)){let h=trace(s,cam,view(...targetP));visible=!!h&&h.id===trueHit.id&&Math.abs(h.P[2]-trueHit.P[2])<1e-7}
 let base=shade(buf,...p),target=color(trueHit),methods={native:{c:native(buf,p,n,.05),reads:1,tileReads:0},pn:{c:base,reads:0,tileReads:0}};
 for(let mode of ["plain","minmax","plane","strict","local"]){let d=digital(buf,ray,mode==="plain"||mode==="local"?null:tiles,mode==="plane"?"plane":mode==='strict'?'strict':'plain');if(mode==="local")d=localPlane(buf,ray,d);
  let c=d.hit?shade(buf,...d.hit.p,d.hit.id):null;methods[mode]={...d,c:c||base}}
 let range=!!trueHit&&trueHit.P[2]<=MAXZ,repr=visible?shade(buf,...targetP,trueHit.id):null;rows.push({x,y,p,n,target,targetP,visible,range,repr,trueID:trueHit?.id||0,methods})}
 return {rows,buf,tiles}
}
function metrics(rs,k){let n=0,sq=0,mae=0,wrong=0,hit=0,acceptedVisible=0,missVisible=0,pos=0,pn=0,reads=0,tiles=0,ph=0,ps=0,er=0,br=0,wrVisible=0,hiddenHits=0,visibleOutOfRange=0,reprSq=0,rn=0,viol=0,cert=0,boundRefuse=0;for(let r of rs){let m=r.methods[k],err=r.target.map((v,i)=>m.c[i]-v);sq+=dot(err,err)/3;mae+=err.reduce((s,v)=>s+Math.abs(v),0)/3;n++;if(r.repr){let e=sub(m.c,r.repr);reprSq+=dot(e,e)/3;rn++}if(r.visible&&!r.range)visibleOutOfRange++;br+=m.barrier||0;boundRefuse+=m.boundRefuse||0;reads+=m.reads||0;tiles+=m.tileReads||0;ph+=m.planeHits||0;ps+=m.planeSkips||0;er+=m.edgeReject||0;
 if(m.hit){hit++;if(m.hit.id!==r.trueID||!r.visible){wrong++;if(r.visible)wrVisible++;else hiddenHits++}else {acceptedVisible++;let e=Math.hypot(...sub(m.hit.p,r.targetP));pos+=e*e;pn++;if(m.hit.pixelBound!==undefined){cert++;if(e>m.hit.pixelBound+1e-8)viol++}}}else if(r.visible)missVisible++}
 return {n,colorRMSE:Math.sqrt(sq/n),mae:mae/n,hit,wrong,acceptedVisible,missVisible,pixelRMSE:pn?Math.sqrt(pos/pn):null,reads:reads/n,tileReads:tiles/n,planeHits:ph,planeSkips:ps,edgeReject:er,barriers:br,boundRefuse,wrongVisible:wrVisible,hiddenHits,visibleOutOfRange,representableRMSE:rn?Math.sqrt(reprSq/rn):null,cert,viol}}
let all={},result={};for(let kind of ["plain","slant","pillars","foreground","occluded","edge"]){let rows=[];for(let frame=0;frame<7;frame++){let q=one(kind,frame);rows.push(...q.rows.map(r=>({...r,frame})))}all[kind]=rows;result[kind]={visible:rows.filter(r=>r.visible).length,total:rows.length};for(let m of ["native","pn","plain","minmax","plane","strict","local"]){result[kind][m]={all:metrics(rows,m),visible:metrics(rows.filter(r=>r.visible),m),hidden:metrics(rows.filter(r=>!r.visible),m)}}}

let svg='<svg xmlns="http://www.w3.org/2000/svg" width="800" height="650"><rect width="800" height="650" fill="#18212e"/>';let panels=[["geometry",r=>r.target],["native offset",r=>r.methods.native.c],["ordinary tile DDA",r=>r.methods.minmax.c],["plane tile DDA",r=>r.methods.plane.c]];
for(let [j,kind] of ["plain","pillars","foreground","edge"].entries()){let rs=all[kind].filter(r=>r.frame===3);for(let [i,[k,fn]] of panels.entries()){svg+='<g transform="translate('+(i*200+4)+' '+(j*160+15)+')"><text y="-4" fill="white" font-size="11">'+kind+' '+k+'</text><rect width="192" height="140" fill="#566477"/>';for(let r of rs){let c=fn(r).map(v=>Math.round(clamp(v,0,1)*255));svg+='<rect x="'+r.x*2+'" y="'+r.y*1.75+'" width="4" height="3.5" fill="rgb('+c.join(",")+')"/>'}svg+='</g>'}}svg+='</svg>';
result.motion={};for(let kind of Object.keys(all)){let rs=all[kind],map=new Map(rs.map(r=>[r.frame+','+r.x+','+r.y,r]));let out={};for(let key of ["native","pn","minmax","plane","strict"]){let sq=0,n=0;for(let r of rs){if(!r.frame)continue;let p=map.get((r.frame-1)+','+r.x+','+r.y);if(!p)continue;let e=sub(sub(r.methods[key].c,p.methods[key].c),sub(r.target,p.target));sq+=dot(e,e)/3;n++}out[key]={n,rmse:Math.sqrt(sq/n)}}result.motion[kind]=out}

svg=svg.replace(/(<g[^>]*><text[^>]*>[^<]*<\/text><rect[^>]*\/>)([\s\S]*?)<\/g>/g,(m,head,body)=>{let p=new Map();for(let q of body.matchAll(/<rect x="([\d.]+)" y="([\d.]+)" width="4" height="3.5" fill="rgb\(([\d,]+)\)"\/>/g)){let c=q[3].split(",").map(x=>Math.round(Number(x)/17)*17).join(",");p.set(c,(p.get(c)||"")+"M"+q[1]+" "+q[2]+"h4v3.5h-4z")}return head+[...p].map(([c,d])=>'<path fill="rgb('+c+')" d="'+d+'"/>').join("")+"</g>"});
console.log(JSON.stringify(result,null,2));if(process.argv.includes('--svg'))writeFileSync(new URL('./comparison.svg',import.meta.url),svg);
