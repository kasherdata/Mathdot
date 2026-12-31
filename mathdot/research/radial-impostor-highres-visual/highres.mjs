// Original CPU research visual; no third-party assets or code.
import {dot,add,mul,norm,unit,cross,clamp,faces,frame,basis,axes,shapes,signal,truth,normals,bake} from "../spherical-hermite-radial-impostor/check.mjs";
const res=128, scans=112, R=1.55;
const glyph={
 A:"01110/10001/10001/11111/10001/10001/10001", B:"11110/10001/10001/11110/10001/10001/11110", C:"01111/10000/10000/10000/10000/10000/01111",D:"11110/10001/10001/10001/10001/10001/11110",E:"11111/10000/10000/11110/10000/10000/11111",F:"11111/10000/10000/11110/10000/10000/10000",G:"01111/10000/10000/10111/10001/10001/01111",H:"10001/10001/10001/11111/10001/10001/10001",I:"11111/00100/00100/00100/00100/00100/11111",J:"00111/00010/00010/00010/10010/10010/01100",K:"10001/10010/10100/11000/10100/10010/10001",L:"10000/10000/10000/10000/10000/10000/11111",M:"10001/11011/10101/10101/10001/10001/10001",N:"10001/11001/10101/10011/10001/10001/10001",O:"01110/10001/10001/10001/10001/10001/01110",P:"11110/10001/10001/11110/10000/10000/10000",Q:"01110/10001/10001/10001/10101/10010/01101",R:"11110/10001/10001/11110/10100/10010/10001",S:"01111/10000/10000/01110/00001/00001/11110",T:"11111/00100/00100/00100/00100/00100/00100",U:"10001/10001/10001/10001/10001/10001/01110",V:"10001/10001/10001/10001/10001/01010/00100",W:"10001/10001/10001/10101/10101/11011/10001",X:"10001/10001/01010/00100/01010/10001/10001",Y:"10001/10001/01010/00100/00100/00100/00100",Z:"11111/00001/00010/00100/01000/10000/11111",
 0:"01110/10001/10011/10101/11001/10001/01110",1:"00100/01100/00100/00100/00100/00100/01110",2:"01110/10001/00001/00010/00100/01000/11111",3:"11110/00001/00001/01110/00001/00001/11110",4:"00010/00110/01010/10010/11111/00010/00010",5:"11111/10000/10000/11110/00001/00001/11110",6:"01110/10000/10000/11110/10001/10001/01110",7:"11111/00001/00010/00100/01000/01000/01000",8:"01110/10001/10001/01110/10001/10001/01110",9:"01110/10001/10001/01111/00001/00001/01110","-":"00000/00000/00000/11111/00000/00000/00000"," ":"00000/00000/00000/00000/00000/00000/00000"};
