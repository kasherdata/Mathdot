#version 450

// Test-only native staged-frame point solver; bind actual private cage SSBOs.
// One invocation owns all eight distinct nodes of a verified generated full cube.
// Axis-aligned static contact: coupled box QP (enumerated active sets) for
// position and friction-zero velocity. Oblique active, travel active, and
// potentially reachable non-lattice bounds refuse. Globally separated axis
// planes omit interval bounds but keep the guarded endpoint check.
layout(local_size_x=1, local_size_y=1, local_size_z=1) in;

layout(std430,set=0,binding=0) readonly buffer Fixture {
    vec4 step;       // dt, lag, drag, h
    vec4 material;   // rho, explicit mount per area, surface ks, alpha
    vec4 holder_min; // xyz, travel radius
    vec4 holder_max; // xyz, reserved zero
    uvec4 counts;    // 8 points, 1 cell, wall count <=3, flags=0
    uvec4 owners;    // soft tag, distinct holder tag, fixture generation, reserved zero
    vec4 walls[3];   // validated actual common static halfspace n.xyz dot(pos)>=w
    vec4 structural[2]; // CPU native builder structural hold, canonical order
} p;

struct NodeInput {
    vec4 x;          // displacement, unused w=0
    vec4 v;          // relative velocity, unused w=0
    vec4 force;      // summed actual native cell forces (N), unused w=0
    vec4 pull;       // native pull (m/s^2), inverse mass (kg^-1)
    vec4 hold;       // raw scalar structure/kg, raw total before floor, packed speed.w, reach_index
};
// Actual native std430 point and motion layout, mathdot_flesh.glsl.
struct NativePoint {
    vec3 rest; float outside;
    uvec2 bones; uvec2 weights;
    float inverse_mass; float hold; uint skip; uint near_skin;
};
struct Motion { vec4 moved; vec4 speed; };
layout(std430,set=0,binding=1) readonly buffer NativePoints { NativePoint data[]; } points;
layout(std430,set=0,binding=2) readonly buffer PointCells { uint data[]; } point_cells;
layout(std430,set=0,binding=3) readonly buffer CellPoints { uint data[]; } cell_points;
layout(std430,set=0,binding=4) buffer Motions { Motion data[]; } motions;
layout(std430,set=0,binding=5) readonly buffer Forces { float data[]; } forces;
layout(std430,set=0,binding=6) readonly buffer Pulls { vec4 data[]; } pulls;
layout(std430,set=0,binding=7) readonly buffer Walls { vec4 data[][3]; } native_walls;
// code,node,stage,completed. New stage frame initializes code=0,
// no_node,stage=0,completed=0; failure is sticky across remaining steps.
layout(std430,set=0,binding=8) buffer Status {
    uvec4 data;
    uvec4 frame; // generation, expected steps, injected-failure step (UINT_MAX off), reserved
} status_out;
struct TraceNode { NodeInput before; vec4 x; vec4 v; vec4 reaction; vec4 position_impulse; vec4 velocity_impulse; vec4 pre_velocity; vec4 native_meta; };
layout(std430,set=0,binding=9) buffer Trace { TraceNode data[]; } trace;
layout(std430,set=0,binding=10) readonly buffer Pressure { float data[]; } pressure;
NodeInput local_input[8];
uint sorted_index[8];

const uint OK=0u, LEGACY=1u, INVALID=2u, HOLD=3u, NORMAL=4u,
           INITIAL_CONSTRAINT=5u, END_CONSTRAINT=6u, MATRIX=7u, CAP=8u, QP=9u;
const uint NO_NODE=0xffffffffu;
const float EPS=1.1920928955078125e-7;
const float FAR=1e10; // inactive sentinel, all certified lattice bounds much smaller
const int base_nodes[4]=int[4](0,2,4,6);
const int upper_nodes[4]=int[4](1,3,5,7);

bool finite1(float a) {return !isnan(a)&&!isinf(a);}
bool finite3(vec3 a) {return !any(isnan(a))&&!any(isinf(a));}
bool finite4(vec4 a) {return !any(isnan(a))&&!any(isinf(a));}
float maxabs(vec4 a) {return max(max(abs(a.x),abs(a.y)),max(abs(a.z),abs(a.w)));}
vec3 rest_at(int i,float h) {
    return h*vec3(float((i>>2)&1),float((i>>1)&1),float(i&1));
}
bool near_equal(float a,float b) {
    return finite1(a)&&finite1(b)&&abs(a-b)<=8.0*EPS*max(abs(a),abs(b));
}
void refuse(uint code,uint node,uint stage) {
    status_out.data=uvec4(code,node,stage,status_out.data.w);
}

