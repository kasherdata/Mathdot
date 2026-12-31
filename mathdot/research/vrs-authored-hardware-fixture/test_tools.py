"""Synthetic tool QA only; never runs engine or capability helpers."""
import pathlib,ast,types,tempfile,json
import numpy as np
from PIL import Image
import run,analyze
P=pathlib.Path(__file__).resolve().parent
for name in ["run.py","analyze.py"]:ast.parse((P/name).read_text())
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td);f=p/"caps.txt"
    f.write_text("adapter=TEST AMD vendor=0x1002 device=0x1234 luid=00000000:00000000 tier=2 tile=8 additional=1\n")
    a=types.SimpleNamespace(capability=str(f),adapter="TEST AMD",backend="d3d12",msaa=False,cap2=False)
    assert run.parse_cap(a)[1:]==(8,4,1)
    f.write_text("adapter=TEST AMD vendor=0x1002 device=0x1234 luid=00000000:00000000 tier=2 tile=16 additional=1\n")
    try:run.parse_cap(a)
    except SystemExit:pass
    else:raise AssertionError("D3D12 tile16 admitted")
    f.write_text("adapter=TEST AMD vendor=0x1002 device=0x1234 attachment=1 tile=16x16 min=8x8 max=16x16 base=1 additional=1 msaa4base=1\n")
    a.backend="vulkan";assert run.parse_cap(a)[1:]==(16,4,1)
    a.msaa=True;assert run.parse_cap(a)[1:]==(16,2,1)
    w=h=128
    for tag in ["ref","test"]:(p/tag).mkdir()
    base=np.full((h,w,3),100,dtype=np.uint8);test=base.copy()
    test[:64,:64]=130;test[:64,64:]=120;test[64:,:64]=140
    for k in range(18):
        Image.fromarray(base).save(p/"ref"/f"frame_{k:02d}.png")
        Image.fromarray(test).save(p/"test"/f"frame_{k:02d}.png")
    m=np.zeros((16,16,3),dtype=np.uint8);m[:8,:8,:2]=255;m[:8,8:,1]=128;m[8:,:8,0]=128
    Image.fromarray(m).save(p/"test"/"map_last.png")
    common=dict(scene="calibration",width=w,height=h,camera=False,tile=8,input_assumed="(128, 128)",gpu_median_ms=1.,map_cpu_median_ms=0.)
    result=analyze.compare(p,dict(common,tag="ref"),dict(common,tag="test"))
    assert result["calibration_pattern_suggested_pass"] and result["temporal_error_rms"]==0
    assert abs(result["mean_area_work"]-.515625)<1e-12
    print(json.dumps({"synthetic_tool_test_only":"PASS","area_work":result["mean_area_work"],"quadrant_rms":result["calibration_quadrant_rms_TL_TR_BL_BR"]}))
