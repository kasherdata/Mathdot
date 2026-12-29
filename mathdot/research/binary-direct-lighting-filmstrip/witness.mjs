
function run(){
 const W=40,H=24,F=9,SS=8,pi=Math.PI,clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),norm=v=>{let k=Math.hypot(...v);return v.map(x=>x/k)},dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),mean=(a,b,p)=>a.map((v,i)=>(1-p)*v+p*b[i]),avg=v=>v.reduce((a,b)=>a+b,0)/v.length;
 const class0={n:norm([-.29,.05,1]),c:[.11,.16,.25],r:.58,m:0},class1={n:norm([.30,-.07,1]),c:[.73,.39,.12],r:.24,m:1};
 function mat(x,y,kind){x=((Math.floor(x)%96)+96)%96;y=((Math.floor(y)%96)+96)%96;let k=((Math.floor(x/4)+Math.floor(y/7))%4+4)%4<2?1:0,a=k?class1:class0;
 if(kind==="flat")return {...class0,k:0};
 if(kind==="same_material")return {...a,c:class0.c,r:class0.r,m:class0.m,k};
 if(kind==="rough_control")return {...a,n:norm([a.n[0]+.2*Math.sin(x*1.3),a.n[1]+.18*Math.cos(y*.9),a.n[2]]),r:a.r+.05*Math.sin(x+y),k};
 if(kind==="sine_control")return {...a,c:a.c.map(v=>v*(.75+.25*Math.cos(x*.4))),n:norm([.37*Math.sin(x/2),.1*Math.cos(y/2),1]),k};
 return {...a,k};
 }
 const f0=a=>a.c.map(v=>(1-a.m)*.04+a.m*v),diff=a=>a.c.map(v=>v*(1-a.m));
 function shade(a,l,v,override){
   const h=norm(l.map((z,i)=>z+v[i])),n=a.n, nl=clamp(dot(n,l)),nv=clamp(dot(n,v)),nh=clamp(dot(n,h)),lh=clamp(dot(l,h)),rr=clamp(a.r,.02,1),alpha=rr*rr,k=alpha/(1-nh*nh+nh*nh*alpha*alpha),D=k*k/pi;
   const G=.5/Math.max(1e-8,2*nl*nv*(1-alpha)+(nl+nv)*alpha),fs=override?.f0??f0(a),dc=override?.diff??diff(a),f90=clamp(fs.reduce((s,x)=>s+x,0)*50*.33,a.m,1),sch=(1-lh)**5;
   // Burley direct diffuse, Godot-style direct microfacet specular; no DFG energy compensation.
   const fd90=2*lh*lh*rr-.5,Fd=(1+fd90*(1-nv)**5)*(1+fd90*(1-nl)**5);
   return fs.map((f,i)=>nl*(Fd*dc[i]/pi+D*G*(f+(f90-f)*sch)));
 }
 function roughnessImport(r,len){if(len>=1)return r;const k=(3*len-len**3)/(1-len*len);return Math.min(1,Math.sqrt(r*r+Math.min(3*.25/Math.max(k,1e-12),.16)));}
 function footprint(x,y,t,kind){let mx=(x+.5)*2.1+t*.19,my=(y+.5)*3.3+t*.12;
  // ellipse-ish anisotropic parallelogram, uniform discrete positive weights
  return Array.from({length:SS*SS},(_,j)=>{let u=(j%SS+.5)/SS-.5,w=(Math.floor(j/SS)+.5)/SS-.5;return mat(mx+8*u+3*w,my+13*w,kind)});
 }
 let summaries={},strip=[],notes={};
 for(let kind of ["binary_plate","flat","same_material","rough_control","sine_control"]){
  let prior=null;const stat={}; const aa=kind==="same_material"?{...class1,c:class0.c,r:class0.r,m:class0.m}:class1; const classes=[class0,aa]; let fixed=true; for(let y=0;y<96;y++)for(let x=0;x<96;x++){const p=mat(x,y,kind),q=classes[p.k]; if(p.r!==q.r||p.m!==q.m||p.n.some((v,i)=>v!==q.n[i])||p.c.some((v,i)=>v!==q.c[i]))fixed=false;}
  for(let frame=0;frame<F;frame++){
   let pix=[];
   for(let y=0;y<H;y++)for(let x=0;x<W;x++){
    let a=footprint(x,y,frame,kind), p=avg(a.map(v=>v.k)),raw=[0,1,2].map(i=>avg(a.map(v=>v.n[i]))),n=norm(raw),r=avg(a.map(v=>v.r)),c=[0,1,2].map(i=>avg(a.map(v=>v.c[i]))),m=avg(a.map(v=>v.m));
    let l=norm([-.75+.19*frame+.25*(x/W-.5),.2*(y/H-.5),1]),v=norm([-.15+.2*(x/W-.5),.2*(y/H-.5),1]);
    let ref=[0,0,0],fs=[0,0,0],dc=[0,0,0];for(let item of a){let sh=shade(item,l,v),ff=f0(item),dd=diff(item);for(let i=0;i<3;i++){ref[i]+=sh[i]/a.length;fs[i]+=ff[i]/a.length;dc[i]+=dd[i]/a.length}}
    // Authored fixed class metadata must match actual all texels; scope is deliberately strict.
    
    let two=mean(shade(class0,l,v),shade(aa,l,v),p),single={n,r,c,m},imp={...single,r:roughnessImport(r,Math.hypot(...raw))};
    let a0=shade(class0,l,v),a1=shade(aa,l,v),p8=Math.round(255*p)/255; let r8=mean(a0,a1,p8);pix.push({ref,two,r8,fixed,p,raw,single,imp,l,v,fs,dc});
   }
   let outputs={base:[],import:[],screen025:[],screen1:[],moment:[],two:[],r8:[],selected:[],oracleR:[]};
   for(let i=0;i<pix.length;i++){
    let a=pix[i],nx=pix[i%W===W-1?i-1:i+1].single.n,ny=pix[i+W<pix.length?i+W:i-W].single.n;
    let variance=a.single.n.reduce((s,z,k)=>s+(z-nx[k])**2+(z-ny[k])**2,0);
    let base=shade(a.single,a.l,a.v),imp=shade(a.imp,a.l,a.v),moment=shade(a.imp,a.l,a.v,{f0:a.fs,diff:a.dc});
    outputs.base.push(base); outputs.import.push(imp);outputs.moment.push(moment);
    for(let [name,amt] of [["screen025",.25],["screen1",1]])outputs[name].push(shade({...a.imp,r:Math.sqrt(Math.min(1,a.imp.r*a.imp.r+Math.min(2*amt*variance,.18)))},a.l,a.v));
    outputs.two.push(a.two);outputs.r8.push(a.r8);outputs.selected.push(a.fixed?a.two:outputs.screen1[outputs.screen1.length-1]);
    // intentionally optimistic one-normal, exact mean F0/diffuse, per-pixel oracle roughness fit using reference.
    let err=Infinity,val=null;for(let j=0;j<=64;j++){let q=shade({...a.single,r:.06+.94*j/64},a.l,a.v,{f0:a.fs,diff:a.dc}),e=q.reduce((s,z,k)=>s+(z-a.ref[k])**2,0);if(e<err){err=e;val=q}}outputs.oracleR.push(val);
   }
   const ref=pix.map(a=>a.ref);let tone=a=>a.map(v=>Math.pow(Math.max(0,v)/(1+Math.max(0,v)),1/2.2));
   let mixed=pix.filter(a=>a.p>0&&a.p<1).length; notes[kind]??={mixed:0,authorGuard:fixed};notes[kind].mixed+=mixed;
   for(let [name,o] of Object.entries(outputs)){
    let s=stat[name]??={sq:0,tone:0,motion:0,n:0,nt:0,worst:0};
    for(let i=0;i<o.length;i++){let t1=tone(o[i]),t2=tone(ref[i]);for(let k=0;k<3;k++){
      let e=o[i][k]-ref[i][k];s.sq+=e*e;s.tone+=(t1[k]-t2[k])**2;s.worst=Math.max(s.worst,Math.abs(e));s.n++;
      if(prior){let delta=e-(prior[name][i][k]-prior.ref[i][k]);s.motion+=delta*delta;s.nt++}
    }}
   }
   prior={...outputs,ref};
   if(frame===4&&kind==="binary_plate")strip=[ref,outputs.import,outputs.moment,outputs.oracleR,outputs.selected].map(frame=>frame.map(tone).map(v=>v.map(w=>Math.round(255*w))));
  }
  summaries[kind]=Object.fromEntries(Object.entries(stat).map(([k,s])=>[k,{rgbRMSE:Math.sqrt(s.sq/s.n),displayRMSE:Math.sqrt(s.tone/s.n),temporalRMSE:Math.sqrt(s.motion/s.nt),peak:s.worst}]));
 }
 return {width:W,height:H,frames:F,notes,summaries,strip};
}

