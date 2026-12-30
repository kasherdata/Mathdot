const unscaled=(()=>{

let seed=34401,rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},sqr=x=>x*x,exp=Math.exp,abs=Math.abs,max=Math.max,min=Math.min;
const n=48,dim=12,patch=3,npatch=49,eps=1e-6;
function fixture(kind){let l=[],v=[],al=[],norm=[],o=[],range=Array.from({length:4},()=>[Infinity,-Infinity]);for(let y=0;y<n;y++)for(let x=0;x<n;x++){let side=x>=24, checker=((x>>2)+(y>>2))%2;let c=kind===0?.6:kind===1?side?2:.2:kind===2?checker?.35:1.1:kind===3?x/47*3+.1:kind===4?x%17===0?48:.02:kind===5?.3+.3*Math.sin(x*.29)*Math.sin(y*.31):.5;
let z=c+ (rand()-.5)*(kind===0?.025:kind===4?.01:.08),l0=[z,z*(.8+.3*rand()),z*(.7+.5*rand())];l.push(l0);let vv=[z,(rand()-.5)*z*.2+(side?.1:0),(rand()-.5)*z*.25,Math.sin(x*.2)*z*.22];v.push(vv);vv.forEach((z,i)=>{range[i][0]=min(range[i][0],z);range[i][1]=max(range[i][1],z)});al.push(kind===1?(side?[.8,.4,.2]:[.2,.8,.9]):[.6,.6,.6]);norm.push(kind===1||kind===2?(side||kind===2&&checker?[0,1,0]:[0,0,1]):[0,0,1]);o.push(kind===5?(checker?.85:0):0);}
return{l,v,al,norm,o,D:max(...range.map(r=>r[1]-r[0]))};}
let all=[];function dist(a,b){return a.reduce((s,v,i)=>s+sqr(v-b[i]),0);}
for(let kind=0;kind<6;kind++){let z=fixture(kind);for(let sigma of [.05,.2,.8])for(let R of [4,8]){let nn=(2*R+1)**2,tot=0,mode={base:{pairs:0,skip:0,err:0,viol:0,cert:0},early:{pairs:0,skip:0,err:0,viol:0,cert:0}},tile=[0,0],nqueries=0;
for(let tx=0;tx<2;tx++){let offsets=[];for(let y=-R;y<=R;y++)for(let x=-R;x<=R;x++)offsets.push([x,y]);let activeBase=new Array(nn).fill(false),activeEarly=new Array(nn).fill(false);
for(let yy=0;yy<8;yy++)for(let xx=0;xx<8;xx++){let p=(16+tx*6+yy)*n+(16+xx),Rlower=1-z.o[p];let threshold=.002*max(.1,abs(z.v[p][0]));let budget=z.D>threshold?threshold*Rlower/(z.D-threshold):Infinity;let W=0,N=[0,0,0,0];let A=[0,0,0,0],WA=0,MA=0,B=[0,0,0,0],WB=0,MB=0;let oi=0;for(let [dx,dy] of offsets){let q=p+dx+dy*n,base=(1-z.o[q])*exp(-(dx*dx+dy*dy)/50-dist(z.al[p],z.al[q])/2-dist(z.norm[p],z.norm[q])/.02),S=0,ns=0,wb=-1,wa=0;let skipA=base+MA<=budget&&!(dx===0&&dy===0),skipB=base+MB<=budget&&!(dx===0&&dy===0);if(skipA){MA+=base;mode.base.skip++;}else{activeBase[oi]=true;mode.base.pairs+=npatch;}if(skipB){MB+=base;mode.early.skip++;wb=0;}
for(let j=-patch;j<=patch;j++)for(let i=-patch;i<=patch;i++){S+=16*dist(z.l[p+i+j*n],z.l[q+i+j*n]);ns++;if(!skipB&&wb<0){mode.early.pairs++;if(ns<npatch&&ns%7===0&&!(dx===0&&dy===0)){let upper=base*exp(-max(0,(S-2*sigma*sigma*npatch)/(3*npatch))/(200*sigma**4));if(upper+MB<=budget){MB+=upper;wb=0;mode.early.skip++;}}}}
let w=base*exp(-max(0,(S-2*sigma*sigma*npatch)/(3*npatch))/(200*sigma**4));W+=w;for(let k=0;k<4;k++)N[k]+=w*z.v[q][k];if(!skipA){WA+=w;for(let k=0;k<4;k++)A[k]+=w*z.v[q][k];}if(wb<0){wb=w;activeEarly[oi]=true;WB+=w;for(let k=0;k<4;k++)B[k]+=w*z.v[q][k];}else if(!skipB)activeEarly[oi]=true;
oi++;}
tot+=nn*npatch;nqueries++;
for(let [name,num,den,mass] of [["base",A,WA,MA],["early",B,WB,MB]]){let err=max(...num.map((v,i)=>abs(v/den-N[i]/W))),bound=z.D*mass/(den+mass);mode[name].err+=err;mode[name].viol+=err>bound+1e-10||err>threshold+1e-10;mode[name].cert+=bound;}
}
tile[0]+=activeBase.filter(Boolean).length;tile[1]+=activeEarly.filter(Boolean).length;
}all.push({kind,sigma,R,D:z.D,tot,nqueries,tileTotal:2*nn,tile,mode});
}}
return all;

})();
const quarter=(()=>{

let seed=34401,rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296},sqr=x=>x*x,exp=Math.exp,abs=Math.abs,max=Math.max,min=Math.min;
const n=48,dim=12,patch=3,npatch=49,eps=1e-6;
function fixture(kind){let l=[],v=[],al=[],norm=[],o=[],range=Array.from({length:4},()=>[Infinity,-Infinity]);for(let y=0;y<n;y++)for(let x=0;x<n;x++){let side=x>=24, checker=((x>>2)+(y>>2))%2;let c=kind===0?.6:kind===1?side?2:.2:kind===2?checker?.35:1.1:kind===3?x/47*3+.1:kind===4?x%17===0?48:.02:kind===5?.3+.3*Math.sin(x*.29)*Math.sin(y*.31):.5;
let z=c+ (rand()-.5)*(kind===0?.025:kind===4?.01:.08),l0=[z,z*(.8+.3*rand()),z*(.7+.5*rand())];l.push(l0.map(x=>x*.25));let vv=[z,(rand()-.5)*z*.2+(side?.1:0),(rand()-.5)*z*.25,Math.sin(x*.2)*z*.22];v.push(vv);vv.forEach((z,i)=>{range[i][0]=min(range[i][0],z);range[i][1]=max(range[i][1],z)});al.push(kind===1?(side?[.8,.4,.2]:[.2,.8,.9]):[.6,.6,.6]);norm.push(kind===1||kind===2?(side||kind===2&&checker?[0,1,0]:[0,0,1]):[0,0,1]);o.push(kind===5?(checker?.85:0):0);}
return{l,v,al,norm,o,D:max(...range.map(r=>r[1]-r[0]))};}
let all=[];function dist(a,b){return a.reduce((s,v,i)=>s+sqr(v-b[i]),0);}
for(let kind=0;kind<6;kind++){let z=fixture(kind);for(let sigma of [.05,.2,.8])for(let R of [4,8]){let nn=(2*R+1)**2,tot=0,mode={base:{pairs:0,skip:0,err:0,viol:0,cert:0},early:{pairs:0,skip:0,err:0,viol:0,cert:0}},tile=[0,0],nqueries=0;
for(let tx=0;tx<2;tx++){let offsets=[];for(let y=-R;y<=R;y++)for(let x=-R;x<=R;x++)offsets.push([x,y]);let activeBase=new Array(nn).fill(false),activeEarly=new Array(nn).fill(false);
for(let yy=0;yy<8;yy++)for(let xx=0;xx<8;xx++){let p=(16+tx*6+yy)*n+(16+xx),Rlower=1-z.o[p];let threshold=.002*max(.1,abs(z.v[p][0]));let budget=z.D>threshold?threshold*Rlower/(z.D-threshold):Infinity;let W=0,N=[0,0,0,0];let A=[0,0,0,0],WA=0,MA=0,B=[0,0,0,0],WB=0,MB=0;let oi=0;for(let [dx,dy] of offsets){let q=p+dx+dy*n,base=(1-z.o[q])*exp(-(dx*dx+dy*dy)/50-dist(z.al[p],z.al[q])/2-dist(z.norm[p],z.norm[q])/.02),S=0,ns=0,wb=-1,wa=0;let skipA=base+MA<=budget&&!(dx===0&&dy===0),skipB=base+MB<=budget&&!(dx===0&&dy===0);if(skipA){MA+=base;mode.base.skip++;}else{activeBase[oi]=true;mode.base.pairs+=npatch;}if(skipB){MB+=base;mode.early.skip++;wb=0;}
for(let j=-patch;j<=patch;j++)for(let i=-patch;i<=patch;i++){S+=16*dist(z.l[p+i+j*n],z.l[q+i+j*n]);ns++;if(!skipB&&wb<0){mode.early.pairs++;if(ns<npatch&&ns%7===0&&!(dx===0&&dy===0)){let upper=base*exp(-max(0,(S-2*sigma*sigma*npatch)/(3*npatch))/(200*sigma**4));if(upper+MB<=budget){MB+=upper;wb=0;mode.early.skip++;}}}}
let w=base*exp(-max(0,(S-2*sigma*sigma*npatch)/(3*npatch))/(200*sigma**4));W+=w;for(let k=0;k<4;k++)N[k]+=w*z.v[q][k];if(!skipA){WA+=w;for(let k=0;k<4;k++)A[k]+=w*z.v[q][k];}if(wb<0){wb=w;activeEarly[oi]=true;WB+=w;for(let k=0;k<4;k++)B[k]+=w*z.v[q][k];}else if(!skipB)activeEarly[oi]=true;
oi++;}
tot+=nn*npatch;nqueries++;
for(let [name,num,den,mass] of [["base",A,WA,MA],["early",B,WB,MB]]){let err=max(...num.map((v,i)=>abs(v/den-N[i]/W))),bound=z.D*mass/(den+mass);mode[name].err+=err;mode[name].viol+=err>bound+1e-10||err>threshold+1e-10;mode[name].cert+=bound;}
}
tile[0]+=activeBase.filter(Boolean).length;tile[1]+=activeEarly.filter(Boolean).length;
}all.push({kind,sigma,R,D:z.D,tot,nqueries,tileTotal:2*nn,tile,mode});
}}
return all;

})();
console.log(JSON.stringify({unscaled,quarter},null,2));
