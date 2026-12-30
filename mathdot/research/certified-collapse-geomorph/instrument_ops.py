from pathlib import Path
p=Path('meshopt/simplifier.cpp').read_text()
needle='#include "meshoptimizer.h"';assert p.count(needle)==1
p=p.replace(needle,needle+'\nextern void md_observe_pass(const unsigned int*, size_t);\nextern void md_begin(size_t);\nextern void md_op(const unsigned int*);')
needle='size_t collapses = performEdgeCollapses(';assert p.count(needle)==1
p=p.replace(needle,'md_begin(vertex_count);\n\t\t'+needle)
needle='// note: we technically don\'t need to lock r1';assert p.count(needle)==1
p=p.replace(needle,'md_op(collapse_remap);\n\t\t'+needle)
needle='// updateQuadrics will update vertex error if we use attributes';assert p.count(needle)==1
p=p.replace(needle,'md_observe_pass(collapse_remap, vertex_count);\n\t\t'+needle)
Path('meshopt/simplifier_operations.cpp').write_text(p)

