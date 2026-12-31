"""Synthetic tool QA only: no engine launch and no actual GPU data."""
import tempfile, pathlib, types, json, ast
import numpy as np
from PIL import Image
import run,analyze
P=pathlib.Path(__file__).resolve().parent
for f in ("run.py","analyze.py","check_shader.py"):ast.parse((P/f).read_text())
a=types.SimpleNamespace(prepass="on",grid_high=128,pairs_high=32,alu_high=256,lights_high=32,layers_high=8)
pairs=run.pairs_for(a)
expected={"triangles":"grid","fetch_total":"pairs","texture_only":"fetch","alu":"alu","lights":"lights","layers_count":"layers","overdraw":"order","native_group":"order","prepass_on":"prepass","prepass_ssao":"prepass","prepass_ssr":"prepass"}
for name,(A,B) in pairs.items():assert {k for k in A if A[k]!=B[k]}=={expected[name]},name
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d);rows=[]
    for slot,arm in enumerate("ABBA"):
        tag=f"mock_{slot}";(p/tag).mkdir()
        Image.fromarray(np.full((64,64,3),100+(1 if arm=="B" else 0),dtype=np.uint8)).save(p/tag/"frame.png")
        v=2. if arm=="A" else 3.
        rows.append(dict(factor="alu",rep=0,slot=slot,arm=arm,tag=tag,target=[64,64],adapter="MOCK",backend="d3d12",requested=pairs["alu"][0 if arm=="A" else 1],prepass="on",viewport_gpu_ms={"p50":v},rd_frame_gpu_ms={"p50":v},wall_ms_per_frame=v+.2,rd_pass_intervals_ms={"Render Opaque Pass":{"p50":v-.5}},engine_visible_counters=[{"objects":1,"primitives":2,"draw_calls":1,"shadow_draw_calls":0}],attribution_valid=True,opaque_marker_seen=True))
    result=analyze.compare(p,rows)
    assert result["near_parity"] is False # 1 code everywhere exceeds .1 MAE, intentionally strict
    assert result["metrics"]["viewport_gpu"]["paired_delta_ms"]==[1.,1.]
    assert result["metrics"]["Render Depth Pre-Pass"]["available"] is False
    assert result["attribution_valid"] is True
    rows[0]["attribution_valid"]=False
    assert analyze.compare(p,rows)["attribution_valid"] is False
    print(json.dumps({"synthetic_tool_qa":"PASS","factor_isolation_count":len(expected),"paired_mock_delta":result["metrics"]["viewport_gpu"]["paired_delta_ms"],"missing_pass_not_assumed_zero":True,"strict_visual_negative":True}))
