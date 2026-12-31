// Original extension of prior pinned prism.cpp (our own research).
// Compile with -I directory containing exact prior source at a25afb2...
#define main prior_main
#include "prism.cpp"
#undef main
#include <chrono>
using Clock=std::chrono::steady_clock;
struct Plan {Aff F; Poly q,poly; double gain=0,jac=0; bool valid=false;};
Plan plan(Prism p,V D,double lambda,double dw){
 Plan o;double n=1.55+.025*pow(550/lambda,2),T1,T2;V d,e;
 if(!refract(D,{0,1,0},1,n,d,T1)||!refract(d,norm({-p.s,1,0}),n,1,e,T2)||e[1]>=-1e-5)return o;
 auto ex=[&](P a){double t=(-p.thick+p.s*a[0])/(d[1]-p.s*d[0]);return V{p.x+a[0]+t*d[0],H+t*d[1],p.z+a[1]+t*d[2]};};
 Aff E=affine([&](P a){auto x=ex(a);return P{x[0]-p.x,x[2]-p.z};});
 o.q=boxpre({{-p.w/2,-p.h/2},{p.w/2,-p.h/2},{p.w/2,p.h/2},{-p.w/2,p.h/2}},E,{-p.w/2,-p.h/2},{p.w/2,p.h/2});
 o.F=affine([&](P a){auto x=ex(a);return P{x[0]-x[1]*e[0]/e[1],x[2]-x[1]*e[2]/e[1]};});
 o.jac=abs(o.F.a[0]*o.F.c[1]-o.F.a[1]*o.F.c[0]);if(o.q.size()<3||o.jac<1e-8)return o;
 o.gain=dw*max(0.,-D[1])*T1*T2/o.jac;
 for(P a:o.q)o.poly.push_back(o.F(a));o.valid=true;return o;
}
P inv(Aff f,P x){double x1=x[0]-f.b[0],y1=x[1]-f.b[1],d=f.a[0]*f.c[1]-f.a[1]*f.c[0];return {(x1*f.c[1]-y1*f.c[0])/d,(f.a[0]*y1-f.a[1]*x1)/d};}
double signedarea(Poly p){double a=0;for(int i=0;i<(int)p.size();i++){auto x=p[i],y=p[(i+1)%p.size()];a+=x[0]*y[1]-x[1]*y[0];}return a/2;}
Poly intersect(Poly p,Poly const&q){double s=signedarea(q)>=0?1:-1;for(int i=0;i<(int)q.size();i++){P a=q[i],b=q[(i+1)%q.size()];double x=-(b[1]-a[1])*s,y=(b[0]-a[0])*s;p=clip(p,x,y,-x*a[0]-y*a[1]);}return p;}
struct Cache {vector<V> data; int i0=0,j0=0,w=0,h=0,pidx=0; int first=0,last=0; Plan center; vector<Plan> home;};
Cache crop(Image im,int pi,int ia,int ib,Plan center,vector<Plan> home){Cache c;c.pidx=pi;c.first=ia;c.last=ib;c.center=center;c.home=home;int i1=-1,j1=-1;c.i0=W;c.j0=K;
 for(int j=0;j<K;j++)for(int i=0;i<W;i++)if(dot(im[j*W+i],{1,1,1})>0){c.i0=min(c.i0,i);i1=max(i1,i);c.j0=min(c.j0,j);j1=max(j1,j);}
 assert(i1>=c.i0);c.i0=max(0,c.i0-2);c.j0=max(0,c.j0-2);i1=min(W-1,i1+2);j1=min(K-1,j1+2);c.w=i1-c.i0+1;c.h=j1-c.j0+1;c.data.reserve(c.w*c.h);for(int j=c.j0;j<=j1;j++)for(int i=c.i0;i<=i1;i++)c.data.push_back(im[j*W+i]);return c;
}
V sample(Cache const& c,P p){double x=(p[0]-xmin)/dx-.5-c.i0,y=(p[1]-zmin)/dz-.5-c.j0;int i=floor(x),j=floor(y);double a=x-i,b=y-j;V r={};for(int v=0;v<2;v++)for(int u=0;u<2;u++)if(i+u>=0&&i+u<c.w&&j+v>=0&&j+v<c.h)r=add(r,mul(c.data[(j+v)*c.w+i+u],(u?a:1-a)*(v?b:1-b)));return r;}
vector<Cache> build(vector<pair<double,V>> sp,vector<pair<V,double>> rays,V D,int group){vector<Cache> cs;
 for(int pi=0;pi<(int)prisms.size();pi++)for(int ia=0;ia<(int)sp.size();ia+=group){int ib=min((int)sp.size(),ia+group);double lam=sp[(ia+ib-1)/2].first;Plan center=plan(prisms[pi],D,lam,1);assert(center.valid);Image im(W*K,V{});vector<Plan> hp;
 for(int k=ia;k<ib;k++)for(auto [d,w]:rays){auto q=plan(prisms[pi],d,sp[k].first,w);assert(q.valid);hp.push_back(q);raster(im,q.poly,mul(sp[k].second,q.gain),1);}
 cs.push_back(crop(move(im),pi,ia,ib,center,move(hp)));
 }return cs;}
