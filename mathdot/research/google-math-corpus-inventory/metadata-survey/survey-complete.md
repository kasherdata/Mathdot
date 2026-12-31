# COMPLETE descriptive metadata sweep (not complete proof ingestion)

The pinned exact inventory consists of 24,834 work directories. A single sequential, rate-limited public arXiv API stream obtained all 24,668 unique arXiv IDs (including 7 legacy IDs); 166 remaining non-arXiv works have pinned title metadata (164 YAML,2 README title headings). No missing API results. No full texts/PDFs or bulk proof contents fetched. Abstracts classified in memory only; checkpoints store metadata title, version, categories, original keyword labels, abstract hash and status, not abstract text. Current arXiv version may differ from the formally pinned version. Check that before reading the formalization.

Verification fetched all 25 persisted checkpoint TSVs from exact prior branch head 115da7bbe541c4d25cdb8cc823434bd56e714e3e and the 166-work title TSV, checked **exact equality of work key sets** with all 13 source index parts. 24,834 unique work keys, 0 duplicates, 0 missing, 0 extra, 0 arXiv ID-path mismatches, 0 missing returned version URLs, 0 ordinary metadata records with blank titles. Reproduce set checks locally with verify.py.

## Broad categories (primary arXiv category)
| Broad category | works |
|---|---:|
| mathematics | 16,528 |
| computer science | 5,020 |
| physics and related | 1,525 |
| mathematical physics | 490 |
| statistics | 452 |
| electrical/systems engineering | 429 |
| quantitative biology | 120 |
| quantitative finance | 59 |
| economics | 45 |
These sum to all 24,668 arXiv works. Another 166 title-only non-arXiv works are separately recorded. Full primary category counts in verification.json.

## Priority queue for actual statement review
| Priority | arXiv work count | status |
|---|---:|---|
| P1 | 1,131 | earliest practical statement screen |
| P2 | 11,003 | broad transfer candidates |
| P3 | 11,655 | lower lexical priority, not dismissed |
| Scope-excluded review | 879 | metadata regex/category flag only; manual disambiguation required; no technical source ingestion on excluded subjects |
Non-arXiv title-only: 7 P2,159 P3. Total all records 24,834. Note scope regex intentionally conservative and may catch generic wording (e.g. 'exploit structure'); this is not a verdict that work is harmful or irrelevant. Scope review queue preserves IDs and reason; sample metadata manually without reproducing dangerous technical material.

Overlapping practical labels in all arXiv records vs P1:
| bucket | all | P1 |
|---|---:|---:|
| optimization_algorithms | 4,272 | 293 |
| physical_simulation | 3,059 | 492 |
| numeric_algorithms | 4,789 | 883 |
| geometry_animation | 1,081 | 247 |
| graphics_optics | 306 | 68 |
| interdisciplinary | 474 | 61 |
| agent_story_tools | 513 | 90 |
Use [priority-queue-P1.tsv](priority-queue-P1.tsv) ordered by score with exact work paths/current metadata, select diverse clusters and actual pinned theorem statements (not a claim of novel math). Full per-item P2/P3 rows retained in checkpoint TSVs. Scope excluded IDs are in a separate review queue. Existing triage-overlay and followup files remain actual theorem/experiment dispositions, distinct from metadata-only labels; cross-reference exact work key.

Next: broad P1 statement screens in batches, verify definitions and hypotheses, record direct practical transfer / promising transfer / defer / no practical match / explicit erroneous or open statement. Also repeatedly sample P2/P3 and scope flags for false-negative coverage and long-term ingestion. A complete metadata set is a map, **not** mathematical understanding or independently built Lean proofs. No engine changes; no user PC. This is the reproducible coverage foundation for continued research.
