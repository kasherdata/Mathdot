#include "../outfit_stage2_core.h"
#include <iostream>
#include <limits>

namespace of = mathdot_outfit;
namespace qa = mathdot_outfit_stage2;
static int checks = 0, failures = 0;
static void ck(bool q, const char *s) { ++checks; if (!q) { ++failures; std::cerr << "FAIL " << s << '\n'; } }
static bool near(of::V3 a, of::V3 b) { return (a-b).norm() < 1e-11; }

static of::Body body() {
	of::Body b;
	b.positions = {{-1,-1,-1},{1,-1,-1},{1,1,-1},{-1,1,-1},{-1,-1,1},{1,-1,1},{1,1,1},{-1,1,1}};
	b.faces = {{0,2,3},{0,1,2},{4,6,5},{4,7,6},{0,7,4},{0,3,7},{1,6,2},{1,5,6},{0,5,1},{0,4,5},{3,6,7},{3,2,6}};
	b.regions.assign(b.faces.size(), 0);
	b.weights.assign(b.positions.size(), {{0,.75},{1,.25},{0,0},{0,0}});
	return b;
}
static of::Surface patch(const of::Body &b, double h) {
	of::Surface s;
	s.faces = {{0,1,2}};
	for (of::V3 bary : {of::V3{.6,.2,.2},of::V3{.2,.6,.2},of::V3{.2,.2,.6}}) {
		of::Anchor a{2,bary,h,0};
		of::Frame f;
		ck(of::make_frame(b.positions,b.faces[2],f),"valid fixture frame");
		s.positions.push_back(of::anchor_position(b,a,f,bary));
		s.correspondence.push_back({a,-1});
	}
	return s;
}
static of::Options opts(double add = 0) {
	of::Options o;
	o.destination_bind_count = 2;
	o.target_bind_map = {1,0};
	o.target_offset_addition = add;
	return o;
}
static qa::Mesh to_mesh(const of::Body &b) {
	qa::Mesh m;
	m.vertices = b.positions; m.faces = b.faces;
	return m;
}
static qa::Layer layer(const of::Surface &s,const of::FittedSurface &fit,double add,bool chart = true) {
	qa::Layer l;
	l.mesh.vertices = fit.positions; l.mesh.faces = s.faces;
	if (chart) {
		qa::Chart c;
		c.body_face = 2; c.region = 0;
		for (int i=0;i<3;i++) {
			c.bary[i] = s.correspondence[i].anchor.bary;
			c.offset[i] = s.correspondence[i].anchor.offset + add;
		}
		l.charts.push_back(c);
	}
	return l;
}
int main() {
	const of::Body source = body();
	of::Body target = source;
	for (auto &v : target.positions) { v.x *= 1.2; v.y *= .8; v.z *= 1.1; }
	const of::Surface inner = patch(source,.002), outer = patch(source,.004);
	const of::Result base = of::fit(source,target,{inner},{},opts());
	const of::Result raised = of::fit(source,target,{inner},{},opts(.004));
	const of::Result raised_outer = of::fit(source,target,{outer},{},opts(.008));
	ck(base.ok && raised.ok && raised_outer.ok,"target-only candidates fit");
	if (!base.ok || !raised.ok || !raised_outer.ok) { return 1; }
	for(int i=0;i<3;i++) {
		ck(near(raised.surfaces[0].positions[i]-base.surfaces[0].positions[i],{0,0,.004}),"flexible target-only displacement");
		ck(of::same_weights(base.surfaces[0].weights[i],raised.surfaces[0].weights[i]),"skin unchanged by added offset");
	}
	qa::Options q;
	q.body_gap = .005; q.layer_gap = .005; q.chart_gap = .005;
	const auto body_mesh = to_mesh(target);
	const qa::Layer one = layer(inner,raised.surfaces[0],.004), two = layer(outer,raised_outer.surfaces[0],.008);
	ck(!qa::audit_rest(body_mesh,target.regions,{layer(inner,base.surfaces[0],0)},q).ok,"initial thin fit refuses actual clearance");
	auto pass = qa::audit_rest(body_mesh,target.regions,{one,two},q);
	ck(pass.ok && pass.paired_chart_gap_certified,"bounded candidate passes strict paired rest");
	ck(!qa::audit_rest(body_mesh,target.regions,{two,one},q).ok,"reversed paired rest refuses");
	qa::Layer u = one, v = two; u.charts.clear();v.charts.clear();
	ck(!qa::audit_rest(body_mesh,target.regions,{u,v},q).ok,"default uncharted multi refusal unchanged");
	pass = qa::audit_rest(body_mesh,target.regions,{u,v},q,false);
	ck(pass.ok && !pass.paired_chart_gap_certified,"separate geometry-only pose accepts but no order claim");
	pass = qa::audit_rest(body_mesh,target.regions,{v,u},q,false);
	ck(pass.ok && !pass.paired_chart_gap_certified,"pose geometry alone cannot establish order");
	for (auto &p : v.mesh.vertices) { p.z -= .006; }
	ck(!qa::audit_rest(body_mesh,target.regions,{u,v},q,false).ok,"sampled pose overlap refuses without charts");
	qa::Mesh open = body_mesh; open.faces.pop_back();
	std::vector<int> r = target.regions; r.pop_back();
	ck(!qa::audit_rest(open,r,{u},q,false).ok,"invalid sampled body refuses");
	of::Surface bad = inner; bad.positions[0].z += .004;
	ck(!of::fit(source,target,{bad},{},opts(.004)).ok,"adding target offset cannot conceal bad source anchor");
	ck(!of::fit(source,target,{inner},{},opts(-.001)).ok,"negative target offset refused");
	ck(!of::fit(source,target,{inner},{},opts(.101)).ok,"over-limit target offset refused");
	ck(!of::fit(source,target,{inner},{},opts(std::numeric_limits<double>::quiet_NaN())).ok,"nonfinite target offset refused");
	const auto high = patch(source,.74);
	ck(!of::fit(source,target,{high},{},opts(.02)).ok,"total offset bound refused");

	of::Surface rigid;
	rigid.faces={{0,1,2}};
	rigid.positions={{-.02,-.02,1.05},{.02,.02,1.05},{.02,-.02,1.05}};
	const of::RigidGroup group{{2,{.4,.3,.3},.05,0},1};
	rigid.correspondence.assign(3,{group.anchor,0});
	const auto rigid_base = of::fit(source,target,{rigid},{group},opts());
	const auto rigid_raise = of::fit(source,target,{rigid},{group},opts(.008));
	ck(rigid_base.ok && rigid_raise.ok,"explicit separate rigid member target proposal");
	if (rigid_base.ok && rigid_raise.ok) {
		for(int i=0;i<3;i++) {
			ck(near(rigid_raise.surfaces[0].positions[i]-rigid_base.surfaces[0].positions[i],{0,0,.008}),"rigid whole group translates along anchor normal");
			ck(rigid_raise.surfaces[0].weights[i]==of::Weights{{0,1.0}},"rigid member one mapped bind");
			for(int j=0;j<3;j++) ck(std::abs((rigid_raise.surfaces[0].positions[i]-rigid_raise.surfaces[0].positions[j]).norm()-(rigid.positions[i]-rigid.positions[j]).norm())<1e-12,"rigid distances preserved");
		}
	}
	std::cout << "OUTFIT_STAGE2B_CORE checks=" << checks << " failures=" << failures << '\n';
	return failures ? 1 : 0;
}
