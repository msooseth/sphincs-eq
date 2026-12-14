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
- (in progress) pre-solver time of a single pair query (hash-consing, pairwise keccak axioms)
