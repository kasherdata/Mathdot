// SPDX-License-Identifier: MIT
// CPU raster of exact generated triangles, not Godot/Forward+.
#include "../forest_core.h"
#include <cstdio>
#include <fstream>
#include <string>
using namespace md_forest;
struct Film {
 int W,H;V camera,target,right,up,forward;double focal,t;
 std::vector<double> depth;std::vector<uint8_t> rgb;
 Film(int w,int h,V c,V look,double time):W(w),H(h),camera(c),target(look),forward(unit(look-c)),focal(h/(2*tan(22.5*PI/180))),t(time),depth(w*h,1e9),rgb(w*h*3){right=unit(cross(forward,V{0,1,0}));up=cross(right,forward);for(int y=0;y<h;y++)for(int x=0;x<w;x++){int i=(y*w+x)*3;V ray=forward+right*((x+.5-w/2.)/focal)+up*((h/2.-y-.5)/focal);V col{.47,.66,.78};if(ray.y<-.001){double d=-camera.y/ray.y;if(d>0){V pos=camera+ray*d;double n=.96+.04*sin(pos.x*4.7)*sin(pos.z*5.1);depth[y*w+x]=d;col=V{.23,.28,.16}*n;}}rgb[i]=quant(srgb(col.x));rgb[i+1]=quant(srgb(col.y));rgb[i+2]=quant(srgb(col.z));}}
 void draw(const Tree&tree,V pos={0,0,0},int lod=0,double shake=0,double shed=0){for(auto&tr:tree.tris){if(tr.lod<lod||(tr.leaf&&tr.a[0].id<shed))continue;V p[3];double X[3]={},Y[3]={},Z[3]={};for(int j=0;j<3;j++){auto v=tr.a[j];p[j]=v.p; if(lod>0&&tr.leaf)p[j]=v.anchor+(v.p-v.anchor)*sqrt(lod==1?2.0:4.0);double y=std::max(v.p.y,0.0),gust=sin(t*1.4+pos.x*.23+pos.z*.17)*.65+sin(t*.63+pos.z*.31)*.35,limb=sin(t*2.7+v.p.x*2.1+v.p.z*2.1),fine=sin(t*7.3+v.id*6.2831);p[j].x+=.4*(.045*y*y/std::max(1.0,tree.nominal_h)*gust+.052*y*v.wind*limb+(tr.leaf?.025*v.wind*fine:0))+shake*.10*y*v.wind*sin(t*13+v.p.y);p[j].z+=.4*(.025*y*y/std::max(1.0,tree.nominal_h)*sin(t*1.1+pos.z*.17)+.028*y*v.wind*limb);p[j]=p[j]+pos;V delta=p[j]-camera;Z[j]=dot(delta,forward);if(Z[j]<=.05)break;X[j]=W*.5+dot(delta,right)*focal/Z[j];Y[j]=H*.5-dot(delta,up)*focal/Z[j];}if(Z[0]<=.05||Z[1]<=.05||Z[2]<=.05)continue;
 double den=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2]);if(std::abs(den)<1e-9)continue;
 int x0=std::max(0,int(floor(std::min({X[0],X[1],X[2]})))),x1=std::min(W-1,int(ceil(std::max({X[0],X[1],X[2]})))),y0=std::max(0,int(floor(std::min({Y[0],Y[1],Y[2]})))),y1=std::min(H-1,int(ceil(std::max({Y[0],Y[1],Y[2]}))));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double u=((Y[1]-Y[2])*(x+.5-X[2])+(X[2]-X[1])*(y+.5-Y[2]))/den,v=((Y[2]-Y[0])*(x+.5-X[2])+(X[0]-X[2])*(y+.5-Y[2]))/den,w=1-u-v;if(u<0||v<0||w<0)continue;double z=1/(u/Z[0]+v/Z[1]+w/Z[2]);int k=y*W+x;if(z>=depth[k])continue;depth[k]=z;u=u*z/Z[0];v=v*z/Z[1];w=w*z/Z[2];V N=unit(tr.a[0].n*u+tr.a[1].n*v+tr.a[2].n*w),P=p[0]*u+p[1]*v+p[2]*w;if(tr.leaf&&dot(N,camera-P)<0)N=N*-1;V col=tr.a[0].c*u+tr.a[1].c*v+tr.a[2].c*w;double light=.34+.62*std::max(0.0,dot(N,unit(V{-1,2,1})));if(tr.leaf)light+=.12*std::max(0.0,dot(N,unit(V{1,-2,-1})));else light*=.89+.11*sin(P.x*48+sin(P.y*4)*1.8)*sin(P.z*45);rgb[3*k]=quant(srgb(col.x*light));rgb[3*k+1]=quant(srgb(col.y*light));rgb[3*k+2]=quant(srgb(col.z*light));
 } }}
 void save(const std::string&path){std::ofstream f(path,std::ios::binary);f<<"P6\n"<<W<<" "<<H<<"\n255\n";f.write(reinterpret_cast<char*>(rgb.data()),rgb.size());}
};
int main(int argc,char**argv){if(argc<2)return 1;std::string out=argv[1];double heights[]={7,8,7,5,8,6,2};for(int k=0;k<7;k++)for(int s=0;s<5;s++){Tree tr=generate(k,1234+s,heights[k]);V aim{0,heights[k]*.45,0};Film f(320,320,aim+V{0,7.4,11.885},aim,0);f.draw(tr);f.save(out+"/tree_"+std::to_string(k)+"_"+std::to_string(s)+".ppm");if(s==0){Film c(420,420,V{1.4,1.4,2.0},V{0,.5,0},.3);c.draw(tr);c.save(out+"/root_"+std::to_string(k)+".ppm");V aim2{0,heights[k]*.72,0};Film cc(420,420,aim2+V{1.2,0,2.8},aim2,.3);cc.draw(tr);cc.save(out+"/close_"+std::to_string(k)+".ppm");Atlas a=atlas(tr,96);std::ofstream p(out+"/atlas_"+std::to_string(k)+".ppm",std::ios::binary);p<<"P6\n"<<a.width<<" "<<a.height<<"\n255\n";for(size_t i=0;i<a.rgba.size();i+=4){unsigned char px[3]={a.rgba[i],a.rgba[i+1],a.rgba[i+2]};p.write((char*)px,3);}}}
 Tree a=generate(OAK,1234,7),b=generate(PINE,1236,8),c=generate(PALM,1238,7);
 for(int n=0;n<48;n++){double time=n/12.;V aim{0,2.4,0};Film f(640,360,aim+V{.2*sin(time),7.4,11.885},aim,time);f.draw(a,{-3,0,0},0,n>16?exp(-4*(time-16/12.)):0,n>16?.18:0);f.draw(b,{3,0,-1});f.draw(c,{0,0,-4});char name[32];snprintf(name,sizeof(name),"/frame_%03d.ppm",n);f.save(out+name);}
}
