// SPDX-License-Identifier: MIT
// Original standalone geometry kernel, shared with the native tests.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <map>
#include <numeric>
#include <utility>
#include <vector>

namespace mathdot_wear {
struct V3 {
	double x = 0, y = 0, z = 0;
	V3 operator+(V3 q) const { return {x+q.x,y+q.y,z+q.z}; }
	V3 operator-(V3 q) const { return {x-q.x,y-q.y,z-q.z}; }
	V3 operator*(double s) const { return {x*s,y*s,z*s}; }
	double dot(V3 q) const { return x*q.x+y*q.y+z*q.z; }
	V3 cross(V3 q) const { return {y*q.z-z*q.y,z*q.x-x*q.z,x*q.y-y*q.x}; }
	double norm2() const { return dot(*this); }
	double axis(int a) const { return a==0?x:(a==1?y:z); }
	bool valid() const { return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z) && std::max({std::abs(x),std::abs(y),std::abs(z)}) <= 1e8; }
};
struct Face { std::array<V3,3> p; };
struct Segment { V3 a,b; };
struct EdgeUse { int face, corner, start, end; };
struct Features {
	std::vector<Segment> exposed, sheltered;
	std::vector<double> upward;
	std::vector<V3> normals;
	int skipped_nonmanifold=0, skipped_winding=0, degenerate_faces=0;
};
inline bool classify(const std::vector<Face> &faces, double degrees, bool boundary_exposed, Features &out) {
	out={};
	if (!std::isfinite(degrees)||degrees<1||degrees>179||faces.empty()) return false;
	std::map<std::array<double,3>,int> weld;
	std::map<std::pair<int,int>,std::vector<EdgeUse>> edges;
	std::vector<V3> n(faces.size());
	out.upward.resize(faces.size(),0);
	for (int i=0;i<(int)faces.size();++i) {
		const auto &p=faces[i].p;
		int ids[3];
		for(int j=0;j<3;++j) {
			if(!p[j].valid())return false;
			auto k=std::array<double,3>{p[j].x,p[j].y,p[j].z};
			auto inserted=weld.emplace(k,(int)weld.size());
			ids[j]=inserted.first->second;
		}
		// Godot front faces wind clockwise, opposite the mathematical cross product.
		V3 a=p[1]-p[0],b=p[2]-p[0];
		V3 raw=b.cross(a); double norm2=raw.norm2();
		if (!(norm2>0) || !std::isfinite(norm2) || norm2 <= a.norm2()*b.norm2()*1e-24) { ++out.degenerate_faces; continue; }
		n[i]=raw*(1/std::sqrt(norm2));
		out.upward[i]=std::clamp(n[i].y,0.0,1.0);
		for(int j=0;j<3;++j) {
			int u=ids[j],v=ids[(j+1)%3];
			if(u!=v) edges[{std::min(u,v),std::max(u,v)}].push_back({i,j,u,v});
		}
	}
	double crease_cos=std::cos(degrees*3.14159265358979323846/180.0);
	for(const auto &kv:edges) {
		const auto &u=kv.second;
		const EdgeUse &a=u.front();
		const auto &pa=faces[a.face].p;
		Segment seg{pa[a.corner],pa[(a.corner+1)%3]};
		if(u.size()==1) { if(boundary_exposed)out.exposed.push_back(seg); continue; }
		if(u.size()!=2){++out.skipped_nonmanifold;continue;}
		const EdgeUse &b=u[1];
		if(a.start!=b.end||a.end!=b.start){++out.skipped_winding;continue;}
		if(n[a.face].dot(n[b.face])>=crease_cos)continue;
		V3 va=pa[(a.corner+2)%3]-seg.a;
		V3 vb=faces[b.face].p[(b.corner+2)%3]-seg.a;
		double sa=n[b.face].dot(va), sb=n[a.face].dot(vb);
		double ea=1e-10*std::sqrt(va.norm2()), eb=1e-10*std::sqrt(vb.norm2());
		if(sa < -ea && sb < -eb) out.exposed.push_back(seg);
		else if(sa > ea && sb > eb) out.sheltered.push_back(seg);
		else ++out.skipped_winding; // zero-area or ambiguous folded seam.
	}
	out.normals=std::move(n);
	return true;
}
inline double segment_distance2(V3 p,const Segment &s) {
	V3 v=s.b-s.a,w=p-s.a; double l=v.norm2();
	if(l==0)return w.norm2();
	double t=std::clamp(w.dot(v)/l,0.0,1.0);
	return (w-v*t).norm2();
}
struct Bounds {
	V3 lo{std::numeric_limits<double>::infinity(),std::numeric_limits<double>::infinity(),std::numeric_limits<double>::infinity()};
	V3 hi{-std::numeric_limits<double>::infinity(),-std::numeric_limits<double>::infinity(),-std::numeric_limits<double>::infinity()};
	void add(V3 p) {
		lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};
		hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};
	}
	double distance2(V3 p) const {
		double d=0;
		for(int i=0;i<3;++i){double q=std::max({lo.axis(i)-p.axis(i),p.axis(i)-hi.axis(i),0.0});d+=q*q;}
		return d;
	}
};
class SegmentTree {
	struct Node { Bounds b; int first=0,last=0,left=-1,right=-1; };
	const std::vector<Segment> &segments;
	std::vector<int> order;
	std::vector<Node> nodes;
	mutable double reach=0;
	int build(int first,int last) {
		Node node;
		node.first=first;node.last=last;
		for(int i=first;i<last;++i){auto &s=segments[order[i]];node.b.add(s.a);node.b.add(s.b);}
		int id=(int)nodes.size();nodes.push_back(node);
		if(last-first>8){
			V3 spans=node.b.hi-node.b.lo;
			int axis=spans.x>=spans.y&&spans.x>=spans.z?0:(spans.y>=spans.z?1:2);
			int mid=first+(last-first)/2;
			std::nth_element(order.begin()+first,order.begin()+mid,order.begin()+last,[&](int a,int b){
				double ca=segments[a].a.axis(axis)+segments[a].b.axis(axis), cb=segments[b].a.axis(axis)+segments[b].b.axis(axis);
				return ca==cb?a<b:ca<cb;
			});
			int left=build(first,mid),right=build(mid,last);
			nodes[id].left=left;nodes[id].right=right;
		}
		return id;
	}
	// With a normal, segments behind the surface don't count: a corner inside a crate must not stain its outside.
	void nearest_impl(int id,V3 p,double &best,const V3 *normal) const {
		const Node &n=nodes[id];
		if(n.b.distance2(p)>best)return;
		if(n.left<0){
			for(int i=n.first;i<n.last;++i){
				const Segment &s=segments[order[i]];
				const double d=segment_distance2(p,s);
				if(d>=best)continue;
				if(normal){
					const double ha=normal->dot(s.a-p),hb=normal->dot(s.b-p),e=reach*1e-3;
					if(std::max(ha,hb)<=e&&std::min(ha,hb)< -e)continue;
				}
				best=d;
			}
			return;
		}
		int a=n.left,b=n.right;
		if(nodes[a].b.distance2(p)>nodes[b].b.distance2(p))std::swap(a,b);
		nearest_impl(a,p,best,normal);nearest_impl(b,p,best,normal);
	}
public:
	explicit SegmentTree(const std::vector<Segment> &s):segments(s) {
		order.resize(s.size());std::iota(order.begin(),order.end(),0);
		if(!order.empty())build(0,(int)order.size());
	}
	double nearest(V3 p,double radius,const V3 *normal=nullptr) const {
		reach=radius;
		double best=radius*radius;
		if(!nodes.empty())nearest_impl(0,p,best,normal);
		return std::sqrt(best);
	}
};
struct Atlas {
	int width=0,height=0,resolution=0,columns=0;
	double distance=0;
	std::vector<uint8_t> rgba;
	std::array<double,2> uv(int f,int j) const {
		double x=(f%columns)*(resolution+2)+1.5+(j==1?resolution-1:0);
		double y=(f/columns)*(resolution+2)+1.5+(j==2?resolution-1:0);
		return {x/width,y/height};
	}
};
inline bool atlas_geometry(int face_count,int resolution,double distance,Atlas &out){
	out={};
	if(face_count<1||resolution<8||resolution>64||!std::isfinite(distance)||distance<0.0001||distance>10000)return false;
	int stride=resolution+2, max_columns=4096/stride;
	if(face_count>max_columns*max_columns)return false;
	int columns=std::min(max_columns,(int)std::ceil(std::sqrt((double)face_count)));
	int rows=(face_count+columns-1)/columns;
	out.width=columns*stride;out.height=rows*stride;out.columns=columns;out.resolution=resolution;out.distance=distance;
	return true;
}
inline bool bake(const std::vector<Face> &faces,int resolution,double distance,const Features &features,Atlas &out){
	if(features.upward.size()!=faces.size()||features.normals.size()!=faces.size()||!atlas_geometry((int)faces.size(),resolution,distance,out))return false;
	out.rgba.resize((size_t)out.width*out.height*4,255);
	SegmentTree wear(features.exposed),dirt(features.sheltered);
	const int stride=resolution+2;
	for(int f=0;f<(int)faces.size();++f){
		const auto &p=faces[f].p;
		int tx=(f%out.columns)*stride,ty=(f/out.columns)*stride;
		for(int y=0;y<stride;++y)for(int x=0;x<stride;++x){
			// Project padding and the unused half of the square onto the UV simplex.
			// This gives correct bilinear edge taps without borrowing another chart.
			double u=std::max(0.0,(x-1.0)/(resolution-1)),v=std::max(0.0,(y-1.0)/(resolution-1));
			if(u+v>1){double delta=(u+v-1)*0.5;u=std::clamp(u-delta,0.0,1.0);v=1-u;}
			V3 q=p[0]+(p[1]-p[0])*u+(p[2]-p[0])*v;
			size_t i=((size_t)(ty+y)*out.width+tx+x)*4;
			out.rgba[i]=(uint8_t)std::lround(255*std::clamp(wear.nearest(q,distance)/distance,0.0,1.0));
			out.rgba[i+1]=(uint8_t)std::lround(255*std::clamp(dirt.nearest(q,distance,&features.normals[f])/distance,0.0,1.0));
			out.rgba[i+2]=(uint8_t)std::lround(255*features.upward[f]);
			out.rgba[i+3]=255;
		}
	}
	return true;
}
} // namespace mathdot_wear
