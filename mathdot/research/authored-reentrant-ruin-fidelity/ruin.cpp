#define main prior_carve_main
#include "carve.cpp"
#undef main
// Original VIRTUAL stone art only. Analytic constructive solid author source and independent sampled mesh.
struct Plane{V n;double d;};struct Cut{V c,r;double cs,sn;bool macro;};struct Block{V c,h;vector<Plane>pl;vector<Cut>cuts;};
vector<Block> blocks;mt19937 rng(71071);double rand01(){return double(rng())/4294967296.;}
V neg(V a){return a*-1;}
void add(Block&b,V p,V r,double a,bool macro){b.cuts.push_back({b.c+p,r,cos(a),sin(a),macro});}
void make_blocks(){
 for(int id=0;id<2;id++){
  Block b;b.c={id*.035,id*.012,id*.28-.14};b.h={.195,.114,.125};double bevel=.006;
  for(int j=0;j<3;j++)for(int sign:{-1,1}){V n={};if(j==0)n.x=sign;if(j==1)n.y=sign;if(j==2)n.z=sign;double d=j==0?b.h.x:j==1?b.h.y:b.h.z;b.pl.push_back({n,d+n.dot(b.c)});}
  for(int ax=0;ax<3;ax++)for(int ay=ax+1;ay<3;ay++)for(int s:{-1,1})for(int t:{-1,1}){
   double h[3]={b.h.x,b.h.y,b.h.z},a[3]={};a[ax]=s;a[ay]=t;V n=V{a[0],a[1],a[2]}.unit();double d=(h[ax]+h[ay]-bevel)/sqrt(2.);b.pl.push_back({n,d+n.dot(b.c)});
  }
  add(b,{.180,-.111,.115},{.060,.061,.044},.3,true);
  add(b,{-.184,-.100,-.113},{.048,.044,.036},-.5,true);
  add(b,{.185,.035,.091},{.038,.044,.039},.8,true);
  // Reentrant pocket has a smaller mouth than its interior; two touching chipped cavities.
  add(b,{.056,-.065,.023},{.056,.060,.047},.25,true);
  add(b,{.105,-.087,.047},{.036,.039,.025},-.6,true);
  // Narrow connected fissure winding behind the lip, actual subtraction geometry.
  for(int j=0;j<9;j++){double t=j/8.;add(b,{-.025-.135*t,-.103+.012*sin(6*t),.012+.084*t+.008*sin(13*t)},{.016+.008*(1-t),.022,.008+.003*sin(3*t)},.55+.25*sin(j),true);}
  for(int j=0;j<5;j++){double t=j/4.;add(b,{-.067+.044*t,-.106,.045+.066*t},{.009,.020,.014},-.3,true);}
  // Authored fine pitting and irregular flaked edges, no physical fracture model.
  for(int j=0;j<80;j++){
   double x=(rand01()-.5)*.37,z=(rand01()-.5)*.23;
   double p=.0025+.0065*pow(rand01(),2),depth=.003+.007*pow(rand01(),2);
   add(b,{x,-.113+.0025*rand01(),z},{p,depth,p*(.6+.9*rand01())},2*PI*rand01(),false);
  }
  for(int j=0;j<22;j++){
   double t=rand01(),r=.004+.009*rand01();int s=j%2?1:-1;
   add(b,{s*(.188-.008*rand01()),-.109+.02*rand01(),-.116+.232*t},{r,r*1.7,r*.8},2*PI*rand01(),false);
  }
  for(int j=0;j<12;j++){
   double t=j/11.;
   add(b,{.12-.09*t,-.108+.003*sin(13*t),-.085+.038*t+.005*cos(10*t)},{.006,.009,.0035},-.5,false);
  }
  blocks.push_back(b);
 }
}
struct Hit{double t=1e30;V n;int block=-1,cut=-1;bool on()const{return t<1e20;}};
bool clipblock(const Block&b,V e,V d,double &a,double &z,V &na,V &nz){
 a=-1e30;z=1e30;
 for(auto p:b.pl){double v=p.n.dot(d),q=p.d-p.n.dot(e);if(abs(v)<1e-14){if(q<0)return false;continue;}
  double t=q/v;if(v<0){if(t>a){a=t;na=p.n;}}else if(t<z){z=t;nz=p.n;}if(a>z)return false;}
 return z>0;
}
V cutlocal(const Cut&c,V q){q=q-c.c;return{(q.x*c.cs+q.z*c.sn)/c.r.x,q.y/c.r.y,(-q.x*c.sn+q.z*c.cs)/c.r.z};}
V cutdir(const Cut&c,V d){return{(d.x*c.cs+d.z*c.sn)/c.r.x,d.y/c.r.y,(-d.x*c.sn+d.z*c.cs)/c.r.z};}
V cutnormal(const Cut&c,V q){V p=cutlocal(c,q);V n={p.x/c.r.x,p.y/c.r.y,p.z/c.r.z};return neg(V{n.x*c.cs-n.z*c.sn,n.y,n.x*c.sn+n.z*c.cs}.unit());}
bool clipcut(const Cut&c,V e,V d,double &lo,double &hi){
 V q=cutlocal(c,e),v=cutdir(c,d);double a=v.dot(v),b=q.dot(v),cc=q.dot(q)-1,disc=b*b-a*cc;if(disc<0||a<1e-30)return false;
 double x=sqrt(max(0.,disc));lo=(-b-x)/a;hi=(-b+x)/a;return hi>0;
}
// Analytic ray first solid interval: convex box minus union of ellipsoid intervals.
Hit trace(V e,V d,bool macro=false,double maxt=1e30,bool base=false){
 Hit out;
 for(int i=0;i<(int)blocks.size();i++){
  auto&b=blocks[i];double lo,hi;V nl,nh;if(!clipblock(b,e,d,lo,hi,nl,nh))continue;
  lo=max(lo,1e-7);hi=min({hi,maxt,out.t});if(lo>=hi)continue;
  vector<array<double,3>> intervals;
  if(!base)for(int j=0;j<(int)b.cuts.size();j++){auto&c=b.cuts[j];if(macro&&!c.macro)continue;double a,z;if(clipcut(c,e,d,a,z)&&z>lo&&a<hi)intervals.push_back({a,z,double(j)});}
  sort(intervals.begin(),intervals.end());double t=lo;int last=-1;
  for(auto a:intervals){if(a[0]>t)break;if(a[1]>t){t=a[1];last=int(a[2]);}if(t>=hi)break;}
  if(t<hi&&t<out.t){out.t=t;out.block=i;out.cut=last;out.n=last<0?nl:cutnormal(b.cuts[last],e+d*t);}
 }
 return out;
}
struct Fval{double s;V n;int block,cut;};
Fval field3(V p,bool macro=false,bool base=false){
 Fval o{1e30,{},-1,-1};for(int i=0;i<(int)blocks.size();i++){
  auto&b=blocks[i];double s=-1e30;V n;int id=-1;for(auto pl:b.pl){double x=pl.n.dot(p)-pl.d;if(x>s){s=x;n=pl.n;}}
  if(!base && s<.006){
   for(int j=0;j<(int)b.cuts.size();j++){auto&c=b.cuts[j];if(macro&&!c.macro)continue;
    V v=p-c.c;double r=max({c.r.x,c.r.y,c.r.z})+.009;if(abs(v.x)>r||abs(v.y)>r||abs(v.z)>r)continue;
    double q=(1-cutlocal(c,p).len())*min({c.r.x,c.r.y,c.r.z});if(q>s){s=q;n=cutnormal(c,p);id=j;}
   }
  }
  if(s<o.s)o={s,n,i,id};
 }return o;
}

