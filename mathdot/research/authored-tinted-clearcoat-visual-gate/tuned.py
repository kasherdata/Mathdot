"""Additional standard PBR tuning control. Same source, normal-baked color + white coat, wood lower IOR spec intensity .25 vs .5."""
from pathlib import Path
s=Path(__file__).with_name('gate.py').read_text().replace("mode=='baked'","mode in ['baked','baked_tuned']").replace("if mode=='coat_view':","if mode=='baked_tuned' and k==0:p.inputs['Specular IOR Level'].default_value=.25\n    if mode=='coat_view':").replace("modes=['raw','baked','coat_view','two_angle']","modes=['raw','baked','coat_view','two_angle','baked_tuned']").replace("for mode in modes:render(label,view,la,az,mode)","for mode in ['baked_tuned']:render(label,view,la,az,mode)")
exec(compile(s,str(Path(__file__).with_name('gate.py')),'exec'))
