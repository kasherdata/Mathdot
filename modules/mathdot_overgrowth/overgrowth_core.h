// SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <unordered_map>
#include <vector>
namespace mathdot_overgrowth {
struct Vec {
 double x=0,y=0,z=0;
 Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
 Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
 Vec operator*(double s)const{return {x*s,y*s,z*s};}
 Vec operator/(double s)const{return *this*(1/s);}
 double dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
 Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double sq()const{return dot(*this);}
 double len()const{return std::sqrt(sq());}
 Vec unit()const{double l=len();return l>1e-12?*this/l:Vec{};}
 bool finite()const{return std::isfinite(x)&&std::isfinite(y)&&std::isfinite(z);}
 double axis(int i)const{return i==0?x:(i==1?y:z);}
};
inline Vec orth(Vec n){return n.cross(std::abs(n.y)<.8?Vec{0,1,0}:Vec{1,0,0}).unit();}
struct Tri {Vec a,b,c,n;};
inline Tri tri(Vec a,Vec b,Vec c){return {a,b,c,(c-a).cross(b-a).unit()};} // Godot clockwise.
inline Vec closest(Vec p,const Tri&t){
 Vec ab=t.b-t.a,ac=t.c-t.a,ap=p-t.a;double d1=ab.dot(ap),d2=ac.dot(ap);
 if(d1<=0&&d2<=0)return t.a;
 Vec bp=p-t.b;double d3=ab.dot(bp),d4=ac.dot(bp);
 if(d3>=0&&d4<=d3)return t.b;
 double vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return t.a+ab*(d1/(d1-d3));
 Vec cp=p-t.c;double d5=ab.dot(cp),d6=ac.dot(cp);
 if(d6>=0&&d5<=d6)return t.c;
 double vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return t.a+ac*(d2/(d2-d6));
 double va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0)return t.b+(t.c-t.b)*((d4-d3)/(d4-d3+d5-d6));
 double s=va+vb+vc;return t.a+ab*(vb/s)+ac*(vc/s);
}
struct Box {
 Vec lo{1e100,1e100,1e100},hi{-1e100,-1e100,-1e100};
 void add(Vec p){lo={std::min(lo.x,p.x),std::min(lo.y,p.y),std::min(lo.z,p.z)};hi={std::max(hi.x,p.x),std::max(hi.y,p.y),std::max(hi.z,p.z)};}
 double dist(Vec p)const{double s=0;for(int i=0;i<3;i++){double v=p.axis(i),d=std::max({lo.axis(i)-v,0.0,v-hi.axis(i)});s+=d*d;}return s;}
};
struct Hit {Vec p,n; double sq=1e100;int id=-1;};
struct BVH {
 struct Node{Box box;int a=0,b=0,l=-1,r=-1;};
 std::vector<Tri> t;std::vector<int> ids;std::vector<Node> nodes;
 int build(int a,int b){
  int idx=int(nodes.size());nodes.push_back({});Box box,centers;
  for(int i=a;i<b;i++){auto &q=t[ids[i]];box.add(q.a);box.add(q.b);box.add(q.c);centers.add((q.a+q.b+q.c)/3);}
  nodes[idx].box=box;nodes[idx].a=a;nodes[idx].b=b;
  if(b-a>8){Vec span=centers.hi-centers.lo;int ax=span.y>span.x?1:0;if(span.z>span.axis(ax))ax=2;
   int mid=(a+b)/2;std::nth_element(ids.begin()+a,ids.begin()+mid,ids.begin()+b,[&](int i,int j){double u=(t[i].a+t[i].b+t[i].c).axis(ax),v=(t[j].a+t[j].b+t[j].c).axis(ax);return u==v?i<j:u<v;});
   int l=build(a,mid),r=build(mid,b);nodes[idx].l=l;nodes[idx].r=r;
  }return idx;
 }
 explicit BVH(std::vector<Tri> triangles):t(std::move(triangles)){for(int i=0;i<int(t.size());i++)if(t[i].n.sq()>.5)ids.push_back(i);if(!ids.empty())build(0,int(ids.size()));}
 void query(int i,Vec p,Hit&h)const{
  const auto &v=nodes[i];if(v.box.dist(p)>h.sq)return;
  if(v.l<0){for(int k=v.a;k<v.b;k++){int j=ids[k];Vec cp=closest(p,t[j]);double d=(cp-p).sq();if(d<h.sq||(d==h.sq&&(h.id<0||j<h.id)))h={cp,t[j].n,d,j};}return;}
  int l=v.l,r=v.r;if(nodes[l].box.dist(p)>nodes[r].box.dist(p))std::swap(l,r);query(l,p,h);query(r,p,h);
 }
 Hit nearest(Vec p)const{Hit h;if(!nodes.empty())query(0,p,h);return h;}
 // Lipschitz certificate: if midpoint clearance minus half segment length is >=r,
 // the ENTIRE centerline segment clears every input triangle. Subdivide otherwise.
 bool clear(Vec a,Vec b,double r,int depth=0)const{
  Vec m=(a+b)*.5;double d=std::sqrt(nearest(m).sq),half=(b-a).len()*.5;
  if(d-half>=r+0.0002)return true;
  if(d<r+0.0002||depth>=10)return false;
  return clear(a,m,r,depth+1)&&clear(m,b,r,depth+1);
 }
};
struct Random {
	uint32_t x;
	explicit Random(uint32_t s) :
			x(s * 2654435761u + 0x6f32a27du) {
		if (!x) {
			x = 1;
		}
		for (int i = 0; i < 8; i++) {
			f();
		}
	}
	double f() {
		x ^= x << 13;
		x ^= x >> 17;
		x ^= x << 5;
		return double(x) / 4294967296.0;
	}
	double range(double a, double b) { return a + (b - a) * f(); }
};

