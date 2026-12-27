# Deadline-conditioned wandering (#133)

An optional native reference-counted class, not a navigation replacement. Given
the base transition matrix P and final allowed goals, h(t,i) is the probability
of success from state i at time t. Bayes' rule gives P*(i,j)=P(i,j) h(t+1,j)/h(t,i).
Using log-sum-exp rather than a single row-wide scale prevents false impossible
states when probabilities differ by hundreds of orders of magnitude.

The user controls graph legality, RNG, timing, and actual movement. The output
is a state ID, not a movement command. Rows may sum below one to model
survival or danger penalties; the resulting conditioned walk is sampled among
surviving walks that arrive on time. Identical input variates reproduce the
same path for a fixed build and table. There is no claim of bit-identical
transcendental functions across platforms.

Validation commands from engine root:
```
g++ -O2 -std=c++17 mathdot/checks/deadline-walk/oracle.cpp -o /tmp/deadline_oracle
/tmp/deadline_oracle
godot --headless --path mathdot/checks --script deadline-walk/probe.gd
```

The first oracle enumerates every finite path independently of the recurrence:
1,000 random directed graphs (including zero-edge rows, repeated destinations,
multiple goals, sub-probability rows and zero-step horizons), 32,838 checks,
maximum absolute probability error 7.77e-16. A 400-step chain of 1e-200
probability transitions is represented by log probability -184206.807 rather
than underflowing to zero.

The second fixture exercises the actual ClassDB script entry, legal movement
and 2,000 seeded arrivals on a wall-constrained map, plus identical seed replay.

The same compiled C++ sampler used by the binding was separately exercised on
that 20-by-20 blocked grid: 2,000 completed walks plus exact replay, 300,150
legal transitions, 2.608 ms setup and 0.102 microseconds per sampling step
on the cloud CPU in the optimized standalone test. This is not a measurement
of GDScript binding overhead or full engine runtime. The script fixture was
parse-checked under official 4.8; it correctly reports the class absent there.
