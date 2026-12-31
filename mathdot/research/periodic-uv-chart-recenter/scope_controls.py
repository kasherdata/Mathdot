import math,json
x=0.23
base=x+1.0
repeat=lambda u:u-math.floor(u)
mirror=lambda u:1-abs((u%2)-1)
clamp=lambda u:min(1,max(0,u))
tri=[.9,1.1,.9]
centroid=sum(tri)/3
fract_centroid=sum(repeat(t) for t in tri)/3
out={"repeat_difference":abs(repeat(base)-repeat(x)),"mirror_difference":abs(mirror(base)-mirror(x)),"clamp_difference":abs(clamp(base)-clamp(x)),"absolute_difference":abs(base-x),"per_vertex_fract_centroid_difference":abs(repeat(centroid)-repeat(fract_centroid))}
assert out["repeat_difference"]<1e-12 and all(out[k]>.1 for k in out if k!="repeat_difference")
print(json.dumps(out,indent=2))
