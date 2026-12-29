#define main polygon_main
#include "polygon.cpp"
#undef main
struct Tex{
 std::vector<std::vector<F>> mips;
 Tex(){std::vector<F> a;for(int y=0;y<64;y++)for(int x=0;x<64;x++)a.push_back(F{.5f+.45f*sinf(.23f*x+.17f*y),float((x/4+y/5)&1),.5f+.45f*cosf(.91f*x-.73f*y)});mips.push_back(a);int n=64;while(n>1){std::vector<F>b;for(int y=0;y<n/2;y++)for(int x=0;x<n/2;x++)b.push_back((a[(2*y)*n+2*x]+a[(2*y)*n+2*x+1]+a[(2*y+1)*n+2*x]+a[(2*y+1)*n+2*x+1])*.25f);mips.push_back(b);a=b;n/=2;}}
 F sample(F uv,int k){int n=64>>k;float x=std::clamp(uv.x,0.f,1.f)*n-.5f,y=std::clamp(uv.y,0.f,1.f)*n-.5f;int ix=floorf(x),iy=floorf(y);float u=x-ix,v=y-iy;auto fetch=[&](int i,int j){return mips[k][std::clamp(j,0,n-1)*n+std::clamp(i,0,n-1)];};return (fetch(ix,iy)*(1-u)+fetch(ix+1,iy)*u)*(1-v)+(fetch(ix,iy+1)*(1-u)+fetch(ix+1,iy+1)*u)*v;}
 F color(F uv,float lod){int lo=std::clamp((int)floorf(lod),0,5),hi=std::clamp((int)floorf(lod+1),1,6);float blend=hi-std::clamp(lod,float(hi-1),float(hi));return sample(uv,lo)*blend+sample(uv,hi)*(1-blend);}
};
int main(){
 Tex tex;std::mt19937_64 rng(2495);
 for(int mode=0;mode<3;mode++){
 Stats st[3];std::vector<std::array<F,4>> cases;
 for(int i=0;i<30000;i++){
 float h=powf(10,randf(rng,-9,1)),s=randf(rng,.1,4),z=mode==0?0:mode==1?randf(rng,-1,1)*h:randf(rng,-5,5);
 std::array<F,4>L={F{-s,h,z},F{s,h,z},F{s,h,z+2},F{-s,h,z+2}};
 if(mode==2)for(auto &p:L)p.x+=randf(rng,-1,1)*0; // same authored parallel rectangle, broader offset
 cases.push_back(L);
 D ref;std::vector<D> H;D dl[4];for(int k=0;k<4;k++){H.push_back(wide(L[k]));dl[k]=wide(L[k]);}
 if(!form_ref(H,ref))continue;
 D ruv;if(!uv(ref,dl,ruv))continue;
 auto lx=dl[1]-dl[0],ly=dl[3]-dl[0],ln=cross(lx,ly);
 long double dist=dot(dl[0],ln);float lod=logl(2048*fabsl(dist)/powl(dot(ln,ln),.75L))/logl(3.L);
 F cr=tex.color(F{float(ruv.x),float(ruv.y),0},dot(ref,ref)<1e-16L?6.f:lod);
 F old{},hy{},at{};bool b1=true,b2=true;
 for(int k=0;k<4;k++){F a=L[k],b=L[(k+1)%4],u=unit(a),v=unit(b);bool ok,ok2;old=old+hill(u,v);hy=hy+hybrid(a,b,u,v,ok);at=at+raw_stable(a,b,u,v,ok2,true,true);b1&=ok;b2&=ok2;}
 F uu,uv2,uv3;bool o=uv(old,L.data(),uu),o2=uv(hy,L.data(),uv2),o3=uv(at,L.data(),uv3);
 st[0].add(o?tex.color(uu,dot(old,old)<1e-16f?6.f:lod):F{},wide(cr),o);st[1].add(o2?tex.color(uv2,dot(hy,hy)<1e-16f?6.f:lod):F{},wide(cr),o2&&b1);st[2].add(o3?tex.color(uv3,dot(at,at)<1e-16f?6.f:lod):F{},wide(cr),o3&&b2);
 }
 printf("color mode%d\n",mode);st[0].print("old");st[1].print("hybrid");st[2].print("atan raw comp");
 double time[3]={};volatile float sink=0;
 for(int rep=0;rep<6;rep++)for(int p=0;p<3;p++){int k=(p+rep)%3;auto t=std::chrono::steady_clock::now();for(auto L:cases){F sum{};for(int i=0;i<4;i++){F a=L[i],b=L[(i+1)%4],u=unit(a),v=unit(b);bool ok;sum=sum+(k==0?hill(u,v):k==1?hybrid(a,b,u,v,ok):raw_stable(a,b,u,v,ok,true,true));}sink=sink+(finite(sum)?sum.y:0);}time[k]+=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();}
 printf("30k paired CPU edge sums ms old %.4f hybrid %.4f exact %.4f\n",time[0]/6,time[1]/6,time[2]/6);
 }
}
