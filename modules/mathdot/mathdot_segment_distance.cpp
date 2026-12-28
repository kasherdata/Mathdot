/**************************************************************************/
/*  mathdot_segment_distance.cpp                                          */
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


#include "mathdot_segment_distance.h"
#include "mathdot_segment_distance_math.h"
#include "core/object/class_db.h"

void MathdotSegmentDistance::_bind_methods() {
	ClassDB::bind_method(D_METHOD("query","points","local_coordinates","abs_tolerance","relative_tolerance"),&MathdotSegmentDistance::query,DEFVAL(0.0));
}
Dictionary MathdotSegmentDistance::query(const PackedFloat64Array &p_points,bool p_local_coordinates,double p_abs_tolerance,double p_relative_tolerance) const {
	using namespace mathdot_segment_distance;
	Dictionary out;
	out["ok"]=false;out["status"]="INVALID_INPUT";
	if(p_points.size()!=12)return out;
	Points p{};
	for(int i=0;i<12;++i)p[i]=p_points[i];
	const SegmentResult r=mathdot_segment_distance::query(p,p_local_coordinates,p_abs_tolerance,p_relative_tolerance);
	switch(r.status){
		case SegmentStatus::INVALID_INPUT:return out;
		case SegmentStatus::UNSUPPORTED_ARITHMETIC:out["status"]="UNSUPPORTED_ARITHMETIC";return out;
		case SegmentStatus::REFUSED_TOLERANCE:out["status"]="REFUSED_TOLERANCE";break;
		case SegmentStatus::OK:out["status"]="OK";out["ok"]=true;break;
	}
	out["lower"]=r.distance.lo;out["upper"]=r.distance.hi;out["midpoint"]=r.midpoint;out["radius"]=r.radius;
	out["candidate_count"]=r.candidate_count;out["certificate_count"]=r.certificate_count;
	switch(r.route){
		case Route::COINCIDENT_ENDPOINT:out["route"]="COINCIDENT_ENDPOINT";break;
		case Route::BASELINE:out["route"]="BASELINE";break;
		case Route::CROSS:out["route"]="CROSS";break;
		default:out["route"]="NONE";break;
	}
	return out;
}
