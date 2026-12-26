# Optional finite-state text search (brief 96)

Godot uses a backtracking regular-expression engine, and can exhaust its matching budget before finding a real match. The existing Mathdot bug fix reports that error but does not recover the match. On official Godot 4.8 stable 6b1d9928d, `official.gd` reproduced both false negatives: `(a+)+c|z` with 40 letters then z (170,088 µs), and `^(\w+,?)+;|!` with 25 letters then ! (217,366 µs). Exit 1 indicates the missed match. Exact time varies.

This review adds a separate class rather than changing any existing RegEx behavior or promising full PCRE compatibility. It compiles the pattern into a state graph. Each character advances all reachable states; each state is visited at most once per position (including zero-width assertions and epsilon cycles). Even if there are exponentially many paths through the graph, there are only as many reachable states as the graph contains. With P compiled states plus character-class ranges, a subject of length N costs O(P·N) time and O(P) additional memory. There is no arbitrary matching-work limit that could turn a positive into a false negative. This is not constant-time: very large patterns and inputs are still expensive, so impose reasonable input limits and handle errors explicitly.

## Usage

```gdscript
var rx = MathdotRegex.new()
if rx.compile("(a+)+c|z") != OK:
    push_error(rx.get_error_message())
    return
if rx.search("aaaaaz") == MathdotRegex.MATCH_FOUND:
    print("A match exists")
```

`search(subject, true)` tests the whole subject. The result is an enum, not a Boolean: MATCH_INVALID = -1 means no valid pattern, MATCH_NONE = 0 means a valid pattern did not match, MATCH_FOUND = 1 means a match exists. Always compare explicitly. A failed compile clears the old automaton.

Supports literal Unicode code points, ordinary and noncapturing groups (not captures), alternation, *, +, ?, ASCII \d, \w, \s and their negations, bracket classes and ordered ranges, dot except LF, ^, $, \A, \Z, \z, \b, \B (ASCII words), escaped punctuation and selected control/hex escapes (\n, \r, \t, \a, \f, \b inside a class, \xNN or \x{NNNN}). \$ and \Z can match before the final LF. No inline flags, backreferences, captures, lookaround, counted repeats, lazy/possessive repeats, POSIX classes, Unicode property escapes, or APIs for match spans, substitutions, and capture position. Unsupported syntax is rejected, not silently reinterpreted. The limit is 2048 pattern characters and 128 nested groups.

The underlying method is from Thompson's 1968 paper ([DOI](https://doi.org/10.1145/363347.363387), [original paper](https://www.jmeiners.com/efficient-programming-with-components/papers/regular-expressions.pdf)); see also Russ Cox's [2007 explanation](https://swtch.com/~rsc/regexp/regexp1.html). This graph parser/evaluator is an independent implementation.

## Tests

From the repository root:

```sh
godot --headless --path mathdot/checks/regex-linear --script official.gd
godot --headless --path mathdot/checks/regex-linear --script check.gd
godot --headless --test --test-case='*Mathdot*Regex*'
```

The native regression tests compare existence and full match on 30,000 random pattern/subject pairs against standard RegEx, exercise syntax/error paths and positive and negative nested-loop patterns up to one million characters. The script test exercises the API that game code calls and returns exit 2 if the class is absent (verified official Godot 4.8).

## Remaining briefing assessment (94–112)

The base handover indexes all numbered briefs 1–112. These are the actual APIs checked in the base tree, not recommendations to duplicate them:

| Brief | Base status and next decision |
| --- | --- |
| 94 | `MathdotStateDiff` streams and decodes cell differences; covered. |
| 95 | `MathdotRandom.share_items` handles fair item division; covered. |
| 96 | base RegEx error reporting only; this review supplies an opt-in existence engine. |
| 97 | `MathdotWater` has water-grid advance, depth, velocity and volume; covered. |
| 98 | `MathdotMotion.curve` implements exact constant turning/acceleration dynamics; handover's prior MathdotSpin mapping was incorrect. |
| 99 | Learned state-machine testing is a developer test workflow, not a missing engine primitive. |
| 100 | `MathdotStatistics.unload_wait`; covered. |
| 101 | `MathdotMotion.stay_safe`; covered. |
| 102 | `MathdotGraphs.find_dodge_spots`; covered. |
| 103 | `MathdotGraphs.test_frame`; covered. |
| 104 | `MathdotRandom.grow_frost`; covered. |
| 105 | `MathdotRandom.mix_slides`; covered. |
| 106 | `MathdotStatistics.rank_votes`; covered. |
| 107 | A particular faction game's ecological rules rather than a general engine defect. |
| 108 | Core String.match implementation already changed (fix 46); covered. |
| 109 | Core similarity fix 47 plus `MathdotText` typo counts and closest-name search; covered. |
| 110 | Crowd neighbor-list optimization is still deferred; research measured only search, not end-to-end crowd simulation and memory cost. Revisit only with real workload. |
| 111 | `MathdotRandom.rare_events`; covered. |
| 112 | Timing wheel remains deferred; changing timer scheduling and pause/time-scale semantics for few actual workloads is not yet justified. |

Earlier explicitly deferred topics: 35 requires a different physics model; 48/49/88/89 are developer/numerical-method work rather than missing engine APIs; 52's original claim was wrong. Review branches for 93, 113 and 119 are distinct; this branch does not merge them.
