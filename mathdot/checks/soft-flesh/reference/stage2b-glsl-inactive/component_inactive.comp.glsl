#version 450

// Reference-only native-shader-shaped diagnostic.
// One invocation owns all eight distinct nodes of a verified generated full cube.
// Active position/velocity contact is NOT implemented here: refuse rather than
// use the old sequential contact correction or claim a coupled active solve.
layout(local_size_x=1, local_size_y=1, local_size_z=1) in;

layout(std430,set=0,binding=0) readonly buffer Fixture {
    vec4 step;       // dt, lag, drag, h
    vec4 material;   // rho, explicit mount per area, surface ks, alpha
    vec4 holder_min; // xyz, travel radius
    vec4 holder_max; // xyz, reserved zero
    uvec4 counts;    // 8 points, 1 cell, wall count <=3, flags=0
    uvec4 owners;    // soft tag, distinct holder tag, fixture generation, reserved zero
    vec4 walls[3];   // explicit common actual halfspace n.xyz dot(pos)>=w
} p;

struct NodeInput {
    vec4 x;          // displacement, unused w=0
    vec4 v;          // relative velocity, unused w=0
    vec4 force;      // summed actual native cell forces (N), unused w=0
    vec4 pull;       // native pull (m/s^2), inverse mass (kg^-1)
    vec4 hold;       // raw scalar structure/kg, raw total before floor, packed speed.w, reach_index
};
layout(std430,set=0,binding=1) readonly buffer Inputs {
    NodeInput data[];
} input_nodes;

struct NodeOutput {
    vec4 x;
    vec4 v;
    vec4 reaction;   // force-only bilateral retaining IMPULSE (Ns); upper nodes zero
};
layout(std430,set=0,binding=2) buffer Outputs {
    NodeOutput data[]; // pre-existing state; untouched on every refusal
} output_nodes;

layout(std430,set=0,binding=3) buffer Status {
    uvec4 data;       // reason, first offending node or sentinel, stage, generation
} status_out;

const uint OK=0u, LEGACY=1u, INVALID=2u, HOLD=3u, NORMAL=4u,
           INITIAL_CONSTRAINT=5u, END_CONSTRAINT=6u, MATRIX=7u;
const uint NO_NODE=0xffffffffu;
const float EPS=1.1920928955078125e-7;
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
    status_out.data=uvec4(code,node,stage,p.owners.z);
}

