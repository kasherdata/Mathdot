// SPDX-License-Identifier: MIT
#include "mathdot_destruction.h"
#include "break_graph.h"
#include "core/object/class_db.h"
void MathdotBreakGraph::_bind_methods(){ClassDB::bind_method(D_METHOD("propagate","offsets","dependencies","released","event"),&MathdotBreakGraph::propagate);}
PackedByteArray MathdotBreakGraph::propagate(const PackedInt32Array &p_offsets,const PackedInt32Array &p_dependencies,const PackedByteArray &p_released,int p_event) const {
 if(p_offsets.size()>513||p_dependencies.size()>4096||p_released.size()>512)return {};
 std::vector<int> offsets,dependencies;std::vector<uint8_t> released;
 for(int i=0;i<p_offsets.size();++i)offsets.push_back(p_offsets[i]);
 for(int i=0;i<p_dependencies.size();++i)dependencies.push_back(p_dependencies[i]);
 for(int i=0;i<p_released.size();++i)released.push_back(p_released[i]);
 auto result=mdbreak::propagate(offsets,dependencies,released,p_event);
 PackedByteArray out;out.resize(result.size());for(int i=0;i<int(result.size());++i)out.set(i,result[i]);return out;
}
