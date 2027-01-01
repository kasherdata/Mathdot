shader_type canvas_item;
render_mode unshaded;
uniform sampler2D m01 : filter_nearest, repeat_disable;
uniform sampler2D m23 : filter_nearest, repeat_disable;
uniform int mode = 0;
uniform int family = 0;
uniform bool narrow_tag = false;
uniform bool show_fallback = false;
uniform float rho : hint_range(0.5,0.998) = 0.95;
uniform float phase = 0.0;
const float TWO_PI = 6.283185307179586;
vec2 cmul(vec2 a, vec2 b) { return vec2(a.x*b.x-a.y*b.y,a.x*b.y+a.y*b.x); }
vec2 cconj(vec2 a) { return vec2(a.x,-a.y); }
bool finite2(vec2 a) { return all(lessThan(abs(a),vec2(1e18))); }
float conventional(vec4 lo, vec4 hi, float r, float phi) {
	if (!finite2(lo.xy) || !finite2(lo.zw) || !finite2(hi.xy) || !finite2(hi.zw)) return 0.0;
	vec2 z=r*vec2(cos(phi),-sin(phi));
	vec2 z2=cmul(z,z),z3=cmul(z2,z),z4=cmul(z3,z);
	float f=1.0+2.0*(cmul(lo.xy,z).x+cmul(lo.zw,z2).x+cmul(hi.xy,z3).x+cmul(hi.zw,z4).x);
	float value=f*(1.0-r)/(1.0+r);
	if (!(value>=-1e18 && value<=1e18)) return 0.0;
	return clamp(value,0.0,1.0);
}
// y is 1 if rational was accepted, 0 if guarded conventional fallback.
vec2 rational(vec4 lo, vec4 hi, float r, float phi, float fallback) {
	vec2 c[5]; vec2 a[5]; vec2 na[5]; vec2 b[4];
	c[0]=vec2(1.0,0.0); c[1]=lo.xy; c[2]=lo.zw; c[3]=hi.xy; c[4]=hi.zw;
	for (int j=0;j<5;j++) {a[j]=vec2(0.0);na[j]=vec2(0.0);}
	for (int j=1;j<5;j++) {
		if (!finite2(c[j]) || dot(c[j],c[j])>1.0001) return vec2(fallback,0.0);
		c[j]*=0.99999;
	}
	float residual_energy=1.0;
	for (int k=1;k<5;k++) {
		if (!(residual_energy>1e-7 && residual_energy<=1.0001)) return vec2(fallback,0.0);
		vec2 d=c[k];
		for (int j=1;j<k;j++) d-=cmul(a[j],c[k-j]);
		vec2 refl=d/residual_energy;
		float rr=dot(refl,refl);
		if (!(rr>=0.0 && rr<0.999999)) return vec2(fallback,0.0);
		for (int j=1;j<k;j++) na[j]=a[j]-cmul(refl,cconj(a[k-j]));
		na[k]=refl;
		for (int j=1;j<=k;j++) a[j]=na[j];
		residual_energy*=1.0-rr;
	}
	for (int k=0;k<4;k++) {
		b[k]=c[k];
		for (int j=1;j<=k;j++) b[k]-=cmul(a[j],c[k-j]);
	}
	vec2 z=r*vec2(cos(phi),-sin(phi));
	vec2 A=vec2(0.0),B=vec2(0.0);
	for (int j=4;j>=1;j--) A=cmul(A+a[j],z);
	for (int j=3;j>=0;j--) B=cmul(B,z)+b[j];
	vec2 den=vec2(1.0,0.0)-A;
	float den2=dot(den,den);
	if (!(den2>1e-12 && den2<1e18) || !finite2(B)) return vec2(fallback,0.0);
	float value=(2.0*cmul(B,cconj(den)).x/den2-1.0)*(1.0-r)/(1.0+r);
	if (!(value>=-0.001 && value<=1.001)) return vec2(fallback,0.0);
	return vec2(clamp(value,0.0,1.0),1.0);
}
float angle_at(vec2 uv, int j) {
	float u=(float(j)+0.5)/40.0;
	float base=TWO_PI*uv.x+0.35*sin(TWO_PI*uv.y);
	float span=0.65+0.25*cos(TWO_PI*uv.y);
	float cover=0.5+0.42*sin(TWO_PI*uv.x+TWO_PI*uv.y);
	if (family==0) return base+(u<cover?-span:span);
	if (family==1) return base+0.025*sin(TWO_PI*u+TWO_PI*uv.y);
	if (family==2) return base+1.2*sin(TWO_PI*u+TWO_PI*uv.x)+0.65*sin(2.0*TWO_PI*u+TWO_PI*uv.y);
	return base+floor(float(j*5)/40.0)*TWO_PI/5.0;
}
float reference(vec2 uv,float r,float phi) {
	float sum=0.0;
	for (int j=0;j<40;j++) {
		float sn=sin(0.5*(angle_at(uv,j)-phi));
		float d=(1.0-r)*(1.0-r);
		sum+=d/(d+4.0*r*sn*sn);
	}
	return sum/40.0;
}
void fragment() {
	vec2 dims=vec2(96.0,32.0);
	vec2 uv=(floor(clamp(UV,vec2(0.0),vec2(0.999999))*dims)+0.5)/dims;
	float r=clamp(rho,0.5,0.998);
	float v=0.0;
	bool rejected=false;
	if (mode==3) { v=reference(uv,r,phase); }
	else {
		vec4 lo=texture(m01,uv), hi=texture(m23,uv);
		float f=conventional(lo,hi,r,phase);
		v=f;
		if (mode==1 || (mode==2 && narrow_tag)) {
			vec2 answer=rational(lo,hi,r,phase,f);
			v=answer.x;
			rejected=answer.y<0.5;
		}
	}
	vec3 tint=vec3(0.035,0.042,0.055)+vec3(0.90,0.67,0.36)*v;
	if (show_fallback && rejected) tint=mix(tint,vec3(1.0,0.0,1.0),0.75);
	COLOR=vec4(tint,1.0);
}
