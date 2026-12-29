// SPDX-License-Identifier: MIT
#pragma once
#ifdef TOOLS_ENABLED
#include "core/math/vector2.h"
#include "core/object/ref_counted.h"
#include "core/templates/vector.h"
#include "core/variant/dictionary.h"

class MathdotPeriodicUV : public RefCounted {
	GDCLASS(MathdotPeriodicUV, RefCounted);
protected:
	static void _bind_methods();
public:
	// Explicit repeat-only chart preprocessing; no resource or import mutation.
	static Dictionary prepare(const Vector<Vector2> &p_uv, const Vector<Vector2> &p_uv2,
			const Vector<int32_t> &p_chart_ids, const Vector<int32_t> &p_indices, bool p_repeat_only);
};
#endif // TOOLS_ENABLED