struct Settings {
	double length = 4; // how far the longest stems reach from the start
	double step = .07;
	double radius = .014; // thickest stem
	double upward = .7;
	double branching = .6;
	double density = .7; // how closely stems and leaves cover the surface
	double age = .8;
	double leaf_size = .085;
	double hanging = .5; // how often stems let go and hang
	Vec light{ .3, 1, .4 };
	uint32_t seed = 3;
	int budget = 30000; // triangles of the finest level, everything included
	bool roots = false;
};

// A stem is a row of places. It starts on another stem, except for the first ones.
struct Stem {
	std::vector<Vec> p, n;
	std::vector<double> r; // thickness, filled in at the end
	std::vector<char> held; // on a surface, or hanging free
	int parent = -1, parent_at = 0;
	double from_start = 0; // way back to the start of the plant
	double length = 0;
	int sides = 5;
};

struct Leaf {
	Vec place, x, y, z; // y to the tip, z the upper side; length is the size
	double shade = 1, youth = 0, chance = 0;
};

struct Result {
	std::vector<Stem> stems;
	std::vector<Leaf> leaves;
	int triangles = 0;
	double reach = 0, total_length = 0;
	bool thinned = false;
	const char *error = "";
};

constexpr int LEAF_COST = 12;

inline int stem_cost(const Stem &s) {
	return (int(s.p.size()) - 1) * 2 * s.sides + 2 * (s.sides - 2);
}

inline bool valid(const Settings &s) {
	auto in = [](double v, double a, double b) { return std::isfinite(v) && v >= a && v <= b; };
	return in(s.length, .2, 20) && in(s.step, .03, .4) && in(s.radius, .003, .09) && in(s.upward, 0, 1) && in(s.branching, 0, 1) &&
			in(s.density, 0, 1) && in(s.age, 0, 1) && in(s.leaf_size, .02, .4) && in(s.hanging, 0, 1) && s.light.finite() && s.budget >= 200 && s.budget <= 2000000;
}

// Counts places per cell, so that stems spread into empty ground.
struct Crowd {
	double cell;
	std::unordered_map<uint64_t, std::vector<std::pair<Vec, int>>> cells;
	static uint64_t key(int x, int y, int z) { return (uint64_t(x & 0x1fffff) << 42) | (uint64_t(y & 0x1fffff) << 21) | uint64_t(z & 0x1fffff); }
	int c(double v) const { return int(std::floor(v / cell)); }
	void add(Vec p, int who) { cells[key(c(p.x), c(p.y), c(p.z))].push_back({ p, who }); }
	// How crowded a place is by others: 1 for each one that is right there.
	double at(Vec p, double r, int who) const {
		double sum = 0;
		for (int x = c(p.x - r); x <= c(p.x + r); x++) {
			for (int y = c(p.y - r); y <= c(p.y + r); y++) {
				for (int z = c(p.z - r); z <= c(p.z + r); z++) {
					auto it = cells.find(key(x, y, z));
					if (it == cells.end()) {
						continue;
					}
					for (const auto &q : it->second) {
						const double d = (q.first - p).len();
						if (q.second != who && d < r) {
							sum += 1 - d / r;
						}
					}
				}
			}
		}
		return sum;
	}
};

