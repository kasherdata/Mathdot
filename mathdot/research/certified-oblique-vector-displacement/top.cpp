#include <bits/stdc++.h>
using namespace std;constexpr int N=128,M=N+1;constexpr double W=.44,H=.38;
struct V{double x,y,z;};
int main(int argc,char**argv){
 if(argc!=3)return 1;ifstream f(argv[1],ios::binary);uint32_t nv,nf;f.read((char*)&nv,4);f.read((char*)&nf,4);vector<V>P(nv);vector<array<uint32_t,3>>F(nf);f.read((char*)P.data(),nv*sizeof(V));f.read((char*)F.data(),nf*12);assert(f);
 vector<double>hi(M*M,-1e30);vector<array<double,16>>layers(M*M);vector<int>count(M*M,0);vector<array<double,3>>norm(M*M,{0,0,1});
 for(auto q:F){V a=P[q[0]],b=P[q[1]],c=P[q[2]];double x=b.x-a.x,y=b.y-a.y,z=c.x-a.x,w=c.y-a.y,det=x*w-y*z;if(abs(det)<1e-20)continue;
  int i0=max(0,int(floor((min({a.x,b.x,c.x})/W+.5)*N))),i1=min(N,int(ceil((max({a.x,b.x,c.x})/W+.5)*N)));int j0=max(0,int(floor((min({a.y,b.y,c.y})/H+.5)*N))),j1=min(N,int(ceil((max({a.y,b.y,c.y})/H+.5)*N)));
  array<double,3>n={y*(c.z-a.z)-(b.z-a.z)*w,(b.z-a.z)*z-x*(c.z-a.z),det};double len=sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]);for(auto&v:n)v/=max(len,1e-30);
  for(int i=i0;i<=i1;i++)for(int j=j0;j<=j1;j++){double px=W*(double(i)/N-.5),py=H*(double(j)/N-.5),u=((px-a.x)*w-(py-a.y)*z)/det,v=(x*(py-a.y)-y*(px-a.x))/det;if(min({u,v,1-u-v})<-1e-10)continue;double zz=a.z+u*(b.z-a.z)+v*(c.z-a.z);int k=i*M+j;if(zz>hi[k]){hi[k]=zz;norm[k]=n;}bool exists=false;for(int l=0;l<count[k];l++)if(abs(layers[k][l]-zz)<1e-5)exists=true;if(!exists&&count[k]<16)layers[k][count[k]++]=zz;}
 }
 int missing=0,multi=0,maxl=0;for(int k=0;k<M*M;k++){if(hi[k]<-1e20){hi[k]=0;missing++;}if(count[k]>1)multi++;maxl=max(maxl,count[k]);}
 ofstream o(argv[2],ios::binary);o.write((char*)hi.data(),M*M*8);o.write((char*)norm.data(),M*M*24);cout<<"missing "<<missing<<" multirays "<<multi<<" max_layers "<<maxl<<"\n";
}
