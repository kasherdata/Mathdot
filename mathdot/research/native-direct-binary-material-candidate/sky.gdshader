shader_type sky;
void sky(){
	float t=clamp(EYEDIR.y*.5+.5,0.0,1.0);
	vec3 warm=vec3(.33,.13,.05);
	vec3 cool=vec3(.06,.17,.35);
	float spot=pow(max(dot(normalize(EYEDIR),normalize(vec3(.3,.15,1.0))),0.0),32.0);
	COLOR=mix(warm,cool,t)+spot*vec3(.4,.32,.17);
}
