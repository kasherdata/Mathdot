#!/usr/bin/env python3
"""Independent arithmetic controls for the neutral static reference, not judge acceptance."""
import numpy as np
from neutral_static_reference import Specimen,contact_area,boundary_contact_diagnostic

rng=np.random.default_rng(20270101)
s=Specimen(2,.065,.2,50)
x=s.p+rng.normal(size=s.p.shape)*.005
d=rng.normal(size=x.shape);d/=np.linalg.norm(d)
g=np.array([0,.5,.9])
e,grad=s.objective(x.ravel(),g)
for h in [1e-4,1e-5,1e-6]:
    fd=(s.objective((x+h*d).ravel(),g)[0]-s.objective((x-h*d).ravel(),g)[0])/(2*h)
    print("GRADIENT",h,fd,grad@d.ravel(),abs(fd-grad@d.ravel()))
    assert abs(fd-grad@d.ravel())<1e-5
rot=np.array([[0,-1,0],[1,0,0],[0,0,1]])
for n in [2,3,4]:
    t=Specimen(n,.065,.2,50)
    vs=t.surface_volume(t.p)
    vt=t.surface_volume(t.p@rot.T+np.array([.3,-.6,.8]))
    assert abs(vs-t.rest_volume)<1e-10 and abs(vs-vt)<1e-10
    print("CLOSED_ROTATION_VOLUME",n,len(t.p),len(t.t),vs,vt)
print("NEUTRAL_STATIC_REFERENCE_ARITHMETIC_CONTROLS_PASS")
tri=np.array([[0.,0.,1.],[1.,0.,1.],[0.,1.,1.]])
r=contact_area(tri,np.array([[0,1,2]]),1.,.1)
assert np.allclose(r['clipped_span_m'],[.1,.1])
assert abs(r['rasters'][1]['area_m2']-.005)<2e-5
print("CONTACT_UNION_TRIANGLE_CONTROL",r)
f=np.array([[0,1,2],[3,4,5]])
a=np.array([[0,0,0],[1,0,0],[0,1,0]])
for b,expect in [(np.array([[.1,.1,0],[.5,.1,0],[.1,.5,0]]),1),
                 (np.array([[.7,.7,0],[1,.7,0],[.7,1,0]]),0),
                 (np.array([[.2,.2,-1],[.2,.2,1],[.4,.3,0]]),1)]:
    r=boundary_contact_diagnostic(np.concatenate([a,b]),f)
    assert r['possible_contacts']==expect
    print("BOUNDARY_SAT_CONTROL",r['possible_contacts'],expect)
