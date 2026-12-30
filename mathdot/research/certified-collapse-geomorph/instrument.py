from pathlib import Path
p=Path('meshopt/simplifier.cpp').read_text()
# Observation only. No options, ranking, collapse logic or index output changes.
needle='// updateQuadrics will update vertex error if we use attributes'
assert p.count(needle)==1
p=p.replace(needle,'md_observe_pass(collapse_remap, vertex_count);\n\t\t'+needle)
p='extern void md_observe_pass(const unsigned int*, size_t);\n'+p if False else p
# size_t comes from existing header; insert after first include.
needle='#include "meshoptimizer.h"'
assert p.count(needle)==1
p=p.replace(needle,needle+'\nextern void md_observe_pass(const unsigned int*, size_t);')
Path('meshopt/simplifier_observed.cpp').write_text(p)
