#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/typed_array.h"
class MathdotSetDressing : public RefCounted {
 GDCLASS(MathdotSetDressing,RefCounted);
protected:
 static void _bind_methods();
public:
 Dictionary bake(const Dictionary &room,const Array &catalog,const Array &rules,int64_t seed,const Array &locked) const;
};
