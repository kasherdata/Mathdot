#define INTERP_LIBRARY
#include "../interp.cpp"
#include <fstream>
#include <iomanip>
int main(){
 LUT lut;lut.bake();std::mt19937_64 g(581317);
 std::ofstream j("fixture.json");j<<std::setprecision(12);j<<"{\"size\":[64,48],\"cardinal\":[";
 std::vector<V> normals={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
 for(int i=0;i<48;i++)normals.push_back(randnorm(g));
 for(int i=0;i<24;i++){double e=pow(10,rnd(g,-8,-2)),a=rnd(g,0,6.2831853);normals.push_back(unit(V{e*cos(a),e*sin(a),1}));}
 std::vector<int> cells;
 for(int i=0;i<(int)normals.size();i++){
  V v=unit(normals[i]);v={float(v.x),float(v.y),float(v.z)};float m=float(maxabs(v)),x=fabsf(v.x),y=fabsf(v.y),z=fabsf(v.z),a,b;
  if(z>=m){a=x/m;b=y/m;}else if(y>=m){a=x/m;b=z/m;}else{a=y/m;b=z/m;}if(a<b)std::swap(a,b);
  if(a>0){int k=std::clamp(int(a*N),0,N-1),l=std::clamp(int((b/a)*N),0,N-1);for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++)cells.push_back(std::clamp(l+dy,0,N-1)*N+std::clamp(k+dx,0,N-1));}
  V c=lut.encode(v,0,false,true);int code[3]={(int)std::round((c.x+1)*127.5),(int)std::round((c.y+1)*127.5),(int)std::round((c.z+1)*127.5)};
  if(i)j<<",";j<<"{\"normal\":["<<v.x<<","<<v.y<<","<<v.z<<"],\"axis\":"<<(a==0?"true":"false")<<",\"expected\":["<<code[0]<<","<<code[1]<<","<<code[2]<<"]}";
 }
 std::sort(cells.begin(),cells.end());cells.erase(std::unique(cells.begin(),cells.end()),cells.end());
 j<<"],\"lut_cells\":[";for(int i=0;i<(int)cells.size();i++){if(i)j<<",";j<<"["<<cells[i]<<","<<int(lut.t[0][cells[i]])<<"]";}j<<"],\"normal_hex\":[";
 const char*hex="0123456789abcdef";
 std::array<std::vector<V>,4> original;
 for(int m=0;m<4;m++){
  if(m)j<<",";j<<"\"";
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){V v=field(x,y,m);original[m].push_back(v);V q=lut.encode(v,0,false,true);int c[]={(int)std::round((q.x+1)*127.5),(int)std::round((q.y+1)*127.5),(int)std::round((q.z+1)*127.5),128};for(int k:c)j<<hex[k>>4]<<hex[k&15];}
  j<<"\"";
 }
 j<<"],\"queries\":[";
 int count=0;
 for(int m=0;m<4;m++)for(int k=0;k<64;k++){
  float u=float(rnd(g,0,1)),v=float(rnd(g,0,1));float stepx=1.f/W,stepy=1.f/H;
  if(k>=58&&k<61){u=(float(k%W)+.5f)/W;v=(float(k%H)+.5f)/H;} // exact/near centers guard refuses
  if(k>=61&&k<63){u=k==61?0.f:1.f;v=.31f;} // clamp boundary
  if(k==63)stepx=1.f/(W/2); // wrong screen increment
  double x=double(u)*W-.5,y=double(v)*H-.5;V query=unit(get(original[m],int(floor(x+.5)),int(floor(y+.5)))+randnorm(g)*.01);
  query={float(query.x),float(query.y),float(query.z)};
  int truth=0;double scores[5];for(int z=0;z<5;z++){float uu=u+float(off[z][0])*stepx,vv=v+float(off[z][1])*stepy;V r=interp(original[m],double(uu)*W-.5,double(vv)*H-.5);scores[z]=score(query,r);if(scores[z]>scores[truth])truth=z;}
  if(count++)j<<",";j<<"{\"uv\":["<<u<<","<<v<<"],\"step\":["<<stepx<<","<<stepy<<"],\"query\":["<<query.x<<","<<query.y<<","<<query.z<<"],\"layer\":"<<m<<",\"truth\":"<<truth<<",\"scores\":[";
  for(int z=0;z<5;z++){if(z)j<<",";j<<scores[z];}j<<"]}";
 }
 j<<"]}";fprintf(stderr,"cardinal %zu sparse cells %zu GI queries %d\n",normals.size(),cells.size(),count);
}
