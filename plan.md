# LeanSphincs.sol ≡ LeanSphincs.eas (hevm)

Source: ethereum/lean-sphincs PR 26, `tmp/lean-sphincs` @ 2dc93d8 (branch `pr26`). Assembler: `tmp/geas` @ b2e2b00.
Workdir: `tmp/sphincs-eq/`. Markers: [todo] [wip] [done] [blocked].

Whole-program equivalence is out: 108 WOTS chains × 16 digit paths (Sol nested ifs, geas PC-relative jump),
~800 uninterpreted keccaks per side. So: per-stage lemmas + stubbed glue + stubbed ABI shell.

## Memory discipline (box has ~10 GB to spare, no swap; earlyoom kills the user's apps)
- every hevm run: `timeout -k 30 -s INT N hevm ... +RTS -M4g -RTS`, `--num-solvers 2`; at most 2 runs at once
- solvers are outside `-M`: systemd-run scope fails in the sandbox, so `--smt-memory 2000 --num-solvers 2` and
  `+RTS -M4g` (~8 GB total per run); check `free -m` before each batch
- never build and run hevm at the same time

## Phase 0: tooling and smoke
- [done] build geas (`./geas`); reassembled LeanSphincsDeploy.eas is byte-identical to committed LeanSphincs.bin
- [done] forge build with official solc 0.8.33 (`./solc-0.8.33`, sha256 checked; nix shell's forge silently uses 0.8.31
  unless `FOUNDRY_SOLC` is set): `sol-runtime.txt`, 11582 B
- [done] `geas-runtime.txt`, 14037 B
- [done] `hevm exec` on both with the key0_0 test vector (`cd-valid0.txt`): both return 1
- [dropped] whole-program partly-symbolic smoke: any symbolic sig byte reaches a branch through a hash; the stage
  harnesses exercise the same hevm features (PC-relative jump fork, jumpi merge)

## Phase 1: stage lemmas (harness per stage per side; inputs from calldata; return outputs + interface memory;
non-interface memory = independent junk G1 (Sol) / G2 (geas) from calldata)
- [done] `gen.py` builds harness/NAME.{sol,eas} from the originals verbatim (Sol: the Yul functions; geas: everything
  before MAIN ENTRY; geas macros are file-local, so no #include); `build.sh` compiles with the verifier's solc settings
- [moved to Phase 2] digest, index extraction, WOTS+C encoding + digit-sum check, digit plumbing to each chain,
  FORS-roots / WOTS-pk hashes, final compare: kept as real code in the glue proof, only the expensive stages are stubbed
- [done] fors0..15 all QED (~3 min each: ~70 s pre-solver, ~105 s solver). fors0..15: `fors(t, base, p)` vs `%fors_tree_body(c, off)`; precondition base low 64 bits 0 (geas builds
  b_z with add, Sol with or). Concrete: agrees for c = 0, 7, 15
- [done] chain: `chain(d, v)` vs jump into `%inline_chain_ladder` (one lemma covers all 108 chains: same macro,
  chain index only lives in memory). chain0..15 (digit fixed, together all digits) QED, 16-28 s each
- [wip] path5a, path5b QED (24 s each); path18 heap-exhausted in geas exploration without hash-consing
  (merged ITE(bit, sib, h)/ITE(bit, h, sib) duplicate h: 2^18 tree) -> rerun with hash-consing.
  `pathN(h0, e, p, base)` vs `%pathN(at)`: `pathN(h0, e, p, base)` vs `%pathN(at)`; preconditions e < 2^height, base low 64
  bits 0. Concrete: agree

## Phase 2: glue (`gen2.py` -> stub/LeanSphincs.{sol,eas}, compiled to stub/{sol,geas}.txt) (both programs with chain ladder, FORS tree bodies, path bodies replaced by the same stub: keccak of
everything the stage reads (P, ADRS, stack inputs), plus side-specific junk written to the stage's scratch)
- [todo] stubbed Sol (Yul function bodies) and stubbed geas (redefined macros)
- [todo] hevm equivalence of the stubbed programs (canonical calldata, len 5646)

## Phase 3: ABI shell (whole verifier stubbed as keccak(P, root, m0, m1, sig[0..5646]))
- [todo] selector, short calldata, callvalue, offsets (canonical / non-canonical / overflowing), len != 5646, truncated sig
- [todo] lemma: geas non-canonical path re-encodes exactly the canonical calldata for its self-STATICCALL

## Phase 4: write-up
- [todo] composition argument; caveats: modulo gas, modulo full 256-bit keccak collisions

## Risks / possible hevm work
- Sol writes at computed address `byte(and(t,1), 0x283a..)` + `calldatacopy(sub(0x62,b),..)`: may not simplify
  to geas's form -> rewrite to ITE, or split on the bit in the harness
- keccak input equality from different store sequences (mstore8 vs mstore, overlapping writes)

## Caveats found so far
- Sol side is checked at Yul-source level: harnesses recompile the Yul functions with the same solc and settings, but
  the deployed Sol bytecode inlines them differently. Trust base includes solc for the Sol side.
- geas non-canonical offsets do a self-STATICCALL with `gas()`: needs more gas than Sol; equivalence is modulo gas.

## Log
- hevm `equiv-perf` branch: check-pairs first asks whether the two paths' conditions can hold together; full chain
  harness (272 pairs, 256 with clashing digits): check-pairs 44 s, was a timeout at 15 min.
- fixed-digit chain harnesses chain0..15 partition the digit range: together they are the chain lemma, one path each.
- Sol FORS tree = 1024 paths: hevm forks on `mstore(byte(and(t,1), ..))` (`--max-mem-arg-split`, default 8);
  with `--max-mem-arg-split 0 --no-hash-cons` fors0 is QED in 3 min (58 s pre-solver, 112 s solver).
- hash-consing costs ~47 s of the 62 s pre-solver time of a chain pair.
- 2026-12-14: chain equivalence: 272 path pairs (16 Sol x 17 geas), ~3 s/pair, mostly hevm-side (0 solving, 24 busy
  tasks) although most pairs have disjoint digit conditions -> worth profiling.
