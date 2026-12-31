shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;
uniform vec3 curve=vec3(.10,0.,.14); // symmetric 2x2 curvature
uniform vec2 tilt=vec2(0.);
uniform float world_per_pixel=.005;
uniform vec3 f0=vec3(.87,.49,.13);
uniform vec3 base_color=vec3(.10,.045,.008);
uniform float roughness_value=.08;
uniform vec3 direction_to_light=vec3(.23,.2,1.);
uniform float light_energy=.045;
uniform float pixel_step=1.;
uniform vec2 expected_size=vec2(256.,192.);
uniform vec2 ellipse_radii=vec2(5.4,4.1);
uniform vec2 ellipse_axis=vec2(1.,0.);
uniform float inscribed_factor=.998; // conservative cos(pi / SEGMENTS) minus margin
uniform float mesh_max_gradient=1.;
uniform bool eligible_scene=false;
uniform bool enable_specialist=false;
uniform int diagnostic=0; // 1 = accepted mask, 2 = bound diagnostic RGB
varying vec2 patch_xy;
const float EPS=1e-8;
void vertex(){
    patch_xy=VERTEX.xy/world_per_pixel;
}
vec3 normal_raw(vec2 p){
    return vec3(curve.x*p.x+curve.y*p.y+tilt.x,curve.y*p.x+curve.z*p.y+tilt.y,1.);
}
float norm2(vec3 p){return dot(p,p);}
float max3(vec3 p){return max(p.x,max(p.y,p.z));}
bool inside_patch(vec2 p){
    vec2 e=vec2(dot(p,ellipse_axis),dot(p,vec2(-ellipse_axis.y,ellipse_axis.x)))/ellipse_radii;
    return dot(e,e)<inscribed_factor*inscribed_factor;
}
vec3 point_shade(vec3 raw,vec3 V,vec3 L,float alpha){
    vec3 N=normalize(raw);vec3 H=normalize(L+V);
    float nl=clamp(dot(N,L),0.,1.);float nv=clamp(dot(N,V),0.,1.);float nh=clamp(dot(N,H),0.,1.);
    // Stable equivalent cross-product formulation for NDF near a sharp peak.
    vec3 c=cross(N,H);float k=alpha/(dot(c,c)+(nh*alpha)*(nh*alpha));
    float D=k*k/PI;
    float G=.5/max((1.-alpha)*2.*nl*nv+alpha*(nl+nv),EPS);
    vec3 F=f0+(vec3(1.)-f0)*pow(1.-clamp(dot(L,H),0.,1.),5.);
    return base_color+light_energy*nl*D*G*F;
}
vec2 edge_mass(vec2 a,vec2 b,float alpha){
    vec2 e=b-a;float len=length(e);
    vec2 q=e/max(len,EPS);vec2 no=vec2(q.y,-q.x);
    float h=dot(a,no);float t0=dot(a,q);float t1=t0+len;float z=sqrt(alpha*alpha+h*h);
    float v=h/(2.*PI*z)*atan(len*z,z*z+t0*t1);
    return vec2(v,abs(v));
}
float edge_norm_min(vec3 n,vec3 A,vec3 B,float e,float halfstep){
    vec3 raw=n+A*e;float q=clamp(-dot(raw,B)/max(dot(B,B),EPS),-halfstep,halfstep);
    return length(raw+B*q);
}
void fragment(){
    vec3 L=normalize(direction_to_light);
    vec3 V=normalize(-VERTEX); // Actual Forward+ view_highp behavior, even ortho.
    vec3 H=normalize(L+V);
    float alpha=roughness_value*roughness_value;
    vec3 center=normal_raw(patch_xy);
    vec3 fallback=point_shade(center,V,L,alpha);
    bool accept=eligible_scene && enable_specialist;
    // Explicit authored patch and camera metadata. Don't infer provenance from
    // derivatives; instead verify expected slope/coordinate footprint.
    float hs=.5*pixel_step;
    vec2 ddx=dFdx(patch_xy);vec2 ddy=dFdy(patch_xy);
    accept=accept && length(vec2(abs(ddx.x),ddx.y)-vec2(pixel_step,0.))<.004*pixel_step && length(vec2(ddy.x,abs(ddy.y))-vec2(0.,pixel_step))<.004*pixel_step;
    accept=accept && length(VIEWPORT_SIZE-expected_size)<.01 && alpha>=.003 && alpha<=.02;
    vec2 p0=vec2(-hs,-hs);vec2 p1=vec2(hs,-hs);vec2 p2=vec2(hs,hs);vec2 p3=vec2(-hs,hs);
    accept=accept && inside_patch(patch_xy+p0) && inside_patch(patch_xy+p1) && inside_patch(patch_xy+p2) && inside_patch(patch_xy+p3);
    vec3 nx=vec3(curve.x,curve.y,0.);vec3 ny=vec3(curve.y,curve.z,0.);
    float determinant=dot(center,cross(nx,ny));
    accept=accept && determinant>1e-7;
    if(!accept){ALBEDO=diagnostic>0?vec3(0.):fallback;return;}
    vec3 n[4];n[0]=center+nx*p0.x+ny*p0.y;n[1]=center+nx*p1.x+ny*p1.y;n[2]=center+nx*p2.x+ny*p2.y;n[3]=center+nx*p3.x+ny*p3.y;
    float dmin=1e20;float dmax=0.;float normhi=0.;float normlo=1e20;
    float lm=1e20;float lM=-1e20;float vm=1e20;float vM=-1e20;
    vec3 T=normalize(cross(vec3(0.,1.,0.),H));vec3 B=cross(H,T);
    vec2 pp[4];
    for(int j=0;j<4;j++){
        float d=dot(n[j],H);float nn=length(n[j]);float l=dot(n[j],L);float v=dot(n[j],V);
        dmin=min(dmin,d);dmax=max(dmax,d);normlo=min(normlo,nn);normhi=max(normhi,nn);
        lm=min(lm,l);lM=max(lM,l);vm=min(vm,v);vM=max(vM,v);
        pp[j]=vec2(dot(n[j],T),dot(n[j],B))/max(d,EPS);
    }
    vec2 xymin=vec2((-center.x*ny.y+center.y*ny.x)/max(determinant,EPS),(nx.y*center.x-nx.x*center.y)/max(determinant,EPS));
    if(max(abs(xymin.x),abs(xymin.y))<=hs){normlo=1.;}
    normlo=min(normlo,edge_norm_min(center,nx,ny,-hs,hs));
    normlo=min(normlo,edge_norm_min(center,nx,ny,hs,hs));
    normlo=min(normlo,edge_norm_min(center,ny,nx,-hs,hs));
    normlo=min(normlo,edge_norm_min(center,ny,nx,hs,hs));
    // Actual tessellated heightfield maximum gradient supplied by construction.
    // Every patch point in footprint is at most this world-space displacement.
    float deltaP=world_per_pixel*pixel_step*.707106782*sqrt(1.+mesh_max_gradient*mesh_max_gradient);
    float dv=deltaP/max(length(VERTEX)-deltaP,EPS);
    float dh=dv/max(length(L+V)-dv,EPS);
    float dang=2.*asin(clamp(.5*dh,0.,1.));
    float dlog=2.*(1.-alpha*alpha)*dang/alpha;
    vm-=normhi*dv;vM+=normhi*dv;
    accept=accept && dmin>.7 && lm/normhi>.55 && vm/normhi>.55 && dlog<.20;
    if(!accept){ALBEDO=diagnostic>0?vec3(0.):fallback;return;}
    float denlo=2.*(1.-alpha)*vm+alpha*(1.+vm/max(lM,EPS))*normlo;
    float denhi=2.*(1.-alpha)*vM+alpha*(1.+vM/max(lm,EPS))*normhi;
    float wlo=.5*pow(normlo,5.)/max(dmax*denhi,EPS);
    float whi=.5*pow(normhi,5.)/max(dmin*denlo,EPS);
    // Real exact alignment solution inside original same-patch pixel, else center.
    vec2 target=H.xy/max(H.z,EPS)-center.xy;
    vec2 p=vec2((ny.y*target.x-ny.x*target.y)/max(determinant,EPS),(-nx.y*target.x+nx.x*target.y)/max(determinant,EPS));
    if(max(abs(p.x),abs(p.y))>hs){p=vec2(0.);}
    vec3 rep=center+nx*p.x+ny*p.y;vec3 rn=normalize(rep);
    float rl=dot(rn,L);float rv=dot(rn,V);
    float G=.5/max((1.-alpha)*2.*rl*rv+alpha*(rl+rv),EPS);
    float wrep=pow(length(rep),4.)/max(dot(rep,H),EPS)*G*rl;
    // FP32 cancellation gate is intentionally stricter than F64 research.
    // It is an empirical preflight gate, not a directed-rounding proof.
    vec2 mm=edge_mass(pp[0],pp[1],alpha)+edge_mass(pp[1],pp[2],alpha)+edge_mass(pp[2],pp[3],alpha)+edge_mass(pp[3],pp[0],alpha);
    accept=accept && mm.x>1e-3*mm.y && mm.x>0. && mm.x<=1.00001 && (whi-wlo)/max(wrep,EPS)<.30;
    vec3 F=f0+(vec3(1.)-f0)*pow(1.-clamp(dot(L,H),0.,1.),5.);
    vec3 dF=5.*(vec3(1.)-f0)*dh;
    float area=pixel_step*pixel_step;
    float coeff=light_energy*mm.x/max(determinant*area,EPS);
    vec3 est=coeff*wrep*F;
    vec3 lo=coeff*wlo*exp(-dlog)*max(vec3(0.),F-dF);
    vec3 hi=coeff*whi*exp(dlog)*min(vec3(1.),F+dF);
    vec3 bound=max(abs(est-lo),abs(hi-est));
    float rel=max3((hi-lo)/max(est,vec3(EPS)));
    accept=accept && rel<.60 && all(greaterThanEqual(est,vec3(0.))) && max3(est)<65500. && max3(bound)<65500.;
    if(diagnostic==1){ALBEDO=accept?vec3(1.):vec3(0.);}
    else if(diagnostic==2){ALBEDO=accept?bound:vec3(0.);}
    else {ALBEDO=accept?base_color+est:fallback;}
}
