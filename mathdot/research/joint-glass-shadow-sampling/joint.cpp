// Original standalone CPU finite directional disk colored visibility study.
#include <array>
#include <vector>
#include <cmath>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <cassert>
#include <cstdint>
#include <chrono>
using namespace std;using V=array<double,3>;using P=array<double,2>;
V add(V a,V b){for(int k=0;k<3;k++)a[k]+=b[k];return a;}V mul(V a,double s){for(double &v:a)v*=s;return a;}
double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}V norm(V a){return mul(a,1/sqrt(dot(a,a)));}V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
uint64_t mix(uint64_t x){x^=x>>30;x*=0xbf58476d1ce4e5b9ULL;x^=x>>27;x*=0x94d049bb133111ebULL;return x^(x>>31);}
double rand01(uint64_t x){return (mix(x)>>11)*0x1.0p-53;}
struct Atom{V d;double w;int r,a;};
vector<Atom> disk(V s,double angle,int N){vector<Atom> A;V u=norm(cross(s,{0,0,1})),v=cross(s,u);double rad=tan(angle*acos(-1)/180.),sum=0;
 for(int r=0;r<N;r++)for(int a=0;a<N;a++){double rho=sqrt((r+.5)/N),phi=2*acos(-1)*(a+.5)/N;V q=add(s,add(mul(u,rad*rho*cos(phi)),mul(v,rad*rho*sin(phi))));double inv=1/sqrt(dot(q,q));V d=mul(q,inv);double w=inv*inv*inv*d[1];sum+=w;A.push_back({d,w,r,a});}
 for(auto &a:A)a.w/=sum;return A;}