vector<pair<double,double>> intervals(V e,V d,double maxt,bool macro=false){
 vector<pair<double,double>> result;
 for(auto &b:blocks){
  double lo,hi;V na,nz;if(!clipblock(b,e,d,lo,hi,na,nz))continue;lo=max(lo,0.);hi=min(hi,maxt);if(lo>=hi)continue;
  vector<pair<double,double>> cut;
  V p0=e+d*lo,p1=e+d*hi;
  for(auto&c:b.cuts){
   if(macro&&!c.macro)continue;
   double rr=max({c.r.x,c.r.y,c.r.z});
   if(max(p0.x,p1.x)<c.c.x-rr||min(p0.x,p1.x)>c.c.x+rr||max(p0.y,p1.y)<c.c.y-rr||min(p0.y,p1.y)>c.c.y+rr||max(p0.z,p1.z)<c.c.z-rr||min(p0.z,p1.z)>c.c.z+rr)continue;
   double a,z;if(clipcut(c,e,d,a,z)&&z>lo&&a<hi)cut.push_back({max(a,lo),min(z,hi)});
  }
  sort(cut.begin(),cut.end());double cur=lo;
  for(auto[a,b]:cut){if(a>cur)result.push_back({cur,a});cur=max(cur,b);}
  if(cur<hi)result.push_back({cur,hi});
 }
 sort(result.begin(),result.end());vector<pair<double,double>> merged;
 for(auto x:result){if(merged.empty()||x.first>merged.back().second)merged.push_back(x);else merged.back().second=max(merged.back().second,x.second);}
 return merged;
}
vector<double> internal_roots(V a,V b,bool macro=false){
 auto in=intervals(a,b-a,1.,macro);vector<double> roots;for(auto q:in){if(q.first>1e-10&&q.first<1-1e-10)roots.push_back(q.first);if(q.second>1e-10&&q.second<1-1e-10)roots.push_back(q.second);}return roots;
}

