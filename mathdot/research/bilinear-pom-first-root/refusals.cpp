#define main research_main
#include "test.cpp"
#undef main
template<class T>T clamp_height(const Texture& h,T x,T y){
 int i=floor(x),j=floor(y);T u=x-i,v=y-j;auto at=[&](int a,int b){return h.h[std::clamp(b,0,h.m-1)*h.n+std::clamp(a,0,h.n-1)];};
 return (T(at(i,j))*(1-u)+T(at(i+1,j))*u)*(1-v)+(T(at(i,j+1))*(1-u)+T(at(i+1,j+1))*u)*v;
}
int main(){
 Texture t{8,8};t.h.assign(64,.95f);
 for(int y=0;y<8;y++)t.h[y*8]=.05f;
 t.build();Ray r{7.2f,3,4,0,32};
 auto a=reference(t,r);double clamp=1; // clamped last column constant .95
 for(int i=1;i<=100000;i++){double s=i/100000.;if(clamp_height(t,r.x+r.dx*s,double(r.y))<=s){clamp=s;break;}}
 printf("address mismatch repeat ref %.9Lg clamp dense %.9g — refuse unsupported sampler\n",a,clamp);
 Texture raw{32,32};raw.h.assign(1024,.9f);raw.build();Texture inv=raw;for(auto &h:inv.h)h=1-h;
 Ray q{0,0,24,0,32};auto ref=reference(inv,q);auto stale=dda<double>(inv,q,true,false);inv.block.clear();inv.build();auto good=dda<double>(inv,q,true,false);
 printf("stale/inverted min metadata ref %.9Lg stale result %.9g refreshed %.9g — require exact depth representation seal\n",ref,stale.t,good.t);
}
