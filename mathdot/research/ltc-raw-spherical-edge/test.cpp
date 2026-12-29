#include <cmath>
#include <cstdio>
#include <random>
#include <array>
#include <vector>
#include <algorithm>
#include <chrono>
#include <limits>
using std::sqrt;template<class T>struct V{T x,y,z;V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}V operator*(T k)const{return{x*k,y*k,z*k};}};
using F=V<float>;using D=V<long double>;
template<class T>T dot(V<T> a,V<T>b){return a.x*b.x+a.y*b.y+a.z*b.z;}
template<class T>V<T> cross(V<T>a,V<T>b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T>T len(V<T>a){return std::sqrt(dot(a,a));}
template<class T>V<T> unit(V<T>a){return a*(T(1)/len(a));}
template<class T>bool finite(V<T>a){return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z);}
D wide(F a){return{a.x,a.y,a.z};}
float approx(float x){float y=std::abs(x);return (5.42031f+(3.12829f+.0902326f*y)*y)/(3.45068f+(4.18814f+y)*y);}
F hill(F a,F b){
 float x=dot(a,b),t=approx(x);
 if(x<0)t=float(M_PI)/sqrtf(1-x*x)-t;
 return cross(a,b)*t;
}
float split_old(F a,F b,F u,F v){
 if(dot(u,v)<-1.f+1e-5f){F h=unit(a+unit(b-a)*dot(a,unit(a-b)));return hill(u,h).y+hill(h,v).y;}
 return hill(u,v).y;
}
float dop(float a,float b,float c,float d){float cd=c*d;return std::fma(a,b,-cd)+std::fma(-c,d,cd);}
F comp_cross(F a,F b){return{dop(a.y,b.z,a.z,b.y),dop(a.z,b.x,a.x,b.z),dop(a.x,b.y,a.y,b.x)};}
float safe_len(F c){float m=std::max({fabsf(c.x),fabsf(c.y),fabsf(c.z)});if(m==0)return 0;F d=c*(1/m);return m*len(d);}
bool exact_ref(F a,F b,D& out){
 D u=wide(a),v=wide(b),c=cross(u,v);long double s=len(c),d=dot(u,v);
 if(s==0){if(d>0){out={};return true;}return false;}
 out=c*(atan2l(s,d)/s);return finite(out);
}
F atan_norm(F a,F b){F c=cross(a,b);float s=safe_len(c),x=dot(a,b);if(s==0){if(x>0)return{};return{NAN,NAN,NAN};}return c*(atan2f(s,x)/s);}
F raw_stable(F a,F b,F u,F v,bool& ok,bool exact,bool comp){
 ok=true;float mx=std::max({fabsf(a.x),fabsf(a.y),fabsf(a.z),fabsf(b.x),fabsf(b.y),fabsf(b.z)});
 float am=std::max({fabsf(a.x),fabsf(a.y),fabsf(a.z)}),bm=std::max({fabsf(b.x),fabsf(b.y),fabsf(b.z)});
 if(!finite(a)||!finite(b)||mx>1048576||am<1e-8f||bm<1e-8f){ok=false;return{};}
 F c=comp?comp_cross(a,b):cross(a,b);float s=safe_len(c),x=dot(a,b);
 if(s<1e-30f||!std::isfinite(s)){if(s==0&&x>0)return{};ok=false;return{};}
 float p=std::clamp(dot(u,v),-1.f,1.f);
 if(exact)return c*(atan2f(s,x)/s);
 if(p<0){float z=s/(len(a)*len(b));return (c*(1/s))*(float(M_PI)-z*approx(p));}
 return cross(u,v)*approx(p);
}
F hybrid(F a,F b,F u,F v,bool &ok){ok=true;if(dot(u,v)>=-.99f)return hill(u,v);return raw_stable(a,b,u,v,ok,false,true);}
float randf(std::mt19937_64& rng,float lo,float hi){return std::uniform_real_distribution<float>(lo,hi)(rng);}
struct Stats{int n=0,bad=0,refuse=0,large=0;double max=0,sse=0;void add(F a,D b,bool ok=true){n++;if(!ok){refuse++;return;}if(!finite(a)){bad++;return;}double e=len(wide(a)-b);max=std::max(max,e);sse+=e*e;large+=e>1e-4;}void print(const char*n){printf("%s n%d bad%d refuse%d >1e-4 %d max %.9g rms %.9g\n",n,this->n,bad,refuse,large,max,sqrt(sse/std::max(1,this->n-bad-refuse)));}};
int edge_main(){
 std::mt19937_64 rng(18241);
 for(int mode=0;mode<5;mode++){
 Stats st[6];int degenerate=0;
 for(int i=0;i<100000;i++){
 F a=unit(F{randf(rng,-1,1),randf(rng,-1,1),randf(rng,-1,1)});
 F t=unit(cross(a,F{.35f,.6f,-.73f}));float e=powf(10,randf(rng,-8,-1));
 F b= mode==0?unit(F{randf(rng,-1,1),randf(rng,-1,1),randf(rng,-1,1)}):mode==1?a*(-1.f)+t*e:mode==2?a+t*e:mode==3?a*(-1.f)+t*e:a*(-1.f);
 float l=powf(10,randf(rng,-4,4)),ll=powf(10,randf(rng,-4,4));a=a*l;b=b*ll;
 if(mode==3){a={-l,e*l,0};b={ll,e*ll,0};}
 D ref;if(!exact_ref(a,b,ref)){degenerate++;continue;}F u=unit(a),v=unit(b);bool o1,o2,o3;
 F s=raw_stable(a,b,u,v,o1,true,true),r=raw_stable(a,b,u,v,o2,false,false),h=hybrid(a,b,u,v,o3);
 st[0].add(hill(u,v),ref);st[1].add(atan_norm(u,v),ref);st[2].add(s,ref,o1);st[3].add(r,ref,o2);st[4].add(h,ref,o3);
 float z=split_old(a,b,u,v);st[5].add(F{float(ref.x),z,float(ref.z)},ref);
 }
 printf("mode %d exact antipodal degenerate %d\n",mode,degenerate);
 const char* names[]={"old","atan_proj","atan_raw_comp","raw_rational_plain","hybrid_comp","old_split_y"};
 for(int j=0;j<6;j++)st[j].print(names[j]);
 }
return 0;
}
