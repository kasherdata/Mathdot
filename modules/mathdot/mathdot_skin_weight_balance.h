// SPDX-License-Identifier: MIT
#pragma once
#ifdef TOOLS_ENABLED
#include "core/object/ref_counted.h"
#include "core/variant/dictionary.h"
#include "core/templates/vector.h"

class MathdotSkinWeightBalance : public RefCounted {
	GDCLASS(MathdotSkinWeightBalance, RefCounted);
protected:
	static void _bind_methods();
public:
	static constexpr int MAX_WEIGHTS = 1048576;
	// Explicit asset-authoring transform; no mesh or importer side effects.
	static Dictionary prepare(const Vector<float> &p_weights, int p_influence_count);
};
#endif // TOOLS_ENABLED

