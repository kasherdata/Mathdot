// Original procedural scene VRS rate-map model. node study.mjs
const W=192,H=128,F=18, rates=[[1,1],[1,2],[2,1],[2,2],[2,4],[4,2],[4,4]];
const cl=(v,a,b)=>Math.max(a,Math.min(b,v)), lum=(a,i)=>.2126*Math.max(0,a[i])+.7152*Math.max(0,a[i+1])+.0722*Math.max(0,a[i+2]);
function model(scene,frame){let city=scene==='city',flash=scene==='unregistered',safe=[
{r:[0,0,72,H],base:[.32,.27,.22],amp:[.025,.018,.012],fx:city?.26:.04,fy:.025},
{r:[72,0,136,H],base:[.45,.38,.31],amp:[.045,.05,.055],fx:.025,fy:city?.35:.04},
{r:[136,0,W,H],base:[.32,.32,.33],amp:[.10,-.02973,0],fx:city?.39:.16,fy:.05}];
let objs=[{r:[29+3*frame,32,61+3*frame,82],type:1},{r:[110-2*frame,20,135-2*frame,105],type:2},{r:[145,18+frame,172,45+frame],type:3}];
let rgb=new Float64Array(W*H*3),id=new Int32Array(W*H);
for(let y=0;y<H;y++)for(let x=0;x<W;x++){let p=y*W+x,k=x<72?0:x<136?1:2,b=safe[k],s=Math.sin(b.fx*x+b.fy*y);id[p]=k;for(let z=0;z<3;z++)rgb[3*p+z]=b.base[z]+b.amp[z]*s;
 for(let o of objs){let [l,t,r,u]=o.r;if(x<l||x>=r||y<t||y>=u)continue;let X=(x-(l+r)/2)/(r-l)*2,Y=(y-(t+u)/2)/(u-t)*2;if(o.type===1&&X*X+Y*Y>1)continue;id[p]=o.type+2;let v=o.type===1?.52+.10*Math.cos(18*X)*Math.cos(12*Y)+.16*Math.exp(-80*(X-.33)**2-20*(Y+.2)**2):o.type===2?.33+.19*Math.sin(3.1*x+1.6*y):.44+.24*Math.sin(.9*x-.82*y);rgb[3*p]=v;rgb[3*p+1]=v*(o.type===1?.68:.78);rgb[3*p+2]=v*(o.type===1?.49:.92);}
 if(flash&&frame>=6&&frame<=11&&x<60&&y>80){let v=.3*Math.sin(2*x+2.2*y+frame);rgb[3*p]+=v;rgb[3*p+1]+=v;rgb[3*p+2]+=v;}
}return{rgb,id,safe,objs};}
function rectHit(a,b){return a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1];}
function native(fr,prev,prior,T,th,frame,BX,BY){let contrast=new Float64Array(BX*BY*2),map=[];if(!prev){contrast.fill(-1);return {contrast,map:Array(BX*BY).fill([1,1])};}
 function choose(c,tx,ty,fr){if((tx*3+ty*5+fr)%8===0)return[1,1];let h=[0,0];for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){let n=2*(cl(ty+j,0,BY-1)*BX+cl(tx+i,0,BX-1));if(c[n]<0)return[1,1];h[0]=Math.max(h[0],c[n]);h[1]=Math.max(h[1],c[n+1]);}let r=h.map(x=>Number(x*.5<=th)+Number(x*1.12<=th));return[1<<Math.min(r[0],r[1]+1),1<<Math.min(r[1],r[0]+1)];}
 let get=(x,y)=>lum(prev,3*(cl(y,0,H-1)*W+cl(x,0,W-1)));
 for(let ty=0;ty<BY;ty++)for(let tx=0;tx<BX;tx++){let n=2*(ty*BX+tx),sum=[0,0],mean=0,k=0;for(let y=0;y<T;y++)for(let x=y&1;x<T;x+=2){let X=tx*T+x,Y=ty*T+y,v=get(X,Y);sum[0]+=(get(X+1,Y)-v)**2;sum[1]+=(get(X,Y+1)-v)**2;mean+=v;k++;}let rate=choose(prior,tx,ty,frame-1);for(let a=0;a<2;a++){let val=Math.sqrt(sum[a]/k)/(mean/k+.02);contrast[n+a]=Math.min(1000,rate[a]>1?Math.max(prior[n+a],val/Math.sqrt(rate[a])):val);}}
 for(let ty=0;ty<BY;ty++)for(let tx=0;tx<BX;tx++)map.push(choose(contrast,tx,ty,frame));return{contrast,map};}
