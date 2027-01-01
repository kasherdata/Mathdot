"""Build only exact altered native methods plus native sort/weights with local container/math shim.
Not a Godot compiler or an engine integration test; ordinary build refusal is intentionally stubbed."""
from pathlib import Path
import argparse
import shutil
import subprocess
import tempfile
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[6])
parser.add_argument('--ubsan', action='store_true')
args=parser.parse_args()
root=args.root.resolve()
path=root/'modules/mathdot'
p=(path/'mathdot_flesh_body.cpp').read_text()
tests=(path/'mathdot_flesh_mass_test.h').read_text()
start=p.index('void MathdotFleshBody::Weights::add(')
end=p.index('// Knows the names of Godot')
weights=p[start:end]
start=p.index('void MathdotFleshBody::sort(')
end=p.index('// Smooth shares',start)
sort=p[start:end]
start=p.index('String MathdotFleshBody::_build_conforming_slab')
new=p[start:]
test=tests[tests.index('struct MathdotFleshConformingSlabTest {'):]
header='''#include "mathdot_flesh_body.h"
namespace { const float STIFFNESS[MathdotFleshBody::PART_MAX]={5000,2000,4000,2800,1800,3500,2600,2400,1300,2400,2800,2600}; constexpr float DENSITY=1000.0f; }
String MathdotFleshBody::build(const LocalVector<Skin> &s,const LocalVector<uint32_t> &t,float) {
  conforming_slab_active=false;points.clear();cells.clear();limbs.clear();
  if(s.is_empty() || t.is_empty()) return "There is no skinned mesh on the skeleton.";
  std::abort(); // this shim executes only the empty-input refusal used by fixture test
}
static unsigned checks=0;
static void check(bool b,int l){++checks;if(!b){std::fprintf(stderr,"failed line %d check %u\\n",l,checks);std::abort();}}
#define CAT0(a,b) a##b
#define CAT(a,b) CAT0(a,b)
static std::vector<void(*)()> &cases(){static std::vector<void(*)()> a;return a;}
struct Register { explicit Register(void(*f)()){cases().push_back(f);} };
#define TEST_CASE(s) static void CAT(test_,__LINE__)(); static Register CAT(reg_,__LINE__)(CAT(test_,__LINE__)); static void CAT(test_,__LINE__)()
#define CHECK(x) check((x),__LINE__)
#define REQUIRE(x) CHECK(x)
#define CHECK_FALSE(x) CHECK(!(x))
'''
with tempfile.TemporaryDirectory(prefix='stage2b-conforming-shim-') as tmp:
    shim=Path(tmp)
    shutil.copyfile(Path(__file__).with_name('shim.h'),shim/'shim.h')
    for rel in ('core/math/aabb.h','core/math/transform_3d.h','core/string/ustring.h','core/templates/local_vector.h','core/variant/variant.h'):
        f=shim/rel
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text('#include "shim.h"\n')
    (shim/'extracted.cpp').write_text(header+weights+sort+new+test+'\nint main(){for(auto f:cases())f(); std::printf("shim PASS %u checks\\n",checks);}\n')
    flags=['-std=c++17','-O2','-Wall','-Wextra','-Werror','-pedantic']
    if args.ubsan:
        flags+=['-fsanitize=undefined','-fno-sanitize-recover=undefined']
    subprocess.run(['c++',*flags,'-I'+str(shim),'-I'+str(path),str(shim/'extracted.cpp'),'-o',str(shim/'test')],check=True)
    subprocess.run([str(shim/'test')],check=True)
