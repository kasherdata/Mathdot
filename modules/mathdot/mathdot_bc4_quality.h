// SPDX-License-Identifier: MIT
#pragma once
#ifdef TOOLS_ENABLED
#include "core/io/image.h"
#include "core/object/ref_counted.h"
#include "core/variant/dictionary.h"

class MathdotBC4Quality : public RefCounted {
	GDCLASS(MathdotBC4Quality, RefCounted);

protected:
	static void _bind_methods();

public:
	// Explicit editor/asset-authoring operation only. No importer/default hook.
	static constexpr int QUALITY_LOCAL = 0;
	static constexpr int QUALITY_EXACT = 1;
	static constexpr int MAX_AXIS = 4096;
	static constexpr int MAX_PIXELS = 1048576;
	static constexpr int MAX_TOTAL_NODES = 8000000;
	static Dictionary compress_r8(const Ref<Image> &p_source, int p_quality_mode, int p_exact_node_budget = MAX_TOTAL_NODES);
};
#endif // TOOLS_ENABLED
