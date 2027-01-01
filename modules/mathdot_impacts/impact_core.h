// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
namespace md_impact {
constexpr int MATERIALS=5, CAP=1024, MARK_CAP=256;
enum Material{STONE,WOOD,DIRT,METAL,CLOTH};
struct V{double x=0,y=0,z=0;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(double b)const{return{x*b,y*b,z*b};}double dot(V b)const{return x*b.x+y*b.y+z*b.z;}V cross(V b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}double len2()const{return dot(*this);}double len()const{return std::sqrt(len2());}V unit()const{double l=len();return l>1e-10?*this*(1/l):V{};}bool valid()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}};
struct Rng{uint64_t s;double next(){s^=s>>12;s^=s<<25;s^=s>>27;return double((s*UINT64_C(2685821657736338717))>>11)*(1./9007199254740992.);}};
struct Particle{V p,v;double size=0,life=0,age=0,aspect=1;int type=0,bounces=0;bool live=false,rest=false;};
struct Frame{V tangent,bitangent,normal;bool valid=false;};
inline Frame make_frame(V n,V direction){Frame f;if(!n.valid()||!direction.valid()||n.len2()<1e-12)return f;n=n.unit();V t=(direction-n*direction.dot(n)).unit();if(t.len2()<.5){V a=std::abs(n.y)<.9?V{0,1,0}:V{1,0,0};t=(a-n*a.dot(n)).unit();}f.normal=n;f.tangent=t;f.bitangent=n.cross(t).unit();f.valid=true;return f;}
// Explicit artistic quantities; not physical injury or impact modeling.
struct Style{int count;double speed,spread,life,size,aspect,drag,restitution,gravity;};
inline Style style(int m){switch(m){case STONE:return{20,2.3,.8,.8,.027,1.5,.5,.36,9.8};case WOOD:return{20,1.75,.55,2.6,.023,4.1,.6,.30,9.8};case DIRT:return{24,1.8,1.25,.78,.052,1.0,2.8,.1,3.7};case METAL:return{24,3.4,.46,.32,.010,7.5,.9,.54,8.0};default:return{7,.6,.7,.26,.013,1.9,2.5,0,5.0};}}
struct Pool{std::array<Particle,CAP> particles{};size_t cursor=0;uint64_t evicted=0;int events=0;double carry=0;size_t live_count()const{size_t n=0;for(const auto&p:particles)n+=p.live;return n;}
 int emit(int material,V point,V normal,V direction,double effect,uint64_t seed,double detail=1){if(material<0||material>=MATERIALS||!point.valid()||!std::isfinite(effect)||effect<0||effect>1||!std::isfinite(detail)||detail<0||detail>1)return -1;Frame f=make_frame(normal,direction);if(!f.valid)return -1;if(detail==0||effect==0)return 0;Style cfg=style(material);if(events>=32)return 0;++events;Rng rng{seed?seed:1};int count=std::max(1,int(std::ceil(cfg.count*(.3+.7*effect)*detail)));for(int i=0;i<count;++i){auto&p=particles[cursor++%CAP];if(p.live)++evicted;int type=material==STONE&&i%3==0?METAL:material;Style own=style(type);double angle=(rng.next()-.5)*2*cfg.spread;double out=(.22+.75*rng.next())*(material==DIRT?1.8:1.0);V v=(f.tangent*(std::cos(angle)*(.5+.5*rng.next()))+f.bitangent*std::sin(angle)+f.normal*out).unit();double speed=own.speed*(.65+.6*rng.next())*(.4+.6*effect);p={};p.p=point+f.normal*(own.size*.55+.005);p.v=v*speed;p.size=own.size*(.6+.75*rng.next());p.life=own.life*(.65+.7*rng.next());p.aspect=own.aspect;p.type=type;p.live=true;}return count;}
 void advance(double dt,double floor_y){if(!std::isfinite(dt)||dt<=0||dt>.1||!std::isfinite(floor_y))return;carry+=dt;events=0;constexpr double h=1./120;int steps=std::min(12,int(std::floor((carry+1e-10)/h)));carry-=steps*h;if(carry<0)carry=0;for(int k=0;k<steps;++k)for(auto&p:particles){if(!p.live)continue;p.age+=h;if(p.age>=p.life){p.live=false;continue;}if(p.rest)continue;Style cfg=style(p.type);p.v=p.v*std::exp(-cfg.drag*h)+V{0,-cfg.gravity*h,0};V next=p.p+p.v*h;double ground=floor_y+p.size*.45;if(next.y<ground){next.y=ground;if(p.v.y<0){p.v.y=-p.v.y*cfg.restitution;p.v.x*=.68;p.v.z*=.68;++p.bounces;}if(p.type==WOOD||p.type==STONE){if(p.v.len()<.38||p.bounces>4){p.rest=true;p.v={};p.life=std::max(p.life,p.age+8.0);}}}p.p=next;}}};
}
