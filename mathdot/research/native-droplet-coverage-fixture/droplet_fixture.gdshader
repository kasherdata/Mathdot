shader_type canvas_item;
render_mode unshaded;

uniform float contact_cos = 0.4;
uniform float view_cos = 0.55;
uniform float pitch = 5.0;
uniform float azimuth = 0.3;
const float M_PI = 3.141592653589793;
const vec2 TILE = vec2(256.0, 168.0);

float segment_area(float q) {
    q = clamp(q, -1.0, 1.0);
    return acos(q) - q * sqrt(max(0.0, 1.0 - q*q));
}

float cap_area(float c, float mu) {
    float s = sqrt(max(0.0, 1.0 - mu*mu));
    float r2 = (1.0-c)*(1.0+c);
    if (c >= s) { return M_PI*r2*mu; }
    if (c <= -s) { return M_PI; }
    float q = c/s;
    float t = c*mu/(s*sqrt(r2));
    return segment_area(q) + mu*r2*segment_area(-t);
}

bool accepted(float c, float mu, float p) {
    // Explicit fixture domain and conservative FP32 margin, not formal outward rounding.
    if (c < -0.98 || c > 0.98 || mu < 0.2 || mu > 1.0 || p <= 0.0) { return false; }
    float d = c >= 0.0 ? sqrt(max(0.0, (1.0-c)*(1.0+c))) : 1.0;
    float margin = 0.0001 * max(1.0, max(d, p));
    if (p <= 2.0*d + margin) { return false; }
    float s = sqrt(max(0.0, 1.0-mu*mu));
    // Flat-footprint case needs separation only in the substrate plane.
    if (c > s + 0.00001) { return true; }
    return mu*p > 2.0*d + margin;
}

int ray_union(vec2 origin, float c, float mu, float p, float phi) {
    // Direct silhouette trace through ideal toy periodic cap solids. No refraction.
    vec3 v = vec3(sqrt(max(0.0, 1.0-mu*mu))*vec2(cos(phi), sin(phi)), mu);
    vec2 last = origin + v.xy * ((1.0-c)/mu);
    // Any capable sphere center lies within radius 1 of the projected ray segment.
    vec2 a = ceil((min(origin,last) - vec2(1.0001)) / p);
    vec2 b = floor((max(origin,last) + vec2(1.0001)) / p);
    ivec2 low = ivec2(a);
    ivec2 high = ivec2(b);
    if (high.x-low.x >= 10 || high.y-low.y >= 10) { return -1; }
    int hits = 0;
    for (int i=0; i<10; i++) {
        int ix = low.x+i;
        if (ix > high.x) { break; }
        for (int j=0; j<10; j++) {
            int iy = low.y+j;
            if (iy > high.y) { break; }
            vec3 d = vec3(origin - vec2(float(ix),float(iy))*p, c);
            float bq = dot(d,v);
            float disc = bq*bq - (dot(d,d)-1.0);
            if (disc >= 0.0 && -bq + sqrt(max(0.0,disc)) >= 0.0) {
                hits++;
            }
        }
    }
    return hits;
}

vec3 trace_color(int hits) {
    if (hits < 0) { return vec3(1.0,0.0,0.0); } // Explicit unsupported-domain marker.
    if (hits == 0) { return vec3(0.0); }
    if (hits == 1) { return vec3(1.0); }
    return vec3(1.0,0.0,1.0); // Multiple droplet silhouettes overlap.
}

void fragment() {
    vec2 pixel = floor(UV * TILE);
    bool use_fast = accepted(contact_cos,view_cos,pitch);
    float cov = 0.0;
    if (use_fast) { cov = cap_area(contact_cos,view_cos)/(view_cos*pitch*pitch); }
    vec3 rgb = vec3(0.0);
    if (pixel.y < 128.0) {
        vec2 origin = ((vec2(mod(pixel.x,128.0),pixel.y) + vec2(0.5))/128.0 - vec2(0.5))*pitch;
        if (pixel.x < 128.0 || !use_fast) {
            rgb = trace_color(ray_union(origin,contact_cos,view_cos,pitch,azimuth));
        } else {
            // Right panel is an area-equivalent coverage bar, NOT a shaded wet surface.
            rgb = ((pixel.x-128.0+0.5)/128.0 < cov) ? vec3(0.15,1.0,0.15) : vec3(0.0);
        }
    } else if (pixel.y < 136.0 && pixel.x < 128.0) {
        // 16 binary bits, little-endian. Black/white encoding avoids gamma and HDR readback ambiguity.
        int q = use_fast ? int(floor(clamp(cov,0.0,1.0)*65535.0+0.5)) : 0;
        int bit_index = int(floor(pixel.x/8.0));
        rgb = ((q >> bit_index) & 1) != 0 ? vec3(1.0) : vec3(0.0);
    } else if (pixel.y < 144.0 && pixel.y >= 136.0) {
        // Route bit, always-white calibration, always-black calibration.
        if (pixel.x < 8.0) { rgb = use_fast ? vec3(1.0) : vec3(0.0); }
        else if (pixel.x < 16.0) { rgb = vec3(1.0); }
        else { rgb = vec3(0.0); }
    } else {
        rgb = vec3(0.03);
    }
    COLOR = vec4(rgb, 1.0);
}
