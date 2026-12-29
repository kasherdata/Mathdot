"""Read-only diagnostic for represented f32 LINEAR signed-scale authoring.
Not an exporter, native importer, source repair, or end-to-end proof.
"""
import math,struct
from fractions import Fraction as F
U=F(1,2**24); TINY=F(1,2**126)
def stored_f32(x):return struct.unpack('<f',struct.pack('<f',float(x)))[0]
def represented(x):
 try:return all(math.isfinite(z) and stored_f32(z)==z for z in x)
 except (OverflowError,ValueError,TypeError):return False
def unit(q):return len(q)==4 and represented(q) and abs(sum(x*x for x in q)-1)<=2e-6
def exact_pair(a,b):
 if not unit(a) or not unit(b):return None,'NONUNIT_OR_NOT_STORED_F32'
 if any(x!=0 and abs(F(x))<TINY for x in [*a,*b]):return None,'SUBNORMAL_INPUT'
 p=[F(x)*F(y) for x,y in zip(a,b)]
 if any(x!=0 and abs(x)<4*TINY for x in p):return None,'TINY_PRODUCT'
 D=sum(p);L=sum(map(abs,p))
 if abs(D)<=64*U*L:return None,'HALF_TURN_CLEARANCE'
 return (D,L),None
def perm(q,axis):
 x,y,z,w=q
 return [tuple(q),(w,z,-y,-x),(-z,w,x,-y),(y,-x,w,-z)][axis]
def check(rest_scale,rest_q,scale_keys,rotation_keys,scale_mode='LINEAR',rotation_mode='LINEAR'):
 if any(mode!='LINEAR' for mode in [scale_mode,rotation_mode]):return 'UNSUPPORTED_INTERPOLATION'
 if not unit(rest_q):return 'NONUNIT_OR_NOT_STORED_F32'
 samples=[rest_scale,*scale_keys]
 if any(len(s)!=3 or not represented(s) or any(abs(x)<=1e-8 for x in s) for s in samples):return 'ZERO_OR_INVALID_SCALE'
 signs=tuple(x>0 for x in rest_scale)
 if any(tuple(x>0 for x in s)!=signs for s in samples):return 'SIGN_CHANGE'
 sigma=math.prod(1 if x else -1 for x in signs);diag=tuple((1 if x else -1)*sigma for x in signs)
 axis=0 if diag==(1,1,1) else 1+diag.index(1)
 if not all(unit(q) for q in rotation_keys):return 'NONUNIT_OR_NOT_STORED_F32'
 for a,b in zip(rotation_keys,rotation_keys[1:]):
  pair,reason=exact_pair(a,b)
  if reason:return reason
  canonical,reason=exact_pair(perm(a,axis),perm(b,axis))
  # The signed permutation is an exact algebraic right multiplication. Any
  # disagreement means the diagnostic is wrong; do not authorize transformation.
  if reason or canonical!=pair:return 'PERMUTATION_DISAGREEMENT'
 return 'STRUCTURAL_AND_HEMISPHERE_PASS_NOT_NATIVE_CERTIFIED'