// Only exact signed coordinate axes contribute to this box QP.
int axis_of(vec3 n) {
    for(int a=0;a<3;a++){
        vec3 e=vec3(0.0);
        e[a]=1.0;
        if(all(equal(n,e))||all(equal(n,-e)))return a;
    }
    return -1;
}

// h is a positive power of two. All actual finite axis coordinates must be
// exact integer multiples of h/32 with |integer|<=131072. Rest is 0 or h,
// hence bound minus rest is an exactly representable binary32 subtraction.
// Inequality comparisons in displacement space then test actual physical
// axis halfspaces without recovering rounded rest+displacement coordinates.
bool lattice(float x,float q) {
    float t=x/q;
    return finite1(t)&&abs(t)<=131072.0&&t==round(t)&&x==t*q;
}

// Exact signed axis minimum over all rest corners and the full travel ball:
 // min(n dot rest) - radius. 32 EPS times the magnitude sum conservatively
 // bounds the two rounded subtractions and scale evaluation. No endpoint
 // rounding or contact tolerance is used to admit a nonlattice bound.
bool globally_inactive_axis(vec4 w,int a) {
    float r=p.holder_min.w;
    float lower=w[a]>0.0?0.0:-p.step.w;
    float margin=(lower-r)-w.w;
    float scale=abs(lower)+r+abs(w.w);
    return finite1(margin)&&finite1(scale)&&margin>32.0*EPS*scale;
}

bool bounds_for(int i,out vec3 lo,out vec3 hi) {
    vec3 rest=rest_at(i,p.step.w);
    lo=vec3(-FAR);
    hi=vec3(FAR);
    if((i&1)==0){
        lo.xy=p.holder_min.xy-rest.xy;
        hi.xy=p.holder_max.xy-rest.xy;
        lo.z=0.0;hi.z=0.0;
    }else{
        lo.z=-rest.z; // actual finite holder top, upper projection checked separately
    }
    for(uint j=0u;j<p.counts.z;j++){
        vec4 w=p.walls[j];
        int a=axis_of(w.xyz);
        if(a<0||!lattice(w.w,p.step.w/32.0))continue; // preflight certified any nonlattice axis
        if(w[a]>0.0)lo[a]=max(lo[a],w.w-rest[a]);
        else hi[a]=min(hi[a],-w.w-rest[a]);
    }
    for(int a=0;a<3;a++){
        if((i&1)==0&&a==2){
            if(lo[a]!=0.0||hi[a]!=0.0)return false;
        }else if(!(lo[a]<hi[a]))return false; // equality boxes unsupported; no rank fiction
    }
    return true;
}

bool feasible_position(int i,vec3 x,vec3 v,vec3 lo,vec3 hi) {
    if(!finite3(x)||!finite3(v)||any(lessThan(x,lo))||any(greaterThan(x,hi)))return false;
    float h=p.step.w;
    vec3 rest=rest_at(i,h);
    vec3 q=rest+x;
    if(!finite3(q))return false;
    if((i&1)==0 && (x.z!=0.0 || v.z!=0.0))return false;
    // Upper projection is an admission guard, not artificial vertical walls.
    if((i&1)!=0){
        for(int a=0;a<2;a++){
            float g=32.0*EPS*(abs(rest[a])+abs(x[a])+abs(p.holder_min[a])+abs(p.holder_max[a])+h);
            if(!(q[a]>p.holder_min[a]+g && q[a]<p.holder_max[a]-g))return false;
        }
    }
    float travel2=p.holder_min.w*p.holder_min.w;
    float length2=dot(x,x);
    if(!finite1(length2)||!finite1(travel2)||!(travel2-length2>32.0*EPS*(travel2+length2)))return false;
    for(uint j=0u;j<p.counts.z;j++){
        vec4 w=p.walls[j];
        if(axis_of(w.xyz)>=0&&lattice(w.w,h/32.0))continue;
        float value=dot(w.xyz,q);
        float bound=dot(abs(w.xyz),abs(rest)+abs(x))+abs(w.w);
        float guard=32.0*EPS*bound;
        if(!finite1(value)||!finite1(bound)||!(value-w.w>guard))return false;
    }
    return true;
}

