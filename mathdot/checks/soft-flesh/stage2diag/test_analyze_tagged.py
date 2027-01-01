import base64,json,struct,tempfile,unittest
from pathlib import Path
from analyze_tagged import readp,compare
def b64(b):return base64.b64encode(b).decode()
def write(root, mutate=None, hold=0., integer_bits=0):
    root.mkdir(parents=True,exist_ok=True)
    pts=bytearray(48);struct.pack_into('<2f',pts,32,1.,hold);struct.pack_into('<I',pts,40,integer_bits)
    (root/'tagged-setup.json').write_text(json.dumps({'generation':1,'front':b64(bytes(36)),'setup':[dict(cage=0,points=b64(pts),point_cells='',cell_points='',stiffness='',point_muscles='',links='')]}))
    rows=[]
    for i in range(301):
        row=dict(generation=1,sequence=i+1,marker=i,cage=0,point_count=1,expected_bytes=16,arrival=i+1,steps=[1,0],
            push=b64(bytes(224)),bones=b64(b'x'),shapes=b64(b'y'),muscles='',body_stiffness=b64(b'a'),touch_stiffness='',data=b64(struct.pack('<4f',0.,0.,0.,0.)),body_stiffness_revision=0,touch_stiffness_revision=0)
        if mutate: mutate(i,row)
        rows.append(row)
    (root/'tagged-readback.jsonl').write_text('\n'.join(json.dumps(r) for r in rows))
    (root/'tagged-status.json').write_text(json.dumps(dict(executed=301,submitted=301,completed=301,failed=0,pending=0,out_of_order=0,generation=1,queued_sequence=301,last_sequence=301,fixture_received=301,missing_markers=[],complete=True)))
class Test(unittest.TestCase):
    def test_exact(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p);a=readp(p);self.assertTrue(compare(a,a)['comparison_ready']);self.assertEqual(compare(a,a)['output_mismatch_count'],0)
    def test_input_mismatch_not_solver(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p/'a');write(p/'b',lambda i,r:r.update(bones=b64(b'changed')) if i==12 else None)
            r=compare(readp(p/'a'),readp(p/'b'));self.assertFalse(r['comparison_ready']);self.assertEqual(r['first_input_mismatch']['sequence'],13);self.assertEqual(r['output_mismatch_count'],0)
    def test_output_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p/'a');write(p/'b',lambda i,r:r.update(data=b64(struct.pack('<4f',0,.1,0,0))) if i==12 else None)
            r=compare(readp(p/'a'),readp(p/'b'));self.assertTrue(r['comparison_ready']);self.assertEqual(r['first_output_mismatch']['sequence'],13)
    def test_nonfinite_hold_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p,hold=float('nan'))
            with self.assertRaisesRegex(ValueError,'nonfinite GpuPoint.*hold'):readp(p)
    def test_integer_fields_not_float(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p,integer_bits=0xffffffff);a=readp(p)
            self.assertTrue(compare(a,a)['comparison_ready'])
    def test_negative_hold_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p,hold=-1.)
            with self.assertRaisesRegex(ValueError,'invalid point mass or hold'):readp(p)
    def test_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);write(p,lambda i,r:r.update(sequence=1) if i==12 else None)
            with self.assertRaises(ValueError):readp(p)
    def test_glide_flag_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            def mod(i,r):
                if i==12:
                    push=bytearray(224);struct.pack_into('<I',push,12,8);r['push']=b64(push)
            write(p,mod)
            with self.assertRaises(ValueError):readp(p)
if __name__=='__main__':unittest.main()