struct MeshStats{long long edges_bad=0,verts=0,tris=0,root_accept=0,root_refuse=0,zero_faces=0,rollback=0;};
pair<Mesh,MeshStats> extract(double h,bool macro=false,bool rooted=false){
 // Canonical tetrahedra per cell; common grid-edge vertex cache gives exact same vertex on shared faces.
 V origin={-.23537,-.14531,-.29543};int nx=ceil(.50/h),ny=ceil(.31/h),nz=ceil(.59/h);
 int X=nx+1,Y=ny+1,Z=nz+1;size_t count=size_t(X)*Y*Z;vector<float> s(count);auto id=[&](int i,int j,int k){return (i*Y+j)*Z+k;};
 auto p=[&](int n){int k=n%Z,j=n/Z%Y,i=n/(Y*Z);return origin+V{i*h,j*h,k*h};};
 for(size_t i=0;i<count;i++)s[i]=float(field3(p(i),macro).s);
 Mesh m;MeshStats st;vector<V> linearP;unordered_map<uint64_t,int> cache;cache.reserve(800000);
 const int tet[6][4]={{0,1,3,7},{0,3,2,7},{0,2,6,7},{0,6,4,7},{0,4,5,7},{0,5,1,7}};
 auto vert=[&](int a,int b){if(a>b)swap(a,b);uint64_t key=(uint64_t(a)<<32)|uint32_t(b);auto it=cache.find(key);if(it!=cache.end())return it->second;double t=double(s[a])/(double(s[a])-double(s[b]));double tl=t;if(rooted){auto roots=internal_roots(p(a),p(b),macro);if(roots.size()==1){t=roots[0];st.root_accept++;}else st.root_refuse++;}V q=p(a)+(p(b)-p(a))*t;int k=m.p.size();m.p.push_back({q,0,0});linearP.push_back(p(a)+(p(b)-p(a))*tl);cache[key]=k;return k;};
 for(int i=0;i<nx;i++)for(int j=0;j<ny;j++)for(int k=0;k<nz;k++){
  int v[8]={id(i,j,k),id(i+1,j,k),id(i,j+1,k),id(i+1,j+1,k),id(i,j,k+1),id(i+1,j,k+1),id(i,j+1,k+1),id(i+1,j+1,k+1)};
  int mask=0;for(int a=0;a<8;a++)mask|=(s[v[a]]<0)<<a;if(mask==0||mask==255)continue;
  for(auto tt:tet){int a[4]={v[tt[0]],v[tt[1]],v[tt[2]],v[tt[3]]};int negs=0;V cen0={},cen1={};for(int j=0;j<4;j++){if(s[a[j]]<0){negs++;cen0=cen0+p(a[j]);}else cen1=cen1+p(a[j]);}if(negs==0||negs==4)continue;
   V N=(cen1/(4-negs)-cen0/negs).unit();vector<int> q;for(int u=0;u<4;u++)for(int w=u+1;w<4;w++)if((s[a[u]]<0)!=(s[a[w]]<0))q.push_back(vert(a[u],a[w]));
   V cen={};for(int x:q)cen=cen+linearP[x];cen=cen/q.size();V A=(linearP[q[0]]-cen).unit(),B=N.cross(A).unit();
   sort(q.begin(),q.end(),[&](int x,int y){V X=linearP[x]-cen,Y=linearP[y]-cen;return atan2(X.dot(B),X.dot(A))<atan2(Y.dot(B),Y.dot(A));});
   for(int w=1;w+1<(int)q.size();w++){array<int,3> z={q[0],q[w],q[w+1]};V vv=(linearP[z[1]]-linearP[z[0]]).cross(linearP[z[2]]-linearP[z[0]]);if(vv.len()<1e-16)st.zero_faces++;if(vv.dot(N)<0)swap(z[1],z[2]);m.t.push_back(z);}
  }
 }
 if(rooted){
  // Keep exactly baseline connectivity/winding. Root vertices remain on canonical edges.
  // If any moved triangle reverses relative to its nondegenerate linear baseline, rollback
  // all modified vertices in that triangle globally, then recheck all incident triangles.
  bool again=true;while(again){again=false;for(auto t:m.t){V A=(linearP[t[1]]-linearP[t[0]]).cross(linearP[t[2]]-linearP[t[0]]),B=(m.p[t[1]].p-m.p[t[0]].p).cross(m.p[t[2]].p-m.p[t[0]].p);if(A.dot(B)<=0||B.len()<1e-16){for(int v:t)if((m.p[v].p-linearP[v]).len()>0){m.p[v].p=linearP[v];st.rollback++;again=true;}}}}
 }
 st.verts=m.p.size();st.tris=m.t.size();unordered_map<uint64_t,pair<int,int>> edges;edges.reserve(m.t.size()*2);
 for(auto t:m.t)for(int j=0;j<3;j++){int a=t[j],b=t[(j+1)%3];auto &q=edges[(uint64_t(min(a,b))<<32)|uint32_t(max(a,b))];q.first++;q.second+=a<b?1:-1;}
 for(auto q:edges)st.edges_bad+=q.second.first!=2||q.second.second!=0;
 return {move(m),st};
}
Img truth(Cam c,bool macro=false,bool base=false,bool depth=false){Img im(c.n);for(int y=0;y<c.n;y++)for(int x=0;x<c.n;x++){V d=ray(c,x,y);Hit h=trace(c.eye,d,macro,1e30,base);if(!h.on())continue;Pixel p;p.p=c.eye+d*h.t;p.z=(p.p-c.eye).dot(c.z);p.n=h.n;p.u=h.block;p.v=h.cut;im.a[y*c.n+x]=p;}return im;}
Hit front(V p){return trace({p.x,-.4,p.z},{0,1,0});}
Img normalmap(Img a){for(auto&p:a.a)if(p.on()&&p.n.y<-.2){Hit h=front(p.p);if(h.on()){p.n=h.n;p.v=h.cut;}}return a;}
Img flatpom(Cam c,const Img&mask){Img a=mask;for(int y=0;y<c.n;y++)for(int x=0;x<c.n;x++){int id=y*c.n+x;Pixel p=mask.a[id];if(!p.on()||p.n.y>=-.2)continue;V d=ray(c,x,y);if(d.y<=1e-8)continue;
 double t0=(-.137-c.eye.y)/d.y,te=min((p.p-c.eye).len()+.13, (.08-c.eye.y)/d.y);if(te<=t0)continue;
 double last=t0,sgn=-1;auto ff=[&](double t){V q=c.eye+d*t;Hit h=front(q);return h.on()?q.y-(-.4+h.t):-1.;};sgn=ff(t0);
 for(int j=1;j<=64;j++){double t=t0+(te-t0)*j/64.,z=ff(t);if(z>=0&&sgn<0){double A=last,B=t;for(int u=0;u<10;u++){double k=(A+B)*.5;if(ff(k)>=0)B=k;else A=k;}V q=c.eye+d*((A+B)*.5);Hit h=front(q);if(h.on()){p.p=q;p.z=(q-c.eye).dot(c.z);p.n=h.n;p.u=h.block;p.v=h.cut;a.a[id]=p;}break;}last=t;sgn=z;}
 }return a;}