bool feasible_velocity(vec3 x,vec3 v,vec3 lo,vec3 hi) {
    for(int a=0;a<3;a++){
        if((x[a]==lo[a]&&v[a]<0.0)||(x[a]==hi[a]&&v[a]>0.0))return false;
    }
    return true;
}

float hadamard(int mode,int node) {
    int bit=mode&node;
    return ((bit^(bit>>1))&1)==0 ? 0.5 : -0.5;
}

// GLSL matrices are column-major. SPD factorization with explicit finite and
// relative pivot checks; no pivot replacement or diagonal regularization.
bool factor4(mat4 A,out mat4 L) {
    L=mat4(0.0);
    float largest=0.0;
    for(int i=0;i<4;i++)largest=max(largest,A[i][i]);
    if(!finite1(largest)||!(largest>0.0))return false;
    for(int i=0;i<4;i++){
        for(int j=0;j<=i;j++){
            float s=A[j][i];
            for(int k=0;k<j;k++)s-=L[k][i]*L[k][j];
            if(!finite1(s))return false;
            if(i==j){
                if(!(s>1e-6*largest))return false;
                L[j][i]=sqrt(s);
            }else{
                L[j][i]=s/L[j][j];
            }
            if(!finite1(L[j][i]))return false;
        }
    }
    return true;
}

bool solve4(mat4 A,mat4 L,vec4 b,out vec4 v) {
    vec4 y=vec4(0.0);
    v=vec4(0.0);
    for(int i=0;i<4;i++){
        float s=b[i];
        for(int j=0;j<i;j++)s-=L[j][i]*y[j];
        y[i]=s/L[i][i];
    }
    for(int i=3;i>=0;i--){
        float s=y[i];
        for(int j=i+1;j<4;j++)s-=L[i][j]*v[j];
        v[i]=s/L[i][i];
    }
    if(!finite4(v))return false;
    float amax=0.0;
    for(int i=0;i<4;i++){
        float row=0.0;
        for(int j=0;j<4;j++)row+=abs(A[j][i]);
        amax=max(amax,row);
    }
    float residual=maxabs(A*v-b);
    float bound=amax*maxabs(v)+maxabs(b);
    return finite1(residual)&&finite1(bound)&&residual<=64.0*EPS*bound;
}

