#define main point_main
#include "test.cpp"
#undef main
constexpr int W=64,H=48;
V field(int x,int y,int m){
 double u=double(x)/W,v=double(y)/H;
 if(m==0)return unit(V{.2*sin(6.283*u)+.12*cos(6.283*v),.17*cos(6.283*(u+v)),1});
 if(m==1)return unit(V{1.4*sin(18.849*u)+.8*cos(12.566*v),1.2*cos(12.566*(u+v)),1});
 if(m==2)return unit(x<W/2?V{-.85,.2,.4}:V{.9,-.2,.4});
 if(m==3)return unit(((x/3+y/3)&1)?V{1,.1,.02}:V{-1,-.1,.03});
 return{0,0,1};
}
int ix(int x){return std::clamp(x,0,W-1);}
int iy(int y){return std::clamp(y,0,H-1);}
V get(const std::vector<V>& a,int x,int y){return a[iy(y)*W+ix(x)];}
V interp(const std::vector<V>& a,double x,double y,bool decode=false){
 int i=floor(x),j=floor(y);double u=x-i,v=y-j;
 V p[4]={get(a,i,j),get(a,i+1,j),get(a,i,j+1),get(a,i+1,j+1)};
 if(decode)for(auto &z:p)z=unit(z);
 return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[2]*(1-u)+p[3]*u)*v;
}
const int off[5][2]={{0,0},{-1,0},{1,0},{0,-1},{0,1}};
struct Shared{V v[5];bool coherent;bool local[5];int unique;};
Shared shared(const std::vector<V>& a,double x,double y,V query,int fieldmode){
 int i=floor(x),j=floor(y);double u=x-i,v=y-j;
 V p[4][4];bool hit[4][4]={};int unique=0;bool coherent=true;
 // Pixel-space offset exactly one known texel; 12 unique unwrapped, clamp duplicates allowed.
 for(auto &o:off)for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){int X=1+o[0]+dx,Y=1+o[1]+dy;
  if(!hit[Y][X]){p[Y][X]=unit(get(a,i+X-1,j+Y-1));hit[Y][X]=true;unique++;coherent&=dot(p[Y][X],query)>.9;}}
 Shared s;s.unique=unique;s.coherent=coherent;
 for(int k=0;k<5;k++){int X=1+off[k][0],Y=1+off[k][1];s.v[k]=(p[Y][X]*(1-u)+p[Y][X+1]*u)*(1-v)+(p[Y+1][X]*(1-u)+p[Y+1][X+1]*u)*v;
 V c[4]={p[Y][X],p[Y][X+1],p[Y+1][X],p[Y+1][X+1]};bool ok=true;
 for(int a=0;a<4;a++)for(int b=a+1;b<4;b++)ok&=dot(c[a],c[b])>=.5;
 // Synthetic known geometry discontinuity label; actual depth evidence not inferred from normals alone.
 int ix0=ix(i+X-1),iy0=iy(j+Y-1),ix1=ix(i+X),iy1=iy(j+Y);
 auto label=[&](int xx,int yy){return fieldmode==2?int(xx<W/2):fieldmode==3?(xx/3+yy/3)&1:0;};
 int id=label(ix0,iy0);ok&=label(ix1,iy0)==id&&label(ix0,iy1)==id&&label(ix1,iy1)==id;s.local[k]=ok;}
 return s;
}
double score(V q,V a){double l=norm(a);return l<1e-6?-2:dot(q,a)/l;}
struct Stat{double ss=0,mx=0,reg=0,maxreg=0,col=0;int match=0,wrongside=0,cancel=0,n=0;
 void add(V val,V ref){n++;if(norm(val)<.05||norm(ref)<.05){cancel++;return;}double e=angle(val,ref);ss+=e*e;mx=std::max(mx,e);}
 void pick(int k,int truth,double loss,double color,bool wrong){match+=k==truth;reg+=loss;maxreg=std::max(maxreg,loss);col+=color*color;wrongside+=wrong;}
 void print(const char*label){printf("%s angleRMS %.9g max %.9g cancel%d pickmatch%d/%d regret%.9g maxreg%.9g colorRMS%.9g wrongside%d\n",label,sqrt(ss/std::max(1,n-cancel)),mx,cancel,match,n,reg/n,maxreg,sqrt(col/n),wrongside);}
};
double ambient(double x,double y,int m){if(m>=2)return x<W/2-.5?.1:.9;return .5+.45*sin(x*.17+y*.11);}
int interp_main(){
 LUT lut;lut.bake();std::mt19937_64 g(97113);
 for(int m=0;m<4;m++){
  std::vector<V> orig;std::array<std::vector<V>,6> enc;
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){V n=field(x,y,m);orig.push_back(n);for(int k=0;k<6;k++)enc[k].push_back(lut.encode(n,k));}
  Stat st[9];int count=60000,accepted=0,acceptedLocal=0;double reuse_max=0;
  for(int j=0;j<count;j++){
   double x=rnd(g,-.5,W-.5),y=rnd(g,-.5,H-.5);
   // half queries near true nearest normal (geometry-like query), half near precise bilinear center.
   V target=interp(orig,x,y);
   V query=unit(j&1?get(orig,int(floor(x+.5)),int(floor(y+.5))):target+randnorm(g)*.025);
   if(norm(target)<1e-6){query=get(orig,int(floor(x+.5)),int(floor(y+.5)));}
   V refs[5];double refscore[5];int truth=0;
   for(int k=0;k<5;k++){refs[k]=interp(orig,x+off[k][0],y+off[k][1]);refscore[k]=score(query,refs[k]);if(refscore[k]>refscore[truth])truth=k;}
   V vals[9][5];for(int scheme=0;scheme<6;scheme++)for(int k=0;k<5;k++)vals[scheme][k]=interp(enc[scheme],x+off[k][0],y+off[k][1]);
   auto sh=shared(enc[0],x,y,query,m);accepted+=sh.coherent;
   for(int k=0;k<5;k++){V independent=interp(enc[0],x+off[k][0],y+off[k][1],true);reuse_max=std::max(reuse_max,norm(independent-sh.v[k]));vals[6][k]=sh.v[k];vals[7][k]=sh.coherent?sh.v[k]:vals[0][k];vals[8][k]=sh.local[k]?sh.v[k]:vals[0][k];acceptedLocal+=sh.local[k];}
   for(int scheme=0;scheme<9;scheme++){
    st[scheme].add(vals[scheme][0],refs[0]);int chosen=0;
    for(int k=1;k<5;k++)if(score(query,vals[scheme][k])>score(query,vals[scheme][chosen]))chosen=k;
    double c=ambient(x+off[chosen][0],y+off[chosen][1],m)-ambient(x+off[truth][0],y+off[truth][1],m);
    bool wrong=m==2&&((x<W/2-.5)!=(x+off[chosen][0]<W/2-.5));
    st[scheme].pick(chosen,truth,refscore[truth]-refscore[chosen],c,wrong);
   }
  }
  printf("field%d acceptedCoherent%d/%d local footprints%d/%d shared exact max %.9g\n",m,accepted,count,acceptedLocal,count*5,reuse_max);
  for(int k=0;k<9;k++)st[k].print(k<6?names[k]:k==6?"decoded_each":k==7?"coherent_only":"local+known_depth");
 }
return 0;
}
#ifndef INTERP_LIBRARY
int main(){return interp_main();}
#endif
