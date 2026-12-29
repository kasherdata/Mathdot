from probe import *

from collections import defaultdict
from PIL import Image
from io import BytesIO
from base64 import b64encode
import html
rows=[('fold',8,.7),('slope',0,1.4),('near',.1,.25)]
modes=['input','baseline','normal-depth','plane-id','oracle']
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="680" viewBox="0 0 1000 680"><rect width="1000" height="680" fill="#222"/>',
'<g font-family="sans-serif" fill="#eee"><text x="12" y="24" font-size="18">Synthetic diffuse skin-filter comparison (sRGB display, 28×28 zoom crop)</text>',
'<text x="12" y="43" font-size="13">Identical source, kernel weights, sample positions. This is a radiance-filter visualization, not a face render.</text>']
for k,m in enumerate(modes):s.append(f'<text x="{12+k*196}" y="65" font-size="14">{m}</text>')
for n,(kind,gap,slope) in enumerate(rows):
    f=make(kind,gap,slope,1.75)
    for k,m in enumerate(modes):
        image=f[-1] if m=='input' else blur(f,m,4.5)
        tile=image[18:46,18:46]
        # Quantization is display-only; all exact tests use linear float.
        tile=np.rint(np.clip(np.where(tile<=.0031308,12.92*tile,1.055*np.power(tile,1/2.4)-.055),0,1)*63)*4
        tile=tile.astype(int)
        originx=12+k*196; originy=80+n*188
        b=BytesIO();Image.fromarray(tile.astype(np.uint8)).resize((168,168),Image.Resampling.NEAREST).save(b,format='PNG')
        encoded=b64encode(b.getvalue()).decode('ascii')
        s.append(f'<image x="{originx}" y="{originy}" width="168" height="168" href="data:image/png;base64,{encoded}"/>')
    s.append(f'<text x="12" y="{250+n*188}" font-size="13">{html.escape(kind)}: depth jump {gap} mm, continuous slope {slope} mm/pixel</text>')
s.append('</g></svg>')
print(''.join(s))
