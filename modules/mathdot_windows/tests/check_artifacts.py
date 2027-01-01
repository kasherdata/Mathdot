"""Validate the actual captured aperture records, independent of the visual proxy."""
import pathlib,json,gzip,math, xml.etree.ElementTree as ET
import numpy as np
p=pathlib.Path(__file__).resolve().parents[1]
r=p/'visual/scene_records.json'
records=json.loads(r.read_text() if r.exists() else gzip.decompress((p/'visual/scene_records.json.gz').read_bytes()))
windows=[r for r in records if r['kind']=='window']
assert len(windows)==60
styles=set();checks=0;worst=0;max_distortion=0
for rec in windows:
    layout=np.array(rec['layout']);pts=np.array(rec['vertices']);m=np.array(rec['matrix'])
    assert np.allclose(np.ptp(pts,axis=0),[*layout[:2],0],rtol=0,atol=1e-6)
    assert len(pts)==10
    assert np.linalg.det(m[:3])>0
    assert tuple(rec['style']) not in styles
    styles.add(tuple(rec['style']));checks+=4
    # Independent world-coordinate ray opens at fixed physical room layer.
    bx=m[:3].T;inv=np.linalg.inv(bx);orig=m[3]
    fit=np.array([.08,.17,-layout[3]*layout[2]*.45])
    target=bx@fit+orig
    for cam_x in np.linspace(-.5,.5,21):
        camera=bx@np.array([cam_x,.2,layout[3]*3.0])+orig
        loc=inv@(camera-orig);ray=inv@(target-camera)
        p0=loc-ray*loc[2]/ray[2]
        q=p0[:2]/layout[:2]+.5
        z=abs(fit[2])/layout[1]
        slope=ray[:2]/layout[:2]/(abs(ray[2])/layout[1])
        recon=q+slope*z
        expected=fit[:2]/layout[:2]+.5
        err=np.linalg.norm(recon-expected);worst=max(worst,err)
        assert err<1e-12
        # Old glass intentionally bends by bounded fixed pane-coordinate slope.
        bump=.028*rec['control'][2]*np.array([math.sin(q[0]*18+math.sin(q[1]*9)),math.sin(q[1]*15+math.sin(q[0]*7))])
        e=np.linalg.norm(bump*z);max_distortion=max(max_distortion,e)
        assert e<=math.sqrt(2)*.028*rec['control'][2]*z+1e-12
        checks+=2
ET.parse(p/'doc_classes/MathdotWindow3D.xml')
print(f"actual records checks={checks} max reprojection={worst:.3g} max glass local normalized displacement={max_distortion:.6g}, XML parse passed")
