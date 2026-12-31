"""How deep a following camera sees, and how fine one sun shadow map is there.
Use: python3 camera_shadow.py DISTANCE_M LOOKS_DOWN_DEG VERTICAL_VIEW_DEG FAR_M [MAP_SIZE]"""
import math, sys
dist, pitch, fov, far = map(float, sys.argv[1:5]); size = int(sys.argv[5]) if len(sys.argv) > 5 else 4096
if pitch <= fov / 2: sys.exit("The horizon is in the picture, so there is no farthest depth.")
up = dist * math.sin(math.radians(pitch))
def depth(a, ground=0.0):
    return (up - ground) / math.sin(math.radians(pitch - a)) * math.cos(math.radians(a))
for g in (0, 3, -4): print(f"ground at {g:+d} m: seen from {depth(-fov/2, g):.1f} to {depth(fov/2, g):.1f} m deep")
t = math.tan(math.radians(fov / 2)); k = t * t * (1 + (16 / 9) ** 2)
c = min(far, far * (1 + k) / 2); r = math.hypot(far - c, far * math.sqrt(k))
print(f"one map to {far:g} m: {2*r:.1f} m wide, {2*r/size*1000:.1f} mm per step; one pixel at the hero (1080p): {2*t*dist/1080*1000:.1f} mm")
