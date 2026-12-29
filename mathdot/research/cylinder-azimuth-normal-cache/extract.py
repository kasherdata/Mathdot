from pathlib import Path
import hashlib,re,sys
src=Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(b'blob '+str(len(src)).encode()+b'\0'+src).hexdigest()=="5e3aedf01f57c30fd5cd91a3214910a3b3787f64"
src=src.decode()
start=src.index("void CylinderMesh::create_mesh_array(")
end=src.index("\n}\n",start)+2
b=src[start:end].replace("void CylinderMesh::create_mesh_array(Array &p_arr,","Mesh cylinder(").replace("LocalVector<","std::vector<")
b=b[:b.index("\n\tp_arr[")]+"\nreturn {std::move(points),std::move(normals),std::move(tangents),std::move(uvs),std::move(uv2s),std::move(indices)};\n}\n#undef ADD_TANGENT\n"
assert b.count("if (i == radial_segments) {")==3
b=b.replace("const real_t side_normal_y = (bottom_radius - top_radius) / height;",'''const real_t side_normal_y = (bottom_radius - top_radius) / height;
 // Gate nonfinite slope to preserve original exceptional behavior.
 bool use_cache=mode!=0 && radial_segments>=4 && std::isfinite(side_normal_y);
 struct Angle {float u,x,z; Vector3 normal;};
 std::vector<Angle> a;
 if (use_cache) {
   a.reserve(radial_segments+1);
   for (int i=0;i<=radial_segments;i++) {
      float u=i; u/=radial_segments;
      float x=0.0,z=1.0;
      if(i!=radial_segments){x=Math::sin(u*Math::TAU);z=Math::cos(u*Math::TAU);}
      Vector3 n{0,0,0};
      if constexpr(mode==2) n=Vector3(x,side_normal_y,z).normalized();
      a.push_back({u,x,z,n});
   }
 }''')
b=b.replace("if (i == radial_segments) {","if (use_cache) { x=a[i].x; z=a[i].z; } else if (i == radial_segments) {")
b=b.replace("normals.push_back(Vector3(x, side_normal_y, z).normalized());","normals.push_back(mode==2 && use_cache ? a[i].normal : Vector3(x, side_normal_y, z).normalized());")
Path("bodies.inc").write_text("template<int mode> __attribute__((noinline)) "+b)
