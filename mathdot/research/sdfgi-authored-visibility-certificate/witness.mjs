// CPU-only SDFGI visibility/interpolation analogue. World local lattice U=4096.
const U=4096, Q=x=>Math.round(x*U), BIAS=Q(.046875), MARGIN=2;
const vec=(...a)=>a.map(Q), clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const box=(axis,c,u0,u1,v0,v1,thickness=.009)=>{let tang=[0,1,2].filter(x=>x!==axis),a=Q(c),lo=[],hi=[];lo[axis]=a-Q(thickness/2);hi[axis]=a+Q(thickness/2);lo[tang[0]]=Q(u0);hi[tang[0]]=Q(u1);lo[tang[1]]=Q(v0);hi[tang[1]]=Q(v1);return {axis,tang,c:a,lo,hi}};
const cases=[
 {name:'wall',walls:[box(0,.47,-2,3,-1,2)]},
 {name:'door',walls:[box(0,.47,-2,.32,-1,2),box(0,.47,.72,3,-1,2),box(0,.47,.32,.72,.75,2)]},
 {name:'corner',walls:[box(0,.47,-2,.67,-1,2),box(1,.67,.47,3,-1,2)]},
 {name:'finitePanel',walls:[box(0,.47,.16,.82,.08,.83)]},
 {name:'unknownWall',walls:[box(0,.47,-2,3,-1,2)],unknown:true},
 {name:'staleDoor',walls:[box(0,.47,-2,.32,-1,2),box(0,.47,.72,3,-1,2)],unknown:true},
 {name:'openRoom',walls:[]},
 {name:'biasedWall',walls:[box(0,.47,-2,3,-1,2)],normal:[1,0,0]},
 {name:'offsetWall',walls:[box(0,.83,-2,3,-1,2)]},
 {name:'phantomOpen',walls:[],proxyWalls:[box(0,.47,-2,3,-1,2)]},
 {name:'phantomDoor',walls:[box(0,.47,-2,.32,-1,2),box(0,.47,.72,3,-1,2)],proxyWalls:[box(0,.47,-2,3,-1,2)]}
];
function hitBox(p,q,w){
 let lo=0,hi=1;
 for(let a=0;a<3;a++){let d=q[a]-p[a];if(d===0){if(p[a]<w.lo[a]||p[a]>w.hi[a])return false;continue}
  let x=(w.lo[a]-p[a])/d,y=(w.hi[a]-p[a])/d;if(x>y)[x,y]=[y,x];lo=Math.max(lo,x);hi=Math.min(hi,y);if(lo>hi)return false;
 }
 return true;
}
const blocked=(p,q,walls)=>walls.some(w=>hitBox(p,q,w));
function strictCross(p,q,w){
 let a=w.axis,s=p[a]-w.c,t=q[a]-w.c;
 if(s===0||t===0||(s>0)===(t>0)||Math.abs(s)<=MARGIN||Math.abs(t)<=MARGIN)return false;
 let d=q[a]-p[a],n=w.c-p[a];if(d<0){d=-d;n=-n}
 // Exact integer products for this bounded local lattice; no floating division.
 for(let u of w.tang){let num=d*p[u]+n*(q[u]-p[u]),lo=d*(w.lo[u]+MARGIN),hi=d*(w.hi[u]-MARGIN);
  if(![num,lo,hi].every(Number.isSafeInteger))throw Error('integer overflow');
  if(!(lo<num&&num<hi))return false;
 }
 return true;
}
const corners=(lo,hi)=>Array.from({length:8},(_,j)=>lo.map((v,a)=>j&(1<<a)?hi[a]:v));
const grid=(q,step)=>q.map(v=>Math.floor(v/step)*step);
const vadd=(a,b)=>a.map((x,i)=>x+b[i]);
const weight=(q,p,n)=>{let d=p.map((x,i)=>x-q[i]),l=Math.hypot(...d);return d.reduce((a,x)=>a*Math.max(0,1-Math.abs(x)/U),1)*Math.max(.005,l?n.reduce((a,x,i)=>a+x*d[i]/l,0):1)};
function light(s,p,held){
 let plane=Q(s.name==='offsetWall'?.83:.47),bright=p[0]>plane;
 if(s.name==='corner'&&p[1]>Q(.67))bright=false;
 let g=1+.08*Math.sin(p[1]/U*1.7)+.06*Math.cos(p[2]/U*1.2);
 return bright?[held?80*g:26*g,8*g,1.4*g]:[.035*g,.045*g,.065*g];
}
const display=a=>a.map(x=>x/(1+x)), error=(a,b)=>a.reduce((s,x,i)=>s+Math.abs(x-b[i]),0)/3;
const add=(a,b,w)=>{for(let i=0;i<3;i++)a[i]+=b[i]*w;return a};
function blend(rows,visibility,base){let s=[0,0,0],n=0;for(let [i,r] of rows.entries()){let w=r.w*visibility[i];add(s,r.c,w);n+=w}return n>1e-18?{v:s.map(x=>x/n),fallback:false}:{v:base,fallback:true}}
function priorMask(s,cell,micro,div,probes,cache){
 let id=div+':'+cell.join(',')+':'+micro.join(',');if(cache.has(id))return cache.get(id);
 if(s.unknown||!s.walls.length){cache.set(id,0);return 0}
 let size=U/div,lo=micro.map(v=>v-BIAS-1),hi=micro.map(v=>v+size+BIAS+1),c=corners(lo,hi);
 let mask=0;
 for(let i=0;i<8;i++)if(s.walls.some(w=>c.every(q=>strictCross(probes[i],q,w))))mask|=(1<<i);
 cache.set(id,mask);return mask;
}
// Strong idealized occlusion-grid input: exact binary visibility at nearby voxel
// positions, trilinearly interpolated (not Godot's propagated/packed field).
function occGrid(s,p,q,cache){
 let step=U/8,lo=grid(q,step),t=q.map((x,i)=>(x-lo[i])/step),v=0;
 for(let i=0;i<8;i++){let a=lo.map((x,j)=>x+(i&(1<<j)?step:0)),w=t.reduce((z,x,j)=>z*(i&(1<<j)?x:1-x),1),key=p.join(',')+':'+a.join(',');
  let val=cache.get(key);if(val===undefined){val=blocked(p,a,s.proxyWalls||s.walls)?0:1;cache.set(key,val)}v+=val*w;
 }
 return v;
}
const modes=['nativeProxy','floor0001','zeroProxy','perfectFloor','roomLabel','mask1','mask2','mask4','mask8','plane','hybridPlane4','exact'];
const init=()=>({n:0,hdr:0,disp:0,max:0,motion:0,motionN:0,fallback:0,blockedWeight:0,certBlocked:0,falseBlock:0,knownBlocked:0});
const report={},visual=[];
for(let held of [false,true])for(let s of cases){
 let stats=Object.fromEntries(modes.map(m=>[m,init()])),prev=Object.fromEntries(modes.map(m=>[m,new Map()])),cache=new Map(),occ=new Map(),unresolved=0,skip=0,roomFalse=0,pairCount=0,images=[];
 let F=held?9:7,W=held?36:32,H=held?22:20,norm=s.normal||[0,0,1],bias=norm.map(x=>x*BIAS);
 for(let f=0;f<F;f++){
 let pix=[];
 for(let j=0;j<H;j++)for(let i=0;i<W;i++){
  let x=Q(-.24+1.36*(i+.37)/W+.038*f+(held?.045:0)), y=Q(-.24+1.56*(j+.61)/H+.026*f+(held?.03:0)),z=Q(.25+(.04*Math.sin(j*.31+i*.14+(held?1:0))));
  let q=[x,y,z];if(s.walls.some(w=>hitBox(q,q,w))){skip++;pix.push(null);continue}
  let b=vadd(q,bias),cell=grid(b,U),probes=corners(cell,cell.map(v=>v+U));
  let rows=probes.map(p=>({w:weight(b,p,norm),c:light(s,p,held),vis:blocked(p,q,s.walls)?0:1,biased:blocked(p,b,s.walls)?0:1,proxy:occGrid(s,p,b,occ)}));
  let base=blend(rows,rows.map(r=>Math.max(.01,r.proxy)),[0,0,0]).v;
  let truth=blend(rows,rows.map(r=>r.vis),base);if(truth.fallback){unresolved++;pix.push(null);continue}
  let r0=rows.map(r=>r.vis),room=probes.map((p,k)=>{let sign=(p[0]>Q(.47))===(q[0]>Q(.47));if(!sign&&rows[k].vis)roomFalse++;return sign?Math.max(.01,rows[k].proxy):0});
  let vals={nativeProxy:rows.map(r=>Math.max(.01,r.proxy)),floor0001:rows.map(r=>Math.max(.0001,r.proxy)),zeroProxy:rows.map(r=>r.proxy),perfectFloor:rows.map(r=>Math.max(.01,r.vis)),roomLabel:room,exact:r0};
  for(let div of [1,2,4,8]){let key='mask'+div, micro=grid(b,U/div),m=priorMask(s,cell,micro,div,probes,cache);vals[key]=rows.map((r,k)=>m&(1<<k)?0:Math.max(.01,r.proxy));for(let k=0;k<8;k++){
     if(!rows[k].vis)stats[key].knownBlocked++;
     if(m&(1<<k)){stats[key].certBlocked++;if(rows[k].vis||rows[k].biased)stats[key].falseBlock++}
    }
  }
  let planeMask=0;
 if(!s.unknown)for(let wall of s.walls){
  let covers=wall.tang.every(a=>wall.lo[a]+MARGIN<cell[a]-BIAS-1&&cell[a]+U+BIAS+1<wall.hi[a]-MARGIN);
  if(!covers)continue;
  let qs=q[wall.axis]-wall.c,bs=b[wall.axis]-wall.c;if(Math.abs(qs)<=MARGIN||Math.abs(bs)<=MARGIN||(qs>0)!==(bs>0))continue;
  for(let k=0;k<8;k++){let ps=probes[k][wall.axis]-wall.c;if(Math.abs(ps)>MARGIN&&(ps>0)!==(qs>0))planeMask|=1<<k;}
 }
 let m4=priorMask(s,cell,grid(b,U/4),4,probes,cache);
 for(let [mode,mask] of [['plane',planeMask],['hybridPlane4',planeMask|m4]]){vals[mode]=rows.map((r,k)=>mask&(1<<k)?0:Math.max(.01,r.proxy));for(let k=0;k<8;k++){if(!rows[k].vis)stats[mode].knownBlocked++;if(mask&(1<<k)){stats[mode].certBlocked++;if(rows[k].vis||rows[k].biased)stats[mode].falseBlock++}}}
 pairCount+=8;
  let truthDisp=display(truth.v),current={};
  for(let m of modes){let val=blend(rows,vals[m],base),a=val.v,d=display(a),e=error(d,truthDisp),res=d.map((v,k)=>v-truthDisp[k]),st=stats[m];st.n++;st.hdr+=error(a,truth.v);st.disp+=e;st.max=Math.max(st.max,e);st.fallback+=val.fallback?1:0;current[m]=d;
    let sum=rows.reduce((a,r,k)=>a+r.w*vals[m][k],0);if(sum>0)st.blockedWeight+=rows.reduce((a,r,k)=>a+(r.vis?0:r.w*vals[m][k]),0)/sum;
    let p=prev[m].get(j*W+i);if(p){st.motion+=error(res,p);st.motionN++}prev[m].set(j*W+i,res);
  }
  pix.push([current.nativeProxy,current.hybridPlane4,current.exact]);
 }
 if(!held&&['wall','door','corner'].includes(s.name)&&(f===0||f===F-1))images.push({f,W,H,pix});
 }
 for(let m of modes){let st=stats[m];for(let k of ['hdr','disp','blockedWeight'])st[k]/=st.n||1;st.motion/=st.motionN||1;}
 report[(held?'holdout':'initial')+'-'+s.name]={stats,skip,unresolved,pairCount,roomFalse,cacheEntries:cache.size};
 if(images.length)visual.push({name:s.name,images});
}
console.log(JSON.stringify({report,visual}));
