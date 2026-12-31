#version 450
layout(local_size_x=32) in;
struct Row { vec4 pos,col,la,lb,flags; };
struct Tap { vec4 loc,raw; };
struct Meta { vec4 va,vb,u0a,u0b,u1a,u1b; };
layout(set=0,binding=0,std430) readonly buffer Rows { Row rows[]; };
layout(set=0,binding=1,std430) readonly buffer Taps { Tap taps[]; };
layout(set=0,binding=2,std430) readonly buffer Metas { Meta metas[]; };
layout(set=0,binding=3,std430) writeonly buffer Results { vec4 results[]; };
layout(set=0,binding=4) uniform sampler2DArray map0;
layout(set=0,binding=5) uniform sampler2DArray map1;
layout(set=0,binding=6) uniform sampler2DArray map2;
layout(set=0,binding=7) uniform sampler2DArray baked;
layout(set=0,binding=8) uniform sampler2DArray probe0;
layout(set=0,binding=9) uniform sampler2DArray probe1;
layout(push_constant,std430) uniform PC { uint count; uint size; uint mips; } pc;
struct Data { vec4 va,vb,c;float baked_value; };
Data empty_data(){return Data(vec4(0),vec4(0),vec4(0),0.0);}
void accumulate(inout Data d,Data a,float w){d.va+=w*a.va;d.vb+=w*a.vb;d.c+=w*a.c;d.baked_value+=w*a.baked_value;}
Data fetch_data(ivec3 pos,int lev){return Data(texelFetch(map0,pos,lev),texelFetch(map1,pos,lev),texelFetch(map2,pos,lev),texelFetch(baked,pos,lev).r);}
Data sampled(vec3 p,float lod){return Data(textureLod(map0,p,lod),textureLod(map1,p,lod),textureLod(map2,p,lod),textureLod(baked,p,lod).r);}
float max4(vec4 a){return max(max(a.x,a.y),max(a.z,a.w));}
float data_delta(Data a,Data b){return max(max4(abs(a.va-b.va)),max(max4(abs(a.vb-b.vb)),max4(abs(a.c-b.c))));}
ivec2 wrap(ivec2 p,int sz){return ((p%sz)+sz)%sz;}
float tap_weight(vec2 uv,float lod,ivec2 target,int level) {
 int lo=int(floor(lod)),hi=min(lo+1,int(pc.mips)-1);precise float a=lod-float(lo);float result=0.0;
 for(int l=0;l<2;l++){
  int lev=l==0?lo:hi;if(lev!=level)continue;
  int sz=int(pc.size)>>lev;precise vec2 p=uv*float(sz)-.5;ivec2 ij=ivec2(floor(p));vec2 w=fract(p);
  float lw=l==0?1.0-a:a;
  for(int y=0;y<2;y++)for(int x=0;x<2;x++){
   if(all(equal(wrap(ij+ivec2(x,y),sz),target))){
    precise float term=lw*(x==0?1.0-w.x:w.x)*(y==0?1.0-w.y:w.y);
    result+=term;
   }
  }
 }
 return result;
}
float eval_raw(Data d,Meta m,Row r){
 float p=d.c.x;vec4 ja=p*m.va+d.c.y*m.u0a+d.c.z*m.u1a;vec4 jb=p*m.vb+d.c.y*m.u0b+d.c.z*m.u1b;
 return r.col.z*(r.col.x+r.col.y*p)+dot(r.la,r.col.x*d.va+r.col.y*ja)+dot(r.lb,r.col.x*d.vb+r.col.y*jb);
}
float bound_raw(Data d,Meta m,Row r,float sumw){
 float total=abs(r.col.x)*(dot(abs(r.la),vec4(.000244140625))+dot(abs(r.lb),vec4(.000244140625,.00048828125,.000244140625,.000244140625)));
 float joint=abs(r.col.y)*sqrt(r.col.z*r.col.z+dot(r.la,r.la)+dot(r.lb,r.lb))*max(d.c.w,0.0);
 float mag=abs(r.col.z)*(abs(r.col.x)+abs(r.col.y*d.c.x))+abs(r.col.x)*(dot(abs(r.la),abs(d.va))+dot(abs(r.lb),abs(d.vb)));
 mag+=abs(r.col.y)*(dot(abs(r.la),abs(d.c.x*m.va)+abs(d.c.y*m.u0a)+abs(d.c.z*m.u1a))+dot(abs(r.lb),abs(d.c.x*m.vb)+abs(d.c.y*m.u0b)+abs(d.c.z*m.u1b)));
 // Conservative fixture arithmetic margin for represented inputs/known finite operations.
 return (total+joint)*(1.0+0.000004)+0.000004*mag+abs(sumw-1.0)*abs(r.col.x*r.col.z)+0.000002;
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Row r=rows[i];Meta m=metas[int(r.pos.w)];int number=int(r.col.w);
 vec3 uv=vec3(r.pos.xy,r.pos.w);float lod=r.pos.z;
 vec4 wa=textureLod(probe0,vec3(r.pos.xy,float(i)),lod),wb=textureLod(probe1,vec3(r.pos.xy,float(i)),lod);
 Data manual=empty_data(),measured=empty_data();float ref_m=0.0,ref_h=0.0,sum_m=0.0,sum_h=0.0,max_w=0.0;
 for(int j=0;j<number;j++){
  Tap t=taps[8*i+uint(j)];
  ivec2 xy=ivec2(t.loc.xy);int lev=int(t.loc.z);Data q=fetch_data(ivec3(xy,int(r.pos.w)),lev);
  float wm=tap_weight(r.pos.xy,lod,xy,lev);max_w=max(max_w,abs(wm-t.loc.w));
  float wh=j<4?wa[j]:wb[j-4];
  accumulate(manual,q,wm);accumulate(measured,q,wh);
  sum_m+=wm;sum_h+=wh;ref_m+=wm*t.raw.x;ref_h+=wh*t.raw.x;
 }
 Data hw=sampled(uv,lod);float mval=eval_raw(manual,m,r),hval=eval_raw(hw,m,r),probeval=eval_raw(measured,m,r);
 float bm=bound_raw(manual,m,r,sum_m),bh=bound_raw(measured,m,r,sum_h)+abs(hval-probeval);
 float mismatch=data_delta(hw,measured);
 bool manual_ok=abs(sum_m-1.0)<.00001&&max_w<.000001;
 bool hardware_ok=abs(sum_h-1.0)<.00002&&mismatch<.00002&&all(greaterThanEqual(wa,vec4(0)))&&all(greaterThanEqual(wb,vec4(0)));
 bool metadata_ok=all(equal(r.flags.zw,r.pos.xy));
 Data wrong=manual;vec2 wrong_uv=metadata_ok?r.pos.xy+vec2(1.0/float(pc.size),0.0):r.flags.zw;wrong.c=textureLod(map2,vec3(wrong_uv,r.pos.w),lod);
 float wrongval=eval_raw(wrong,m,r);
 results[5*i]=vec4(sum_m,sum_h,max_w,mismatch);
 results[5*i+1]=vec4(mval,ref_m,bm,(manual_ok&&metadata_ok&&bm<=.001)?1.0:0.0);
 results[5*i+2]=vec4(hval,ref_h,bh,(hardware_ok&&metadata_ok&&bh<=.001)?1.0:0.0);
 results[5*i+3]=vec4(manual.baked_value,hw.baked_value,wrongval,r.flags.x);
 results[5*i+4]=vec4(manual_ok?1.0:0.0,hardware_ok?1.0:0.0,metadata_ok?1.0:0.0,probeval);
}
