# What proving LeanSphincs.sol ≡ LeanSphincs.eas with hevm needed

## Setup
- geas is not in the nix shell: built it from source (`go build ./cmd/geas`, Go 1.27 from the system).
- solc: the repo pins 0.8.33 but the nix shell's forge silently compiles with its own 0.8.31; downloaded the
  official 0.8.33 binary (sha256 checked against binaries.soliditylang.org/list.json) and set `FOUNDRY_SOLC`.
- systemd-run memory scopes don't work from the Claude sandbox, so solver memory is capped with `--smt-memory`.

## Why not one `hevm equivalence` call
- WOTS+C chains: 108 chains x 16 digit values. Sol: nested `if lt(d, ..)`; geas: `pc + byte(d, REL_TABLE)` computed
  jump. Path count ~16^108 on both sides; hevm's branch merging doesn't apply (the branches write memory).
- ~800 keccaks per side make one query far too big anyway.
- So: per-stage harnesses (`gen.py` copies the original Yul functions / geas macros verbatim, appends a harness body)
  proven separately, then a stubbed glue proof.

## hevm flags needed
- `--max-mem-arg-split 0`: Sol's "branchless" Merkle ordering `mstore(byte(and(t,1), 0x283a..), h)` writes to a
  computed address; by default hevm forks on such small-range memory arguments to keep memory concrete. A FORS tree
  (10 such writes) became 1024 paths on the Sol side vs 1 on geas, and the pair checks ran out of heap.
- `--no-hash-cons`: hash-consing made the pre-solver work for one chain pair 62 s instead of ~16 s. But path18 needs
  it: geas's merged Merkle ordering `ITE(bit, sib, h)`, `ITE(bit, h, sib)` references h twice per level, so without
  sharing 18 levels are a 2^18 tree and exploration runs out of heap.
- `+RTS -N4`: the hevm exe otherwise uses every hardware thread.

## What worked out of the box
- geas's computed jump (`pc add jump`) forks into the 16 targets (`maxWidth` 100).
- geas's `jumpi @ordered` / `swap1` Merkle ordering merges into one path (Merge.hs).

## hevm improvements (branch, see git log)
- Equivalence pair pre-check (`src/EVM/Equivalence.hs`): before the full query (both path conditions + outputs
  differ), ask about the path conditions alone; pairs whose conditions clash are done without encoding the outputs.
  Pairs whose path conditions simplify to False are dropped up front. Chain harness (16 x 17 paths): 44 s instead of
  a 15-min timeout (same flags, old hevm: 808 s; check-pairs 18x faster).
- Exploration hang on shared terms (`src/EVM/HashCons.hs`, `src/EVM/Expr.hs`): the stubbed geas program never got past
  the WOTS+C digit-sum check. Its stub hashes read memory holding earlier hashes, written with `MSTORE8`, so path
  conditions are deep DAGs of `JoinBytes`. Three gaps made hevm compare equal copies of them as trees, exponential in
  depth: `JoinBytes` was not hash-consed, hash-consing rebuilt a shared non-canonical subterm once per path to it, and
  the path-condition fixpoints compared each round's output structurally. Fixed all three (needed together): geas
  side of the glue explores in 15 s (19 paths) instead of hanging. Found by sampling a profiling build into the
  eventlog (`+RTS -p -l-au --eventlog-flush-interval=1`), since the hung process never exits to write a `.prof`.
- Terms that were never hash-consed (`src/EVM/HashCons.hs`, `src/EVM/Expr.hs`): end states come straight out of
  execution, and several traversals only remembered canonical nodes, so they walked these DAGs as trees: the
  equivalence checker's renaming of fresh variables (glue build-pairs: stuck, now 9 s; path18: 22 s, now 0 s), storage
  decomposition and the visit-once folds (path18 ran out of heap). All now also memoize by StableName. Regression
  test: every traversal of a never-hash-consed DAG of nested keccaks, 2^64 nodes as a tree, finishes.
- Keccak pair assumptions (`src/EVM/Keccak.hs`): for every pair of keccaks, three times per pair, both inputs were
  rewritten in full just to read their lengths; nested keccaks made that quadratic. Now once per keccak, from the write
  chain only. path18's query preparation: never finished, now 8 s.
- path18's query needs ~3 GB in bitwuzla: run with one solver and a bigger cap (`--num-solvers 1 --smt-memory 12000`);
  QED in 258 s.
- SMT encoding (`src/EVM/SMT.hs`): the abstract-arithmetic lemmas were built from the props before CSE, so each lemma
  about a word read from copied memory wrote the whole 582-byte copy out byte by byte (13,550 times in 90 s on glue;
  10 GB heap exhausted after 41 of 132 pairs). They now use the CSE'd props and names; the keccak pair assumptions
  share named words too.
- Query assembly: two quadratic list folds (declared variables, buffer reads) over tens of thousands of keccak
  assumption props kept the solvers waiting for the query text; now linear.
- Abstract arithmetic: terms were sorted by a node count that walked each term as a tree (80% of the time); now by
  height, computed once per shared node.
- Keccak distance (`src/EVM/Keccak.hs`): every two keccak results were assumed at least 256 apart, two 256-bit
  subtractions per pair, ~6,700 pairs on a glue query. Only storage slots need it; now the default, with
  `--keccak-distance-all` for every pair.
- Read assumptions (`src/EVM/SMT.hs`): "calldata past its end reads as zero" was a 256-bit comparison per byte read at a
  symbolic offset (9,046 per glue query). Now one subtraction per read and a comparison with a constant per byte.
- Keccak injectivity and congruence (`src/EVM/Keccak.hs`, `src/EVM/SMT.hs`): stated for every pair of keccaks, each
  comparing the inputs word by word. Now each hash is an uninterpreted function of its input words, with inverse
  functions back to the length and the words: linear in the number of keccaks. A glue query: 22,543 assertions, now
  10,429.
- `--smt-debug` printed the props as trees in the query file's comments and ran out of memory on glue queries; such props
  are now left out.
- Canonical hash inputs (`src/EVM/Keccak.hs`, `src/EVM/Expr.hs`): the two sides write the same hash inputs
  differently, so hevm had two keccak terms for one hash and the solver proved their inputs equal, hash by hash.
  Before encoding, each keccak of a concrete length up to 1024 bytes now hashes a buffer rebuilt from its bytes,
  innermost first; words of masks, shifts and ors get one form per set of bits; bits a prop `0 == e` forces to zero
  count as zero (the padding check). A glue query: 81 keccaks, unknown after 300 s; now 21, unsat in 6 s.
- Constant propagation (`src/EVM/Expr.hs`): a term pinned by a prop kept its old subterms, so a known calldata offset
  was never substituted into it.
- Reading a byte through a copy with a symbolic source offset (`src/EVM/Expr.hs`): now reads the source.
- glue: QED on canonical calldata, with the padding check prepended to both sides and two small lemmas that it
  changes nothing (README Phase 2).
- Overwritten bytes (`src/EVM/Expr.hs`): a word written at a constant offset now zeroes the bytes it hides in the
  constant buffer below, so solc's free-memory pointer, overwritten by the stub, no longer kept two hash inputs apart.
- Glue on any calldata (`src/EVM/Expr.hs`, `src/EVM/Keccak.hs`, `src/EVM/Equivalence.hs`): comparisons with a
  constant decided by the path conditions' bounds (hevm's overflow clamp of copy offsets, 23,000 copies in one query);
  bounds through `x - c`; a byte of a word read at a symbolic offset is that byte's read; a byte of an `or` whose
  other side is masked to zero there; the check that two paths can both be taken capped at the branch timeout.
