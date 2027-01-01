// SPDX-License-Identifier: MIT
#include "../wear_geometry.h"
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <random>

using namespace mathdot_wear;
static int checks=0;
static void require(bool ok,const char *what) { ++checks;if(!ok){std::cerr<<"FAIL "<<what<<"\n"; std::exit(1);} }
static Face oriented(V3 a,V3 b,V3 c,V3 outward){
	Face f{{a,b,c}};
	if((c-a).cross(b-a).dot(outward)<0)std::swap(f.p[1],f.p[2]);
	return f;
}
static void quad(std::vector<Face> &a,V3 p,V3 q,V3 r,V3 s,V3 n) {
	a.push_back(oriented(p,q,r,n)); a.push_back(oriented(p,r,s,n));
}
static std::vector<Face> cube(){
	std::vector<Face> a;
	quad(a,{0,0,0},{0,0,1},{0,1,1},{0,1,0},{-1,0,0});
	quad(a,{1,0,0},{1,1,0},{1,1,1},{1,0,1},{1,0,0});
	quad(a,{0,0,0},{1,0,0},{1,0,1},{0,0,1},{0,-1,0});
	quad(a,{0,1,0},{0,1,1},{1,1,1},{1,1,0},{0,1,0});
	quad(a,{0,0,0},{0,1,0},{1,1,0},{1,0,0},{0,0,-1});
	quad(a,{0,0,1},{1,0,1},{1,1,1},{0,1,1},{0,0,1});
	return a;
}
static int pixel(const Atlas &a,int face,int x,int y,int channel) {
	int stride=a.resolution+2, tx=(face%a.columns)*stride,ty=(face/a.columns)*stride;
	return a.rgba[((size_t)(ty+y)*a.width+tx+x)*4+channel];
}
int main(){
	auto t0=std::chrono::steady_clock::now();
	Features f;auto a=cube();
	require(classify(a,35,true,f),"cube classifies");
	require(f.exposed.size()==12&&f.sheltered.empty(),"cube exactly 12 exposed edges, no sheltered edges");
	require(f.skipped_nonmanifold==0&&f.skipped_winding==0&&f.degenerate_faces==0,"cube valid");
	int up=0;for(double x:f.upward)if(x>.99)++up;
	require(up==2,"two top triangles");
	Atlas atlas;require(bake(a,32,.25,f,atlas),"cube atlas");
	require(atlas.width==136&&atlas.height==102,"cube atlas dimensions");
	for(int k=0;k<12;++k) {
		for(int j=0;j<3;++j) {
			auto uv=atlas.uv(k,j);
			int x=(int)std::floor(uv[0]*atlas.width)-(k%atlas.columns)*(atlas.resolution+2);
			int y=(int)std::floor(uv[1]*atlas.height)-(k/atlas.columns)*(atlas.resolution+2);
			require(pixel(atlas,k,x,y,0)==0,"cube corner worn");
			require(pixel(atlas,k,x,y,1)==255,"cube no concave dirt");
		}
		// The diagonal midpoint is the face center, not a geometric crease.
		require(pixel(atlas,k,1,16,0)>0||pixel(atlas,k,16,1,0)>0||pixel(atlas,k,16,16,0)>0,"some interior not worn");
		// Brute-force oracle validates every atlas texel against independent direct enumeration.
		for(int y=0;y<34;++y)for(int x=0;x<34;++x){
			double u=std::max(0.0,(x-1.0)/31),v=std::max(0.0,(y-1.0)/31);
			if(u+v>1){u=std::clamp((u-v+1)*.5,0.0,1.0);v=1-u;}
			V3 p=a[k].p[0]+(a[k].p[1]-a[k].p[0])*u+(a[k].p[2]-a[k].p[0])*v;double d=.25;
			for(auto &s:f.exposed){
				V3 e=s.b-s.a; double t=std::clamp(e.dot(p-s.a)/e.dot(e),0.0,1.0);
				d=std::min(d,std::sqrt((p-(s.a+e*t)).norm2()));
			}
			int expected=std::lround(d/.25*255);
			require(std::abs(pixel(atlas,k,x,y,0)-expected)<=1,"atlas nearest oracle");
			require(pixel(atlas,k,x,y,1)==255,"cube dirt absent");
			if(d>.249999)require(pixel(atlas,k,x,y,0)==255,"cube center unworn");
		}
	}
	std::vector<Face> convex{Face{{V3{0,0,1},V3{0,0,0},V3{1,0,0}}},Face{{V3{0,0,0},V3{0,0,1},V3{0,-1,0}}}};
	require(classify(convex,35,false,f)&&f.exposed.size()==1&&f.sheltered.empty(),"convex hinge");
	convex[1].p[2]={0,1,0};
	require(classify(convex,35,false,f)&&f.exposed.empty()&&f.sheltered.size()==1,"concave hinge");
	require(bake(convex,16,.25,f,atlas),"concave atlas");
	require(pixel(atlas,0,1,1,1)==0&&pixel(atlas,0,1,1,0)==255,"concave edge gets dirt not wear");
	std::vector<Face> open{convex[0]};
	require(classify(open,35,false,f)&&f.exposed.empty(),"open boundary disabled");
	require(classify(open,35,true,f)&&f.exposed.size()==3,"open boundary exposed");
	std::vector<Face> nonmanifold=convex;nonmanifold.push_back(convex[1]);
	require(classify(nonmanifold,35,false,f)&&f.skipped_nonmanifold>=1,"non-manifold refused");
	std::swap(convex[1].p[0],convex[1].p[1]);
	require(classify(convex,35,false,f)&&f.skipped_winding==1,"inconsistent winding refused");
	Face deg{{V3{0,0,0},V3{0,0,0},V3{1,0,0}}};
	require(classify({deg},35,true,f)&&f.degenerate_faces==1&&f.exposed.empty(),"degenerate ignored");
	Face invalid=deg;invalid.p[0].x=std::numeric_limits<double>::quiet_NaN();
	require(!classify({invalid},35,true,f),"nonfinite rejected");
	require(!atlas_geometry(1000000,64,.25,atlas),"bounded storage");
	require(!atlas_geometry(1,7,.25,atlas),"chart lower limit");
	require(!atlas_geometry(1,8,0,atlas),"invalid reach");
	std::mt19937_64 rng(36629);std::uniform_real_distribution<double> un(-4,4);
	std::vector<Segment> segments;
	for(int i=0;i<511;++i)segments.push_back({{un(rng),un(rng),un(rng)},{un(rng),un(rng),un(rng)}});
	SegmentTree tree(segments);
	for(int i=0;i<5000;++i){
		V3 p{un(rng),un(rng),un(rng)};
		double best=1.2;for(auto &s:segments) best=std::min(best,std::sqrt(segment_distance2(p,s)));
		require(std::abs(tree.nearest(p,1.2)-best)<1e-12,"BVH nearest independent traversal");
	}
	auto elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
	std::cout<<checks<<" checks passed; cube12 exposed, 0 sheltered; convex/concave/open/nonmanifold, atlas and 5,000 BVH queries. "<<elapsed<<" s standalone geometry; NOT engine or GPU timing\n";
}