vector<V> shadeR(const Img&a,Cam c,Cam lc,const Img&sm,bool meshNormal=false,bool oracle=false){
 vector<V> out;out.reserve(a.a.size());for(auto p:a.a){if(!p.on()){out.push_back({.027,.035,.046});continue;}
  if(meshNormal){auto q=field3(p.p);p.n=q.n;p.u=q.block;p.v=q.cut;}
  V n=p.n;if(n.dot(c.eye-p.p)<0)n=neg(n);V L=(lc.eye-p.p).unit(),Vv=(c.eye-p.p).unit(),hh=(L+Vv).unit();double nd=max(0.,n.dot(L)),nH=max(0.,n.dot(hh));
  V q=p.p;if(oracle&&n.y<-.05){auto h=front(p.p);if(h.on())q.y=-.4+h.t;}
  double vis=shadow(sm,lc,q),grain=.45*sin(395*p.p.x+622*p.p.z+312*p.p.y)+.25*sin(712*p.p.x-528*p.p.z)+.3*sin(1190*p.p.z+490*p.p.y);
  double strata=.5*sin(65*p.p.z+9*sin(17*p.p.x))+.3*sin(92*p.p.x+44*p.p.z);
  V al=V{.47,.40,.30}*(1+.11*grain+.07*strata);if(p.v>=0)al=al*1.07;
  double strength=1.3/(.45+3*(lc.eye-p.p).dot(lc.eye-p.p));double light=nd*vis*strength;
  out.push_back(al*(.11+light)+V{1,.88,.68}*(.025*pow(nH,18)*light));
 }return out;
}
void metric(string tag,int tris,Img const&r,Img const&a,vector<V>const&C,vector<V>const&Q,int ci,int fr){
 long long uni=0,diff=0,both=0,ref=0;double depth=0,im=0,sh=0;vector<double> ang;
 for(size_t i=0;i<r.a.size();i++){auto x=r.a[i],y=a.a[i];bool b=x.on(),c=y.on();uni+=b||c;diff+=b!=c;ref+=b;double ee=(C[i]-Q[i]).dot(C[i]-Q[i])/3;im+=ee;if(b&&c){both++;depth+=(x.z-y.z)*(x.z-y.z);sh+=ee;ang.push_back(acos(clamp(x.n.dot(y.n),-1.,1.))*180/PI);}}
 double p95=0;if(ang.size()){int i=.95*(ang.size()-1);nth_element(ang.begin(),ang.begin()+i,ang.end());p95=ang[i];}
 printf("%d %d %s %d %lld %.9g %.9g %.9g %.9g %.9g\n",ci,fr,tag.c_str(),tris,ref,double(diff)/max(1LL,uni),sqrt(depth/max(1LL,both)),p95,sqrt(sh/max(1LL,both)),sqrt(im/r.a.size()));fflush(stdout);
}
 #ifndef RUIN_NO_MAIN
