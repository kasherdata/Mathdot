// Original combination of own pinned research disk.cpp and joint.cpp.
// Neither source nor native renderer modified. See README.
#define P disk_panes
#define norm disk_norm
#include "disk.cpp"
#undef norm
#undef P
#define main former_joint_main
#include "joint.cpp"
#undef main
#include <chrono>
using Clock=std::chrono::steady_clock;
struct Sun{V s,u,v;double r,Z;};
Sun makeSun(V s,double deg){V u=norm(cross(s,{0,0,1})),v=cross(s,u);double r=tan(deg*acos(-1)/180);return {s,u,v,r,s[1]*acos(-1)/(1+r*r)};}
V rawdir(Sun f,V2 q){return add(f.s,add(mul(f.u,f.r*q.x),mul(f.v,f.r*q.y)));}
double wgeom(Sun f,V2 q){auto d=rawdir(f,q);return d[1]/pow(1+f.r*f.r*dot(q,q),2);}
Line paneLine(P p,Sun f,double h,int axis,double edge){int k=axis?2:0;double a=p[axis]-edge;return {f.r*(a*f.u[1]+h*f.u[k]),f.r*(a*f.v[1]+h*f.v[k]),a*f.s[1]+h*f.s[k]};}
bool inside(Poly const&p,V2 q,double tol=0){for(int j=0;j<(int)p.size();j++)if(cross(sub(p[(j+1)%p.size()],p[j]),sub(q,p[j]))< -tol)return false;return true;}
struct Cell{Poly p;double A=0;V2 M,lo,hi;int id;};
bool setbox(Cell &c){c.lo={1e10,1e10};c.hi={-1e10,-1e10};auto addpt=[&](V2 v){c.lo.x=min(c.lo.x,v.x);c.lo.y=min(c.lo.y,v.y);c.hi.x=max(c.hi.x,v.x);c.hi.y=max(c.hi.y,v.y);};
 for(int i=0;i<(int)c.p.size();i++){V2 a=c.p[i],b=c.p[(i+1)%c.p.size()],d=sub(b,a);if(dot(a,a)<=1+1e-12)addpt(a);double A=dot(d,d),B=dot(a,d),C=dot(a,a)-1,D=B*B-A*C;if(A>1e-28&&D>=0)for(double t:{(-B-sqrt(D))/A,(-B+sqrt(D))/A})if(t>=-1e-12&&t<=1+1e-12)addpt(add(a,mul(d,t)));}
 for(V2 q:vector<V2>{{1,0},{-1,0},{0,1},{0,-1}})if(inside(c.p,q,1e-12))addpt(q);
 if(c.hi.x<c.lo.x||c.hi.y<c.lo.y)return false;
 c.lo.x=max(-1.,c.lo.x-1e-11);c.lo.y=max(-1.,c.lo.y-1e-11);c.hi.x=min(1.,c.hi.x+1e-11);c.hi.y=min(1.,c.hi.y+1e-11);
 double box=(c.hi.x-c.lo.x)*(c.hi.y-c.lo.y);return box>0&&c.A/box>=.06&&c.A<=box+1e-10;
}
struct PlanA{vector<Cell> cells;bool valid=true;int lines=0;double sum=0;};
PlanA planA(P p,Sun f,bool two){
 PlanA o;double kap=f.s[1]-f.r*hypot(f.u[1],f.v[1]);if(kap<=1e-4){o.valid=false;return o;}
 vector<Line> lines;vector<double> edges;for(int i=0;i<=4;i++)edges.push_back(-1.5+.75*i);
 for(int i=0;i<4;i++){edges.push_back(-1.5+.75*(i+.045));edges.push_back(-1.5+.75*(i+.955));}
 sort(edges.begin(),edges.end());
 auto get=[&](double h,double offset,int axis){int k=axis?2:0;double d=axis?0:offset;
   double center=p[axis]+h*f.s[k]/f.s[1]+d;
   double reach=h*f.r*hypot(f.u[k]*f.s[1]-f.s[k]*f.u[1],f.v[k]*f.s[1]-f.s[k]*f.v[1])/(f.s[1]*kap);
   auto j=lower_bound(edges.begin(),edges.end(),center-reach-1e-10);
   for(;j!=edges.end()&&*j<=center+reach+1e-10;j++){auto l=paneLine(p,f,h,axis,*j-d);double h2=hypot(l.a,l.b);if(h2>1e-15&&abs(l.c)<h2+1e-12)lines.push_back(l);}
 };
 get(2,0,0);get(2,0,1);if(two){get(2.35,.17,0);get(2.35,.17,1);}o.lines=lines.size();
 vector<Poly> polys={Poly{{-1,-1},{1,-1},{1,1},{-1,1}}};
 for(auto l:lines){vector<Poly> next;for(auto &x:polys)for(double sg:{-1.,1.}){auto y=clip(x,l,sg);if(y.size()>=3)next.push_back(move(y));}polys=move(next);if(polys.size()>128){o.valid=false;return o;}}
 for(auto &x:polys){auto m=lines.empty()?Moment{acos(-1),{0,0}}:disk(x);if(m.A<=1e-12)continue;V2 c=mul(m.M,1/m.A);if(dot(c,c)>1+1e-9||!inside(x,c,1e-9)){o.valid=false;return o;}
 Cell a;a.p=move(x);a.A=m.A;a.M=m.M;a.id=colorID(p,norm(rawdir(f,c)),two);o.sum+=m.A;
 // Uniform full-disk path bypasses candidate and needs no sampling boxes;
 // positive nonzero cells only. Exact zero tint allows no visibility samples.
 if(dot(tint(a.id),tint(a.id))>0&&!setbox(a)){o.valid=false;return o;}o.cells.push_back(move(a));
 }if(abs(o.sum-acos(-1))>1e-9||o.cells.empty())o.valid=false;return o;
}
struct StatA{long attempts=0,vis=0,bounds=0,lines=0,cells=0,membership=0,fallback=0,uniform=0;};
bool sampleCell(Cell const& c,uint64_t seed,StatA&st,V2&out,bool whole=false){
 V2 lo=whole?V2{-1,-1}:c.lo,hi=whole?V2{1,1}:c.hi;
 for(int k=0;k<128;k++){uint64_t x=mix(seed+0x9e3779b97f4a7c15ULL*(k+1));V2 q={lo.x+(hi.x-lo.x)*rand01(x),lo.y+(hi.y-lo.y)*rand01(x^0x6618b4d92ULL)};st.attempts++;if(dot(q,q)<=1&&inside(c.p,q)){out=q;return true;}}
 return false;
}

