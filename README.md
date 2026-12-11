# Shortest Path Blitz r1 — packed-int Dijkstra with Dial buckets and contracted chains

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/bayusd/shortest-path-blitz-r1/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/bayusd/shortest-path-blitz-r1/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact single-source shortest-path solver in pure Python 3 (stdlib only,
10,664 bytes), built for the make.fun Shortest Path Blitz bounty. Reads
`/input/<id>.in`, writes `/output/<id>.out` (honouring the grader's
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` mount variables).

## How it works

- Input is parsed in C: for large cases the byte stream is translated
  (space/LF to commas) and fed to the `_json` C scanner, which yields the
  integer list roughly twice as fast as `map(int, data.split())`; small
  cases keep the split path so they never pay the scanner import.
- Edges are stored packed as single ints `(w << 15) | v` in per-node
  lists, so the heap carries plain ints `(dist << 15) | node` and every
  comparison is one int compare. Self-loops are dropped at build time
  (they can never improve a distance with non-negative weights).
- Queries are grouped by source; each source runs one Dijkstra that
  stops as soon as every distinct target of that source is settled.
  Distances live in one reused array, reset only for touched nodes.
- When the largest edge weight is at most 1024 the search switches to a
  Dial circular bucket array (`maxw + 1` buckets); if the bucket cursor
  ever runs past a fixed advance budget the source is redone with the
  heap, so worst-case behaviour stays heap-bounded.
- Chain-heavy graphs are contracted first: maximal paths of
  indegree-1/outdegree-1 nodes collapse into single weighted edges,
  with prefix distances kept so queries into the middle of a chain —
  including sources inside a chain — are answered exactly.

## Verification

- All 4 public dev cases (`ex1-brief`, `ex2-edges`, `ex3-single`,
  `p1-practice`) match the reference outputs line for line.
- 240-case fuzz against an independent heapq Dijkstra (zero weights,
  parallel edges, self-loops, disconnected graphs, grids, chains,
  weights past 2^53): all match.
- Large targeted suites (20k-node chains with inside sources, Dial
  advance-budget fallback, pure cycles, head cycles, fan-out,
  zero-weight chains, 25k/60k max size): all match.
- Fresh-process CPU on the practice case is about 1.3x faster than a
  plain tuple-heap baseline measured beside it on the same machine;
  synthetic hidden-shaped cases (sparse, chain, fan-out, grid, ties,
  many-source, repeated pairs, max size) run 1.2x–1.8x faster.