const vector<V> palette={{0,0,0},{.79,.10,.05},{.05,.18,.75},{.13,.62,.10},{.72,.52,.06},{1,1,1}};
int pane(P p,V d,double h,double offset=0){double x=(p[0]+h*d[0]/d[1]+offset)/3+.5,z=(p[1]+h*d[2]/d[1])/3+.5;if(x<0||x>=1||z<0||z>=1)return 5;double X=4*x,Z=4*z;int i=floor(X),j=floor(Z);double a=X-i,b=Z-j;if(a<.045||a>.955||b<.045||b>.955)return 0;return 1+(i+3*j)%4;}
int colorID(P p,V d,bool two){int i=pane(p,d,2);if(!two)return i*6+5;return i*6+pane(p,d,2.35,.17);}
V tint(int k){V a=palette[k/6],b=palette[k%6];for(int i=0;i<3;i++)a[i]*=b[i];return a;}
bool visible(P p,V d,double move,bool blocker){if(!blocker)return true;double x=p[0]+d[0]/d[1],z=p[1]+d[2]/d[1];bool b1=x>=-.35+move&&x<=.28+move&&z>=-.57&&z<=.57;double x2=p[0]+1.4*d[0]/d[1],z2=p[1]+1.4*d[2]/d[1];bool b2=x2>=-.83&&x2<=-.77&&z2>=-.35+move&&z2<=.60+move;return !(b1||b2);}
struct Group{double w=0;vector<int> atoms;};
int pick(Group const&g,vector<Atom> const&A,double u){double t=u*g.w,s=0;for(int i:g.atoms){s+=A[i].w;if(s>=t)return i;}return g.atoms.back();}
struct Eval{V truth={},mu={},product={},angular={},color={},cv={},mid={},lo={},hi={},looseLo={},looseHi={};double v=0;int groups=0,queries=0;bool supported=true,gate=false,looseGate=false;};
double maxdiff(V a,V b){double e=0;for(int k=0;k<3;k++)e=max(e,abs(a[k]-b[k]));return e;}
Eval eval(P p,vector<Atom> const&A,int N,double move,bool two,bool blocker,int budget,uint64_t seed){
 Eval out;array<Group,36> G;int nr=budget==16?4:4,na=budget/nr;vector<Group> angular(nr*na),paired(nr*(na/2));vector<V> cm(paired.size());vector<int> ids(A.size());
 for(int i=0;i<(int)A.size();i++){auto a=A[i];int id=colorID(p,a.d,two);ids[i]=id;auto &g=G[id];g.w+=a.w;g.atoms.push_back(i);int j=(a.r*nr/N)*na+(a.a*na/N);angular[j].w+=a.w;angular[j].atoms.push_back(i);V c=tint(id);int pairidx=(a.r*nr/N)*(na/2)+(a.a*(na/2)/N);paired[pairidx].w+=a.w;paired[pairidx].atoms.push_back(i);cm[pairidx]=add(cm[pairidx],mul(c,a.w));out.mu=add(out.mu,mul(c,a.w));if(visible(p,a.d,move,blocker)){out.truth=add(out.truth,mul(c,a.w));out.v+=a.w;}}
 out.product=mul(out.mu,out.v); // exact visibility marginal ORACLE only.
 // Strong ordinary joint angular stratification, actual color and actual
 // opaque visibility from the same sampled direction; no marginal oracle.
 for(int j=0;j<(int)angular.size();j++){auto &g=angular[j];int i=pick(g,A,rand01(seed+0x9e3779b97f4a7c15ULL*(j+1)));if(visible(p,A[i].d,move,blocker))out.angular=add(out.angular,mul(tint(ids[i]),g.w));}
 // Cross-fit unbiased two-ray control variate. Exact authored local color
 // means are known; independent paired directions supply actual opaque visibility.
 for(int j=0;j<(int)paired.size();j++){auto &g=paired[j];int i=pick(g,A,rand01(seed^mix(111111ULL+j*2))),k=pick(g,A,rand01(seed^mix(111112ULL+j*2)));double a=visible(p,A[i].d,move,blocker),b=visible(p,A[k].d,move,blocker);V x=tint(ids[i]),y=tint(ids[k]);out.cv=add(out.cv,add(mul(cm[j],.5*(a+b)),mul(add(x,mul(y,-1)),.5*g.w*(a-b))));}
 // Tight deterministic interval conditional on actual exact v. For each
 // channel rearrange visibility mass to lowest/highest available tint.
 // The sampled geometry's visibility is NOT used beyond oracle total.
 for(int k=0;k<3;k++){vector<pair<double,double>> groups;for(int j=0;j<36;j++)if(G[j].w>0)groups.push_back({tint(j)[k],G[j].w});sort(groups.begin(),groups.end());auto extremum=[&](double vis,bool rev){double l=vis,s=0;for(int i=0;i<(int)groups.size();i++){auto [t,w]=groups[rev?(int)groups.size()-1-i:i];double a=min(w,max(0.,l));s+=a*t;l-=a;}return s;};out.lo[k]=extremum(out.v,false);out.hi[k]=extremum(out.v,true);
 out.looseLo[k]=extremum(max(0.,out.v-.02),false);out.looseHi[k]=extremum(min(1.,out.v+.02),true);out.mid[k]=.5*(out.lo[k]+out.hi[k]);assert(out.truth[k]>=out.lo[k]-1e-11 && out.truth[k]<=out.hi[k]+1e-11);}
 out.gate=maxdiff(out.lo,out.hi)<=.02;out.looseGate=maxdiff(out.looseLo,out.looseHi)<=.02;
 // Color-conditioned strata: exact authored discrete tint masses, actual
 // per-direction visibility evaluation only where tint not identically zero.
 // Group allocation minimizes a worst-case scalar variance proxy.
 vector<int> active;array<int,36> counts{};double sum=0;array<double,36> score{};
 for(int g=0;g<36;g++)if(G[g].w>0&&dot(tint(g),tint(g))>0){active.push_back(g);score[g]=G[g].w*sqrt(dot(tint(g),tint(g)));sum+=score[g];counts[g]=1;}
 out.groups=active.size();
 if(active.size()==1 && G[active.front()].w>1.-1e-12){ // angular stratification within single nonzero tint still useful at boundary.
   // Uniform nonzero tint over the complete disk: ordinary angular fallback.
   // A mixture with zero-transmission atoms still benefits from exact group mass.
   out.color=out.angular;out.queries=budget;return out;
 }
 if((int)active.size()>budget){out.supported=false;out.color=out.angular;out.queries=budget;return out;}
 if(active.empty()){out.queries=0;return out;}
 int remaining=budget-(int)active.size();
 while(remaining--){int best=active.front();double gain=-1;for(int g:active){double x=score[g]*score[g]/(counts[g]*(counts[g]+1.));if(x>gain){gain=x;best=g;}}counts[best]++;}
 for(int g:active){auto &h=G[g];int hit=0;for(int j=0;j<counts[g];j++){int i=pick(h,A,rand01(seed^mix(uint64_t(g+19)*0x9e3779b97f4a7c15ULL+j)));hit+=visible(p,A[i].d,move,blocker);}out.color=add(out.color,mul(tint(g),h.w*hit/counts[g]));out.queries+=counts[g];}
 return out;
}
using Image=vector<V>;
void save(Image const&im,string p){ofstream f(p,ios::binary);f.write((char*)im.data(),im.size()*sizeof(V));}
struct Stats{double E[5]={},count=0,peak=0,errgate=0;long gate=0,loose=0,query=0,active=0,fallback=0,partial=0,partialgate=0,partialloose=0,negativeCV=0,upperCV=0;};
void accum(Stats& s,Eval const&e){
 V vals[]={e.product,e.angular,e.color,e.mid,e.cv};for(int k=0;k<5;k++)for(int j=0;j<3;j++)s.E[k]+=pow(vals[k][j]-e.truth[j],2);
 s.count++;s.negativeCV+=min({e.cv[0],e.cv[1],e.cv[2]})<-1e-12;s.upperCV+=(e.cv[0]>e.mu[0]+1e-12||e.cv[1]>e.mu[1]+1e-12||e.cv[2]>e.mu[2]+1e-12);s.peak=max(s.peak,maxdiff(e.truth,e.product));s.gate+=e.gate;s.loose+=e.looseGate;s.query+=e.queries;s.active+=e.groups;s.fallback+=!e.supported;if(e.v>1e-9&&e.v<1-1e-9){s.partial++;s.partialgate+=e.gate;s.partialloose+=e.looseGate;}if(e.gate)s.errgate=max(s.errgate,maxdiff(e.mid,e.truth));}
