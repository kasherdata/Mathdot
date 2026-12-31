shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;
uniform int layer_id=0;
uniform float time_index=0.0;
uniform float world_per_film_pixel=0.005;
varying vec2 film_pixel;
void vertex(){
    film_pixel=vec2(VERTEX.x,-VERTEX.y)/world_per_film_pixel+vec2(128.0,96.0);
}
void fragment(){
    float x=film_pixel.x;
    float y=film_pixel.y;
    float t=time_index;
    vec3 col=vec3(0.0);
    bool mask=true;
    if(layer_id==0){
        x-=9.0*sin(t*.31);y-=3.0*sin(t*.27);
        float u=x-22.0; float v=y-101.0;
        float h=length(vec2(u*.87,v+12.0))-48.0;
        float h2=length(vec2(u*.88,v-14.0))-33.0;
        bool bars=(abs(h)<1.15 && x<84.0 && y<152.0) || (abs(h2)<.85 && x<80.0 && y>42.0);
        bars=bars||(abs(x-29.0-8.0*sin(y*.055))<.85 && y>18.0 && y<173.0);
        float cy=round((y-18.0)/12.0)*12.0+18.0;
        float cx=29.0+8.0*sin(cy*.055);
        bool beads=(dot(vec2(x-cx,y-cy),vec2(x-cx,y-cy))<3.6*3.6 && cy>20.0 && cy<174.0);
        mask=bars||beads;
        float spec=exp(-dot(vec2(x-cx+1.3,y-cy+1.0),vec2(x-cx+1.3,y-cy+1.0))/2.5);
        col=vec3(.36,.16,.035)+spec*vec3(6.2,3.8,.8)+(.15+.1*sin(y*.23))*vec3(.7,.34,.07);
    }else if(layer_id==1){
        float u=x-(128.0+2.0*sin(t*.23)); float v=y-(91.0+1.1*sin(t*.37));
        float r=length(vec2(u,v));float a=atan(v,u);
        bool core=r<48.0;bool ring=r>=42.0&&core;
        float relief=sin(.62*r+3.0*sin(9.0*a))*.5+.5;
        float weave=.5+.5*sin(1.8*u+5.0*sin(v*.09))*sin(1.65*v);
        vec3 face=vec3(.045,.23,.31)+relief*vec3(.06,.19,.18)+weave*vec3(.035,.055,.06);
        vec3 gold=vec3(.7,.32,.045)+(.5+.5*cos(37.0*a))*vec3(1.7,.75,.19);
        col=ring?gold:face;
        bool vine=abs(sin(6.0*a+.12*r))<.065 && r>11.0 && r<41.0;
        bool circ=abs(r-19.0)<.38 || abs(r-34.0)<.35;
        if(vine||circ){col=gold;}
        if(r<10.0){col=vec3(.42,.015,.038)+exp(-dot(vec2(u+3.0,v+4.0),vec2(u+3.0,v+4.0))/8.0)*vec3(6.0,1.4,1.4);}
        float theta=round((a+PI)/(TAU/42.0))*(TAU/42.0)-PI;
        vec2 d=vec2(u-51.0*cos(theta),v-51.0*sin(theta));
        bool bead=dot(d,d)<1.55*1.55;
        bool fine=abs(r-53.6)<.38;
        bool drops=v>37.0 && v<74.0 && abs(u-12.0*sin(v*.15))<.48;
        vec2 e=vec2(u-12.0*sin(74.0*.15),v-74.0);
        bool drop=dot(e,e)<2.6*2.6;
        mask=core||bead||fine||drops||drop;
        if(bead||fine||drops||drop){float shine=exp(-dot(d+vec2(.6,.45),d+vec2(.6,.45))/.45);col=gold+shine*vec3(4.0,2.0,.4);}
    }else{
        float u=x-2.0*sin(t*.17); float v=y;
        float gx=round((u-17.0)/40.0)*40.0+17.0; float gy=round((v-33.0)/43.0)*43.0+33.0;
        float dx=u-gx; float dy=v-gy;
        float rad=2.4+1.1*(.5+.5*cos(gx*.07+gy*.1));
        bool light=dx*dx+dy*dy<rad*rad;
        float hue=.5+.5*sin(gx*.1+gy*.06);
        vec3 lamp=vec3(9.6,3.1,.46)+hue*vec3(-4.0,1.9,5.5);
        float shade=.018+.014*(.5+.5*sin(u*.12+3.0*sin(v*.041)));
        col=shade*vec3(.62,.77,1.0)+(.03*exp(-(dx*dx+dy*dy)/24.0))*vec3(1.0,.48,.2);
        if(light){col=lamp;}
    }
    if(!mask){discard;}
    // No ALPHA write: opaque fragment or discard, no transparent blending.
    ALBEDO=col;
    // Calibration readback must confirm these actual linear HDR values.
}
