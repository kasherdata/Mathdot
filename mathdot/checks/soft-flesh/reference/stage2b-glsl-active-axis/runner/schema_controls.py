"""Run parser/schema controls only; no RenderingDevice/GPU execution."""
import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--godot',default='godot')
args=parser.parse_args()
project=Path(__file__).resolve().parent
fixture=json.loads((project.parent/'fixtures.json').read_text())
with tempfile.TemporaryDirectory(prefix='stage2b-schema-') as temp:
    tmp=Path(temp)
    env=os.environ.copy()
    for name,folder in [('XDG_CACHE_HOME','cache'),('XDG_CONFIG_HOME','config'),('XDG_DATA_HOME','data')]:
        (tmp/folder).mkdir()
        env[name]=str(tmp/folder)
    base=[args.godot,'--headless','--path',str(project),'--script','res://run_fixture.gd']
    def run(extra,out,expected):
        p=subprocess.run(base+['--',*extra,'--out='+str(out)],env=env,text=True,capture_output=True,timeout=60)
        assert p.returncode==expected,(p.returncode,p.stdout,p.stderr)
        result=json.loads(out.read_text())
        assert result['dispatches']==0
        return result
    p=subprocess.run(base+['--check-only'],env=env,text=True,capture_output=True,timeout=60)
    assert p.returncode==0,p.stderr
    good=run(['--schema-only'],tmp/'schema.json',0)
    assert good['passed'] and good['schema_accept']==34 and good['schema_refuse']==17 and good['verified_accept']==0 and good['verified_refuse']==0
    unsupported=run([],tmp/'backend.json',2)
    assert not unsupported['passed'] and unsupported['display'].lower()=='headless'
    controls={}
    for label in ('duplicate','badhex','tolerance','missing_expected','missing_active_count'):
        x=copy.deepcopy(fixture)
        if label=='duplicate':
            x['fixtures'][1]['generation']=x['fixtures'][0]['generation']
        elif label=='badhex':
            x['fixtures'][0]['inputs_hex']='z'+x['fixtures'][0]['inputs_hex'][1:]
        elif label=='tolerance':
            x['future_absolute_tolerances']['position_m']=1
        elif label=='missing_expected':
            del x['fixtures'][0]['cpu_expected']
        else:
            del x['fixtures'][0]['cpu_active_count']
        bad=tmp/(label+'.json')
        bad.write_text(json.dumps(x))
        result=run(['--schema-only','--fixtures='+str(bad)],tmp/(label+'-result.json'),1)
        assert not result['passed'] and result['errors']
        controls[label]={'exit':1,'dispatches':0,'errors':result['errors']}
    print(json.dumps({'parser_exit':0,'schema_count':51,'schema_accept':34,'schema_refuse':17,'actual_headless_guard_exit':2,'dispatches':0,'negative_controls':controls},indent=2,sort_keys=True))