function authored(scene,fr,T,eps,kind,BX,BY,max=4){let maps=[];for(let ty=0;ty<BY;ty++)for(let tx=0;tx<BX;tx++){let r=[tx*T,ty*T,(tx+1)*T,(ty+1)*T],b=fr.safe.find(o=>r[0]>=o.r[0]+(o.r[0]>0?3:0)&&r[1]>=o.r[1]+(o.r[1]>0?3:0)&&r[2]<=o.r[2]-(o.r[2]<W?3:0)&&r[3]<=o.r[3]-(o.r[3]<H?3:0));
 let protectedTile=!b||fr.objs.some(o=>rectHit(r,(kind==='fixed'||kind==='staticGuard')?[o.type===1?22:o.type===2?69:138,(o.type===3?18:o.r[1])-7,(o.type===1?112:o.type===2?135:172)+7,(o.type===3?62:o.r[3])+7]:[o.r[0]-7,o.r[1]-7,o.r[2]+7,o.r[3]+7]));
 if(scene==='registered'&&rectHit(r,[0,77,63,H]))protectedTile=true; // authored unknown flash/light, never certify
 if(protectedTile){maps.push([1,1]);continue;}
 if(kind==='fixed'){maps.push([max,max]);continue;}
 let a=Math.max(...b.amp.map(Math.abs));let opts=rates.filter(z=>z[0]<=max&&z[1]<=max && a*(Math.abs(b.fx)*(z[0]-1)+Math.abs(b.fy)*(z[1]-1))<=eps);
 opts.sort((u,v)=>v[0]*v[1]-u[0]*u[1]||a*(b.fx*(u[0]-1)+b.fy*(u[1]-1))-a*(b.fx*(v[0]-1)+b.fy*(v[1]-1)));maps.push(opts[0]);}return maps;}
function render(fr,map,T,BX,BY,rep){let out=new Float64Array(fr.rgb.length),inv=0,err=0,maxErr=0,viol=0,faceErr=0,faceCount=0;for(let ty=0;ty<BY;ty++)for(let tx=0;tx<BX;tx++){let [rx,ry]=map[ty*BX+tx];for(let y=ty*T;y<(ty+1)*T;y+=ry)for(let x=tx*T;x<(tx+1)*T;x+=rx){let groups=new Map;for(let j=0;j<ry;j++)for(let i=0;i<rx;i++){let p=(y+j)*W+x+i,id=fr.id[p];if(!groups.has(id))groups.set(id,[]);groups.get(id).push(p);}for(let pp of groups.values()){inv++;let s=pp[rep===0?0:rep===1?Math.floor(pp.length/2):pp.length-1];for(let p of pp){let e=0;for(let k=0;k<3;k++){let v=fr.rgb[3*s+k];out[3*p+k]=v;let d=v-fr.rgb[3*p+k];e+=d*d/3;maxErr=Math.max(maxErr,Math.abs(d));if(Math.abs(d)>.025+1e-12)viol++;}err+=e;if(fr.id[p]===3){faceErr+=e;faceCount++;}}}}}return{out,inv,err,maxErr,viol,faceErr,faceCount};}
function trial(scene,T,kind,param,max=4,rep=0){let BX=W/T,BY=H/T,prior=new Float64Array(BX*BY*2).fill(-1),prev=null,rprev=null,sum={inv:0,err:0,maxErr:0,viol:0,faceErr:0,faceCount:0,temp:0,mapSwitch:0},last=null;for(let f=0;f<F;f++){let fr=model(scene==='registered'?'unregistered':scene,f), map;if(kind==='native'){let n=native(fr,prev,prior,T,param,f,BX,BY);prior=n.contrast;map=n.map;if(max===2)map=map.map(v=>v.map(z=>Math.min(2,z)));}else map=authored(scene,fr,T,param,kind,BX,BY,max);
 let r=render(fr,map,T,BX,BY,rep);for(let k of ['inv','err','viol','faceErr','faceCount'])sum[k]+=r[k];sum.maxErr=Math.max(sum.maxErr,r.maxErr);if(prev){for(let i=0;i<prev.length;i++)sum.temp+=((r.out[i]-fr.rgb[i])-(prev[i]-rprev[i]))**2/3;for(let t=0;t<map.length;t++)sum.mapSwitch+=Number(map[t][0]!==last[t][0]||map[t][1]!==last[t][1]);}prev=r.out;rprev=fr.rgb;last=map;}
 return {scene,T,kind,param,max,rep,work:sum.inv/(W*H*F),rms:Math.sqrt(sum.err/(W*H*F)),faceRms:Math.sqrt(sum.faceErr/sum.faceCount),maxErr:sum.maxErr,viol:sum.viol,temporal:Math.sqrt(sum.temp/(W*H*(F-1))),mapSwitch:sum.mapSwitch,tiles:BX*BY};}
let result=[];for(let scene of ['palace','city','registered','unregistered'])for(let T of [8,16]){for(let th of [.02,.04,.08,.12,.16,.2])result.push(trial(scene,T,'native',th));for(let max of [2,4])for(let rep of [0,1,2])result.push(trial(scene,T,'guard',.025,max,rep));result.push(trial(scene,T,'fixed',.025));result.push(trial(scene,T,'staticGuard',.025));}console.log(JSON.stringify(result,null,2));
