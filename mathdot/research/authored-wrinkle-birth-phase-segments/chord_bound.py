from fractions import Fraction as Q
import json
# All numbers are conservative rational bounds, source circular bend and sleeve grid.
pi_upper=Q('3.141592653589794');ds=Q(1,96);dv=2*pi_upper/64;tw_max=Q('.2');bmax=Q(2);L=Q('.64');rmin=Q('.06715');rmax=Q('.091');body=Q('.067')
# Popoviciu variance bound for axial angle, plus cosine lower bound for radial section.
angular_loss=rmin*(dv+tw_max*ds)**2/8
axial_loss=(L*bmax+rmax*bmax*bmax)*ds**2/8
gap=rmin-body-angular_loss-axial_loss
assert gap>Q('.000043')
print(json.dumps(dict(rational_gap=str(gap),gap_m=float(gap),angular_loss_m=float(angular_loss),axial_loss_m=float(axial_loss),lower_bound_43um=True)))
