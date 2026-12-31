shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled;
uniform int kind=0;
uniform bool city=false;
uniform bool calibration=false;
uniform int flash_phase=-1;
uniform vec2 output_size=vec2(1920.0,1080.0);
uniform float world_width=227.5555556;
varying vec2 canonical;
void vertex(){
 vec3 w=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
 canonical=vec2(w.x/world_width*192.0+96.0,64.0-w.y);
}
void fragment(){
 vec2 p=canonical*output_size/vec2(192.0,128.0);
 vec3 base=vec3(0.32,0.27,0.22),amp=vec3(0.025,0.018,0.012);
 vec2 freq=vec2(city?0.26:0.04,0.025);
 if(kind==1){base=vec3(0.45,0.38,0.31);amp=vec3(0.045,0.05,0.055);freq=vec2(0.025,city?0.35:0.04);}
 if(kind==2){base=vec3(0.32,0.32,0.33);amp=vec3(0.10,-0.02973,0.0);freq=vec2(city?0.39:0.16,0.05);}
 float ripple=0.0;
 for(int i=1;i<=96;i++){float k=float(i);ripple+=0.000004*sin(p.x*0.002*k+p.y*0.001*k+sin(k*0.7));}
 vec3 col=base+amp*sin(dot(p,freq))+vec3(ripple);
 if(kind==3){vec2 q=UV*2.0-1.0;float a=0.52+0.10*cos(18.0*q.x)*cos(12.0*q.y)+0.16*exp(-80.0*(q.x-0.33)*(q.x-0.33)-20.0*(q.y+0.2)*(q.y+0.2));col=a*vec3(1.0,0.68,0.49)+vec3(ripple);}
 if(kind==4){float a=0.33+0.19*sin(3.1*p.x+1.6*p.y);col=a*vec3(1.0,0.78,0.92)+vec3(ripple);}
 if(kind==5){float a=0.44+0.24*sin(0.9*p.x-0.82*p.y);col=a*vec3(1.0,0.78,0.92)+vec3(ripple);}
 if(kind<3 && flash_phase>=6 && flash_phase<=11 && canonical.x<60.0 && canonical.y>80.0){col+=vec3(0.3*sin(2.0*p.x+2.2*p.y+float(flash_phase)));}
 if(calibration){col=vec3(0.42+0.25*sin(1.34*p.x+1.87*p.y));}
 ALBEDO=max(col,vec3(0.0));
}