int main(int argc,char**argv){
 string out=argv[1];make_blocks();vector<pair<Mesh,MeshStats>> meshes;for(double h:{.009,.0045,.00225}){auto m=extract(h);printf("mesh %.8g %lld %lld %lld\n",h,m.second.verts,m.second.tris,m.second.edges_bad);fflush(stdout);meshes.push_back(move(m));}
 Cam lc=camera({.36,-.48,.49},{0,0,.02},768,510);auto sr=truth(lc,false,false,true),sb=truth(lc,true,true,true),sm=truth(lc,true,false,true);vector<Img> shadows;for(auto&m:meshes)shadows.push_back(raster(m.first,lc,true));
 for(int ci=0;ci<3;ci++)for(int fr=0;fr<3;fr++){
  V eyes[]={{.57,-.72,.28},{.32,-.38,.19},{.59,-.28,.23}};
  V targets[]={{0,0,.01},{.07,-.075,.17},{.14,-.07,.14}};
  double f[]={290,360,350};double a=(fr-1)*.022;V e=eyes[ci];e={e.x*cos(a)-e.y*sin(a),e.x*sin(a)+e.y*cos(a),e.z};Cam C=camera(e,targets[ci],W,f[ci]);
  auto r=truth(C);auto Rc=shadeR(r,C,lc,sr);map<string,Img> I;map<string,vector<V>> Q;map<string,int> T;
  auto base=truth(C,true,true),macro=truth(C,true);
  I.emplace("normal",normalmap(base));Q["normal"]=shadeR(I.at("normal"),C,lc,sb);T["normal"]=0;
  I.emplace("macro_boolean",macro);Q["macro_boolean"]=shadeR(macro,C,lc,sm);T["macro_boolean"]=0;
  I.emplace("macro_normal",normalmap(macro));Q["macro_normal"]=shadeR(I.at("macro_normal"),C,lc,sm);T["macro_normal"]=0;
  I.emplace("pom64",flatpom(C,macro));Q["pom64"]=shadeR(I.at("pom64"),C,lc,sr,true,true);T["pom64"]=0;
  auto clip=r;auto cc=Rc;for(size_t i=0;i<clip.a.size();i++)if(!macro.a[i].on()){clip.a[i]=Pixel{};cc[i]={.027,.035,.046};}
  I.emplace("clipped_oracle",move(clip));Q["clipped_oracle"]=cc;T["clipped_oracle"]=0;
  for(int j=0;j<3;j++){string name="mesh"+to_string(j);auto im=raster(meshes[j].first,C);Q[name]=shadeR(im,C,lc,shadows[j],true);for(auto&p:im.a)if(p.on())p.n=field3(p.p).n;I.emplace(name,move(im));T[name]=meshes[j].second.tris;}
  for(auto&[k,v]:I){metric(k,T[k],r,v,Rc,Q[k],ci,fr);if(fr==1)save(out+"/view"+to_string(ci)+"."+k+".ppm",Q[k],W);}
  if(fr==1)save(out+"/view"+to_string(ci)+".ref.ppm",Rc,W);
 }
}

#endif