struct Move {
	Vec p, n;
	bool held = false;
	bool ok = false;
};

// One step along the surface, around its edges and into its corners. The way
// there is checked against every triangle nearby.
inline Move crawl(const BVH &mesh, Vec old, Vec oldn, Vec d, Vec preferred, double ds, double lift_off, double clearance) {
	Move out;
	double best = -1e100;
	static const double angles[] = { 0, .5, -.5, 1.1, -1.1, 1.8, -1.8 };
	static const double lifts[] = { 0, -.85, .85, -1.65, 1.65 };
	const Vec old_surface = mesh.nearest(old).p;
	for (double a : angles) {
		const Vec tdir = preferred * std::cos(a) + oldn.cross(preferred) * std::sin(a);
		for (double lift : lifts) {
			const Hit h = mesh.nearest(old + tdir * ds + oldn * (lift * ds));
			if (h.id < 0 || h.sq > std::pow(ds * 1.45 + lift_off, 2)) {
				continue;
			}
			Vec nn = h.n;
			if (nn.dot(oldn) < -.95) {
				nn = nn * -1; // the back of a thin sheet
			}
			auto consider = [&](Vec q, Vec new_n, double bonus) {
				const Vec delta = q - old;
				const double l = delta.len();
				if (l < ds * .3 || l > ds * 1.85 || delta.dot(d) < -ds * .3) {
					return;
				}
				const double score = delta.dot(preferred) / l * 1.6 + delta.dot(d) / l * .5 - std::abs(l - ds) / ds * .6 + new_n.dot(oldn) * .18 + bonus;
				if (score > best && mesh.clear(old, q, clearance)) {
					best = score;
					out = { q, new_n, true, true };
				}
			};
			consider(h.p + nn * lift_off, nn, 0);
			const double alignment = nn.dot(oldn);
			if (std::abs(alignment) < .92) {
				// Around an edge: the place where both faces meet, if the mesh is there.
				const Vec axis = oldn - nn * alignment;
				const Vec edge = h.p - axis * ((h.p - old_surface).dot(oldn) / axis.sq());
				if (mesh.nearest(edge).sq < 1e-8 && (edge - old_surface).len() < ds * 1.8) {
					consider(edge + (oldn + nn).unit() * lift_off, nn, .65);
				}
			}
		}
		if (a == 0 && best > 1.9) {
			return out; // flat ground
		}
	}
	if (best < .2) {
		out.ok = false;
	}
	return out;
}