function renderHit(sh,M,p,k){
 const q=dot(p,p);if(q>=R*R)return null;const zmax=Math.sqrt(R*R-q);
 function query(z,final){
   let x=p[0]+z*k[0],y=p[1]+z*k[1],w=p[2]+z*k[2],l=Math.sqrt(x*x+y*y+w*w);if(l<1e-10)return -1;
   if(!M&&!final){let r=1;for(let i=0;i<sh.waves.length;i++){let [a,b,c]=sh.waves[i],v=axes[i];r+=a*Math.sin(b*(x*v[0]+y*v[1]+w*v[2])/l+c)}if(sh.cap)r-=.16*Math.exp(100*((x*axes[0][0]+y*axes[0][1]+w*axes[0][2])/l-1));return l-r;}
   let [f,u,v]=basis([x,y,w]),a=M?M.evalF(f,u,v):truth(sh,f,u,v);return final?{z,n:normals(f,u,v,...a).n}:l-a[0];
 }
 let last=zmax,prev=query(last,false);
 for(let i=1;i<=scans;i++){let z=zmax*(1-2*i/scans),v=query(z,false);if(prev>0&&v<=0){let lo=z,hi=last;for(let b=0;b<20;b++){let m=(lo+hi)/2;if(query(m,false)<=0)lo=m;else hi=m;}return query(lo,true)}last=z;prev=v;}
 return null;
}
function png(w,h,rgb){
 const out=[137,80,78,71,13,10,26,10],u=n=>[(n>>>24)&255,(n>>>16)&255,(n>>>8)&255,n&255],append=a=>{for(let i=0;i<a.length;i++)out.push(a[i])};
 function crc(a){let c=0xffffffff;for(const v of a){c^=v;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0)}return (c^0xffffffff)>>>0}
 function chunk(name,data){let n=[...name].map(x=>x.charCodeAt(0));append(u(data.length));append(n);append(data);append(u(crc(n.concat(data))))}
 chunk("IHDR",[...u(w),...u(h),8,2,0,0,0]);let z=[120,1],raw=[];for(let j=0;j<h;j++){raw.push(0);for(let i=0;i<w*3;i++)raw.push(rgb[j*w*3+i]);}
 let a=1,b=0;for(const v of raw){a=(a+v)%65521;b=(b+a)%65521}
 for(let i=0;i<raw.length;i+=65535){let n=Math.min(65535,raw.length-i),q=65535-n;z.push(i+n===raw.length?1:0,n&255,n>>8,q&255,q>>8);for(let j=i;j<i+n;j++)z.push(raw[j]);}
 z.push(...u((b<<16)|a));chunk("IDAT",z);chunk("IEND",[]);const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let B="";
 for(let i=0;i<out.length;i+=3){let x=(out[i]<<16)|((out[i+1]||0)<<8)|(out[i+2]||0);B+=abc[(x>>>18)&63]+abc[(x>>>12)&63]+(i+1<out.length?abc[(x>>>6)&63]:"=")+(i+2<out.length?abc[x&63]:"=")}return B;
}
function makeHigh(shapeName,view=0){
 const sh=shapes.find(t=>t.name===shapeName);if(!sh)throw Error("shape");let w=4*res+5*6,h=2*res+60,rgb=new Array(w*h*3);for(let j=0;j<rgb.length;j+=3){rgb[j]=20;rgb[j+1]=24;rgb[j+2]=32}
 const pixel=(x,y,c)=>{if(x>=0&&x<w&&y>=0&&y<h){let i=3*(x+y*w);rgb[i]=c[0];rgb[i+1]=c[1];rgb[i+2]=c[2]}};
 const label=(x,y,s,scale=1)=>{for(const ch of s.toUpperCase()){let g=(glyph[ch]||glyph[" "]).split("/");for(let j=0;j<7;j++)for(let i=0;i<5;i++)if(g[j][i]==="1")for(let b=0;b<scale;b++)for(let a=0;a<scale;a++)pixel(x+i*scale+a,y+j*scale+b,[230,238,250]);x+=6*scale}};
 const methods=[null,bake(sh,32,"bilinear",16,1),bake(sh,16,"hermite",16,1),bake(sh,32,"bspline",16,1)],names=["REFERENCE","BILINEAR 32","HERMITE 16","B-SPLINE 32"];
 let a=.23+view*.066,k=shapeName==="narrowCrater"?unit(add(axes[0],mul(axes[1],.22+view*.06))):unit([Math.sin(a),.15,Math.cos(a)]),right=unit(cross([0,1,0],k)),up=cross(k,right),light=unit(add(k,add(mul(right,-.55),mul(up,.8)))),halfway=unit(add(light,k)),extent=shapeName==="narrowCrater"?1.22:2.65;
 label(6,6,shapeName+" VIEW "+(view+1)+" 128 X 128");label(6,17,"TOP SHADED  BOTTOM CAMERA-SPACE NORMALS  CENTERED R16");
 let counts=[],hitsRef=[];
 for(let j=0;j<4;j++){const X=6+j*(res+6);label(X,30,names[j]);let n=0,mismatch=0;
 for(let y=0;y<res;y++)for(let x=0;x<res;x++){let p=add(mul(right,extent*((x+.5)/res-.5)),mul(up,extent*(.5-(y+.5)/res)))),I=renderHit(sh,methods[j],p,k),idx=x+y*res;if(j===0)hitsRef[idx]=!!I;else if(hitsRef[idx]!==!!I)mismatch++;
 let C=[18,22,29],N=C;if(I){n++;let nl=Math.max(0,dot(I.n,light)),nh=Math.max(0,dot(I.n,halfway)),S=.09+.62*nl+.53*nh**50;C=[1,.79,.58].map(ch=>Math.round(255*Math.sqrt(clamp(ch*S,0,1))));N=[dot(I.n,right),dot(I.n,up),dot(I.n,k)].map(n=>Math.round(clamp(.5+.5*n,0,1)*255))}
 pixel(X+x,41+y,C);pixel(X+x,41+res+6+y,N);}
 counts.push({method:names[j],hits:n,silhouetteMismatch:mismatch});}
 return {shape:shapeName,view,res,w,h,extent,scans,counts,bytes:methods.map(M=>M?.bytes||0),png:png(w,h,rgb)}
}
if(typeof process!=="undefined"&&process.stdout)console.log(JSON.stringify(makeHigh(process.argv[2]||"rough",+(process.argv[3]||0))));
