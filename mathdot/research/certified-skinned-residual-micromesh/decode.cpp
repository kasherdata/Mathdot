#include <bits/stdc++.h>
using namespace std;
uint32_t u32(const uint8_t*p){uint32_t x;memcpy(&x,p,4);return x;}
uint16_t u16(const uint8_t*p){uint16_t x;memcpy(&x,p,2);return x;}
vector<uint8_t> file(const string&s){ifstream f(s,ios::binary);return vector<uint8_t>((istreambuf_iterator<char>(f)),{});}
int floor_div(int x,int d){return x>=0?x/d:-((-x+d-1)/d);}
uint32_t bits(const uint8_t*p,int bit,int w){if(!w)return 0;int shift=bit&31;uint32_t x=u32(p+4*(bit>>5));uint32_t y=(shift+w>32)?u32(p+4*(bit>>5)+4):0;uint32_t t=(x>>shift)|(shift&&shift+w>32?y<<(32-shift):0);return t&((1u<<w)-1);}
struct Decoder{
 vector<uint8_t> s;int N,B,step,qbits,cs,ps;const uint8_t*control,*meta,*data;
 Decoder(string f):s(file(f)){N=u32(s.data());B=u32(s.data()+4);step=u32(s.data()+8);qbits=u32(s.data()+12);cs=N/step+1;ps=N/B;control=s.data()+40;meta=control+cs*cs*3*2;data=meta+ps*ps*8;assert(B==8&&N==64);}
 array<int,3> get(int f,int u,int v)const{
  int i=min(u/B,ps-1),j=min(v/B,ps-1),a=i*B,b=j*B,du=u-a,dv=v-b,vc=B+(j==ps-1);
  const uint8_t*rec=meta+8*(f*ps*ps+i*ps+j);int off=u32(rec),w0=rec[4],w1=rec[5],w2=rec[6],mode=rec[7];int widths[3]={w0,w1,w2};int bit=(du*vc+dv)*(w0+w1+w2);array<int,3> rr{};
  for(int k=0;k<3;k++){int w=widths[k];if(w){int x=bits(data+off,bit,w);if(mode&&(x&(1<<(w-1))))x-=1<<w;rr[k]=x;bit+=w;}}
  if(!mode)return rr;
  int xw[3],yw[3],cnt,den,delta;
  if(mode==1){xw[0]=B-du;xw[1]=du;yw[0]=B-dv;yw[1]=dv;cnt=2;den=B*B;delta=B;}
  else{int m=B/2;xw[0]=2*(du-m)*(du-B);xw[1]=-4*du*(du-B);xw[2]=2*du*(du-m);yw[0]=2*(dv-m)*(dv-B);yw[1]=-4*dv*(dv-B);yw[2]=2*dv*(dv-m);cnt=3;den=B*B*B*B;delta=m;}
  int sum[3]={0,0,0};for(int x=0;x<cnt;x++)for(int y=0;y<cnt;y++){int cx=(a+x*delta)/step,cy=(b+y*delta)/step,w=xw[x]*yw[y];const uint8_t*p=control+6*(f*cs*cs+cx*cs+cy);for(int k=0;k<3;k++)sum[k]+=w*int(u16(p+2*k));}
  for(int k=0;k<3;k++)rr[k]+=floor_div(sum[k]+den/2,den);
  return rr;
 } void decode_all(vector<array<int,3>>&out)const{
 for(int f=0;f<1;f++)for(int i=0;i<ps;i++)for(int j=0;j<ps;j++){
  int a=i*B,b=j*B,uc=B+(i==ps-1),vc=B+(j==ps-1);
  const uint8_t*rec=meta+8*(f*ps*ps+i*ps+j);int off=u32(rec),ws[3]={rec[4],rec[5],rec[6]},mode=rec[7];int bit=0;
  int xw[9][3]={},yw[9][3]={},hx[9][3][3]={},cnt=0,den=1,delta=0;
  if(mode){
   if(mode==1){cnt=2;den=B*B;delta=B;for(int x=0;x<9;x++){xw[x][0]=yw[x][0]=B-x;xw[x][1]=yw[x][1]=x;}}
   else{cnt=3;den=B*B*B*B;delta=B/2;for(int x=0;x<9;x++){int m=B/2;xw[x][0]=yw[x][0]=2*(x-m)*(x-B);xw[x][1]=yw[x][1]=-4*x*(x-B);xw[x][2]=yw[x][2]=2*x*(x-m);}}
   int cp[3][3][3]={};for(int x=0;x<cnt;x++)for(int y=0;y<cnt;y++){const uint8_t*p=control+6*(f*cs*cs+((a+x*delta)/step)*cs+(b+y*delta)/step);for(int k=0;k<3;k++)cp[x][y][k]=u16(p+2*k);}
   for(int x=0;x<uc;x++)for(int y=0;y<cnt;y++)for(int k=0;k<3;k++)for(int l=0;l<cnt;l++)hx[x][y][k]+=xw[x][l]*cp[l][y][k];
  }
  for(int x=0;x<uc;x++)for(int y=0;y<vc;y++){
   array<int,3>rr{};for(int k=0;k<3;k++){int w=ws[k],r=0;if(w){r=bits(data+off,bit,w);if(mode&&(r&(1<<(w-1))))r-=1<<w;bit+=w;}if(mode){int s=0;for(int l=0;l<cnt;l++)s+=hx[x][l][k]*yw[y][l];r+=floor_div(s+den/2,den);}rr[k]=r;}out[f*(N+1)*(N+1)+(a+x)*(N+1)+b+y]=rr;
  }
 }
 }

};
int main(int argc,char**argv){if(argc!=3)return 2;Decoder d(argv[1]);auto q=file(argv[2]);int qb=u32(q.data()),ch=u32(q.data()+4),count=(d.N+1)*(d.N+1);assert(qb==d.qbits&&q.size()==8+size_t(count+2)*6);auto direct=[&](int i){const uint8_t*p=q.data()+8+6*i;return array<int,3>{u16(p),u16(p+2),u16(p+4)};};auto patch=[&](int i){return d.get(0,i/(d.N+1),i%(d.N+1));};for(int i=0;i<count;i++)assert(direct(i)==patch(i));assert(!memcmp(q.data()+8+6*count,d.s.data()+d.s.size()-12,12));
 vector<uint8_t> tight((count*ch*qb+7)/8+8);int bit=0;for(int i=0;i<count;i++){auto a=direct(i);for(int k=0;k<ch;k++){for(int z=0;z<qb;z++)if(a[k]&(1<<z))tight[(bit+z)/8]|=1u<<((bit+z)%8);bit+=qb;}}
 auto raw=[&](int i){array<int,3> a{};for(int k=0;k<ch;k++)a[k]=bits(tight.data(),(i*ch+k)*qb,qb);return a;};for(int i=0;i<count;i++)assert(raw(i)==direct(i));
 vector<array<int,3>> all(count),r(count);d.decode_all(all);for(int i=0;i<count;i++)assert(all[i]==direct(i));vector<int> order(count);iota(order.begin(),order.end(),0);mt19937 rng(23);shuffle(order.begin(),order.end(),rng);
 auto bench=[&](auto fn){vector<double> ms;volatile uint64_t z=0;for(int i=0;i<3;i++){auto a=chrono::steady_clock::now();for(int j=0;j<50;j++)for(int k:order){auto v=fn(k);z+=v[0]+v[1]+v[2];}auto b=chrono::steady_clock::now();ms.push_back(chrono::duration<double,nano>(b-a).count()/(count*50));}sort(ms.begin(),ms.end());return ms[1];};
 auto block=[&](bool p){vector<double> ms;volatile int z=0;for(int i=0;i<3;i++){auto a=chrono::steady_clock::now();for(int j=0;j<50;j++){if(p)d.decode_all(all);else for(int k=0;k<count;k++)r[k]=raw(k);z+=p?all[j][0]:r[j][0];}auto b=chrono::steady_clock::now();ms.push_back(chrono::duration<double,nano>(b-a).count()/(count*50));}sort(ms.begin(),ms.end());return ms[1];};
 printf("%d %d %d %.3f %.3f %.3f %.3f %.3f\n",count,qb,ch,bench(direct),bench(raw),bench(patch),block(false),block(true));
}