void stats(Stats const&s){cout<<" queries "<<s.count<<" oracle_product/angular/color/oracle_mid/crossfit_RMS ";for(double x:s.E)cout<<sqrt(x/(3*s.count))<<" ";cout<<" product_max "<<s.peak<<" gate "<<s.gate<<" loose_gate "<<s.loose<<" partial "<<s.partial<<" partial_gate "<<s.partialgate<<" partial_loose "<<s.partialloose<<" gate_max "<<s.errgate<<" mean_visibility_queries "<<s.query/s.count<<" mean_classes "<<s.active/s.count<<" class_fallback "<<s.fallback<<" crossfit_negative "<<s.negativeCV<<" crossfit_above_pane_mean "<<s.upperCV;}
int main(int argc,char**argv){assert(argc==2);string out=argv[1];cout<<setprecision(11);
 // Actual receiver image, finite directional disk and known moving blockers.
 for(int f=0;f<3;f++){double a=f?3:.25;V s=norm(f==2?V{.39,1,.11}:V{.35,1,.18});double move=f==2?.16:0.;bool two=f==2;auto A=disk(s,a,32);const int W=256,H=176;Image truth(W*H),product(W*H),angular(W*H),color(W*H),oracle(W*H),bound(W*H),cv(W*H);Stats st;
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){P p={-2.5+5*(i+.5)/W,-2+4*(j+.5)/H};int k=j*W+i;auto e=eval(p,A,32,move,two,true,16,12345+uint64_t(k)*73471);truth[k]=e.truth;product[k]=e.product;angular[k]=e.angular;color[k]=e.color;oracle[k]=e.gate?e.mid:e.angular;bound[k]={maxdiff(e.lo,e.hi),0,0};cv[k]=e.cv;accum(st,e);}
 cout<<"scene "<<f;stats(st);cout<<"\n";save(truth,out+"/truth-"+to_string(f)+".bin");save(product,out+"/product-"+to_string(f)+".bin");save(angular,out+"/angular-"+to_string(f)+".bin");save(color,out+"/color-"+to_string(f)+".bin");save(oracle,out+"/oracle-"+to_string(f)+".bin");save(bound,out+"/bound-"+to_string(f)+".bin");save(cv,out+"/crossfit-"+to_string(f)+".bin");
 }
 // Motion and edge-rich probes, multiple independent seed repeats, compare
 // discrete reference convergence (not continuum proof), real visibility oracle.
 Stats a16,a32;double conv=0,tmA=0,tmC=0,tmV=0;vector<V> prevR,prevA,prevC,prevV;
 for(int frame=0;frame<9;frame++){double m=-.08+.02*frame;V s=norm({.35+.004*frame,1,.18-.002*frame});auto A=disk(s,3,32),B=disk(s,3,64);vector<V> R,U,C,VV;
 for(int i=0;i<200;i++){double z=-.85+1.7*rand01(i+951);double x=-.70+(i%2?.04:-.04)+.18*(rand01(i+17)-.5);P p={x,z};
 auto e=eval(p,A,32,m,frame>=5,true,16,999+i*117);auto e2=eval(p,A,32,m,frame>=5,true,32,999+i*117);accum(a16,e);accum(a32,e2);R.push_back(e.truth);U.push_back(e.angular);C.push_back(e.color);VV.push_back(e.cv);
 if(i<24){auto e4=eval(p,B,64,m,frame>=5,true,16,999+i*117);conv=max(conv,maxdiff(e.truth,e4.truth));}
 }
 if(frame)for(int i=0;i<200;i++)for(int k=0;k<3;k++){double d=R[i][k]-prevR[i][k];tmA+=pow((U[i][k]-prevA[i][k])-d,2);tmC+=pow((C[i][k]-prevC[i][k])-d,2);tmV+=pow((VV[i][k]-prevV[i][k])-d,2);}prevR=R;prevA=U;prevC=C;prevV=VV;
 }cout<<"motion16";stats(a16);cout<<"\nmotion32";stats(a32);cout<<"\nref_convergence_max "<<conv<<" temporal_RMS_angular "<<sqrt(tmA/(8*200*3))<<" color "<<sqrt(tmC/(8*200*3))<<" crossfit "<<sqrt(tmV/(8*200*3))<<"\n";
 // Held-out seeds and independent source/blocker positions, edge-rich.
 Stats hold16,hold32;
 for(int seed=0;seed<8;seed++)for(int i=0;i<250;i++){V s=norm({.33+.05*rand01(seed+770),1,.13+.07*rand01(seed+900)});auto A=disk(s,3,32);P p={-.69+.3*(rand01(i+seed*333+17)-.5),-.9+1.8*rand01(i+seed*333+921)};double move=-.1+.2*rand01(seed+2200);bool two=seed%2;accum(hold16,eval(p,A,32,move,two,true,16,uint64_t(seed+7)*9911+i*117));accum(hold32,eval(p,A,32,move,two,true,32,uint64_t(seed+7)*9911+i*117));}
 cout<<"heldout16";stats(hold16);cout<<"\nheldout32";stats(hold32);cout<<"\n";

 // Independent dense continuum-discretization check on held-out actual rays.
 // No group/probe estimator state is used in the direct reference.
 double e3264=0,e64128=0,eA=0,eC=0,mx3264=0,mx64128=0;int n=180;
 auto refonly=[](P p,vector<Atom> const& D,double m,bool two){V z={};for(auto a:D)if(visible(p,a.d,m,true))z=add(z,mul(tint(colorID(p,a.d,two)),a.w));return z;};
 for(int i=0;i<n;i++){V s=norm({.33+.05*rand01(i+18333),1,.13+.07*rand01(i+18400)});auto A=disk(s,3,32),B=disk(s,3,64),C=disk(s,3,128);P p={-.69+.3*(rand01(i+19017)-.5),-.9+1.8*rand01(i+19921)};double move=-.1+.2*rand01(i+21200);bool two=i%2;auto x=refonly(p,A,move,two),y=refonly(p,B,move,two),z=refonly(p,C,move,two);auto q=eval(p,A,32,move,two,true,16,i*1729+812);for(int k=0;k<3;k++){e3264+=pow(x[k]-y[k],2);e64128+=pow(y[k]-z[k],2);eA+=pow(q.angular[k]-z[k],2);eC+=pow(q.color[k]-z[k],2);}mx3264=max(mx3264,maxdiff(x,y));mx64128=max(mx64128,maxdiff(y,z));}
 cout<<"independent_dense n "<<n<<" RMS32to64 "<<sqrt(e3264/(3*n))<<" RMS64to128 "<<sqrt(e64128/(3*n))<<" max32to64 "<<mx3264<<" max64to128 "<<mx64128<<" angular16_vs128 "<<sqrt(eA/(3*n))<<" color16_vs128 "<<sqrt(eC/(3*n))<<"\n";

}
