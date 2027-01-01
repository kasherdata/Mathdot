#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/typed_array.h"
class MathdotDriftField : public RefCounted {
 GDCLASS(MathdotDriftField,RefCounted);
protected:
 static void _bind_methods();
public:
 Dictionary bake(int nx,int nz,double spacing,double minimum_y,double maximum_y,const PackedVector3Array &triangles) const;
 Dictionary update_field(const Dictionary &grid,const PackedFloat64Array &depth,const Dictionary &params,const Array &commands) const;
};
