# Create a derived CPU experiment from our own pinned prior prism source.
# Changes only transmitted power coefficient; geometry/sample directions identical.
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
needle="double A=area(q); st.accepted+=flux*A*col[1];double ty=flux*T1*T2;"
replacement="""double A=area(q); st.accepted+=flux*A*col[1];double ty=flux*T1*T2;
#ifdef CORRELATED
 auto fresnel=[&](V v,V normal,double ni,double nt){double ca=-dot(v,normal),eta=ni/nt,cb=sqrt(max(0.,1-eta*eta*(1-ca*ca)));double rs=(ni*ca-nt*cb)/(ni*ca+nt*cb),rp=(nt*ca-ni*cb)/(nt*ca+ni*cb);return array<double,2>{1-rs*rs,1-rp*rp};};
 V N1={0,1,0},N2=norm({-p.s,1,0}),s1=cross(D,N1),s2=cross(d,N2);double den=dot(s1,s1)*dot(s2,s2);double c2=den>1e-24?clamp(pow(dot(s1,s2),2)/den,0.,1.):.5;
 auto a=fresnel(D,N1,1,n),b=fresnel(d,N2,n,1);
 ty=flux*(T1*T2+(a[0]-a[1])*(b[0]-b[1])*(2*c2-1)/4);
#endif
"""
assert needle in s
s=s.replace(needle,replacement)
# Small same-direction witness: 31 bands x 16 directions, no additional scene variants.
p=s.index("int main(int argc")
s=s[:p]+"""int main(int argc,char**argv){
 assert(argc==3);
 auto sp=spectrum(argv[1],31);
 for(int f=0;f<3;f++){
 V D=norm(f==1?V{.12,-1,.03}:V{.045,-1,-.018});
 Stats st;auto im=render(sp,disk(D,.25,16),false,f==2,0,st);
 save(im,string(argv[2])+"/facet-"+to_string(f)+".bin");
 cout<<f<<" flux "<<st.transmitted<<" blocked "<<st.blocked<<" receiver "<<st.receiver<<"\\n";
 }
}
"""
Path(sys.argv[2]).write_text(s)