inline Result grow(const BVH &mesh, Vec start, Vec authored_normal, Settings s) {
	Result out;
	if (mesh.ids.empty() || !start.finite() || !authored_normal.finite() || !valid(s)) {
		out.error = "A setting is out of range, or there is no surface here.";
		return out;
	}
	const Hit first = mesh.nearest(start);
	if (first.sq > s.step * s.step * 4) {
		out.error = "The start is not on a surface.";
		return out;
	}
	Vec n = first.n;
	if (authored_normal.sq() > .5 && n.dot(authored_normal) < 0) {
		n = n * -1;
	}
	Random rng(s.seed);
	const Vec up{ 0, s.roots ? -1.0 : 1.0, 0 };
	const Vec light = s.light.unit();
	const double spacing = s.leaf_size * (s.roots ? 1.6 : 1) * (2.4 - 1.5 * s.density); // between neighboring stems
	Crowd crowd;
	crowd.cell = std::max(.02, spacing);

	struct Tip {
		int stem;
		Vec d;
		double target, turn = 0, hang = 0, hang_most = 0, next_branch = 0;
		int level = 0;
		int hemmed = 0;
		int wait = 0; // side stems start later, so that the first ones get ahead
	};
	std::vector<Tip> tips;
	auto thickness = [&](int level) { return level == 0 ? s.radius : (level == 1 ? s.radius * .5 : s.radius * .3); };
	auto branch_gap = [&]() { return spacing * rng.range(1.2, 3.2) / std::max(.08, .25 + s.branching); };

	// The first stems fan out from the start.
	const Vec tangent_up = [&]() {
		Vec t = (up - n * up.dot(n)).unit();
		return t.sq() < .5 ? orth(n) : t;
	}();
	const bool level_start = std::abs(n.y) > .9;
	const int trunks = std::max(1, int(std::lround(1 + s.branching * (1 + 5 * s.age))));
	for (int i = 0; i < trunks; i++) {
		const double spread = level_start ? 6.283 * i / trunks : (trunks > 1 ? (double(i) / (trunks - 1) - .5) * 2.5 : 0);
		const double a = spread + rng.range(-.25, .25);
		const Vec d = (tangent_up * std::cos(a) + n.cross(tangent_up) * std::sin(a)).unit();
		Stem st;
		const Vec p = first.p + n * (s.radius * .6 + .003);
		st.p.push_back(p);
		st.n.push_back(n);
		st.held.push_back(1);
		out.stems.push_back(st);
		Tip t;
		t.stem = int(out.stems.size()) - 1;
		t.d = d;
		t.target = s.length * (i == trunks / 2 ? 1 : rng.range(.6, 1));
		t.next_branch = branch_gap();
		tips.push_back(t);
	}
	if (!mesh.clear(out.stems[0].p[0], out.stems[0].p[0] + n * .002, .001)) {
		out.error = "There is no room for a stem here.";
		return out;
	}

	// All tips grow a step in turn, so that they compete for room.
	int segments = 0;
	const int most_segments = std::min(60000, s.budget / (s.roots ? 9 : 20));
	while (!tips.empty() && segments < most_segments) {
		for (size_t i = 0; i < tips.size() && segments < most_segments;) {
			Tip &t = tips[i];
			if (t.wait > 0) {
				t.wait--;
				i++;
				continue;
			}
			Stem &st = out.stems[t.stem];
			const Vec old = st.p.back(), oldn = st.n.back();
			const double way = st.from_start + st.length;
			bool alive = way < t.target - s.step * .3;
			Move move;
			if (alive) {
				t.turn = t.turn * .82 + rng.range(-1, 1) * .22;
				const double thin = thickness(t.level);
				const double lift_off = thin * .6 + .003;
				if (t.hang > 0) {
					// Hanging free: bends down by its own weight.
					const Vec d = (t.d * .8 + Vec{ rng.range(-.16, .16), -.42, rng.range(-.16, .16) }).unit();
					const Vec q = old + d * s.step;
					t.hang += s.step;
					if (t.hang < t.hang_most && mesh.clear(old, q, thin * .5 + .002)) {
						move = { q, oldn, false, true };
					}
				} else {
					const Vec right = oldn.cross(t.d).unit();
					const double feel = spacing * .9;
					const double left_crowd = crowd.at(old + (t.d - right * .8) * feel, feel, t.stem);
					const double right_crowd = crowd.at(old + (t.d + right * .8) * feel, feel, t.stem);
					const double avoid = std::clamp((left_crowd - right_crowd) * .35, -.7, .7);
					const Vec drive = t.d * .9 + up * (s.upward * (t.level ? .18 : .34)) + light * .05 + right * (t.turn + avoid);
					Vec preferred = (drive - oldn * drive.dot(oldn)).unit();
					if (preferred.sq() < .5) {
						preferred = t.d;
					}
					move = crawl(mesh, old, oldn, t.d, preferred, s.step, lift_off, .0015);
					// Over an edge, or under an arch, some let go.
					const bool edge = move.ok && move.n.dot(oldn) < .5 && oldn.y < .5 && move.n.y > .5;
					const bool ceiling = oldn.y < -.5;
					if (!s.roots && (!move.ok || (edge && rng.f() < s.hanging * (t.level ? .6 : .15)) || (ceiling && rng.f() < s.hanging * .12))) {
						t.hang = s.step;
						t.hang_most = rng.range(.15, .25 + s.hanging * 1.3) * std::min(1.0, s.length / 3);
						const Vec d = (t.d * (ceiling ? .25 : .55) + oldn * .55 + Vec{ 0, -.3, 0 }).unit();
						const Vec q = old + d * s.step;
						move.ok = mesh.clear(old, q, .0015);
						move = { q, oldn, false, move.ok };
					}
					if (move.ok && crowd.at(move.p, spacing * .75, t.stem) > (t.level ? .9 : 1.6) && way > spacing * 3) {
						t.hemmed++;
						if (t.hemmed > (t.level ? 3 : 25)) {
							move.ok = false; // no room left here
						}
					} else {
						t.hemmed = 0;
					}
				}
				alive = move.ok;
			}
			if (!alive) {
				tips[i] = tips.back();
				tips.pop_back();
				continue;
			}
			const double l = (move.p - old).len();
			t.d = (move.p - old) / l;
			if (move.held) {
				// Keep the heading on the new face.
				const Vec along = t.d - move.n * t.d.dot(move.n);
				if (along.sq() > .05) {
					t.d = along.unit();
				}
			}
			st.p.push_back(move.p);
			st.n.push_back(move.n);
			st.held.push_back(move.held ? 1 : 0);
			st.length += l;
			segments++;
			crowd.add(move.p, t.stem);
			t.next_branch -= l;
			if (t.next_branch <= 0 && t.hang == 0 && t.level < 4 && s.branching > 0) {
				t.next_branch = branch_gap();
				const double left = t.target - (st.from_start + st.length);
				if (left > s.step * 3) {
					const double side = rng.f() < .5 ? -1 : 1;
					const double a = side * rng.range(.5, 1.25);
					Stem b;
					b.parent = t.stem;
					b.parent_at = int(st.p.size()) - 1;
					b.from_start = st.from_start + st.length;
					b.p.push_back(move.p);
					b.n.push_back(move.n);
					b.held.push_back(1);
					Tip bt;
					bt.stem = int(out.stems.size());
					bt.d = (t.d * std::cos(a) + move.n.cross(t.d) * std::sin(a)).unit();
					bt.level = t.level + 1;
					bt.wait = 12;
					bt.target = b.from_start + left * rng.range(.35, 1);
					bt.next_branch = branch_gap();
					out.stems.push_back(std::move(b)); // may move st and t
					tips.push_back(bt);
				}
			}
			i++;
		}
	}
	if (segments >= most_segments) {
		out.thinned = true;
	}

	// A stem is as thick as what it feeds.
	std::vector<std::vector<double>> feeds(out.stems.size());
	double whole = 0;
	for (size_t i = 0; i < out.stems.size(); i++) {
		feeds[i].assign(out.stems[i].p.size(), 0);
		whole += out.stems[i].length;
	}
	for (int i = int(out.stems.size()) - 1; i >= 0; i--) { // children come after their parents
		Stem &st = out.stems[i];
		for (int k = int(st.p.size()) - 2; k >= 0; k--) {
			feeds[i][k] += feeds[i][k + 1] + (st.p[k + 1] - st.p[k]).len();
		}
		if (st.parent >= 0) {
			feeds[st.parent][st.parent_at] += feeds[i][0];
		}
	}
	const double most_feed = std::max(1e-6, whole / trunks);
	std::vector<Stem> kept;
	int cost = 0;
	for (size_t i = 0; i < out.stems.size(); i++) {
		Stem &st = out.stems[i];
		if (st.p.size() < 2) {
			continue;
		}
		for (size_t k = 0; k < st.p.size(); k++) {
			const double r = .0016 + (s.radius - .0016) * std::min(1.0, std::pow(feeds[i][k] / most_feed, .5)) * (.5 + .5 * s.age);
			st.r.push_back(std::min(r, std::sqrt(mesh.nearest(st.p[k]).sq) + .55 * r));
		}
		st.r.back() *= .4;
		st.sides = st.r[0] > .008 ? 7 : (st.r[0] > .0035 ? 5 : 3);
		out.total_length += st.length;
		out.reach = std::max(out.reach, st.from_start + st.length);
		kept.push_back(st);
		cost += stem_cost(st);
	}
	if (kept.empty()) {
		out.error = "No stem finds a way from here.";
		return out;
	}

	if (!s.roots) {
		// Leaves stand on both sides in turn, overlap like tiles, hang their
		// tips down and turn their faces outwards and to the light.
		Crowd shingles;
		shingles.cell = std::max(.02, s.leaf_size * .7);
		for (const Stem &st : kept) {
			double next = s.leaf_size * rng.range(.2, .6);
			int side = rng.f() < .5 ? -1 : 1;
			double gone = 0;
			for (size_t k = 1; k < st.p.size(); k++) {
				const Vec a = st.p[k - 1], b = st.p[k];
				const double l = (b - a).len();
				while (next <= gone + l) {
					const Vec at = a + (b - a) * ((next - gone) / l);
					const Vec along = (b - a) / l;
					const double to_tip = st.length - next;
					next += s.leaf_size * rng.range(.35, .7) / (.45 + .75 * s.density);
					side = -side;
					const bool held = st.held[k];
					Vec nn = held ? st.n[k] : Vec{ st.n[k].x, 0, st.n[k].z }.unit();
					if (nn.sq() < .5) {
						nn = Vec{ 0, 1, 0 };
					}
					const double grown = std::min(1.0, .35 + to_tip / .6);
					const double size = s.leaf_size * grown * (.65 + .45 * s.age) * rng.range(.7, 1.25);
					const Vec across = nn.cross(along).unit() * side;
					const Vec jitter{ rng.range(-1, 1), rng.range(-1, 1), rng.range(-1, 1) };
					Vec z = (nn * (held ? 1 : .8) + light * .55 + jitter * .38).unit();
					if (held && z.dot(nn) < .35) {
						z = (z + nn * .6).unit();
					}
					const Vec wanted = across * .8 + Vec{ 0, -.75, 0 } + along * .25 + jitter * .2;
					Vec y = (wanted - z * wanted.dot(z)).unit();
					if (y.sq() < .5) {
						y = orth(z);
					}
					const Vec x = y.cross(z).unit();
					const double lift = rng.f();
					Vec place = at + across * (size * rng.range(.15, .5)) + nn * (.006 + size * (.12 + .55 * lift * s.density));
					if (shingles.at(place, s.leaf_size * .7, -1) > 1.2 + 2.2 * s.density) {
						continue; // covered already
					}
					// Out of the wall, if a lobe reaches into it.
					bool free = false;
					for (int round = 0; round < 4 && !free; round++) {
						double deepest = 0;
						for (const Vec &corner : { place, place + y * size, place + x * (size * .55) + y * (size * .3), place - x * (size * .55) + y * (size * .3) }) {
							const Hit h = mesh.nearest(corner);
							if (h.sq < size * size * 1.5) {
								Vec hn = h.n;
								if (held && hn.dot(nn) < -.95) {
									hn = hn * -1;
								}
								deepest = std::max(deepest, .004 - (corner - h.p).dot(hn));
							}
						}
						free = deepest <= 0;
						place = place + nn * (deepest * 1.05);
					}
					if (!free) {
						continue;
					}
					shingles.add(place, 0);
					Leaf leaf;
					leaf.place = place;
					leaf.x = x * size;
					leaf.y = y * size;
					leaf.z = z * size;
					leaf.shade = held ? .35 + .65 * lift : .9;
					leaf.youth = std::clamp(1 - to_tip / .35, 0.0, 1.0);
					leaf.chance = rng.f();
					out.leaves.push_back(leaf);
				}
				gone += l;
			}
		}
	}

	// Over the limit: fewer leaves everywhere, then fewer side stems.
	while (cost > s.budget * (s.roots ? 1.0 : .6) && kept.size() > 1) {
		size_t least = 0;
		double shortest = 1e100;
		for (size_t i = 0; i < kept.size(); i++) {
			if (kept[i].r[0] < shortest) {
				shortest = kept[i].r[0];
				least = i;
			}
		}
		if (kept[least].sides > 3) {
			cost -= stem_cost(kept[least]);
			kept[least].sides = 3;
			cost += stem_cost(kept[least]);
			kept[least].r[0] += 1e-9;
		}
		cost -= stem_cost(kept[least]);
		kept[least] = kept.back();
		kept.pop_back();
		out.thinned = true;
	}
	if (cost > s.budget) {
		for (Stem &st : kept) {
			cost -= stem_cost(st);
			const size_t room = size_t(std::max(2, (s.budget / int(kept.size()) - 2 * (st.sides - 2)) / (2 * st.sides) + 1));
			if (st.p.size() > room) {
				st.p.resize(room);
				st.n.resize(room);
				st.r.resize(room);
				st.held.resize(room);
			}
			cost += stem_cost(st);
		}
		out.thinned = true;
	}
	const int room = std::max(0, (s.budget - cost) / LEAF_COST);
	if (int(out.leaves.size()) > room) {
		std::nth_element(out.leaves.begin(), out.leaves.begin() + room, out.leaves.end(), [](const Leaf &a, const Leaf &b) { return a.chance < b.chance; });
		out.leaves.resize(room);
		out.thinned = true;
	}
	out.stems = std::move(kept);
	out.triangles = cost + int(out.leaves.size()) * LEAF_COST;
	return out;
}
} // namespace mathdot_overgrowth
