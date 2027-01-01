/**************************************************************************/
/*  test_fork_lightmap_data.cpp                                           */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_lightmap_data)

#ifndef _3D_DISABLED

#include "core/io/resource_loader.h"
#include "core/io/resource_saver.h"
#include "scene/3d/lightmap_gi.h"
#include "tests/test_utils.h"

namespace TestForkLightmapData {

// Renderers decode a lightmap by this marker, so it must be saved with the light, and older bakes must not have it.
TEST_CASE("[SceneTree][Fork][LightmapGI] Baked light remembers how it was stored") {
	LightmapGI *node = memnew(LightmapGI);
	CHECK_MESSAGE(!node->is_accurate_directional(), "Bakes stay as they were unless asked.");
	node->set_accurate_directional(true);
	CHECK(node->is_accurate_directional());
	memdelete(node);

	for (bool accurate : { false, true }) {
		CAPTURE(accurate);
		Ref<LightmapGIData> data;
		data.instantiate();
		CHECK_FALSE(bool(data->get("_uses_accurate_directional")));
		data->set_uses_spherical_harmonics(true);
		data->set("_uses_accurate_directional", accurate);

		const String path = TestUtils::get_temp_path("fork_light.tres");
		REQUIRE(ResourceSaver::save(data, path) == OK);
		Ref<LightmapGIData> loaded = ResourceLoader::load(path, "", ResourceFormatLoader::CACHE_MODE_IGNORE);
		REQUIRE(loaded.is_valid());
		CHECK(loaded->is_using_spherical_harmonics());
		CHECK(bool(loaded->get("_uses_accurate_directional")) == accurate);
	}
}

} // namespace TestForkLightmapData

#endif // _3D_DISABLED
