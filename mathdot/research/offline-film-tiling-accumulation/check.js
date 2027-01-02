// Original synthetic scalar HDR film integration/tiling control, no renderer.
const W=96,H=64,TILE=24,R=5;
const tone=x=>x/(1+x);
function signal(x,y,t){
 // moving high radiance thin wire plus circular emissive highlight and dark stationary edge
 let v=.03+.13*(x>46.5);
 let wire=24.2+22*t+.22*y;
 if(Math.abs(x-wire)<.62&&y>11&&y<53)v+=4;
 let d=(x-(52+24*t))**2+(y-28.5)**2;
 if(d<25)v+=10;
 return v;
}
function image(S,T,nonlinear=false){
 let out=new Float64Array(W*H);
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  let sum=0;
  for(let t=0;t<T;t++)for(let i=0;i<S;i++)for(let j=0;j<S;j++){
   let v=signal(x+(i+.5)/S,y+(j+.5)/S,(t+.5)/T);
   sum+=nonlinear?tone(v):v;
  }
  out[y*W+x]=sum/(S*S*T);
 }
 return out;
}
const K=Array.from({length:2*R+1},(_,i)=>Math.exp(-.5*((i-R)/2)**2));let norm=K.reduce((a,b)=>a+b,0);for(let i=0;i<K.length;i++)K[i]/=norm;
function blur(input,tile,halo){
 let out=new Float64Array(W*H), min=(x,a,b)=>Math.max(a,Math.min(b,x));
 for(let y=0;y<H;y++)for(let x=0;x<W;x++){
  let x0=tile?Math.max(0,Math.floor(x/TILE)*TILE-halo):0,x1=tile?Math.min(W-1,(Math.floor(x/TILE)+1)*TILE-1+halo):W-1;
  let y0=tile?Math.max(0,Math.floor(y/TILE)*TILE-halo):0,y1=tile?Math.min(H-1,(Math.floor(y/TILE)+1)*TILE-1+halo):H-1;
  let sum=0;
  for(let a=-R;a<=R;a++)for(let b=-R;b<=R;b++)sum+=K[a+R]*K[b+R]*input[min(y+a,y0,y1)*W+min(x+b,x0,x1)];
  out[y*W+x]=sum;
 }return out;
}
function stats(a,b){let sum=0,max=0,n=0;for(let i=0;i<a.length;i++){let e=Math.abs(a[i]-b[i]);sum+=e*e;max=Math.max(e,max);if(e>1e-12)n++}return{rms:Math.sqrt(sum/a.length),max,pixels_different:n}}
const linear=image(4,16), reference=image(8,64), single=image(1,1), strong=image(4,1);
const output=a=>a.map(tone);
const full=output(blur(linear,false,0)), noHalo=output(blur(linear,true,0)), halo2=output(blur(linear,true,2)), halo5=output(blur(linear,true,5));
const E={size:[W,H],reference_samples_per_pixel:8*8*64,ordinary_single:stats(output(single),output(reference)),ordinary_static_16x:stats(output(strong),output(reference)),ordinary_spatiotemporal_256:stats(output(linear),output(reference)),nonlinear_per_sample_vs_linear_average:stats(image(4,16,true),output(linear)),tile_0_halo:stats(noHalo,full),tile_2_halo:stats(halo2,full),tile_5_halo:stats(halo5,full)};
const WW=7680,HH=4320,C=2048,P=64;
let allocated=0,core=0,largest=0,count=0;
for(let y=0;y<HH;y+=C)for(let x=0;x<WW;x+=C){
 const cw=Math.min(C,WW-x),ch=Math.min(C,HH-y),tw=Math.min(WW,x+cw+P)-Math.max(0,x-P),th=Math.min(HH,y+ch+P)-Math.max(0,y-P);
 allocated+=tw*th;core+=cw*ch;largest=Math.max(largest,tw*th);count++;
}
E.memory_payload_only={tiles:count,full_rgba16f_MiB:WW*HH*8/2**20,full_rgba32f_MiB:WW*HH*16/2**20,largest_tile_rgba16f_MiB:largest*8/2**20,largest_tile_rgba32f_MiB:largest*16/2**20,tile_pixels_overhead_percent:(allocated/core-1)*100,full_32bit_cpu_accum_MiB:WW*HH*16/2**20};
E.scope='Finite box spatial/time quadrature and compact 5px convolution. No actual camera projection, depth, lens refraction, tone mapping mode, HDR capture, dynamic physics, fog/shadows/screen history, renderer, real GPU or measured film.';
console.log(JSON.stringify(E,null,2));