// Joint four-coordinate convex box QP. For a positive definite A the
// minimizer of 1/2(q-target)^T A(q-target) over interval constraints obeys
// free-row zero gradient, lower-active nonnegative gradient, upper-active
// nonpositive gradient. Enumerate all 3^4 fixed sets; each remaining
// principal block is solved together. No independent bottom-node clipping.
bool box4(mat4 A,vec4 target,vec4 lo,vec4 hi,out vec4 best,out int active_count) {
    best=target;active_count=0;
    if(!finite4(target)||maxabs(target)>=FAR*0.5)return false;
    if(all(greaterThanEqual(target,lo))&&all(lessThanEqual(target,hi)))return true;
    float scale=0.0;
    for(int i=0;i<4;i++)scale=max(scale,A[i][i]);
    if(!finite1(scale)||!(scale>0.0))return false;
    vec4 orig=A*target;
    float best_objective=FAR;
    bool found=false;
    for(int mask=1;mask<81;mask++){
        int code=mask;int status[4];vec4 fixed_value=vec4(0.0);
        bool skip=false;int count=0;
        for(int i=0;i<4;i++){
            status[i]=code%3;code/=3;
            if(status[i]==1){
                if(lo[i]<=-FAR){skip=true;break;}
                fixed_value[i]=lo[i];count++;
            }else if(status[i]==2){
                if(hi[i]>=FAR){skip=true;break;}
                fixed_value[i]=hi[i];count++;
            }
        }
        if(skip)continue;
        mat4 B=A;vec4 rhs=orig;
        for(int i=0;i<4;i++){
            if(status[i]==0){
                for(int j=0;j<4;j++)if(status[j]!=0)rhs[i]-=A[j][i]*fixed_value[j];
            }
        }
        for(int j=0;j<4;j++){
            if(status[j]!=0){
                for(int i=0;i<4;i++){B[j][i]=0.0;B[i][j]=0.0;}
                B[j][j]=scale;rhs[j]=scale*fixed_value[j];
            }
        }
        mat4 L;vec4 q;
        if(!factor4(B,L)||!solve4(B,L,rhs,q))continue;
        // Equality coordinates assigned the exact certified constraint value.
        // This is the active-set equality solve, not a sequential correction.
        for(int i=0;i<4;i++)if(status[i]!=0)q[i]=fixed_value[i];
        if(!finite4(q)||any(lessThan(q,lo))||any(greaterThan(q,hi)))continue;
        vec4 grad=A*(q-target);
        float normA=0.0;
        for(int i=0;i<4;i++){
            float row=0.0;
            for(int j=0;j<4;j++)row+=abs(A[j][i]);
            normA=max(normA,row);
        }
        float tol=64.0*EPS*normA*(maxabs(q)+maxabs(target));
        if(!finite4(grad)||!finite1(tol))continue;
        for(int i=0;i<4;i++){
            if((status[i]==0&&abs(grad[i])>tol)||(status[i]==1&&grad[i]<-tol)||(status[i]==2&&grad[i]>tol)){
                skip=true;break;
            }
        }
        if(skip)continue;
        float objective=dot(q-target,grad);
        if(!finite1(objective)||objective<0.0)continue;
        if(!found||count<active_count||(count==active_count&&objective<best_objective)){
            found=true;best=q;best_objective=objective;active_count=count;
        }
    }
    return found;
}

