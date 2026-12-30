const F=Math.fround,ceil=(a,b)=>Math.ceil(a/b),cl=(x,a,b)=>Math.max(a,Math.min(b,x));
function layer(x,y){return 2*(y%2)+(x%2);}
function alive(x,y,l,mode){let d=2**l,ox=x%2,oy=y%2;if(l<=2||mode==='fixed')return x%d===ox&&y%d===oy;return x%d===ox&&(oy%d===oy);}
function ownership(baseX,baseY,mode){let ret=[];for(let l=1;l<=4;l++){let dX=Math.max(1,Math.floor(baseX/2**l)),dY=Math.max(1,Math.floor(baseY/2**l)),w=new Uint16Array(dX*dY*4),out=0,lanes=0,invalidReadAddresses=0,readsNonOwner=0;let groupsX=ceil(baseX,8),groupsY=ceil(baseY,8);
for(let gy=0;gy<groupsY;gy++)for(let gx=0;gx<groupsX;gx++)for(let y=0;y<8;y++)for(let x=0;x<8;x++){
if(!alive(x,y,l,mode))continue;if(l===4&&mode==='fixed'&&(gx%2||gy%2))continue;lanes++;
let dx=Math.floor((gx*8+x)/2**l),dy=Math.floor((gy*8+y)/2**l),k=layer(x,y);
if(dx>=dX||dy>=dY)out++;else w[(dy*dX+dx)*4+k]++;
// Address arithmetic only, never load an invalid/stale value.
if(l<=3){let stride=2**(l-1),cx=x-x%2,cy=y-y%2;for(let [ix,iy] of [[0,0],[0,stride],[stride,0],[stride,stride]]){let a=cx+ix,b=cy+iy;if(a>=8||b>=8){invalidReadAddresses++;continue;}if(l>1&&(a%stride||b%stride))readsNonOwner++;}}
}
let missing=0,multiple=0,maxW=0,validStores=0;for(let n of w){if(n===0)missing++;if(n>1)multiple++;maxW=Math.max(maxW,n);validStores+=n;}
ret.push({mip:l,dest:[dX,dY],lanes,outOfDestCandidates:out,validStores,missing,multiple,maxW,invalidReadAddresses,readsNonOwner});}
return ret;}
let cases=[];for(let [x,y] of [[8,8],[16,16],[17,13],[24,24],[960,540],[1920,1080],[959,539],[480,270],[32,3]])for(let mode of ['native','fixed'])cases.push({base:[x,y],mode,levels:ownership(x,y,mode)});
function avg(s){let m=Math.min(...s),w=s.map(x=>cl(F(F(F(x-m)*F(x-m))*-1+1),0,1));let num=0,den=0;for(let i=0;i<4;i++){num=F(num+F(w[i]*s[i]));den=F(den+w[i]);}return F(num/den);}
function down(a,w,h){let nw=Math.max(1,w>>1),nh=Math.max(1,h>>1),r=new Float32Array(nw*nh);let at=(x,y)=>a[Math.min(h-1,y)*w+Math.min(w-1,x)];for(let y=0;y<nh;y++)for(let x=0;x<nw;x++)r[y*nw+x]=avg([at(2*x,2*y),at(2*x,2*y+1),at(2*x+1,2*y),at(2*x+1,2*y+1)]);return [r,nw,nh];}
function localFixed(a,w,h){let mip3=new Float32Array(w/8*h/8),mip4=new Float32Array(w/16*h/16);for(let gy=0;gy<h/8;gy++)for(let gx=0;gx<w/8;gx++){
let shared=Array.from({length:8},(_,x)=>Array.from({length:8},(_,y)=>a[(gy*8+y)*w+gx*8+x]));
for(let l=1;l<=3;l++){let stride=2**(l-1),d=stride*2;for(let x=0;x<8;x+=d)for(let y=0;y<8;y+=d)shared[x][y]=avg([shared[x][y],shared[x][y+stride],shared[x+stride][y],shared[x+stride][y+stride]]);}
mip3[gy*(w/8)+gx]=shared[0][0];
if(gx%2===0&&gy%2===0)mip4[(gy/2)*(w/16)+gx/2]=shared[0][0];
}return [mip3,mip4];}
let numeric=[];
for(let regime of ['flat','ramp','edge','checker','thin_near','curved']){let w=128,h=128,a=new Float32Array(w*h);for(let y=0;y<h;y++)for(let x=0;x<w;x++){let z=regime==='flat'?4:regime==='ramp'?2+.02*x+.01*y:regime==='edge'?x<63?3:12:regime==='checker'?((x+y)%2?3:12):regime==='thin_near'?(x%31===0?2:8):2+.001*((x-64)**2+(y-64)**2);a[y*w+x]=F(z);}
let [r1,w1,h1]=down(a,w,h),[r2,w2,h2]=down(r1,w1,h1),[r3,w3,h3]=down(r2,w2,h2),[r4,w4,h4]=down(r3,w3,h3),[m3,m4]=localFixed(a,w,h);let errors=0,approxErr=0,approxMax=0,expectedTopLeft=0;for(let i=0;i<m3.length;i++)if(m3[i]!==r3[i])errors++;
for(let i=0;i<m4.length;i++){let x=i%w4,y=Math.floor(i/w4);if(m4[i]!==r3[(2*y)*w3+2*x])expectedTopLeft++;let d=Math.abs(m4[i]-r4[i]);approxErr+=d;approxMax=Math.max(approxMax,d);}
numeric.push({regime,mip3Comparisons:r3.length,errors,mip4Comparisons:r4.length,expectedTopLeft,approxMean:approxErr/m4.length,approxMax});}
let modes={};let qualityRows=[];
for(let ao=0;ao<5;ao++)for(let il=0;il<5;il++)for(let ha of [false,true])for(let hi of [false,true]){
 let m=0,use=ao>2||il>2;
 if(ao===0&&il===0)m=4;else if(use)m=2;
 if(ha&&hi)m++;else if(ha!==hi){if(use)m=6;else{m=2;use=true;}}
 modes[m]=(modes[m]||0)+1;qualityRows.push({ao,il,ha,hi,mode:m,useMips:use});
}
console.log(JSON.stringify({cases,numeric,modes,qualityRows}));
