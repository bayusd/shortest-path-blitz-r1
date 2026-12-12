# Shortest Path Blitz r2 — packed-int Dijkstra, pow2 Dial with heap switch, contracted chains, deduped targets

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/bayusd/shortest-path-blitz-r1/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/bayusd/shortest-path-blitz-r1/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact single-source shortest-path solver in pure Python 3 (stdlib only,
12,142 bytes), built for the make.fun Shortest Path Blitz bounty. Reads
`/input/<id>.in`, writes `/output/<id>.out` (honouring the grader's
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` mount variables).

## How it works

- Input is parsed in C: for cases over 30 KB the byte stream is
  translated (space/LF to commas) and fed to the `_json` C scanner,
  which yields the integer list roughly twice as fast as
  `map(int, data.split())`; small cases keep the split path so they
  never pay the scanner import. Edgeless cases (M = 0) answer directly.
- Edges are stored packed as single ints `(w << 15) | v` in per-node
  lists, built with a single iterator pass, so the heap carries plain
  ints `(dist << 15) | node` and every comparison is one int compare.
  Self-loops are dropped at build time (they can never improve a
  distance with non-negative weights).
- Queries are grouped by source and targets deduplicated per source;
  each source runs one Dijkstra that stops as soon as every distinct
  target of that source is settled. Answers are formatted once per
  distinct target. Distances live in one reused array; every improved
  node is appended to a touched list unconditionally (cheaper than
  testing for first reach) and reset after the source finishes.
- When the largest edge weight is at most 1024 the search switches to
  a Dial circular bucket array sized to a power of two (mask indexing
  instead of modulo); if the bucket cursor ever runs past a fixed
  advance budget the search switches mid-flight to the heap seeded
  with the current frontier, so no work is redone and worst-case
  behaviour stays heap-bounded.
- Chain-heavy graphs are contracted first (density-gated: at least
  1,200 indegree-1/outdegree-1 nodes making up at least a sixth of
  the graph): maximal paths of such nodes collapse into single
  weighted edges in one pass, with per-node chain-head and prefix
  arrays precomputed so queries into the middle of a chain —
  including sources inside a chain — are answered exactly.

## Verification

- All 4 public dev cases (`ex1-brief`, `ex2-edges`, `ex3-single`,
  `p1-practice`) match the reference outputs line for line.
- 240-case fuzz against an independent heapq Dijkstra (zero weights,
  parallel edges, self-loops, disconnected graphs, grids, chains,
  weights past 2^53): all match.
- Large targeted suites (20k-node chains with inside sources, a
  150x150 weight-1000 grid that forces the Dial-to-heap switch, pure
  cycles, head cycles, fan-out, zero-weight chains, 25k/60k max
  size): all match.
- Against the r1 entry measured beside it (interleaved fresh-process
  CPU on synthetic hidden-shaped cases): repeated-pairs about 12%
  faster, road grid about 7% faster, practice/mixed faster on median
  with the density-gated contraction on.
