from pathlib import Path
import sys, hashlib
root=Path(sys.argv[1])
srcs={
'servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl':'2449897c99e8b445f24aef0a15e0639c1e0cc0d0',
'servers/rendering/renderer_rd/renderer_scene_render_rd.cpp':'3fad0b7a1bf122460e142e69f09381dd95ea747c',
'servers/rendering/renderer_rd/shaders/effects/cube_to_dp.glsl':'b45e310b6131353df99a1603023310453d7c7716',
'servers/rendering/renderer_rd/shaders/forward_clustered/scene_forward_clustered.glsl':'d001bd4c55423da97066524ae892c890f3f6e7e7',
'scene/3d/light_3d.cpp':'0d38bf55ed3828746bd94e4a1c71364ada2efc53',
}
for p,h in srcs.items():
 b=(root/p).read_bytes()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,p
print('Exact source blobs validated')
