#include "test.cpp"
template<class T>V<T> cut(V<T> a,V<T>b){return a*(-b.y)+b*a.y;}
int clip_source(F* L,bool robust=false){
 auto I=[robust](F a,F b){return robust?F{dop(a.y,b.x,b.y,a.x),0,dop(a.y,b.z,b.y,a.z)}:cut(a,b);};
 int c=0;for(int i=0;i<4;i++)if(L[i].y>0)c|=1<<i;int n=0;
 switch(c){
 case 1:n=3;L[1]=I(L[0],L[1]);L[2]=I(L[0],L[3]);break;
 case 2:n=3;L[0]=I(L[1],L[0]);L[2]=I(L[1],L[2]);break;
 case 3:n=4;L[2]=I(L[1],L[2]);L[3]=I(L[0],L[3]);break;
 case 4:n=3;L[0]=I(L[2],L[3]);L[1]=I(L[2],L[1]);break;
 case 6:n=4;L[0]=I(L[1],L[0]);L[3]=I(L[2],L[3]);break;
 case 7:n=5;L[4]=I(L[0],L[3]);L[3]=I(L[2],L[3]);break;
 case 8:n=3;L[0]=I(L[3],L[0]);L[1]=I(L[3],L[2]);L[2]=L[3];break;
 case 9:n=4;L[1]=I(L[0],L[1]);L[2]=I(L[3],L[2]);break;
 case 11:n=5;L[4]=L[3];L[3]=I(L[3],L[2]);L[2]=I(L[1],L[2]);break;
 case 12:n=4;L[1]=I(L[2],L[1]);L[0]=I(L[3],L[0]);break;
 case 13:n=5;L[4]=L[3];L[3]=L[2];L[2]=I(L[2],L[1]);L[1]=I(L[0],L[1]);break;
 case 14:n=5;L[4]=I(L[3],L[0]);L[0]=I(L[1],L[0]);break;
 case 15:n=4;break;
 }
 if(n==3)L[3]=L[0];if(n==4)L[4]=L[0];return n;
}
bool exact_edge(D a,D b,D& E){D c=cross(a,b);long double s=len(c),x=dot(a,b);if(s==0){if(x>0){E={};return true;}return false;}E=c*(atan2l(s,x)/s);return finite(E);}
std::vector<D>clip_ref(const F* L){std::vector<D> v;for(int i=0;i<4;i++){D a=wide(L[i]),b=wide(L[(i+1)%4]);if(a.y>0)v.push_back(a);if((a.y>0)!=(b.y>0)){long double t=a.y/(a.y-b.y);v.push_back(a+(b-a)*t);}}return v;}
bool form_ref(const std::vector<D>& v,D& F){F={};for(int i=0;i<(int)v.size();i++){D e;if(!exact_edge(v[i],v[(i+1)%v.size()],e))return false;F=F+e;}return true;}
template<class T>bool uv(V<T> f,const V<T>* L,V<T>& out){
 if(dot(f,f)<T(1e-16)){out={T(.5),T(.5),0};return true;}
 V<T>lx=L[1]-L[0],ly=L[3]-L[0],ln=cross(lx,ly);
 T dist=dot(L[0],ln),d=dist/dot(f,ln);V<T>li=f*d-L[0];
 T xy=dot(lx,ly),inv=T(1)/dot(lx,lx);V<T>ly1=ly-lx*(xy*inv);
 T y=dot(li,ly1)/dot(ly1,ly1),x=dot(li,lx)*inv-xy*inv*y;out={1-x,1-y,0};return finite(out);
}
int main(){
 edge_main();
 F col{1,2,3};for(float k:{-1.f,-2.f,1.f}){F p=col*k;D ref;bool a=exact_ref(col,p,ref),b;hybrid(col,p,unit(col),unit(p),b);printf("collinear k%.1f exact%d hybrid%d\n",k,a,b);}
 std::mt19937_64 rng(11890);
 for(int mode=0;mode<4;mode++){
 Stats tex[3],clip[4],UV[3];int guard=0,degenerate=0,zero=0,uv_ref_invalid=0;
 for(int i=0;i<30000;i++){
 F L0[4];float h=powf(10,randf(rng,-9,0)),side=randf(rng,.1,4),z=mode==0?0:mode==1?randf(rng,-1,1)*h:randf(rng,-2,2);
 if(mode<=1){L0[0]={-side,h,z};L0[1]={side,h,z};L0[2]={side,h,z+2};L0[3]={-side,h,z+2};}
 else {
 F n=unit(F{randf(rng,-1,1),randf(rng,-1,1),randf(rng,-1,1)}),t=unit(cross(n,F{.35f,.6f,-.73f}))*side,b=cross(n,t)*(randf(rng,.1f,3.f)/side);
 F p= mode==2 ? F{randf(rng,-4,4),randf(rng,-4,4),randf(rng,-4,4)} : n*h+t*randf(rng,-.1,.1)+b*randf(rng,-.1,.1);
 L0[0]=p-t-b;L0[1]=p+t-b;L0[2]=p+t+b;L0[3]=p-t+b;
 }
 D refF;std::vector<D> raw;for(auto p:L0)raw.push_back(wide(p));
 if(!form_ref(raw,refF)){degenerate++;continue;}
 F old{},hyp{},at{};bool hok=true,aok=true;
 for(int k=0;k<4;k++){F a=L0[k],b=L0[(k+1)%4],u=unit(a),v=unit(b);bool ok,ok2;
 old=old+hill(u,v);hyp=hyp+hybrid(a,b,u,v,ok);at=at+raw_stable(a,b,u,v,ok2,true,true);hok&=ok;aok&=ok2;}
 tex[0].add(old,refF);tex[1].add(hyp,refF,hok);tex[2].add(at,refF,aok);
 D fu;D dl[4];for(int k=0;k<4;k++)dl[k]=wide(L0[k]);
 if(uv(refF,dl,fu)){F a,b,c;bool o1=uv(old,L0,a),o2=uv(hyp,L0,b),o3=uv(at,L0,c);UV[0].add(a,fu,o1);UV[1].add(b,fu,hok&&o2);UV[2].add(c,fu,aok&&o3);}else uv_ref_invalid++;
 F L[5]={L0[0],L0[1],L0[2],L0[3]};int n=clip_source(L);auto rr=clip_ref(L0);D rv;if(!form_ref(rr,rv)){degenerate++;continue;}
 if(n==0){zero++;continue;}
 F proj[5];for(int k=0;k<n;k++)proj[k]=unit(L[k]);
 F pnorm=unit(cross(proj[0]-proj[1],proj[2]-proj[1]));
 // preserve actual caller near-contact policy; this comparison isolates the edge solve only.
 if(fabsf(dot(pnorm,proj[0]))<1e-10){guard++;continue;}
 float v0=0,v1=0,v2=0;bool b1=true,b2=true;
 for(int k=0;k<n;k++){int j=(k+1)%n;bool ok,ok2;
 v0+=split_old(L[k],L[j],proj[k],proj[j]);v1+=hybrid(L[k],L[j],proj[k],proj[j],ok).y;v2+=raw_stable(L[k],L[j],proj[k],proj[j],ok2,true,true).y;b1&=ok;b2&=ok2;}
 double val=fabsl(rv.y)/(2*M_PI);D target={val,0,0};
 clip[0].add(F{fabsf(v0)/(2*float(M_PI)),0,0},target);clip[1].add(F{fabsf(v1)/(2*float(M_PI)),0,0},target,b1);clip[2].add(F{fabsf(v2)/(2*float(M_PI)),0,0},target,b2);
 F robustL[5]={L0[0],L0[1],L0[2],L0[3]};int nn=clip_source(robustL,true);float v3=0;bool b3=(nn==n);
 for(int k=0;k<nn;k++){int j=(k+1)%nn;bool ok;v3+=raw_stable(robustL[k],robustL[j],unit(robustL[k]),unit(robustL[j]),ok,true,true).y;b3&=ok;}
 clip[3].add(F{fabsf(v3)/(2*float(M_PI)),0,0},target,b3);
 }
 printf("polygon mode%d degenerate%d pnorm_guard%d zero%d uv_ref_invalid%d\n",mode,degenerate,guard,zero,uv_ref_invalid);
 for(int i=0;i<3;i++){tex[i].print(i==0?"tex old":i==1?"tex hybrid":"tex exact");UV[i].print(i==0?"uv old":i==1?"uv hybrid":"uv exact");clip[i].print(i==0?"clip old":i==1?"clip hybrid":"clip exact");}clip[3].print("clip compensated intersections + exact edge");
 }
return 0;
}
