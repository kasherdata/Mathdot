#!/usr/bin/env python3
import contextlib
import io
import json
import random
import struct
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
import fixtures
import morph_orientation as mo

def direct(M,w):
    e=[sum(M[i][0][j]*w[i] for i in range(len(M))) for j in range(2)]
    f=[sum(M[i][1][j]*w[i] for i in range(len(M))) for j in range(2)]
    return e[0]*f[1]-e[1]*f[0]

def solve_fraction(A,rhs):
    n=len(rhs)
    B=[[Fraction(x) for x in a]+[Fraction(b)] for a,b in zip(A,rhs)]
    for k in range(n):
        p=next((i for i in range(k,n) if B[i][k]),None)
        if p is None:return None
        B[k],B[p]=B[p],B[k];v=B[k][k];B[k]=[x/v for x in B[k]]
        for i in range(n):
            if i==k:continue
            f=B[i][k]
            if f:B[i]=[x-f*y for x,y in zip(B[i],B[k])]
    return [row[-1] for row in B]

def all_support_ref(M):
    def det(a,b):return a[0]*b[1]-a[1]*b[0]
    Q=[[det(e,h)+det(g,f) for g,h in M] for e,f in M]
    n=len(M)
    for mask in range(1,1<<n):
        I=[i for i in range(n) if mask>>i&1]
        A=[[Q[i][j] for j in I]+[-1] for i in I]+[[1]*len(I)+[0]]
        x=solve_fraction(A,[0]*len(I)+[1])
        if x is None or any(w<0 for w in x[:-1]):continue
        w=[Fraction(0)]*n
        for i,v in zip(I,x[:-1]):w[i]=v
        if direct(M,w)<=0:return False
    return True

class Checks(unittest.TestCase):
    def test_glb_cases(self):
        self.summary={}
        for name,(glb,manifest,expected) in fixtures.cases().items():
            with self.subTest(name=name):
                if expected=="reject":
                    with self.assertRaises(mo.Unsupported):
                        mo.validate(glb,manifest)
                else:
                    r=mo.validate(glb,manifest)
                    self.assertEqual(r["counts"][expected],1)
                    self.summary[name]=r
                    self.assertEqual(sum(r["counts"].values()),r["triangle_count"])
                    if expected=="projected_nonpositive":
                        detail=r["details"][0]
                        self.assertLessEqual(len(detail["witness"]),3)
                        self.assertEqual(sum(Fraction(x["weight"]) for x in detail["witness"]),1)
        h=self.summary["hidden"]["details"][0]
        self.assertEqual(h["reason"],"triple")
        self.assertEqual([Fraction(x["weight"]) for x in h["witness"]],
                         [Fraction(1,2),Fraction(11,42),Fraction(5,21)])
        self.assertEqual(self.summary["rotation_projection_only"]["details"][0]["reason"],"vertex")
    def test_budgets(self):
        r=fixtures.cases()
        h,m,_=r["hidden"]; x=mo.validate(h,m,triple_cap=0)
        self.assertEqual(x["counts"]["unknown"],1);self.assertFalse(x["complete"])
        x=mo.validate(h,m,max_work=0)
        self.assertEqual(x["reasons"]["global work budget exhausted"],1)
        h,m,_=r["mild_stride"]
        self.assertEqual(mo.validate(h,m,triple_cap=0)["counts"]["projected_positive"],1)
    def test_exact_float32(self):
        seed=0x132b5a91
        finite=reject=0
        for _ in range(100000):
            seed=(1664525*seed+1013904223)&0xffffffff
            q=struct.unpack("<f",struct.pack("<I",seed))[0]
            if (seed>>23)&255==255:
                with self.assertRaises(mo.Unsupported):mo.f32_grid(seed)
                reject+=1
            else:
                self.assertEqual(Fraction(q),Fraction(mo.f32_grid(seed),1<<149))
                finite+=1
        self.assertEqual(finite+reject,100000)
    def test_exact_kkt_oracle(self):
        rng=random.Random(0x63228ca1)
        cases=120
        valid=invalid=0
        for k in range(cases):
            n=rng.randrange(4,8)
            M=[[(rng.randint(-30,30),rng.randint(-30,30)) for _ in range(2)] for _ in range(n)]
            if k%2==0:
                for A in M:
                    if direct([A],[1])<0:A.reverse()
            if k%5==0:M[-1]=M[0]
            if k%7==0:
                # mild family creates fully positive cases requiring all-support reference.
                M=[[(100+rng.randint(-5,5),rng.randint(-5,5)),(rng.randint(-5,5),100+rng.randint(-5,5))] for _ in range(n)]
            r=mo.check_projected(M,mo.Budget(100000),100000)
            want=all_support_ref(M)
            self.assertEqual(r[0],"projected_positive" if want else "projected_nonpositive")
            if want:valid+=1
            else:
                invalid+=1
                w=[Fraction(0)]*n
                for item in r[2]:w[item["pose"]]=Fraction(item["weight"])
                self.assertEqual(sum(w),1);self.assertLessEqual(direct(M,w),0)
        print("PY_EXACT_KKT",json.dumps({"cases":cases,"valid":valid,"invalid":invalid}))
    def test_cli_boundaries(self):
        # Only new synthetic temporary files; output file must be new.
        with tempfile.TemporaryDirectory(prefix="mathdot-orientation-synthetic-") as temp:
            p=Path(temp)
            for name in ["hidden","mild_stride","external","rotation_projection_only","degenerate"]:
                g,m,expected=fixtures.cases()[name]
                glb=p/(name+".glb");spec=p/(name+".json");out=p/(name+".report.json")
                glb.write_bytes(g);spec.write_text(json.dumps(m))
                code=mo.main(["--glb",str(glb),"--poses",str(spec),"--out",str(out)])
                self.assertEqual(code,0 if expected=="projected_positive" else 1 if expected=="projected_nonpositive" else 2)
                self.assertTrue(out.exists())
                saved=out.read_bytes()
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(mo.main(["--glb",str(glb),"--poses",str(spec),"--out",str(out)]),2)
                self.assertEqual(out.read_bytes(),saved)
    def test_json_and_header_rejections(self):
        with self.assertRaises(mo.Unsupported):mo.json_data(b'{"mesh":1,"mesh":2}')
        with self.assertRaises(mo.Unsupported):mo.json_data(b'{"v":NaN}')
        with self.assertRaises(mo.Unsupported):mo.unpack_glb(b"not-a-glb")
        g,_,_=fixtures.cases()["hidden"]
        # extra chunk with valid header size must still fail closed.
        a=bytearray(g)
        a.extend(struct.pack("<II",0,0x12345678))
        struct.pack_into("<I",a,8,len(a))
        with self.assertRaises(mo.Unsupported):mo.unpack_glb(a)

if __name__=="__main__":
    unittest.main()
