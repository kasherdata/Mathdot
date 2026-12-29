# Independent exact oracle: Python float32 bit unpack, exact rational via as_integer_ratio.
import subprocess, struct, math, fractions, sys, collections
lim=(1<<64)-1
def exact(bits):
    x=struct.unpack("<f",struct.pack("<I",bits))[0]
    if not math.isfinite(x) or x<0: return None
    return fractions.Fraction(*x.as_integer_ratio())
def expected(bits):
    v=[exact(b) for b in bits]
    if any(x is None for x in v):return None
    if not any(v):return (0,0,[0]*len(v))
    den=max(x.denominator for x in v)
    numer=[x.numerator*(den//x.denominator) for x in v]
    tz=min((a&-a).bit_length()-1 for a in numer if a)
    units=[a>>tz for a in numer]
    exp=tz-(den.bit_length()-1)
    return (exp,sum(units),units) if sum(units)<=lim else None
out=subprocess.check_output([sys.argv[1],"--dyadic-cases"],text=True)
c=collections.Counter()
for line in out.splitlines():
    row,bits,status,*rest=line.split("\t")
    b=list(map(int,bits.split(",")))
    e=expected(b)
    actual=None if status=="refuse" else (int(status),int(rest[0]),list(map(int,rest[1].split(","))))
    assert actual==e,(row,b,actual,e)
    c[("admit" if actual is not None else "refuse",int(row)%8)]+=1
print("cases",sum(c.values()),"admitted",sum(n for (s,_),n in c.items() if s=="admit"),"refused",sum(n for (s,_),n in c.items() if s=="refuse"))
for f in range(8):print("family",f,"admit",c["admit",f],"refuse",c["refuse",f])
