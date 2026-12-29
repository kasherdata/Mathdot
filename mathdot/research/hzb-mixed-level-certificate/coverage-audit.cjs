// Run with node. Exhaustive finite source footprint interval audit and boundary-neighbor padding audit.
let checks=0,bad=0;
for(let n=1;n<=1024;n++){
 let prev=Array.from({length:n},(_,i)=>[i,i]),w=n,k=0;
 do{let nw=Math.max(1,w>>1),u=2**(++k),next=[];
 for(let x=0;x<nw;x++){let i0=2*x,i1=Math.min(w-1,i0+1+w%2),true0=prev[i0][0],true1=prev[i1][1],own0=x*u,own1=x===nw-1?n-1:(x+1)*u-1;
 checks++;if(true0>own0||true1<own1||own0>own1)bad++;next.push([true0,true1]);}
 prev=next;w=nw;}while(w!==1);
}
let b=new DataView(new ArrayBuffer(4)),f=Math.fround,fl=(v,n,dir)=>Math.min(n-1,Math.max(0,Math.trunc(f(f(v*n)+dir))));
let checked=0,padBad=0,eg=null;
for(let n=1;n<=1024;n++){let w=n,l=0,samples=[];
 for(let p=0;p<=n;p++){let u=f(p/n);b.setFloat32(0,u);let raw=b.getUint32(0);
 for(let off of [-1,0,1])if(raw+off>=0){b.setUint32(0,raw+off);let r=b.getFloat32(0);if(Number.isFinite(r)&&r>=0&&r<=1)samples.push(r);}}
 do{for(let r of samples){let a0=Math.min(w-1,Math.floor(fl(r,n,-1)/2**l)),a1=Math.min(w-1,Math.floor(fl(r,n,1)/2**l)),z0=fl(r,w,-1),z1=fl(r,w,1);checked++;if(z0>a0||z1<a1){padBad++;if(!eg)eg={n,w,l,r,a0,a1,z0,z1};}}l++;w=Math.max(1,w>>1);}while(w>1);
}
console.log(JSON.stringify({cover:{checks,bad},padding:{checked,bad:padBad,eg}},null,2));