void main() {
    // A singleton dispatch is required (if over-dispatched, only invocation 0 writes).
    if(any(notEqual(gl_GlobalInvocationID,uvec3(0u))))return;
    if(status_out.data.x!=OK)return;
    if(status_out.frame.x!=p.owners.z||status_out.frame.y==0u||status_out.frame.y>128u||
       status_out.frame.w!=0u||status_out.data.w>=status_out.frame.y||
       trace.data.length()!=int(status_out.frame.y)*8){
        refuse(INVALID,NO_NODE,0u);return;
    }
    if(status_out.frame.z==status_out.data.w){refuse(10u,NO_NODE,0u);return;}
    if(p.material.w==0.0){refuse(LEGACY,NO_NODE,0u);return;}
    if(points.data.length()!=8||point_cells.data.length()!=64||cell_points.data.length()!=8||
       motions.data.length()!=8||forces.data.length()!=24||pulls.data.length()!=8||native_walls.data.length()!=8||pressure.data.length()!=1||
       p.counts.x!=8u||p.counts.y!=1u||p.counts.z>3u||p.counts.w!=0u||
       p.owners.x==0u||p.owners.y==0u||p.owners.x==p.owners.y||p.owners.z==0u||p.owners.w!=0u||
       !finite4(p.step)||!finite4(p.material)||!finite4(p.holder_min)||!finite4(p.holder_max)||
       !(p.step.x>0.0)||p.step.y<0.0||p.step.z<0.0||!(p.step.w>0.0)||
       !(p.material.x>0.0)||!(p.material.y>0.0)||!(p.material.z>0.0)||
       !(p.material.w>0.0&&p.material.w<=1.0)||
       !(p.holder_min.w>0.0)||p.holder_max.w!=0.0||
       p.holder_min.x>0.0||p.holder_min.y>0.0||p.holder_min.z>=0.0||
       p.holder_max.x<p.step.w||p.holder_max.y<p.step.w||p.holder_max.z!=0.0){
        refuse(INVALID,NO_NODE,0u);return;
    }
    for(uint j=0u;j<p.counts.z;j++){
        vec4 w=p.walls[j];
        if(!finite4(w)||abs(dot(w.xyz,w.xyz)-1.0)>1e-5){refuse(INVALID,NO_NODE,0u);return;}
    }
    float dt=p.step.x,lag=p.step.y,drag=p.step.z,h=p.step.w;
    int exponent;
    float mantissa=frexp(h,exponent);
    float quantum=h/32.0;
    if(mantissa!=0.5||h<1.0/64.0||h>1.0/16.0||!(quantum>0.0)||!finite1(quantum)||p.holder_min.w>131072.0*quantum){
        refuse(INVALID,NO_NODE,0u);return;
    }
    for(int a=0;a<2;a++){
        if(!lattice(p.holder_min[a],quantum)||!lattice(p.holder_max[a],quantum)){
            refuse(INVALID,NO_NODE,0u);return;
        }
    }
    for(uint j=0u;j<p.counts.z;j++){
        int a=axis_of(p.walls[j].xyz);
        if(a>=0&&!lattice(p.walls[j].w,quantum)&&!globally_inactive_axis(p.walls[j],a)){
            refuse(INVALID,NO_NODE,0u);return;
        }
    }
    // Build canonical [xbit2,ybit1,zbit0] order from actual CELLS indices,
    // and verify inverse incidence, rest coordinates, actual pull/mass,
    // actual packed hold and FREE mode. No inferred wall from zero buffer.
    if(!finite1(pressure.data[0])){refuse(INVALID,NO_NODE,1u);return;}
    uint seen=0u;
    for(int k=0;k<8;k++){
        uint i=cell_points.data[k];
        if(i>=8u||(seen&(1u<<i))!=0u){refuse(INVALID,uint(k),1u);return;}
        seen|=1u<<i;sorted_index[k]=i;
        NativePoint np=points.data[i];Motion mo=motions.data[i];
        if(any(notEqual(np.rest,rest_at(k,h)))||mo.moved.w!=0.0||
           pulls.data[i].w!=np.inverse_mass){refuse(INVALID,uint(k),1u);return;}
        vec3 force=vec3(0.0);
        for(uint j=0u;j<8u;j++){
            uint which=point_cells.data[i*8u+j];
            if(which!=(j==uint(7-k)?uint(k):0xffffffffu)){refuse(INVALID,uint(k),1u);return;}
            if(which!=0xffffffffu)force+=vec3(forces.data[which*3u],forces.data[which*3u+1u],forces.data[which*3u+2u]);
        }
        // This first native diagnostic validates a separately certified actual
        // holder box and shape_count=0; reject native collision state outright.
        for(int j=0;j<3;j++)if(any(notEqual(native_walls.data[i][j],vec4(0.0)))){
            refuse(INVALID,uint(k),1u);return;
        }
        local_input[k].x=vec4(mo.moved.xyz,0.0);
        local_input[k].v=vec4(mo.speed.xyz,0.0);
        local_input[k].force=vec4(force,0.0);
        local_input[k].pull=pulls.data[i];
        local_input[k].hold=vec4(p.structural[k/4][k%4],np.hold,mo.speed.w,float(np.near_skin>>1u));
    }
    float physical_mass=p.material.x*h*h*h/8.0;
    if(!finite1(physical_mass)||physical_mass<1e-9){refuse(INVALID,NO_NODE,0u);return;}
    float inv=local_input[0].pull.w;
    if(!(inv>0.0)||!finite1(inv)||!near_equal(inv,1.0/physical_mass)){
        refuse(INVALID,0u,0u);return;
    }
    float m=1.0/inv;
    float raw_structure=p.material.y*h*h*0.25*inv;
    float hstruct=floor(local_input[0].hold.x);
    if(!finite1(raw_structure)||!finite1(hstruct)||!(hstruct>0.0)){
        refuse(HOLD,0u,0u);return;
    }
    float full[8],protected[4];
    vec3 xp[8],vp[8],rp[8],jp[8],jv[8],pre_v[8],lo_p[8],hi_p[8];
    for(int i=0;i<8;i++){
        NodeInput q=local_input[i];
        if(!finite4(q.x)||!finite4(q.v)||!finite4(q.force)||!finite4(q.pull)||!finite4(q.hold)||
           q.x.w!=0.0||q.v.w!=0.0||q.force.w!=0.0||q.pull.w!=inv||maxabs(q.v)>=FAR*0.5||
           q.hold.y<0.0||q.hold.w<0.0||q.hold.w!=floor(q.hold.w)){
            refuse(INVALID,uint(i),1u);return;
        }
        bool retained=(i&1)==0;
        if(retained&&(q.x.z!=0.0||q.v.z!=0.0)){
            refuse(NORMAL,uint(i),1u);return;
        }
        if(retained){
            if(!near_equal(q.hold.x,raw_structure)||floor(q.hold.x)!=hstruct||
               q.hold.y<q.hold.x||q.hold.y>=500000.0){
                refuse(HOLD,uint(i),1u);return;
            }
        }else if(q.hold.x!=0.0){
            refuse(HOLD,uint(i),1u);return;
        }
        float packed=floor(min(q.hold.y,500000.0))+min(q.hold.w,31.0)/32.0;
        if(q.hold.z!=packed){
            refuse(HOLD,uint(i),1u);return;
        }
        float H=floor(q.hold.z);
        float reach=(q.hold.z-H)*0.128;
        if(reach>0.0){
            float stretched=dot(q.x.xyz,q.x.xyz)/(reach*reach);
            H+=10000.0*min(stretched*stretched,20.0);
        }
        if(!finite1(H)||H<0.0||(retained&&floor(q.hold.z)<hstruct)){
            refuse(HOLD,uint(i),1u);return;
        }
        full[i]=H;
        if(retained)protected[i/2]=m*(H-hstruct);
        if(!bounds_for(i,lo_p[i],hi_p[i])||!feasible_position(i,q.x.xyz,q.v.xyz,lo_p[i],hi_p[i])){
            refuse(INITIAL_CONSTRAINT,uint(i),1u);return;
        }
        xp[i]=vec3(0.0);vp[i]=vec3(0.0);rp[i]=vec3(0.0);jp[i]=vec3(0.0);jv[i]=vec3(0.0);pre_v[i]=vec3(0.0);
    }

    // Uniform full-cell structural old hold, Q1 Gram orthogonal modes.
    // Matrix is in sorted local order [0,2,4,6], not arbitrary point IDs.
    float oldk=m*hstruct;
    float area=h*h;
    vec4 divisor=vec4(4.0,12.0,12.0,36.0);
    vec4 surface=vec4(p.material.z*area)/divisor;
    if(!finite1(oldk)||!(oldk>0.0)||!finite4(surface)||any(lessThanEqual(surface,vec4(0.0)))){
        refuse(MATRIX,NO_NODE,2u);return;
    }
    vec4 ev=vec4(1.0)/(vec4(1.0/oldk)+p.material.w/surface);
    if(!finite4(ev)||any(lessThanEqual(ev,vec4(0.0)))){
        refuse(MATRIX,NO_NODE,2u);return;
    }
    mat4 K=mat4(0.0);
    for(int i=0;i<4;i++){
        for(int j=0;j<4;j++){
            for(int z=0;z<4;z++)K[j][i]+=hadamard(z,i)*ev[z]*hadamard(z,j);
        }
        K[i][i]+=protected[i];
    }
    mat4 A=mat4(m*(1.0+dt*drag))+dt*(dt+lag)*K;
    mat4 L;
    if(!factor4(A,L)){refuse(MATRIX,NO_NODE,2u);return;}
    int position_active=0,velocity_active=0;
    for(int axis=0;axis<2;axis++){
        vec4 x=vec4(0.0),b=vec4(0.0),vstar=vec4(0.0);
        vec4 lo=vec4(0.0),hi=vec4(0.0);
        for(int k=0;k<4;k++){
            int i=base_nodes[k];
            NodeInput q=local_input[i];
            x[k]=q.x[axis];
            b[k]=m*q.v[axis]+dt*(q.force[axis]+m*q.pull[axis]);
            lo[k]=lo_p[i][axis];hi[k]=hi_p[i][axis];
        }
        b-=dt*(K*x);
        if(!solve4(A,L,b,vstar)){refuse(MATRIX,NO_NODE,2u);return;}
        vec4 position;int active_local;
        if(!box4(A,x+dt*vstar,lo,hi,position,active_local)){
            refuse(QP,NO_NODE,2u);return;
        }
        position_active+=active_local;
        // Instantaneous physical diagonal M projection; unlike A, it never
        // couples an impulse into a free coordinate.
        vec4 impact_velocity=all(equal(position,x+dt*vstar))?vstar:(position-x)/dt;
        vec4 velocity=impact_velocity;
        vec4 position_impulse=(A*(position-(x+dt*vstar)))/dt;
        for(int k=0;k<4;k++){
            if((position[k]==lo[k]&&velocity[k]<0.0)||(position[k]==hi[k]&&velocity[k]>0.0)){
                velocity[k]=0.0;velocity_active++;
            }
        }
        for(int k=0;k<4;k++){
            vp[base_nodes[k]][axis]=velocity[k];
            xp[base_nodes[k]][axis]=position[k];
            jp[base_nodes[k]][axis]=position_impulse[k];
            jv[base_nodes[k]][axis]=m*(velocity[k]-impact_velocity[k]);
            pre_v[base_nodes[k]][axis]=impact_velocity[k];
        }
    }
    for(int k=0;k<4;k++){
        int i=base_nodes[k];
        NodeInput q=local_input[i];
        rp[i].z=-dt*(q.force.z+m*q.pull.z);
    }
    for(int k=0;k<4;k++){
        int i=upper_nodes[k];
        NodeInput q=local_input[i];
        // Same scalar point update as native glsl:641–642. No contacts here.
        vec3 numerator=q.v.xyz+(q.force.xyz*q.pull.w+q.pull.xyz)*dt-q.x.xyz*(dt*full[i]);
        float denominator=1.0+dt*(dt+lag)*full[i]+dt*drag;
        if(!finite3(numerator)||!finite1(denominator)||!(denominator>0.0)){
            refuse(MATRIX,uint(i),2u);return;
        }
        vec3 vstar=numerator/denominator;
        vec3 target=q.x.xyz+dt*vstar;
        if(!finite3(vstar)||!finite3(target)||maxabs(vec4(vstar,0.0))>=FAR*0.5||maxabs(vec4(target,0.0))>=FAR*0.5){refuse(MATRIX,uint(i),2u);return;}
        // Upper DOFs truly have diagonal metric, so each interval optimum
        // is the exact ordinary one-dimensional minimizer, unlike base.
        for(int a=0;a<3;a++){
            float pos=target[a];
            if(pos<lo_p[i][a]){pos=lo_p[i][a];position_active++;}
            else if(pos>hi_p[i][a]){pos=hi_p[i][a];position_active++;}
            float impact_velocity=pos==target[a]?vstar[a]:(pos-q.x[a])/dt;
            float vel=impact_velocity;
            if((pos==lo_p[i][a]&&vel<0.0)||(pos==hi_p[i][a]&&vel>0.0)){
                vel=0.0;velocity_active++;
            }
            xp[i][a]=pos;vp[i][a]=vel;
            jp[i][a]=m*denominator*(pos-target[a])/dt;
            jv[i][a]=m*(vel-impact_velocity);
            pre_v[i][a]=impact_velocity;
        }
    }
    if(position_active>8||velocity_active>8){refuse(CAP,NO_NODE,2u);return;}
    for(int i=0;i<8;i++){
        if(!finite3(rp[i])||!finite3(jp[i])||!finite3(jv[i])||!finite3(pre_v[i])||!feasible_position(i,xp[i],vp[i],lo_p[i],hi_p[i])||
           !feasible_velocity(xp[i],vp[i],lo_p[i],hi_p[i])){
            refuse(END_CONSTRAINT,uint(i),3u);return;
        }
    }
    // Transaction boundary: no live-output writes anywhere above.
    for(int i=0;i<8;i++){
        uint n=sorted_index[i];
        uint offset=status_out.data.w*8u+uint(i);
        trace.data[offset].before=local_input[i];
        trace.data[offset].x=vec4(xp[i],0.0);
        trace.data[offset].v=vec4(vp[i],0.0);
        trace.data[offset].reaction=vec4(rp[i],0.0);
        trace.data[offset].position_impulse=vec4(jp[i],0.0);
        trace.data[offset].velocity_impulse=vec4(jv[i],0.0);
        trace.data[offset].pre_velocity=vec4(pre_v[i],0.0);
        trace.data[offset].native_meta=vec4(motions.data[n].moved.w,motions.data[n].speed.w,pressure.data[0],float(n));
        // Staged native motion only. Preserve actual FREE and packed hold.
        motions.data[n].moved.xyz=xp[i];
        motions.data[n].speed.xyz=vp[i];
    }
    status_out.data=uvec4(OK,NO_NODE,4u,status_out.data.w+1u);
}
