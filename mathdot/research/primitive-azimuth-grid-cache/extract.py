from pathlib import Path
import re,sys
src=Path(sys.argv[1]).read_text()
f=open("bodies.inc","w")
for k in ("Sphere","Capsule"):
 start=src.index("void "+k+"Mesh::create_mesh_array(")
 end=src.index("\n}\n",start)+2
 body=src[start:end]
 body=body.replace("void "+k+"Mesh::create_mesh_array(Array &p_arr,","Mesh "+k+"( ").replace("LocalVector<","std::vector<")
 body=body[:body.index("\n\tp_arr[")]+"\nreturn {std::move(points),std::move(normals),std::move(tangents),std::move(uvs),std::move(uv2s),std::move(indices)};\n}\n#undef ADD_TANGENT\n"
 f.write("template<int mode> __attribute__((noinline)) "+body.replace("point = 0;",'''point = 0;
 struct Angle {float u,x,z;};
 std::vector<Angle> angles;
 if constexpr(mode==1) {
   angles.reserve(radial_segments+1);
   for(int i=0;i<=radial_segments;i++) {
      float u=i; u/=radial_segments;
      float x=i==radial_segments?0.0: SIGN Math::sin(u*Math::TAU);
      float z=i==radial_segments?1.0:Math::cos(u*Math::TAU);
      angles.push_back({u,x,z});
   }
 }
 '''.replace("SIGN","-" if k=="Capsule" else ""),1).replace(
  "if (i == radial_segments) {","if constexpr(mode==1) { u=angles[i].u; x=angles[i].x; z=angles[i].z; } else if constexpr(mode==2) {x=0;z=1;} else if (i == radial_segments) {") )