// Strict inactive guard. Conservative inward separation handles finite-float
// uncertainty; this diagnostic does not solve or touch an active boundary.
// Exact base z=0 is not counted as an external contact.
bool interior(int i,vec3 x,vec3 v) {
    if(!finite3(x)||!finite3(v))return false;
    float h=p.step.w;
    vec3 rest=rest_at(i,h);
    vec3 q=rest+x;
    if(!finite3(q))return false;
    if((i&1)==0 && (x.z!=0.0 || v.z!=0.0))return false;
    for(int a=0;a<2;a++){
        float g=32.0*EPS*(abs(rest[a])+abs(x[a])+abs(p.holder_min[a])+abs(p.holder_max[a])+h);
        if(!(q[a]>p.holder_min[a]+g && q[a]<p.holder_max[a]-g))return false;
    }
    if((i&1)!=0){
        float g=32.0*EPS*(abs(rest.z)+abs(x.z)+h);
        if(!(q.z>g))return false;
    }
    float travel2=p.holder_min.w*p.holder_min.w;
    float length2=dot(x,x);
    if(!finite1(length2)||!finite1(travel2)||!(travel2-length2>32.0*EPS*(travel2+length2)))return false;
    for(uint j=0u;j<p.counts.z;j++){
        vec4 w=p.walls[j];
        float value=dot(w.xyz,q);
        float bound=dot(abs(w.xyz),abs(rest)+abs(x))+abs(w.w);
        float guard=32.0*EPS*bound;
        if(!finite1(value)||!finite1(bound)||!(value-w.w>guard))return false;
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

void main() {
    // A singleton dispatch is required (if over-dispatched, only invocation 0 writes).
    if(any(notEqual(gl_GlobalInvocationID,uvec3(0u))))return;
    if(p.material.w==0.0){refuse(LEGACY,NO_NODE,0u);return;}
    if(input_nodes.data.length()!=8||output_nodes.data.length()!=8||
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
    float physical_mass=p.material.x*h*h*h/8.0;
    if(!finite1(physical_mass)||physical_mass<1e-9){refuse(INVALID,NO_NODE,0u);return;}
    float inv=input_nodes.data[0].pull.w;
    if(!(inv>0.0)||!finite1(inv)||!near_equal(inv,1.0/physical_mass)){
        refuse(INVALID,0u,0u);return;
    }
    float m=1.0/inv;
    float raw_structure=p.material.y*h*h*0.25*inv;
    float hstruct=floor(input_nodes.data[0].hold.x);
    if(!finite1(raw_structure)||!finite1(hstruct)||!(hstruct>0.0)){
        refuse(HOLD,0u,0u);return;
    }
    float full[8],protected[4];
    vec3 xp[8],vp[8],rp[8];
    for(int i=0;i<8;i++){
        NodeInput q=input_nodes.data[i];
        if(!finite4(q.x)||!finite4(q.v)||!finite4(q.force)||!finite4(q.pull)||!finite4(q.hold)||
           q.x.w!=0.0||q.v.w!=0.0||q.force.w!=0.0||q.pull.w!=inv||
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
        if(!interior(i,q.x.xyz,q.v.xyz)){
            refuse(INITIAL_CONSTRAINT,uint(i),1u);return;
        }
        xp[i]=vec3(0.0);vp[i]=vec3(0.0);rp[i]=vec3(0.0);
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
    for(int axis=0;axis<2;axis++){
        vec4 x=vec4(0.0),b=vec4(0.0),v=vec4(0.0);
        for(int k=0;k<4;k++){
            NodeInput q=input_nodes.data[base_nodes[k]];
            x[k]=q.x[axis];
            b[k]=m*q.v[axis]+dt*(q.force[axis]+m*q.pull[axis]);
        }
        b-=dt*(K*x);
        if(!solve4(A,L,b,v)){refuse(MATRIX,NO_NODE,2u);return;}
        for(int k=0;k<4;k++){
            vp[base_nodes[k]][axis]=v[k];
            xp[base_nodes[k]][axis]=x[k]+dt*v[k];
        }
    }
    for(int k=0;k<4;k++){
        int i=base_nodes[k];
        NodeInput q=input_nodes.data[i];
        rp[i].z=-dt*(q.force.z+m*q.pull.z);
    }
    for(int k=0;k<4;k++){
        int i=upper_nodes[k];
        NodeInput q=input_nodes.data[i];
        // Same scalar point update as native glsl:641–642. No contacts here.
        vec3 numerator=q.v.xyz+(q.force.xyz*q.pull.w+q.pull.xyz)*dt-q.x.xyz*(dt*full[i]);
        float denominator=1.0+dt*(dt+lag)*full[i]+dt*drag;
        if(!finite3(numerator)||!finite1(denominator)||!(denominator>0.0)){
            refuse(MATRIX,uint(i),2u);return;
        }
        vp[i]=numerator/denominator;
        xp[i]=q.x.xyz+dt*vp[i];
    }
    for(int i=0;i<8;i++){
        if(!finite3(rp[i])||!interior(i,xp[i],vp[i])){
            refuse(END_CONSTRAINT,uint(i),3u);return;
        }
    }
    // Transaction boundary: no live-output writes anywhere above.
    for(int i=0;i<8;i++){
        output_nodes.data[i].x=vec4(xp[i],0.0);
        output_nodes.data[i].v=vec4(vp[i],0.0);
        output_nodes.data[i].reaction=vec4(rp[i],0.0);
    }
    status_out.data=uvec4(OK,NO_NODE,4u,p.owners.z);
}
