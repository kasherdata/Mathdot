#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <vector>
using P=std::array<float,4>;
void old(const P* a,P*b,int w,int h){int dw=std::max(1,w/2), dh=std::max(1,h/2);for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){P s{};for(int j=0;j<2;j++)for(int i=0;i<2;i++){auto p=a[std::min(2*y+j,h-1)*w+std::min(2*x+i,w-1)];for(int c=0;c<3;c++)s[c]+=p[c]*p[3];s[3]+=p[3];}if(s[3]>0)for(int c=0;c<3;c++)s[c]/=s[3];s[3]*=.25f;b[y*dw+x]=s;}}
void exact(const P*a,P*b,int w,int h){
 if((w%2==0||w==1)&&(h%2==0||h==1)){old(a,b,w,h);return;}
 int dw=std::max(1,w/2),dh=std::max(1,h/2);
 for(int y=0;y<dh;y++){int64_t y0=int64_t(y)*h,y1=int64_t(y+1)*h;
  for(int x=0;x<dw;x++){int64_t x0=int64_t(x)*w,x1=int64_t(x+1)*w;double s[4]={};for(int j=y0/dh;j<=(y1-1)/dh;j++){double wy=std::min(y1,int64_t(j+1)*dh)-std::max(y0,int64_t(j)*dh);for(int i=x0/dw;i<=(x1-1)/dw;i++){double wx=std::min(x1,int64_t(i+1)*dw)-std::max(x0,int64_t(i)*dw);double q=wx*wy;auto p=a[j*w+i];for(int c=0;c<3;c++)s[c]+=q*p[c]*p[3];s[3]+=q*p[3];}}
   P p{};if(s[3]>0)for(int c=0;c<3;c++)p[c]=s[c]/s[3];p[3]=s[3]/(double(w)*h);b[y*dw+x]=p;
  }
 }
}
int main(){for(auto wh: {std::pair{512,512},std::pair{511,509},std::pair{17,513}}){auto [w,h]=wh;std::vector<P>a(w*h),b(std::max(1,w/2)*std::max(1,h/2));for(int i=0;i<w*h;i++)a[i]={float(i%127)/127,.4f,.8f,.7f};for(auto f:{old,exact}){std::vector<double>ts;for(int t=0;t<7;t++){auto s=std::chrono::steady_clock::now();f(a.data(),b.data(),w,h);auto e=std::chrono::steady_clock::now();ts.push_back(std::chrono::duration<double,std::milli>(e-s).count());}std::sort(ts.begin(),ts.end());printf("%dx%d %s median_ms %g checksum %g\n",w,h,f==old?"old":"exact",ts[3],b.back()[0]);}}}