struct Res{Image im=Image(W*K,V{});double bound=0,flux=0;bool valid=true;};
Res warp(vector<Cache> const& cs,vector<pair<double,V>>sp,vector<pair<V,double>> rays,V D,bool blocker,double tol){
 Res r;if(blocker){r.valid=false;return r;} // arbitrary moving blocker never masquerades as cached visibility
 // Cache guard evaluates actual ray footprints, exact convex intersections; no unknown visibility.
 for(auto const& c:cs){int pi=c.pidx,ia=c.first,ib=c.last;auto cur=plan(prisms[pi],D,sp[(ia+ib-1)/2].first,1);if(!cur.valid){r.valid=false;return r;}double g=cur.gain/c.center.gain;int k0=0;
 for(int k=ia;k<ib;k++)for(auto [d,w]:rays){auto q=plan(prisms[pi],d,sp[k].first,w);if(!q.valid){r.valid=false;return r;}auto const& h=c.home[k0++];Poly warped;for(auto v:h.poly)warped.push_back(cur.F(inv(c.center.F,v)));double A=area(q.poly),B=area(warped),I=area(intersect(q.poly,warped));double col=dot(sp[k].second,{1,1,1});r.bound+=col*max(0.,q.gain*A+h.gain*g*B-2*min(q.gain,h.gain*g)*I);r.flux+=col*q.gain*A;}
 }
 if(r.bound>tol*r.flux){r.valid=false;return r;}
 for(auto const& c:cs){auto cur=plan(prisms[c.pidx],D,sp[(c.first+c.last-1)/2].first,1);double g=cur.gain/c.center.gain;
 double x0=xmin+c.i0*dx,z0=zmin+c.j0*dz,x1=x0+c.w*dx,z1=z0+c.h*dz;Poly box={{x0,z0},{x1,z0},{x1,z1},{x0,z1}};double lo=1e9,hi=-1e9,lz=1e9,hz=-1e9;for(auto p:box){auto v=cur.F(inv(c.center.F,p));lo=min(lo,v[0]);hi=max(hi,v[0]);lz=min(lz,v[1]);hz=max(hz,v[1]);}
 for(int j=max(0,int(floor((lz-zmin)/dz))-1);j<=min(K-1,int(ceil((hz-zmin)/dz))+1);j++)for(int i=max(0,int(floor((lo-xmin)/dx))-1);i<=min(W-1,int(ceil((hi-xmin)/dx))+1);i++){P p={xmin+(i+.5)*dx,zmin+(j+.5)*dz};r.im[j*W+i]=add(r.im[j*W+i],mul(sample(c,c.center.F(inv(cur.F,p))),g));}
 }
 return r;
}
double L1(Image const&a,Image const&b){double x=0,y=0;for(int i=0;i<W*K;i++)for(int j=0;j<3;j++){x+=abs(a[i][j]-b[i][j]);y+=abs(b[i][j]);}return x/y;}
double ms(Clock::time_point t){return chrono::duration<double,milli>(Clock::now()-t).count();}
int single_main(int argc,char**argv){assert(argc==3);auto sp=spectrum(argv[1],9);V home=norm({.045,-1,-.018});auto hr=disk(home,.25,16);auto t=Clock::now();auto one=build(sp,hr,home,9),nine=build(sp,hr,home,1);cout<<setprecision(10)<<"build_ms "<<ms(t)<<"\n";
 for(auto &c:{one,nine}){int64_t n=0;for(auto &x:c)n+=x.data.size();cout<<"cache "<<c.size()<<" texels "<<n<<" RGB32F_bytes "<<n*12<<" metadata_home_paths "<<c.size()*c[0].home.size()<<"\n";}
 for(int f=0;f<21;f++){double delta=(f-10)*.004;V d=norm({.045+delta,-1,-.018+delta*.34});bool block=f==18;auto rays=disk(d,.25,16);Stats st;auto t=Clock::now();auto ref=render(sp,rays,false,block,0,st);double live=ms(t);Stats st3;t=Clock::now();auto base3=render(spectrum(argv[1],3),rays,false,block,0,st3);double live3=ms(t);
 cout<<"frame "<<f<<" delta "<<delta<<" blocker "<<block<<" live9_ms "<<live<<" live3_ms "<<live3<<" live3_RMS "<<error(base3,ref);
 for(auto const& c:{one,nine}){t=Clock::now();auto r=warp(c,sp,rays,d,block,.13);double time=ms(t);cout<<" cache"<<c.size()<<" valid "<<r.valid<<" ms "<<time<<" bound "<<(r.flux?r.bound/r.flux:0);if(r.valid){cout<<" RMS "<<error(r.im,ref)<<" L1 "<<L1(r.im,ref);if(f==10||f==14||f==20)save(r.im,string(argv[2])+"/cache"+to_string(c.size())+"-"+to_string(f)+".bin");}}
 if(f==10||f==14||f==18||f==20){save(ref,string(argv[2])+"/live-"+to_string(f)+".bin");save(base3,string(argv[2])+"/live3-"+to_string(f)+".bin");}cout<<"\n";
 }
 return 0;
}