const result=run();
const {strip,...metrics}=result;
console.log(JSON.stringify(metrics,null,2));
if(process.argv.includes("--filmstrip")){
 const fs=await import("node:fs");
 const labels=["64-sample reference","Import roughness limiter","Exact F0/diffuse moments","Oracle roughness","Guarded dual class"];
 const W=result.width,H=result.height;
 let out='<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="720" viewBox="0 0 200 144"><rect width="200" height="144" fill="#16191f"/>';
 for(let j=0;j<strip.length;j++){
  let ox=(j%2)*100+10,oy=Math.floor(j/2)*48+10;
  out+='<text x="'+ox+'" y="'+(oy-3)+'" font-family="monospace" font-size="3.1" fill="white">'+labels[j]+'</text><g shape-rendering="crispEdges" transform="translate('+ox+' '+oy+') scale(2 1.4)">';
  const paths=new Map();
  for(let i=0;i<strip[j].length;i++){let col=strip[j][i].map(z=>z.toString(16).padStart(2,"0")).join("");let d="M"+(i%W)+","+Math.floor(i/W)+"h1v1h-1z";paths.set(col,(paths.get(col)||"")+d);}
  for(let [col,d] of paths)out+='<path fill="#'+col+'" d="'+d+'"/>';
  out+='</g>';
 }
 out+='</svg>';fs.writeFileSync("filmstrip.svg",out);
}
