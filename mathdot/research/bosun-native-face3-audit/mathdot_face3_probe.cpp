#include "mathdot_face3_probe.h"
#include "core/math/face3.h"
#include "core/object/class_db.h"
void MathdotFace3Probe::_bind_methods() {
 ClassDB::bind_static_method("MathdotFace3Probe", D_METHOD("real_bits"), &MathdotFace3Probe::real_bits);
 ClassDB::bind_static_method("MathdotFace3Probe", D_METHOD("closest_points","queries"), &MathdotFace3Probe::closest_points);
}
int MathdotFace3Probe::real_bits(){return sizeof(real_t)*8;}
PackedFloat64Array MathdotFace3Probe::closest_points(const PackedVector3Array &q){
 PackedFloat64Array out;
 if(q.size()%4||q.size()>400000)return out;
 out.resize(q.size());
 for(int i=0;i<q.size();i+=4){
  Face3 f(q[i],q[i+1],q[i+2]);const Vector3 p=q[i+3],c=f.get_closest_point_to(p);
  out.set(i,double(c.x));out.set(i+1,double(c.y));out.set(i+2,double(c.z));out.set(i+3,double(c.distance_to(p)));
 }
 return out;
}
