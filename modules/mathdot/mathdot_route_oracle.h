#pragma once
#include "core/object/ref_counted.h"
#include "core/variant/variant.h"
#include "mathdot_route_oracle_math.h"

class MathdotRouteOracle : public RefCounted {
 GDCLASS(MathdotRouteOracle, RefCounted);
 mathdot_route::Oracle oracle;
protected:
 static void _bind_methods();
public:
 bool configure(int32_t p_node_count, const PackedInt32Array &p_from, const PackedInt32Array &p_to, const PackedInt64Array &p_costs, const PackedInt32Array &p_landmarks);
 bool set_snapshot(const PackedInt64Array &p_base_costs,const PackedInt32Array &p_extra_from,const PackedInt32Array &p_extra_to,const PackedInt64Array &p_extra_costs);
 Dictionary find_path(int32_t p_from,int32_t p_to) const;
};
