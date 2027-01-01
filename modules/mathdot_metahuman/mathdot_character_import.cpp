// SPDX-License-Identifier: MIT
#include "mathdot_character_import.h"
#include "weight_projection.h"
#include "core/object/class_db.h"
void MathdotCharacterImport::_bind_methods() {
	ClassDB::bind_method(D_METHOD("reduce_influences","bones","weights","cap"),&MathdotCharacterImport::reduce_influences,DEFVAL(8));
}
Dictionary MathdotCharacterImport::reduce_influences(const PackedInt32Array &bones,const PackedFloat32Array &weights,int cap) const {
	Dictionary d;
	d["ok"]=false;
	if (bones.size()!=weights.size() || bones.size()>65536) return d;
	std::vector<mathdot_metahuman::Influence> input;
	input.reserve(bones.size());
	for(int i=0;i<bones.size();++i) input.push_back({bones[i],weights[i]});
	auto result=mathdot_metahuman::reduce(input,cap);
	if(!result.ok) return d;
	PackedInt32Array ids;
	PackedFloat32Array values;
	for(auto i:result.weights) {ids.push_back(i.bone);values.push_back(i.weight);}
	d["ok"]=true;
	d["bones"]=ids;
	d["weights"]=values;
	d["discarded_mass"]=result.discarded_mass;
	d["l2_squared"]=result.l2_squared;
	return d;
}