bool sampleGroup(PlanA const& R,vector<int>const&G,P p,Sun f,bool two,int id,uint64_t seed,StatA&st,V2&out,bool whole){
 // Each proposal has a constant acceptance density over the UNION,
 // not a per-cell capped secondary rejection following an area draw.
 double total=0;vector<double> box;for(int i:G){auto &c=R.cells[i];double a=(c.hi.x-c.lo.x)*(c.hi.y-c.lo.y);box.push_back(a);total+=a;}
 for(int k=0;k<128;k++){uint64_t x=mix(seed+0x9e3779b97f4a7c15ULL*(k+1));V2 q;st.attempts++;
  if(whole){double rho=sqrt(rand01(x)),phi=2*acos(-1)*rand01(x^0x6618b4d92ULL);q={rho*cos(phi),rho*sin(phi)};if(colorID(p,norm(rawdir(f,q)),two)==id){out=q;return true;}continue;}
  double t=rand01(x)*total;int j=(int)G.size()-1;for(int u=0;u<(int)G.size();u++){t-=box[u];if(t<=0){j=u;break;}}auto &c=R.cells[G[j]];double a=rand01(x^0x6618b4d92ULL),b=rand01(x^0xdc0fd7719ULL);q={c.lo.x+(c.hi.x-c.lo.x)*a,c.lo.y+(c.hi.y-c.lo.y)*b};if(dot(q,q)<=1&&inside(c.p,q)){out=q;return true;}
 }return false;
}
V angularContinuous(P p,Sun f,bool two,bool block,double shift,int B,uint64_t seed){
 V total={};int nr=4,na=B/nr;
 // Continuous equal-area angular strata; importance weight exact cosine Jacobian.
 for(int r=0;r<nr;r++)for(int a=0;a<na;a++){uint64_t x=mix(seed+uint64_t(r*na+a+1)*0x9e3779b97f4a7c15ULL);double rho=sqrt((r+rand01(x))/nr),phi=2*acos(-1)*(a+rand01(x^0x7731b8aULL))/na;V2 q={rho*cos(phi),rho*sin(phi)};V d=norm(rawdir(f,q));if(visible(p,d,shift,block))total=add(total,mul(tint(colorID(p,d,two)),wgeom(f,q)*acos(-1)/(f.Z*B)));}
 return total;
}