int main(int argc,char**argv){assert(argc==3 || argc==4);
 if(argc==4){assert(string(argv[3])=="--single");return single_main(3,argv);}
 auto sp=spectrum(argv[1],9),sp3=spectrum(argv[1],3);
 struct Anchor{double delta;vector<Cache> one,nine;};vector<Anchor> bank;
 auto t=Clock::now();
 for(double delta:{-.04,-.02,0.,.02,.04}){V d=norm({.045+delta,-1,-.018+delta*.34});auto r=disk(d,.25,16);bank.push_back({delta,build(sp,r,d,9),build(sp,r,d,1)});}
 cout<<setprecision(10)<<"bank_build_ms "<<ms(t)<<"\n";int64_t n1=0,n9=0;
 for(auto &a:bank){for(auto &c:a.one)n1+=c.data.size();for(auto &c:a.nine)n9+=c.data.size();}
 cout<<"bank_RGB32F_bytes "<<n1*12<<" "<<n9*12<<" 2160 home ray plans in each bank\n";
 // Matched source states with half-grid steps deliberately at anchor transition.
 int accept[2]={};double rms[2]={},tr[2]={},mx[2]={},summs[2]={},boundmax[2]={};int switches=0,last=-1;Image prevR,prev[2];
 double sum3=0,sum9ms=0,sum3ms=0,sum8ms=0,sum12ms=0,sum8err=0,sum12err=0;
 for(int f=0;f<41;f++){double delta=(f-20)*.002;bool block=f==34;V d=norm({.045+delta,-1,-.018+delta*.34});auto rays=disk(d,.25,16);int k=0;for(int j=1;j<(int)bank.size();j++)if(abs(bank[j].delta-delta)<abs(bank[k].delta-delta)-1e-12)k=j;if(last>=0&&k!=last)switches++;last=k;
 Stats st;auto t=Clock::now();auto ref=render(sp,rays,false,block,0,st);double live=ms(t);sum9ms+=live;Stats st3;t=Clock::now();auto c3=render(sp3,rays,false,block,0,st3);sum3ms+=ms(t);sum3+=error(c3,ref);Stats st8,st12;t=Clock::now();auto c8=render(sp,disk(d,.25,8),false,block,0,st8);sum8ms+=ms(t);sum8err+=error(c8,ref);t=Clock::now();auto c12=render(sp,disk(d,.25,12),false,block,0,st12);sum12ms+=ms(t);sum12err+=error(c12,ref);
 cout<<"bank_frame "<<f<<" delta "<<delta<<" anchor "<<k<<" blocker "<<block;
 for(int i=0;i<2;i++){t=Clock::now();auto r=warp(i?bank[k].nine:bank[k].one,sp,rays,d,block,.04);double tim=ms(t);summs[i]+=tim+(r.valid?0:live);
  double bound=r.flux?r.bound/r.flux:0; if(r.valid){accept[i]++;boundmax[i]=max(boundmax[i],bound);}
  Image cur=r.valid?move(r.im):ref;double e=error(cur,ref);rms[i]+=e;mx[i]=max(mx[i],e);
  if(!prevR.empty()){double err=0,signal=0;for(int p=0;p<W*K;p++)for(int ch=0;ch<3;ch++){double diff=(cur[p][ch]-prev[i][p][ch])-(ref[p][ch]-prevR[p][ch]);err+=diff*diff;signal+=pow(ref[p][ch]-prevR[p][ch],2);}tr[i]+=sqrt(err/max(1e-30,signal));}
  prev[i]=cur;cout<<" cache"<<(i?27:3)<<" accepted "<<r.valid<<" bound "<<bound<<" RMS "<<e;
  if(f==9||f==10||f==11||f==12||f==24||f==34)save(cur,string(argv[2])+"/bank"+to_string(i?27:3)+"-"+to_string(f)+".bin");
 }
 if(f==9||f==10||f==11||f==12||f==24||f==34){save(ref,string(argv[2])+"/bankref-"+to_string(f)+".bin");save(c3,string(argv[2])+"/banklive3-"+to_string(f)+".bin");}prevR=move(ref);cout<<"\n";
 }
 cout<<"live9x8_ms "<<sum8ms/41<<" mean_RMS "<<sum8err/41<<" live9x12_ms "<<sum12ms/41<<" mean_RMS "<<sum12err/41<<"\n";
 cout<<"bank_summary live9_ms "<<sum9ms/41<<" live3_ms "<<sum3ms/41<<" live3_RMS "<<sum3/41<<" switches "<<switches<<"\n";
 for(int i=0;i<2;i++)cout<<"bank"<<(i?27:3)<<" accept "<<accept[i]<<" total_ms_with_fallback "<<summs[i]/41<<" mean_RMS "<<rms[i]/41<<" max_RMS "<<mx[i]<<" motion_residual_over_reference "<<tr[i]/40<<" max_accepted_continuous_bound "<<boundmax[i]<<"\n";
}
