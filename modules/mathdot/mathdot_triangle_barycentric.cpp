/**************************************************************************/
/*  mathdot_triangle_barycentric.cpp                                      */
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


#include "mathdot_triangle_barycentric.h"
#include "mathdot_triangle_barycentric_math.h"

#include "core/object/class_db.h"

void MathdotTriangleBarycentric::_bind_methods(){
	ClassDB::bind_method(D_METHOD("query","points","local_coordinates","abs_tolerance"),&MathdotTriangleBarycentric::query);
}
Dictionary MathdotTriangleBarycentric::query(const PackedFloat64Array &p_points,bool p_local_coordinates,double p_abs_tolerance) const {
	using namespace mathdot_barycentric;
	Dictionary out;
	out["ok"]=false;out["status"]="INVALID_INPUT";
	if(p_points.size()!=12)return out;
	Points p{};
	for(int i=0;i<12;++i)p[i]=p_points[i];
	const BaryResult r=mathdot_barycentric::query(p,p_local_coordinates,p_abs_tolerance);
	switch(r.status){
		case BaryStatus::INVALID_INPUT:return out;
		case BaryStatus::UNSUPPORTED_ARITHMETIC:out["status"]="UNSUPPORTED_ARITHMETIC";return out;
		case BaryStatus::DEGENERATE_OR_UNCERTAIN:out["status"]="DEGENERATE_OR_UNCERTAIN";return out;
		case BaryStatus::REFUSED_TOLERANCE:out["status"]="REFUSED_TOLERANCE";break;
		case BaryStatus::OK:out["status"]="OK";out["ok"]=true;break;
	}
	PackedFloat64Array lower,upper,weights,radius;
	for(int i=0;i<3;++i){
		lower.push_back(r.bounds[i].lo);upper.push_back(r.bounds[i].hi);
		weights.push_back(r.midpoint[i]);radius.push_back(r.radius[i]);
	}
	out["lower"]=lower;out["upper"]=upper;out["weights"]=weights;out["radius"]=radius;
	out["scale_exp"]=r.scale_exp;
	return out;
}
