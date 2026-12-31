#define main old_main
#include "../polygon.cpp"
#undef main
#include "rows.h"
int main(){
 int failures=0,counts[3]={},oldbad=0,polybad=0,nearpoly=0,diagnosticuv=0,diagnosticclip=0;
 double maxnear=0,maxexact=0,maxordinary=0,maxff=0,maxuv=0,broad_uv=0,broad_clip=0;
 auto check=[&](bool ok,int i,const char*label){if(!ok){printf("fail %d %s\n",i,label);failures++;}};
 int i=-1;
 for(auto r:rows){i++;
  if(!r.poly){
   auto a=r.p[0],b=r.p[1];bool ok,ok2;F u=unit(a),v=unit(b);F c=hybrid(a,b,u,v,ok),e=raw_stable(a,b,u,v,ok2,true,true),o=hill(u,v);
   // shader eligibility is checked before preserving old ordinary path
   float am=std::max({fabsf(a.x),fabsf(a.y),fabsf(a.z)}),bm=std::max({fabsf(b.x),fabsf(b.y),fabsf(b.z)});
   if(am<1e-8||bm<1e-8||std::max(am,bm)>1048576)ok=ok2=false;
   int s=ok?(dot(u,v)>=-.99f?2:1):0;counts[s]++;check(s==r.status,i,"status");
   oldbad+=!finite(o);
   if(!r.status){check(!ok2,i,"exact refusal");continue;}
   double ee=len(wide(e)-r.expected),ce=len(wide(c)-r.expected);maxexact=std::max(maxexact,ee);check(ok2&&ee<2e-5,i,"exact");
   if(r.status==1){maxnear=std::max(maxnear,ce);check(ce<2e-5,i,"near");}
   else{maxordinary=std::max(maxordinary,ce);check(ce<6e-5&&o.x==c.x&&o.y==c.y&&o.z==c.z,i,"ordinary");}
  }else{
   F a{},b{},e{};bool bk=true,ek=true;
   for(int j=0;j<4;j++){F p=r.p[j],q=r.p[(j+1)%4],u=unit(p),v=unit(q);bool ok,ok2;a=a+hill(u,v);b=b+hybrid(p,q,u,v,ok);e=e+raw_stable(p,q,u,v,ok2,true,true);bk&=ok;ek&=ok2;}
   polybad+=!finite(a);F q;bool uvok=uv(b,r.p,q)&&bk;double ue=uvok?len(wide(q)-D{r.uvx,r.uvy,0}):0;
   if(r.strict){nearpoly++;maxff=std::max(maxff,(double)len(wide(b)-r.expected));maxuv=std::max(maxuv,ue);check(bk&&len(wide(b)-r.expected)<6e-5,i,"FF");check(uvok&&ue<2e-5,i,"UV");check(ek&&len(wide(e)-r.expected)<2e-5,i,"exact FF");}
   else{
    if(uvok)broad_uv=std::max(broad_uv,ue);else diagnosticuv++;
    F L[5]={r.p[0],r.p[1],r.p[2],r.p[3]};int n=clip_source(L);float sum=0;bool cl=true;
    for(int k=0;k<n;k++){int j=(k+1)%n;bool ok;sum+=raw_stable(L[k],L[j],unit(L[k]),unit(L[j]),ok,true,true).y;cl&=ok;}
    if(cl)broad_clip=std::max(broad_clip,fabs(fabs(sum)/(2*M_PI)-r.clipped));else diagnosticclip++;
   }
  }
 }
 printf("counts %d %d %d nearpoly %d oldbad %d polybad %d max near %.9g exact %.9g ordinary %.9g FF %.9g UV %.9g broadUV %.9g refuses%d broadClip %.9g refuses%d failures%d\n",counts[0],counts[1],counts[2],nearpoly,oldbad,polybad,maxnear,maxexact,maxordinary,maxff,maxuv,broad_uv,diagnosticuv,broad_clip,diagnosticclip,failures);
 return failures?1:0;
}