struct ReuseDraw{V d;double w;};
static array<vector<vector<ReuseDraw>>,2> tab;
void prepare(Sun f){for(int k=0;k<2;k++){int B=k?32:16,nr=4,na=B/nr;tab[k].clear();for(int l=0;l<64;l++){vector<ReuseDraw>a;for(int r=0;r<nr;r++)for(int j=0;j<na;j++){uint64_t x=mix(uint64_t(l+1)*791923+uint64_t(r*na+j+1)*0x9e3779b97f4a7c15ULL);double rho=sqrt((r+rand01(x))/nr),phi=2*acos(-1)*(j+rand01(x^0x7731b8aULL))/na;V2 q={rho*cos(phi),rho*sin(phi)};a.push_back({norm(rawdir(f,q)),wgeom(f,q)*acos(-1)/(f.Z*B)});}tab[k].push_back(move(a));}}}
V angularReusable(P p,bool two,bool block,double shift,int B,uint64_t seed,int constant=-1){V z={};auto &r=tab[B==32][mix(seed)&63];for(auto a:r)if(visible(p,a.d,shift,block))z=add(z,mul(tint(constant>=0?constant:colorID(p,a.d,two)),a.w));return z;}
V analytic(P p,Sun f,bool two,bool block,double shift,int B,uint64_t seed,StatA&st,bool whole=false,bool reuse=false){
 auto R=planA(p,f,two);st.lines+=R.lines;st.cells+=R.cells.size();
 auto fallback=[&](){st.fallback++;st.vis+=B;return reuse?angularReusable(p,two,block,shift,B,seed^0xef052a741ULL):angularContinuous(p,f,two,block,shift,B,seed^0xef052a741ULL);};
 if(!R.valid)return fallback();
 if(R.cells.size()==1&&R.cells[0].A>acos(-1)-1e-10){st.uniform++;if(dot(tint(R.cells[0].id),tint(R.cells[0].id))==0)return {};st.vis+=B;return reuse?angularReusable(p,two,block,shift,B,seed,R.cells[0].id):angularContinuous(p,f,two,block,shift,B,seed);}
 array<vector<int>,36> G;array<double,36>M{},score{};array<int,36>n{};vector<int> ids;
 for(int i=0;i<(int)R.cells.size();i++){auto &c=R.cells[i];if(dot(tint(c.id),tint(c.id))==0)continue;G[c.id].push_back(i);M[c.id]+=c.A;}
 for(int k=0;k<36;k++)if(M[k]>0){ids.push_back(k);n[k]=1;score[k]=M[k]*sqrt(dot(tint(k),tint(k)));}
 if(ids.size()>size_t(B))return fallback();
 if(ids.empty())return {};
 for(int j=ids.size();j<B;j++){int best=ids[0];double x=-1;for(int k:ids){double m=score[k]*score[k]/(n[k]*(n[k]+1.));if(m>x){x=m;best=k;}}n[best]++;}
 // All geometry-only sampling is completed before any visibility queries;
 // on numerical membership/128-candidate refusal discard plan and use
 // independent ordinary RNG. No visibility-dependent acceptance.
 struct Draw{V d;double w;int id;};vector<Draw> draws;
 for(int k:ids)for(int j=0;j<n[k];j++){uint64_t base=mix(seed^mix(uint64_t(k+5)*0x9e3779b97f4a7c15ULL+j));V2 q;if(!sampleGroup(R,G[k],p,f,two,k,base^0xacc987654ULL,st,q,whole))return fallback();
   V d=norm(rawdir(f,q));if(colorID(p,d,two)!=k){st.membership++;return fallback();}
   draws.push_back({d,M[k]*wgeom(f,q)/(f.Z*n[k]),k});
 }
 V total={};for(auto const&a:draws){st.vis++;if(visible(p,a.d,shift,block))total=add(total,mul(tint(a.id),a.w));}return total;
}
V discrete(P p,Sun f,vector<Atom> const&A,bool two,bool block,double shift,int B,uint64_t seed){
 array<Group,36> G;for(int i=0;i<(int)A.size();i++){int k=colorID(p,A[i].d,two);G[k].w+=A[i].w;G[k].atoms.push_back(i);}vector<int> ids;array<int,36> n{};array<double,36>s{};for(int k=0;k<36;k++)if(G[k].w>0&&dot(tint(k),tint(k))>0){ids.push_back(k);n[k]=1;s[k]=G[k].w*sqrt(dot(tint(k),tint(k)));}
 if(ids.empty())return {};if(ids.size()>size_t(B))return angularContinuous(p,f,two,block,shift,B,seed);
 // Same uniform path ordinary discrete angular sampling; no oracle visibility.
 if(ids.size()==1&&G[ids[0]].w>1.-1e-12){V out={};int N=sqrt(A.size()),nr=4,na=B/nr;vector<Group> a(B);for(int i=0;i<(int)A.size();i++){int j=(A[i].r*nr/N)*na+A[i].a*na/N;a[j].atoms.push_back(i);a[j].w+=A[i].w;}for(int j=0;j<B;j++){int i=pick(a[j],A,rand01(seed+j*1717));if(visible(p,A[i].d,shift,block))out=add(out,mul(tint(ids[0]),a[j].w));}return out;}
 for(int j=ids.size();j<B;j++){int best=ids[0];double x=-1;for(int k:ids){double m=s[k]*s[k]/(n[k]*(n[k]+1.));if(m>x){x=m;best=k;}}n[best]++;}
 V out={};for(int k:ids){int hit=0;for(int j=0;j<n[k];j++){int i=pick(G[k],A,rand01(seed^mix(uint64_t(k+19)*0x9e3779b97f4a7c15ULL+j)));hit+=visible(p,A[i].d,shift,block);}out=add(out,mul(tint(k),G[k].w*hit/n[k]));}return out;
}
V refonly(P p,vector<Atom>const&A,bool two,double shift){V z={};for(auto a:A)if(visible(p,a.d,shift,true))z=add(z,mul(tint(colorID(p,a.d,two)),a.w));return z;}
double rms(Image const&a,Image const&b){double t=0;for(int i=0;i<(int)a.size();i++)for(int k=0;k<3;k++)t+=pow(a[i][k]-b[i][k],2);return sqrt(t/(3*a.size()));}
double ms(Clock::time_point t){return chrono::duration<double,milli>(Clock::now()-t).count();}
int main(int argc,char**argv){assert(argc==2);string out=argv[1];cout<<setprecision(10);
 for(int f=0;f<3;f++){double angle=f?3:.25;V s=norm(f==2?V{.39,1,.11}:V{.35,1,.18});Sun sun=makeSun(s,angle);double move=f==2?.16:0.;bool two=f==2;auto A=disk(s,angle,32);auto R=disk(s,angle,64);const int W=256,H=176;Image truth(W*H),ordinary(W*H),candidate(W*H),grid(W*H),whole(W*H),fixed(W*H),fixedA(W*H);prepare(sun);vector<P> positions;for(int j=0;j<H;j++)for(int i=0;i<W;i++)positions.push_back({-2.5+5*(i+.5)/W,-2+4*(j+.5)/H});
  auto t=Clock::now();for(int k=0;k<W*H;k++)ordinary[k]=angularContinuous(positions[k],sun,two,true,move,16,12345+uint64_t(k)*73471);double oa=ms(t);
  t=Clock::now();StatA st;for(int k=0;k<W*H;k++)candidate[k]=analytic(positions[k],sun,two,true,move,16,12345+uint64_t(k)*73471,st);double ca=ms(t);
  t=Clock::now();StatA stw;for(int k=0;k<W*H;k++)whole[k]=analytic(positions[k],sun,two,true,move,16,12345+uint64_t(k)*73471,stw,true);double cw=ms(t);
  t=Clock::now();for(int k=0;k<W*H;k++)grid[k]=discrete(positions[k],sun,A,two,true,move,16,12345+uint64_t(k)*73471);double cg=ms(t);
  t=Clock::now();for(int k=0;k<W*H;k++)fixed[k]=angularReusable(positions[k],two,true,move,16,12345+uint64_t(k)*73471);double cf=ms(t);
  t=Clock::now();StatA stf;for(int k=0;k<W*H;k++)fixedA[k]=analytic(positions[k],sun,two,true,move,16,12345+uint64_t(k)*73471,stf,false,true);double cfa=ms(t);
  for(int k=0;k<W*H;k++)truth[k]=refonly(positions[k],R,two,move);
  cout<<"scene "<<f<<" RMS angular "<<rms(ordinary,truth)<<" analytic "<<rms(candidate,truth)<<" whole "<<rms(whole,truth)<<" grid "<<rms(grid,truth)<<" CPU_ms angular "<<oa<<" analytic "<<ca<<" whole "<<cw<<" grid "<<cg<<" lines "<<st.lines<<" cells "<<st.cells<<" attempts "<<st.attempts<<" actual_vis "<<st.vis<<" uniform "<<st.uniform<<" fallback "<<st.fallback<<" membership "<<st.membership<<" whole_attempts "<<stw.attempts<<" whole_fallback "<<stw.fallback<<" reusable_RMS "<<rms(fixed,truth)<<" reusable_analytic_RMS "<<rms(fixedA,truth)<<" reusable_CPU_ms "<<cf<<" reusable_analytic_CPU_ms "<<cfa<<"\n";
  save(truth,out+"/truth-"+to_string(f)+".bin");save(ordinary,out+"/angular-"+to_string(f)+".bin");save(candidate,out+"/analytic-"+to_string(f)+".bin");save(grid,out+"/grid-"+to_string(f)+".bin");save(fixed,out+"/reusable-"+to_string(f)+".bin");save(fixedA,out+"/reusable-analytic-"+to_string(f)+".bin");
 }
 // High-resolution independent reference, heldout motion and source changes.
 double e[2][2]={},motion[2]={},massmax=0,meanMaxZ=0;long check=0,samples=0;StatA sa[2];Image prevT,prevA,prevB;
 for(int frame=0;frame<9;frame++){double move=-.08+.02*frame;V s=norm({.35+.004*frame,1,.18-.002*frame});Sun f=makeSun(s,3);auto ref=disk(s,3,128);Image T,A,B;
  for(int i=0;i<160;i++){P p={-.70+(i%2?.04:-.04)+.18*(rand01(i+17)-.5),-.85+1.7*rand01(i+951)};bool two=frame>=5;auto z=refonly(p,ref,two,move);auto a=angularContinuous(p,f,two,true,move,16,999+i*117),b=analytic(p,f,two,true,move,16,999+i*117,sa[0]);auto a2=angularContinuous(p,f,two,true,move,32,999+i*117),b2=analytic(p,f,two,true,move,32,999+i*117,sa[1]);for(int k=0;k<3;k++){e[0][0]+=pow(a[k]-z[k],2);e[0][1]+=pow(b[k]-z[k],2);e[1][0]+=pow(a2[k]-z[k],2);e[1][1]+=pow(b2[k]-z[k],2);}T.push_back(z);A.push_back(a);B.push_back(b);
  if(i<12){auto o=planA(p,f,two);if(o.valid){massmax=max(massmax,abs(o.sum-acos(-1)));check++;for(auto &c:o.cells)if(c.A>.01&&dot(tint(c.id),tint(c.id))>0){V2 sum={};V2 sq={};StatA st;int n=2048;for(int j=0;j<n;j++){V2 q;bool ok=sampleCell(c,mix(uint64_t(frame*1000+i*77+j)+uint64_t(c.id)*719371),st,q);assert(ok);assert(inside(c.p,q)&&dot(q,q)<=1);assert(colorID(p,norm(rawdir(f,q)),two)==c.id);sum=add(sum,q);sq=add(sq,{q.x*q.x,q.y*q.y});samples++;}V2 m=mul(c.M,1/c.A);double zx=abs(sum.x/n-m.x)/sqrt(max(1e-30,(sq.x/n-pow(sum.x/n,2))/n)),zy=abs(sum.y/n-m.y)/sqrt(max(1e-30,(sq.y/n-pow(sum.y/n,2))/n));meanMaxZ=max({meanMaxZ,zx,zy});}}}
  }
  if(frame)for(int i=0;i<160;i++)for(int k=0;k<3;k++){double d=T[i][k]-prevT[i][k];motion[0]+=pow((A[i][k]-prevA[i][k])-d,2);motion[1]+=pow((B[i][k]-prevB[i][k])-d,2);}prevT=std::move(T);prevA=std::move(A);prevB=std::move(B);
 }
 cout<<"motion16 angular "<<sqrt(e[0][0]/(9*160*3))<<" analytic "<<sqrt(e[0][1]/(9*160*3))<<" motion32 angular "<<sqrt(e[1][0]/(9*160*3))<<" analytic "<<sqrt(e[1][1]/(9*160*3))<<" temporal angular "<<sqrt(motion[0]/(8*160*3))<<" analytic "<<sqrt(motion[1]/(8*160*3))<<"\n";
 cout<<"controls valid_plans "<<check<<" area_sum_max "<<massmax<<" membership_samples "<<samples<<" centroid_max_standard_errors "<<meanMaxZ<<" motion16_attempts "<<sa[0].attempts<<" fallback "<<sa[0].fallback<<" motion32_attempts "<<sa[1].attempts<<" fallback "<<sa[1].fallback<<"\n";
 double mRMS=0,mMax=0,zmax=0;long mN=0;int valid=0;
 for(int k=0;k<180;k++){V s=norm({.30+.12*rand01(k+123),1,.08+.14*rand01(k+173)});Sun f=makeSun(s,k%2?3:.25);P p={-.70+.6*(rand01(k+77)-.5),-.85+1.7*rand01(k+951)};bool two=k%3==0;auto o=planA(p,f,two);if(!o.valid)continue;valid++;array<double,36>a{},b{};for(auto &c:o.cells)a[c.id]+=c.A/acos(-1);double z=0;int N=128;
  for(int r=0;r<N;r++)for(int j=0;j<N;j++){double rho=sqrt((r+.5)/N),phi=2*acos(-1)*(j+.5)/N;V2 q={rho*cos(phi),rho*sin(phi)};b[colorID(p,norm(rawdir(f,q)),two)]+=1./(N*N);z+=wgeom(f,q)*acos(-1)/(N*N);}
  for(int i=0;i<36;i++){mRMS+=pow(a[i]-b[i],2);mMax=max(mMax,abs(a[i]-b[i]));mN++;}zmax=max(zmax,abs(z-f.Z));
 }cout<<"mass_controls valid "<<valid<<" class_mass_RMS "<<sqrt(mRMS/mN)<<" class_mass_max "<<mMax<<" exact_normalizer_dense_delta "<<zmax<<"\n";

 long gtests=0,gsamples=0,gfail=0;double gz=0;
 for(int i=0;i<180;i++){V s=norm({.35+.04*rand01(i+899),1,.11+.08*rand01(i+900)});Sun f=makeSun(s,5);P p={-.70+.65*(rand01(i+77)-.5),-.85+1.7*rand01(i+951)};bool two=true;auto o=planA(p,f,two);if(!o.valid)continue;array<vector<int>,36> G;for(int j=0;j<(int)o.cells.size();j++)if(dot(tint(o.cells[j].id),tint(o.cells[j].id))>0)G[o.cells[j].id].push_back(j);
  for(int k=0;k<36;k++)if(G[k].size()>1){double a=0;V2 m={};for(int j:G[k]){a+=o.cells[j].A;m=add(m,o.cells[j].M);}if(a<.01)continue;m=mul(m,1/a);V2 sum={},sq={};int n=0;StatA st;
   for(int j=0;j<2048;j++){V2 q;if(!sampleGroup(o,G[k],p,f,two,k,mix(uint64_t(i*551+j)+uint64_t(k)*801371),st,q,false)){gfail++;continue;}assert(colorID(p,norm(rawdir(f,q)),two)==k);sum=add(sum,q);sq=add(sq,{q.x*q.x,q.y*q.y});n++;gsamples++;}
   if(n<2)continue;gtests++;double zx=abs(sum.x/n-m.x)/sqrt(max(1e-30,(sq.x/n-pow(sum.x/n,2))/n)),zy=abs(sum.y/n-m.y)/sqrt(max(1e-30,(sq.y/n-pow(sum.y/n,2))/n));gz=max({gz,zx,zy});
  }
 }cout<<"union_group_controls groups "<<gtests<<" accepted "<<gsamples<<" capped "<<gfail<<" centroid_max_standard_errors "<<gz<<"\n";

}
