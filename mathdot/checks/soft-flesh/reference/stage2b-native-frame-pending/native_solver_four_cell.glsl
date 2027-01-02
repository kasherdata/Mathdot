#version 450

// Test-only native staged-frame four-cell augmented active-set solver; bind actual private cage SSBOs.
// One invocation owns 18 distinct nodes of a verified four-cell 2x2x1 slab.
// Axis-aligned static contact: coupled box QP (bounded working set, no exponential enumeration) for
// position and friction-zero velocity. Oblique active, travel active, and
// potentially reachable non-lattice bounds refuse. Globally separated axis
// planes omit interval bounds but keep the guarded endpoint check.
layout(local_size_x=1, local_size_y=1, local_size_z=1) in;

layout(std430,set=0,binding=0) readonly buffer Fixture {
    vec4 step;       // dt, lag, drag, h
    vec4 material;   // rho, explicit mount per area, surface ks, alpha
    vec4 holder_min; // xyz, travel radius
    vec4 holder_max; // xyz, reserved zero
    uvec4 counts;    // 18 points, 4 cells, wall count <=3, flags=0
    uvec4 owners;    // soft tag, distinct holder tag, fixture generation, reserved zero
    vec4 walls[3];   // validated actual common static halfspace n.xyz dot(pos)>=w
    vec4 structural[5]; // CPU native builder structural hold, canonical order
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
// Fixed four-cell SSBO lengths are validated exactly by RenderingDevice's
// storage-buffer uniform_set_create. The dynamic trace is sized exactly by
// the private wrapper from the independently checked expected step count.
layout(std430,set=0,binding=1) readonly buffer NativePoints { NativePoint data[18]; } points;
layout(std430,set=0,binding=2) readonly buffer PointCells { uint data[144]; } point_cells;
layout(std430,set=0,binding=3) readonly buffer CellPoints { uint data[32]; } cell_points;
layout(std430,set=0,binding=4) buffer Motions { Motion data[18]; } motions;
layout(std430,set=0,binding=5) readonly buffer Forces { float data[96]; } forces;
layout(std430,set=0,binding=6) readonly buffer Pulls { vec4 data[18]; } pulls;
layout(std430,set=0,binding=7) readonly buffer Walls { vec4 data[18][3]; } native_walls;
// code,node,stage,completed. New stage frame initializes code=0,
// no_node,stage=0,completed=0; failure is sticky across remaining steps.
layout(std430,set=0,binding=8) buffer Status {
    uvec4 data;
    uvec4 frame; // generation, expected steps, injected-failure step (UINT_MAX off), reserved
} status_out;
struct TraceNode { NodeInput before; vec4 x; vec4 v; vec4 reaction; vec4 position_impulse; vec4 velocity_impulse; vec4 pre_velocity; vec4 native_meta; };
layout(std430,set=0,binding=9) buffer Trace { TraceNode data[]; } trace;
layout(std430,set=0,binding=10) readonly buffer Pressure { float data[4]; } pressure;
// Exact 100-word CELLS witness for each successful step: ordered four
// cell force blocks (96 floats) then four separate pressures.
// Private wrapper pins trace sizes and fills unused suffixes with A5.
layout(std430,set=0,binding=11) buffer CellTrace { float data[]; } cell_trace;
NodeInput local_input[18];
uint sorted_index[18];

const uint OK=0u, LEGACY=1u, INVALID=2u, HOLD=3u, NORMAL=4u,
           INITIAL_CONSTRAINT=5u, END_CONSTRAINT=6u, MATRIX=7u, CAP=8u, QP=9u;
const uint NO_NODE=0xffffffffu;
const float EPS=1.1920928955078125e-7;
const float FAR=1e10; // inactive sentinel, all certified lattice bounds much smaller
const int base_nodes[9]=int[9](0,2,4,6,8,10,12,14,16);
const int upper_nodes[9]=int[9](1,3,5,7,9,11,13,15,17);
// Actual sort/mapping predicted from pinned native grid Morton ordering,
// verified against actual point rest and native cell_points / inverse slots.
const uint canonical_sorted[18]=uint[18](0u,4u,2u,6u,12u,14u,1u,5u,3u,7u,13u,15u,8u,10u,9u,11u,16u,17u);
const int cell_nodes[32]=int[32](0,1,2,3,6,7,8,9,6,7,8,9,12,13,14,15,2,3,4,5,8,9,10,11,8,9,10,11,14,15,16,17);
const int cell_base[16]=int[16](0,1,3,4,3,4,6,7,1,2,4,5,4,5,7,8);
int degree_of(int i) { return (i/2%3==1?2:1)*(i/6==1?2:1); }

bool finite1(float a) {return !isnan(a)&&!isinf(a);}
bool finite3(vec3 a) {return !any(isnan(a))&&!any(isinf(a));}
bool finite4(vec4 a) {return !any(isnan(a))&&!any(isinf(a));}
float maxabs(vec4 a) {return max(max(abs(a.x),abs(a.y)),max(abs(a.z),abs(a.w)));}
vec3 rest_at(int i,float h) {
    return h*vec3(float(i/6),float(i/2%3),float(i&1));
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
    float lower=w[a]>0.0?0.0:-(a==2?1.0:2.0)*p.step.w;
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

// Bounded bridge only: row-major 18x18 dense factor with a 9-variable
// auxiliary subblock. No dense inverse, no enumeration of 3^9 subsets.
// This is not a general sparse GPU solver nor a performance claim.
float maxabsN(float a[18],int n){float v=0.0;for(int i=0;i<n;i++)v=max(v,abs(a[i]));return v;}
bool finiteN(float a[18],int n){for(int i=0;i<n;i++)if(!finite1(a[i]))return false;return true;}
void mulN(float A[324],float x[18],int n,out float r[18]){
    for(int i=0;i<18;i++)r[i]=0.0;
    for(int i=0;i<n;i++)for(int j=0;j<n;j++)r[i]+=A[18*i+j]*x[j];
}
float normN(float A[324],int n){
    float amax=0.0;
    for(int i=0;i<n;i++){float row=0.0;for(int j=0;j<n;j++)row+=abs(A[18*i+j]);amax=max(amax,row);}
    return amax;
}
bool factorN(float A[324],int n,out float L[324]){
    for(int i=0;i<324;i++)L[i]=0.0;
    float largest=0.0;
    for(int i=0;i<n;i++)largest=max(largest,A[18*i+i]);
    if(!finite1(largest)||!(largest>0.0))return false;
    for(int i=0;i<n;i++)for(int j=0;j<=i;j++){
        float s=A[18*i+j];
        for(int k=0;k<j;k++)s-=L[18*i+k]*L[18*j+k];
        if(!finite1(s))return false;
        if(i==j){if(!(s>1e-6*largest))return false;L[18*i+j]=sqrt(s);}
        else L[18*i+j]=s/L[18*j+j];
        if(!finite1(L[18*i+j]))return false;
    }
    return true;
}
bool solveN(float A[324],float L[324],float b[18],int n,out float v[18]){
    float y[18];for(int i=0;i<18;i++){y[i]=0.0;v[i]=0.0;}
    for(int i=0;i<n;i++){float s=b[i];for(int j=0;j<i;j++)s-=L[18*i+j]*y[j];y[i]=s/L[18*i+i];}
    for(int i=n-1;i>=0;i--){float s=y[i];for(int j=i+1;j<n;j++)s-=L[18*j+i]*v[j];v[i]=s/L[18*i+i];}
    if(!finiteN(v,n))return false;
    float r[18];mulN(A,v,n,r);for(int i=0;i<n;i++)r[i]-=b[i];
    float bound=normN(A,n)*maxabsN(v,n)+maxabsN(b,n);
    return finiteN(r,n)&&finite1(bound)&&maxabsN(r,n)<=64.0*EPS*bound;
}
float matT[324],facT[324],matH[324],facH[324];
float dval[9],pval[9],mbar[9],crossval[9],bdiag[9];
float alpha,gain,Tlower,Alower;
bool applyK(float x[18],out float r[18]){
    float rhs[18],z[18];for(int i=0;i<18;i++)rhs[i]=i<9?dval[i]*x[i]:0.0;
    if(!solveN(matT,facT,rhs,9,z))return false;
    for(int i=0;i<18;i++)r[i]=i<9?(dval[i]+pval[i])*x[i]-alpha*dval[i]*z[i]:0.0;
    return finiteN(r,9);
}
bool applyA(float delta[18],out float grad[18],out float error){
    float rhs[18],y[18];
    for(int i=0;i<18;i++)rhs[i]=i<9?-crossval[i]*delta[i]:0.0;
    if(!solveN(matT,facT,rhs,9,y))return false;
    float residual[18];mulN(matT,y,9,residual);
    float xmax=0.0,bmax=0.0;
    for(int i=0;i<9;i++){residual[i]-=rhs[i];xmax=max(xmax,abs(crossval[i]));bmax=max(bmax,bdiag[i]);}
    // Charge a conservative auxiliary residual bound to the original KKT
    // budget; 3>=sqrt(9). Additional operation roundoff reserve covers the
    // 9-term row accumulation and residual subtraction. No tolerance increase.
    float roundbound=16.0*EPS*(normN(matT,9)*maxabsN(y,9)+maxabsN(rhs,9));
    error=xmax*3.0*(maxabsN(residual,9)+roundbound)/Tlower;
    for(int i=0;i<18;i++)grad[i]=i<9?bdiag[i]*delta[i]+crossval[i]*y[i]:0.0;
    error+=4.0*EPS*(bmax*maxabsN(delta,9)+xmax*maxabsN(y,9));
    return finiteN(grad,9)&&finite1(error);
}
bool in_box(float q[18],float lo[18],float hi[18]){
    for(int i=0;i<9;i++)if(q[i]<lo[i]||q[i]>hi[i])return false;return true;
}
bool eq9(float a[18],float b[18]){for(int i=0;i<9;i++)if(a[i]!=b[i])return false;return true;}
bool global_box(float target[18],float lo[18],float hi[18],out float q[18],out int active_count){
    q=target;active_count=0;
    if(!finiteN(target,9)||maxabsN(target,9)>=FAR*0.5)return false;
    if(in_box(target,lo,hi))return true;
    int st[9];uint seen[104];int visited=0;
    for(int i=0;i<9;i++){st[i]=target[i]<lo[i]?1:(target[i]>hi[i]?2:0);q[i]=clamp(target[i],lo[i],hi[i]);}
    float scale=0.0;for(int i=0;i<18;i++)scale=max(scale,matH[18*i+i]);
    for(int iter=0;iter<104;iter++){
        uint code=0u;for(int i=0;i<9;i++)code|=uint(st[i])<<uint(2*i);
        for(int j=0;j<visited;j++)if(seen[j]==code)return false;seen[visited++]=code;
        float B[324]=matH,L[324],rhs[18],delta[18],candidate[18];
        for(int i=0;i<18;i++)rhs[i]=0.0;
        for(int i=0;i<18;i++)if(i>=9||st[i]==0){
            for(int j=0;j<9;j++)if(st[j]!=0)rhs[i]-=matH[18*i+j]*(q[j]-target[j]);
        }
        for(int j=0;j<9;j++)if(st[j]!=0){
            for(int i=0;i<18;i++){B[18*i+j]=0.0;B[18*j+i]=0.0;}
            B[18*j+j]=scale;rhs[j]=scale*(q[j]-target[j]);
        }
        if(!factorN(B,18,L)||!solveN(B,L,rhs,18,delta))return false;
        candidate=q;
        for(int i=0;i<9;i++)if(st[i]==0)candidate[i]=target[i]+delta[i];
        int blocker=-1,side=0;float frac=1.0;
        for(int i=0;i<9;i++)if(st[i]==0){
            int s=candidate[i]<lo[i]?1:(candidate[i]>hi[i]?2:0);
            if(s!=0){
                float f=((s==1?lo[i]:hi[i])-q[i])/(candidate[i]-q[i]);
                if(!finite1(f)||f<0.0||f>1.0)return false;
                if(blocker<0||f<frac){frac=f;blocker=i;side=s;}
            }
        }
        if(blocker>=0){
            for(int i=0;i<9;i++)if(st[i]==0)q[i]=q[i]+frac*(candidate[i]-q[i]);
            q[blocker]=side==1?lo[blocker]:hi[blocker];st[blocker]=side;
            if(!finiteN(q,9)||!in_box(q,lo,hi))return false;
            continue;
        }
        q=candidate;
        for(int i=0;i<18;i++)delta[i]=q[i]-target[i];
        float grad[18],err;
        if(!applyA(delta,grad,err))return false;
        float tol=64.0*EPS*Alower*(maxabsN(q,9)+maxabsN(target,9));
        if(!finite1(tol)||!finiteN(q,9)||!in_box(q,lo,hi))return false;
        int release=-1;float bad=0.0,free_error=0.0;
        for(int i=0;i<9;i++){
            if(st[i]==0)free_error=max(free_error,abs(grad[i]));
            else {float violation=st[i]==1?-grad[i]:grad[i];if(violation>bad){bad=violation;release=i;}}
        }
        if(bad>max(0.0,tol-err)){if(release<0)return false;st[release]=0;continue;}
        if(max(bad,free_error)+err>tol)return false;
        float objective=0.0;for(int i=0;i<9;i++)objective+=delta[i]*grad[i];
        if(!finite1(objective)||objective<0.0)return false;
        // A coupled active coordinate may equal its target yet have nonzero
        // multiplier: count every working-set bound, no q==target discount.
        for(int i=0;i<9;i++)if(st[i]!=0)active_count++;
        return active_count<=8;
    }
    return false;
}

void main() {
    // A singleton dispatch is required (if over-dispatched, only invocation 0 writes).
    if(any(notEqual(gl_GlobalInvocationID,uvec3(0u))))return;
    if(status_out.data.x!=OK)return;
    if(status_out.frame.x!=p.owners.z||status_out.frame.y==0u||status_out.frame.y>128u||
       status_out.frame.w!=0u||status_out.data.w>=status_out.frame.y){
        refuse(INVALID,NO_NODE,0u);return;
    }
    if(status_out.frame.z==status_out.data.w){refuse(10u,NO_NODE,0u);return;}
    if(p.material.w==0.0){refuse(LEGACY,NO_NODE,0u);return;}
    if(p.counts.x!=18u||p.counts.y!=4u||p.counts.z>3u||p.counts.w!=0u||
       p.owners.x==0u||p.owners.y==0u||p.owners.x==p.owners.y||p.owners.z==0u||p.owners.w!=0u||
       !finite4(p.step)||!finite4(p.material)||!finite4(p.holder_min)||!finite4(p.holder_max)||
       !(p.step.x>0.0)||p.step.y<0.0||p.step.z<0.0||!(p.step.w>0.0)||
       !(p.material.x>0.0)||!(p.material.y>0.0)||!(p.material.z>0.0)||
       !(p.material.w>0.0&&p.material.w<=1.0)||
       !(p.holder_min.w>0.0)||p.holder_max.w!=0.0||
       p.holder_min.x>0.0||p.holder_min.y>0.0||p.holder_min.z>=0.0||
       p.holder_max.x<2.0*p.step.w||p.holder_max.y<2.0*p.step.w||p.holder_max.z!=0.0){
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
    // Read actual native CELLS inputs. Validate all four cell records and
    // exact shared inverse incidence before summing each distinct node once.
    for(int c=0;c<4;c++)if(!finite1(pressure.data[c])){refuse(INVALID,NO_NODE,1u);return;}
    for(int k=0;k<96;k++)if(!finite1(forces.data[k])){refuse(INVALID,NO_NODE,1u);return;}
    for(int k=0;k<32;k++)if(cell_points.data[k]!=canonical_sorted[cell_nodes[k]]){
        refuse(INVALID,uint(k),1u);return;
    }
    uint seen=0u;
    for(int k=0;k<18;k++){
        uint i=canonical_sorted[k];
        if(i>=18u||(seen&(1u<<i))!=0u){refuse(INVALID,uint(k),1u);return;}
        seen|=1u<<i;sorted_index[k]=i;
        NativePoint np=points.data[i];Motion mo=motions.data[i];
        if(any(notEqual(np.rest,rest_at(k,h)))||mo.moved.w!=0.0||
           pulls.data[i].w!=np.inverse_mass){refuse(INVALID,uint(k),1u);return;}
        vec3 force=vec3(0.0);
        int adjacent=0;
        for(uint j=0u;j<8u;j++){
            uint which=point_cells.data[i*8u+j];
            uint wanted=0xffffffffu;
            for(int c=0;c<4;c++)if(cell_nodes[8*c+7-int(j)]==k){
                if(wanted!=0xffffffffu){refuse(INVALID,uint(k),1u);return;}
                wanted=uint(8*c+7-int(j));
            }
            if(which!=wanted){refuse(INVALID,uint(k),1u);return;}
            if(which!=0xffffffffu){
                adjacent++;
                force+=vec3(forces.data[which*3u],forces.data[which*3u+1u],forces.data[which*3u+2u]);
            }
        }
        if(adjacent!=degree_of(k)){refuse(INVALID,uint(k),1u);return;}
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
    float m_node[18];
    float raw_structure=p.material.y*h*h*0.25*inv;
    float hstruct=floor(local_input[0].hold.x);
    if(!finite1(raw_structure)||!finite1(hstruct)||!(hstruct>0.0)){
        refuse(HOLD,0u,0u);return;
    }
    float full[18],protected[9];
    vec3 xp[18],vp[18],rp[18],jp[18],jv[18],pre_v[18],lo_p[18],hi_p[18];
    for(int i=0;i<18;i++){
        NodeInput q=local_input[i];
        if(!finite4(q.x)||!finite4(q.v)||!finite4(q.force)||!finite4(q.pull)||!finite4(q.hold)||
           q.x.w!=0.0||q.v.w!=0.0||q.force.w!=0.0||!near_equal(q.pull.w,1.0/(physical_mass*float(degree_of(i))))||maxabs(q.v)>=FAR*0.5||
           q.hold.y<0.0||q.hold.w<0.0||q.hold.w!=floor(q.hold.w)){
            refuse(INVALID,uint(i),1u);return;
        }
        m_node[i]=1.0/q.pull.w;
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
        if(retained)protected[i/2]=m_node[i]*(H-hstruct);
        if(!bounds_for(i,lo_p[i],hi_p[i])||!feasible_position(i,q.x.xyz,q.v.xyz,lo_p[i],hi_p[i])){
            refuse(INITIAL_CONSTRAINT,uint(i),1u);return;
        }
        xp[i]=vec3(0.0);vp[i]=vec3(0.0);rp[i]=vec3(0.0);jp[i]=vec3(0.0);jv[i]=vec3(0.0);pre_v[i]=vec3(0.0);
    }

    // Global Q1 surface assembly; no per-cell condensation.
    const float gram[16]=float[16](4,2,2,1, 2,4,1,2, 2,1,4,2, 1,2,2,4);
    float S[324];for(int i=0;i<324;i++){S[i]=0.0;matT[i]=0.0;matH[i]=0.0;}
    float sscale=p.material.z*h*h/36.0;
    if(!finite1(sscale)||!(sscale>0.0)){refuse(MATRIX,NO_NODE,2u);return;}
    for(int c=0;c<4;c++)for(int i=0;i<4;i++)for(int j=0;j<4;j++)
        S[18*cell_base[4*c+i]+cell_base[4*c+j]]+=sscale*gram[4*i+j];
    alpha=p.material.w;gain=dt*(dt+lag);
    Tlower=FAR;Alower=0.0;
    float smin=FAR,sdiag=0.0,dmin=FAR,dmax=0.0,amin=FAR,bmax=0.0,tdiag=0.0;
    for(int i=0;i<9;i++){
        int n=base_nodes[i];float m=m_node[n];
        dval[i]=m*hstruct;pval[i]=protected[i];mbar[i]=m*(1.0+dt*drag);
        crossval[i]=-sqrt(gain*alpha)*dval[i];bdiag[i]=mbar[i]+gain*(pval[i]+dval[i]);
        float sl=sscale*float(degree_of(n));
        smin=min(smin,sl);sdiag=max(sdiag,S[18*i+i]);dmin=min(dmin,dval[i]);dmax=max(dmax,dval[i]);
        float al=mbar[i]+gain*pval[i];amin=min(amin,al);Alower=max(Alower,al);bmax=max(bmax,bdiag[i]);
        Tlower=min(Tlower,sl+alpha*dval[i]);tdiag=max(tdiag,S[18*i+i]+alpha*dval[i]);
        matH[18*i+i]=bdiag[i];matH[18*i+9+i]=crossval[i];matH[18*(9+i)+i]=crossval[i];
    }
    // The original 1e-6 SPD relative pivot guard for S, C and A is
    // conservatively certified by exact-real lower/upper spectral bounds.
    // Retain the explicit factor guard on both augmented matrices as well.
    if(!(smin>1e-6*sdiag)||!(1.0/dmax>1e-6*(1.0/dmin+alpha/smin))||
       !(amin>1e-6*bmax)||!(Tlower>1e-6*tdiag)||!(Alower>0.0)){
        refuse(MATRIX,NO_NODE,2u);return;
    }
    for(int i=0;i<9;i++)for(int j=0;j<9;j++){
        float t=S[18*i+j]+(i==j?alpha*dval[i]:0.0);
        matT[18*i+j]=t;matH[18*(i+9)+j+9]=t;
    }
    Tlower*=1.0-8.0*EPS;Alower*=1.0-8.0*EPS;
    if(!factorN(matT,9,facT)||!factorN(matH,18,facH)){refuse(MATRIX,NO_NODE,2u);return;}
    int position_active=0,velocity_active=0;
    for(int axis=0;axis<2;axis++){
        float x[18],b[18],vstar[18],lo[18],hi[18],kx[18],target[18],position[18];
        for(int k=0;k<18;k++){
            x[k]=0.0;b[k]=0.0;lo[k]=0.0;hi[k]=0.0;target[k]=0.0;
            if(k<9){
                int i=base_nodes[k];NodeInput q=local_input[i];float m=m_node[i];
                x[k]=q.x[axis];b[k]=m*q.v[axis]+dt*(q.force[axis]+m*q.pull[axis]);
                lo[k]=lo_p[i][axis];hi[k]=hi_p[i][axis];
            }
        }
        if(!applyK(x,kx)){refuse(MATRIX,NO_NODE,2u);return;}
        for(int k=0;k<9;k++)b[k]-=dt*kx[k];
        if(!solveN(matH,facH,b,18,vstar)){refuse(MATRIX,NO_NODE,2u);return;}
        float check_av[18],check_err;
        if(!applyA(vstar,check_av,check_err)){refuse(MATRIX,NO_NODE,2u);return;}
        for(int k=0;k<9;k++)check_av[k]-=b[k];
        float solve_tol=64.0*EPS*(Alower*maxabsN(vstar,9)+maxabsN(b,9));
        if(!finite1(solve_tol)||maxabsN(check_av,9)+check_err>solve_tol){refuse(MATRIX,NO_NODE,2u);return;}
        for(int k=0;k<9;k++)target[k]=x[k]+dt*vstar[k];
        int local_count;
        if(!global_box(target,lo,hi,position,local_count)){refuse(QP,NO_NODE,2u);return;}
        position_active+=local_count;
        bool whole_free=eq9(position,target);
        float delta[18],position_impulse[18],err;
        for(int k=0;k<18;k++)delta[k]=position[k]-target[k];
        if(!applyA(delta,position_impulse,err)){refuse(MATRIX,NO_NODE,2u);return;}
        for(int k=0;k<9;k++){
            int i=base_nodes[k];float m=m_node[i];
            float impact_velocity=whole_free?vstar[k]:(position[k]-x[k])/dt;
            float velocity=impact_velocity;
            if((position[k]==lo[k]&&velocity<0.0)||(position[k]==hi[k]&&velocity>0.0)){
                velocity=0.0;velocity_active++;
            }
            vp[i][axis]=velocity;xp[i][axis]=position[k];
            jp[i][axis]=position_impulse[k]/dt;
            jv[i][axis]=m*(velocity-impact_velocity);pre_v[i][axis]=impact_velocity;
        }
    }
    for(int k=0;k<9;k++){
        int i=base_nodes[k];
        NodeInput q=local_input[i];
        rp[i].z=-dt*(q.force.z+m_node[i]*q.pull.z);
    }
    for(int k=0;k<9;k++){
        int i=upper_nodes[k];
        NodeInput q=local_input[i];
        float m=m_node[i];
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
    for(int i=0;i<18;i++){
        if(!finite3(rp[i])||!finite3(jp[i])||!finite3(jv[i])||!finite3(pre_v[i])||!feasible_position(i,xp[i],vp[i],lo_p[i],hi_p[i])||
           !feasible_velocity(xp[i],vp[i],lo_p[i],hi_p[i])){
            refuse(END_CONSTRAINT,uint(i),3u);return;
        }
    }
    // Transaction boundary: no live-output writes anywhere above. Store
    // genuine native per-cell force/pressure values before any scatter.
    uint cell_trace_off=status_out.data.w*100u;
    for(uint k=0u;k<96u;k++)cell_trace.data[cell_trace_off+k]=forces.data[k];
    for(uint k=0u;k<4u;k++)cell_trace.data[cell_trace_off+96u+k]=pressure.data[k];
    for(int i=0;i<18;i++){
        uint n=sorted_index[i];
        uint offset=status_out.data.w*18u+uint(i);
        trace.data[offset].before=local_input[i];
        trace.data[offset].x=vec4(xp[i],0.0);
        trace.data[offset].v=vec4(vp[i],0.0);
        trace.data[offset].reaction=vec4(rp[i],0.0);
        trace.data[offset].position_impulse=vec4(jp[i],0.0);
        trace.data[offset].velocity_impulse=vec4(jv[i],0.0);
        trace.data[offset].pre_velocity=vec4(pre_v[i],0.0);
        trace.data[offset].native_meta=vec4(motions.data[n].moved.w,motions.data[n].speed.w,0.0,float(n));
        // Staged native motion only. Preserve actual FREE and packed hold.
        motions.data[n].moved.xyz=xp[i];
        motions.data[n].speed.xyz=vp[i];
    }
    status_out.data=uvec4(OK,NO_NODE,4u,status_out.data.w+1u);
}

