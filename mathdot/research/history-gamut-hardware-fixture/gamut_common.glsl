// Independent shader model of native variance and Ikkala et al. 2024 DOP axes.
// Numeric published axes, CC0 1.0: https://webpages.tuni.fi/vga/publications/k_DOP_clipping__supplementary_material.pdf
#ifndef MODE
#define MODE 0
#endif
const vec3 AX32[16]=vec3[16](vec3(1,0,0),vec3(0,1,0),vec3(0,0,1),vec3(.820081,.456727,-.344773),vec3(.540295,.829202,.143195),vec3(.255800,.841084,-.476597),vec3(-.406935,-.389062,.826459),vec3(-.826708,-.382923,-.412219),vec3(.260942,-.577482,.773578),vec3(.254398,.637821,.726957),vec3(.310900,-.728083,-.610930),vec3(.798513,-.556827,-.228738),vec3(.673383,-.163602,-.720964),vec3(-.813922,.369658,-.448201),vec3(.477650,-.853722,.207384),vec3(-.554854,-.041550,-.830910));
const vec3 AX22[11]=vec3[11](vec3(1,0,0),vec3(0,1,0),vec3(0,0,1),vec3(0,.664104,-.747640),vec3(-.656496,-.656139,.372149),vec3(-.664251,0,-.747509),vec3(-.664672,0,.747135),vec3(0,.664287,.747478),vec3(.657415,-.657637,-.367857),vec3(-.656571,-.657954,-.368796),vec3(.656800,-.655635,.372501));
const vec3 YCC[3]=vec3[3](vec3(.25,.5,.25),vec3(.5,0,-.5),vec3(-.25,.5,-.25));
bool finite3(vec3 v){return !any(isnan(v))&&!any(isinf(v));}
vec3 tm(vec3 c){return c/(1.0+c);}
vec3 inv_tm(vec3 c){return c/max(vec3(1e-8),1.0-c);}
float luminance(vec3 c){return max(dot(c,vec3(.299,.587,.114)),.0001);}
vec3 clip_native(vec3 C[9],vec3 H,float gamma){
 vec3 s=vec3(0),ss=vec3(0);
 for(int i=0;i<9;i++){s+=C[i];ss+=C[i]*C[i];}
 vec3 m=s/9.0;vec3 d=sqrt(abs(ss/9.0-m*m))*gamma;
 // Equivalent ray from mean through H; sequential clipping, as actual native shader.
 vec3 r=H-m;
 for(int i=0;i<3;i++)if(r[i]>d[i]+1e-8)r*=d[i]/r[i];
 for(int i=0;i<3;i++)if(r[i]<-d[i]-1e-8)r*=(-d[i])/r[i];
 return max(m+r,vec3(1e-8));
}
vec3 clip_history(vec3 C[9],vec3 H,float gamma){
#if MODE == 0
 return clip_native(C,H,gamma);
#else
 vec3 mean=vec3(0);
 for(int j=0;j<9;j++)mean+=C[j];
 mean/=9.0;
 #if MODE == 3 || MODE == 5 || MODE == 6 || MODE == 7 || MODE == 8 || MODE == 13
 vec3 anchor=C[4];
 #else
 vec3 anchor=mean;
 #endif
 vec3 ray=H-anchor;float frac=1.0;
 #if MODE == 1 || MODE == 7 || MODE == 10
 const int COUNT=3;
 #elif MODE == 2 || MODE == 3 || MODE == 11
 const int COUNT=11;
 #else
 const int COUNT=16;
 #endif
 for(int i=0;i<COUNT;i++){
 #if MODE == 1
  vec3 ax=YCC[i];
 #elif MODE == 7 || MODE == 10
  vec3 ax=AX32[i];
 #elif MODE == 2 || MODE == 3 || MODE == 11
  vec3 ax=AX22[i];
 #else
  vec3 ax=AX32[i];
 #endif
 #if MODE >= 10
  float origin=dot(anchor-mean,ax);
 #else
  float origin=dot(anchor,ax);
 #endif
  float den=dot(ray,ax);float lo,hi;
 #if MODE == 6 || MODE == 9
  lo=1e30;hi=-1e30;
  for(int j=0;j<9;j++){float v=dot(C[j],ax);lo=min(lo,v);hi=max(hi,v);}
  lo-=1e-5;hi+=1e-5;
 #else
  float s=0.0,ss=0.0;
  for(int j=0;j<9;j++){
  #if MODE >= 10
   float v=dot(C[j]-mean,ax);
  #else
   float v=dot(C[j],ax);
  #endif
   s+=v;ss+=v*v;
  }
  float m=s/9.0;
 #if MODE >= 10
  // Centered mean already computed in RGB; sum squared centered projections, no cancellation.
  float sig=sqrt(ss/9.0)*gamma;
 #elif MODE == 8
  // Exact author variance expression, diagnostic only. Preserve NaN as a reported failure.
  float var=ss/9.0-m*m;
  if(var<0.0)return vec3(uintBitsToFloat(0x7fc00000u));
  float sig=sqrt(var)*gamma;
 #else
  float sig=sqrt(max(0.0,ss/9.0-m*m))*gamma;
 #endif
  lo=min(m-sig,origin);hi=max(m+sig,origin);
 #endif
  if(abs(den)>1e-12)frac=min(frac,(den>=0.0?hi-origin:lo-origin)/den);
 }
 return max(anchor+clamp(frac,0.0,1.0)*ray,vec3(1e-8));
#endif
}
vec3 resolve_hdr(vec3 H,vec3 current,float blend,out float actual_blend){
 vec3 h=tm(H),c=tm(current);
 float lh=luminance(h),lc=luminance(c);
 float diff=1.0-abs(lc-lh)/max(lc,max(lh,1.001));
 actual_blend=blend*diff*diff;
 return inv_tm(mix(h,c,actual_blend));
}
