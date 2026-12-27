"""Independent compiled SciPy EDT reference on actual tiled arrays."""
import sys
import subprocess
from time import perf_counter
import numpy as np
from scipy.ndimage import distance_transform_edt

exe=sys.argv[1]
rng=np.random.default_rng(9521)
nvalues=0
for h,w in [(1,257),(133,197),(256,256),(513,511),(1024,1024)]:
    mask=(rng.random((h,w))<0.072).astype(np.uint8)
    for wrap_x,wrap_y in [(False,False),(True,False),(False,True),(True,True)]:
        native=subprocess.run([exe,str(w),str(h),str(int(wrap_x)),str(int(wrap_y))],input=mask.tobytes(),capture_output=True,check=True)
        actual=np.frombuffer(native.stdout,dtype=np.int64).reshape(h,w)
        t=perf_counter()
        tiled=np.tile(mask,(3 if wrap_y else 1,3 if wrap_x else 1))
        # SciPy treats nonzero as background pixels to be measured.
        dist=distance_transform_edt(tiled==0)
        expected=np.rint(dist[(h if wrap_y else 0):(2*h if wrap_y else h),(w if wrap_x else 0):(2*w if wrap_x else w)]**2).astype(np.int64)
        scipy_ms=(perf_counter()-t)*1000
        assert np.array_equal(actual,expected)
        nvalues+=h*w
        print(f"{w}x{h} wrap={int(wrap_x)}{int(wrap_y)} native_O2_ms={float(native.stderr):.3f} scipy_tiled_ms={scipy_ms:.3f}",flush=True)
print(f"SciPy independent exact comparisons: {nvalues} values, zero mismatches")
