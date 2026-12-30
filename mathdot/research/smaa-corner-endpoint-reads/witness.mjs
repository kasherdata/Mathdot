const F=Math.fround,cl=x=>Math.max(0,Math.min(1,x));
function submul(x,r,e,mode){return mode===0?F(x-F(r*e)):F(x-r*e);}
function pair(a,b,edges,w,mode,skip){let r0=F(.75*(b>=a?1:0)),r1=F(.75*(a>=b?1:0)),den=F((b>=a?1:0)+(a>=b?1:0));r0=F(r0/den);r1=F(r1/den);
 let x=1,y=1;
 if(!skip||r0!==0){x=submul(x,r0,edges[0],mode);y=submul(y,r0,edges[2],mode);}
 if(!skip||r1!==0){x=submul(x,r1,edges[1],mode);y=submul(y,r1,edges[3],mode);}
 return [F(w[0]*cl(x)),F(w[1]*cl(y))];
}
let results=[];for(let mode=0;mode<2;mode++){
 let s={mode,cases:0,mismatch:0,components:0,edgeEndpoints:0,edgeTie:0};let v=[0,F(1/255),.25,.75,1];
 for(let a=0;a<=64;a++)for(let b=0;b<=64;b++)for(let e0 of v)for(let e1 of v)for(let e2 of v)for(let e3 of v){
 let e=[e0,e1,e2,e3],w=[F(.43),F(.21)],x=pair(a,b,e,w,mode,false),y=pair(a,b,e,w,mode,true);
 s.cases++;if(a===b)s.edgeTie++;else s.edgeEndpoints++;for(let i=0;i<2;i++){s.components++;if(!Object.is(x[i],y[i]))s.mismatch++;}
 }
 results.push(s);
}
let state=0x34522;const rnd=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state>>>8)/16777216;};
let random={cases:0,components:0,mismatch:0,mode0:0,mode1:0};
for(let mode=0;mode<2;mode++)for(let i=0;i<100000;i++){
 let a=i%17===0?0:Math.floor(rnd()*65),b=i%11===0?a:Math.floor(rnd()*65),e=Array.from({length:4},()=>F(rnd())),w=[F(rnd()),F(rnd())];
 if(i%19===0)w[0]=-0;
 if(i%23===0)w[1]=0;
 let x=pair(a,b,e,w,mode,false),y=pair(a,b,e,w,mode,true);random.cases++;for(let j=0;j<2;j++){random.components++;if(!Object.is(x[j],y[j])){random.mismatch++;random["mode"+mode]++;}}
}
let spatial=[];
for(let regime of ['tiny_lines','medium_lines','long_lines','very_long_cap','mixed','checker_tie','single_edge']){let w=512,h=64,mask=Array.from({length:h},()=>Array(w).fill(null));for(let y=0;y<h;y++){let pos=0;while(pos<w){let n=regime==='tiny_lines'?3:regime==='medium_lines'?23:regime==='long_lines'?83:regime==='very_long_cap'?512:regime==='mixed'?3+Math.floor(rnd()*96):regime==='checker_tie'?1:1;
 if(regime==='single_edge'&&y!==0)break;
 for(let x=0;x<n&&pos+x<w;x++){let a=Math.min(64,x),b=Math.min(64,n-1-x);mask[y][pos+x]=[a,b];}
 pos+=n+(regime==='very_long_cap'?0:5);
 }}
 let active=0,unequal=0,tie=0,waves=0,waveBase=0,waveCand=0;
 // 8x4 spatial subgroup proxy, only active helper lanes counted, not exact hardware lane packing.
 for(let sy=0;sy<h;sy+=4)for(let sx=0;sx<w;sx+=8){let any=false,L=false,R=false;for(let y=sy;y<sy+4;y++)for(let x=sx;x<sx+8;x++){let m=mask[y][x];if(!m)continue;any=true;active++;if(m[0]!==m[1])unequal++;else tie++;L=L||m[0]<=m[1];R=R||m[1]<=m[0];}
 if(any){waves++;waveBase+=4;waveCand+=2*Number(L)+2*Number(R);}
 }
 spatial.push({regime,active,unequal,tie,logicalReduction:unequal/(2*active),waves,waveBase,waveCand,waveReduction:1-waveCand/waveBase});
}
console.log(JSON.stringify({results,random,spatial}));
