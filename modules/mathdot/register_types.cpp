/**************************************************************************/
/*  register_types.cpp                                                    */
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


#include "register_types.h"

#include "mathdot_advisor.h"
#include "mathdot_exact.h"
#include "mathdot_flesh_3d.h"
#include "mathdot_graphs.h"
#include "mathdot_scent_tracker.h"
#include "mathdot_shaders.h"
#include "mathdot_stained_glass.h"
#include "mathdot_regex.h"
#include "mathdot_groom.h"
#include "mathdot_deadline_walk.h"
#include "mathdot_surface_flow.h"
#include "mathdot_route_oracle.h"
#include "mathdot_local_diffusion.h"
#include "mathdot_animation_binding.h"
#include "mathdot_owned_scene.h"
#ifdef TOOLS_ENABLED
#include "mathdot_bc4_quality.h"
#endif
#include "mathdot_media.h"
#include "mathdot_coverage_mask.h"
#include "mathdot_triangle_distance.h"
#include "mathdot_cubic_arc_length.h"
#include "mathdot_segment_distance.h"
#include "mathdot_triangle_barycentric.h"
#include "mathdot_motion.h"
#include "mathdot_network.h"
#include "mathdot_planning.h"
#include "mathdot_random.h"
#include "mathdot_shapes.h"
#include "mathdot_statistics.h"
#include "mathdot_terrain.h"
#include "mathdot_living_clothing_3d.h"
#include "mathdot_tree_sway.h"

#include "core/object/class_db.h"

void initialize_mathdot_module(ModuleInitializationLevel p_level) {
#ifdef TOOLS_ENABLED
	if (p_level == MODULE_INITIALIZATION_LEVEL_EDITOR) {
		GDREGISTER_CLASS(MathdotOwnedScene);
		GDREGISTER_CLASS(MathdotBC4Quality);
		return;
	}
#endif
	if (p_level != MODULE_INITIALIZATION_LEVEL_SCENE) {
		return;
	}
	GDREGISTER_ABSTRACT_CLASS(MathdotAdvisor);
	GDREGISTER_ABSTRACT_CLASS(MathdotShaders);
	GDREGISTER_ABSTRACT_CLASS(MathdotGraphs);
	GDREGISTER_CLASS(MathdotCrowdFlow);
	GDREGISTER_CLASS(MathdotSpring);
	GDREGISTER_CLASS(MathdotMove);
	GDREGISTER_CLASS(MathdotSway);
	GDREGISTER_CLASS(MathdotTreeSway);
	GDREGISTER_CLASS(MathdotStainedGlass);
	GDREGISTER_CLASS(MathdotLivingClothing3D);
	GDREGISTER_CLASS(MathdotFlesh3D);
	GDREGISTER_INTERNAL_CLASS(MathdotFleshSolver);
	GDREGISTER_CLASS(MathdotTracker);
	GDREGISTER_CLASS(MathdotGait);
	GDREGISTER_CLASS(MathdotSpin);
	GDREGISTER_ABSTRACT_CLASS(MathdotMotion);
	GDREGISTER_ABSTRACT_CLASS(MathdotRandom);
	GDREGISTER_CLASS(MathdotSequence);
	GDREGISTER_CLASS(MathdotTiles);
	GDREGISTER_ABSTRACT_CLASS(MathdotShapes);
	GDREGISTER_CLASS(MathdotSurface);
	GDREGISTER_CLASS(MathdotScentTracker);
	GDREGISTER_CLASS(MathdotDeadlineWalk);
	GDREGISTER_CLASS(MathdotSurfaceFlow);
	GDREGISTER_CLASS(MathdotRouteOracle);
	GDREGISTER_CLASS(MathdotLocalDiffusion);
	GDREGISTER_ABSTRACT_CLASS(MathdotAnimationBinding);
	GDREGISTER_CLASS(MathdotRegex);
	GDREGISTER_ABSTRACT_CLASS(MathdotGroom);
	GDREGISTER_ABSTRACT_CLASS(MathdotTerrain);
	GDREGISTER_CLASS(MathdotWind);
	GDREGISTER_CLASS(MathdotWater);
	GDREGISTER_CLASS(MathdotText);
	GDREGISTER_ABSTRACT_CLASS(MathdotExact);
	GDREGISTER_CLASS(MathdotStateCoder);
	GDREGISTER_ABSTRACT_CLASS(MathdotRepair);
	GDREGISTER_ABSTRACT_CLASS(MathdotStatistics);
	GDREGISTER_CLASS(MathdotSkill);
	GDREGISTER_ABSTRACT_CLASS(MathdotSound);
	GDREGISTER_ABSTRACT_CLASS(MathdotTexture);
	GDREGISTER_ABSTRACT_CLASS(MathdotCoverageMask);
	GDREGISTER_CLASS(MathdotTriangleDistance);
	GDREGISTER_CLASS(MathdotCubicArcLength);
	GDREGISTER_CLASS(MathdotSegmentDistance);
	GDREGISTER_CLASS(MathdotTriangleBarycentric);
	GDREGISTER_CLASS(MathdotSchedule);
	GDREGISTER_CLASS(MathdotLootTable);
	GDREGISTER_CLASS(MathdotStateDiff);
}

void uninitialize_mathdot_module(ModuleInitializationLevel p_level) {
}
