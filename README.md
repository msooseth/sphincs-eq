# LeanSphincs.sol ≡ LeanSphincs.eas (hevm)

Source: [ethereum/lean-sphincs PR 26](https://github.com/ethereum/lean-sphincs/pull/26),
[`tmp/lean-sphincs`](../lean-sphincs) @ [2dc93d8](https://github.com/ethereum/lean-sphincs/commit/2dc93d8) (branch `pr26`).
Assembler: [`tmp/geas`](../geas) @ [b2e2b00](https://github.com/fjl/geas/commit/b2e2b00).
Workdir: [`tmp/sphincs-eq/`](.). Markers: 🔴 todo, 🟡 wip, 🟢 done, ⚪ dropped/moved, ⛔ blocked.

Whole-program equivalence is out: 108 WOTS chains × 16 digit paths (Sol nested ifs, geas PC-relative jump),
~800 uninterpreted keccaks per side. So: per-stage lemmas + stubbed glue + stubbed ABI shell.

## Phase 0: tooling
- 🟢 build geas (`./geas`); reassembled LeanSphincsDeploy.eas is byte-identical to committed LeanSphincs.bin
- 🟢 forge build with official solc 0.8.33 (`./solc-0.8.33`, sha256 checked; nix shell's forge silently uses 0.8.31
  unless `FOUNDRY_SOLC` is set): `sol-runtime.txt`, 11582 B
- 🟢 `geas-runtime.txt`, 14037 B
- 🟢 `hevm exec` on both with the key0_0 test vector (`cd-valid0.txt`): both return 1

## Phase 1: stage lemmas
One harness per stage per side: inputs from calldata, returns outputs + interface memory; other memory gets
independent junk per side.
- 🟢 `gen.py` builds harness/NAME.{sol,eas} from the originals verbatim (Sol: the Yul functions; geas: everything
  before MAIN ENTRY; geas macros are file-local, so no #include); `build.sh` compiles with the verifier's solc settings
- 🟢 chain: `chain(d, v)` vs jump into `%inline_chain_ladder`. One lemma covers all 108 chains (same macro, the chain
  index only lives in memory); split by digit into chain0..15, which together cover all digits
- 🟢 fors0..15: `fors(t, base, p)` vs `%fors_tree_body(c, off)`; precondition `base` low 64 bits 0 (geas builds `b_z`
  with `add`, Sol with `or`)
- 🟢 path5a, path5b: `path5(h0, e, p, base)` vs `%path5(at)` for layers 0 and 1; preconditions `e < 2^5`, `base` low 64
  bits 0
- 🟡 path18: same, `e < 2^18`. Needs hash-consing: merged `ITE(bit, sib, h)` / `ITE(bit, h, sib)` duplicate `h`, a 2^18
  tree without sharing; rerun running

## Phase 2: glue
Both programs with the chain ladder, FORS tree bodies and path bodies replaced by the same stub: keccak of everything
the stage reads (P, ADRS, stack inputs), plus side-specific junk written to the stage's scratch. Everything else stays
real code: digest, index extraction, WOTS+C encoding and digit-sum check, digits to each chain, FORS-roots and WOTS-pk
hashes, final compare.
- 🟢 `gen2.py` -> stub/LeanSphincs.{sol,eas} (Sol: Yul function bodies, geas: redefined macros), compiled to
  stub/{sol,geas}.txt
- 🟡 hevm equivalence of the stubbed programs, fully symbolic calldata (so the ABI paths of Phase 3 are in it too,
  with the stubs). Needs hash-consing: each stub hash reads memory holding earlier stub
  hashes, so without sharing the terms grow exponentially (heap exhausted exploring Sol); rerun running

## Phase 3: ABI shell
Whole verifier stubbed as `keccak(P, root, m0, m1, sig[0..5646])`.
- 🔴 selector, short calldata, callvalue, offsets (canonical / non-canonical / overflowing), len != 5646, truncated sig
- 🔴 lemma: geas non-canonical path re-encodes exactly the canonical calldata for its self-STATICCALL

## Phase 4: write-up
- 🔴 composition argument; caveats: modulo gas, modulo full 256-bit keccak collisions

## Results
Logs of every run: [`logs/`](logs/) (`RUN.log` console, `RUN.jsonl` progress).

| Lemma | Paths Sol / geas | Pairs | Total | Check-pairs | Slowest query | Result |
|---|---|---|---|---|---|---|
| chain0 | 1 / 1 | 1 | 31 s | 28.0 s | 8.5 s | 🟢 QED |
| chain1 | 2 / 1 | 2 | 28 s | 23.9 s | 9.7 s | 🟢 QED |
| chain2 | 3 / 1 | 3 | 29 s | 25.4 s | 13.8 s | 🟢 QED |
| chain3 | 4 / 1 | 4 | 27 s | 22.6 s | 10.1 s | 🟢 QED |
| chain4 | 5 / 1 | 5 | 26 s | 22.6 s | 9.9 s | 🟢 QED |
| chain5 | 6 / 1 | 6 | 26 s | 22.7 s | 8.5 s | 🟢 QED |
| chain6 | 7 / 1 | 7 | 24 s | 21.0 s | 6.2 s | 🟢 QED |
| chain7 | 8 / 1 | 8 | 25 s | 21.7 s | 6.1 s | 🟢 QED |
| chain8 | 9 / 1 | 9 | 23 s | 20.6 s | 4.6 s | 🟢 QED |
| chain9 | 10 / 1 | 10 | 23 s | 20.0 s | 3.5 s | 🟢 QED |
| chain10 | 11 / 1 | 11 | 21 s | 18.6 s | 2.9 s | 🟢 QED |
| chain11 | 12 / 1 | 12 | 22 s | 19.1 s | 2.5 s | 🟢 QED |
| chain12 | 13 / 1 | 13 | 20 s | 17.6 s | 2.1 s | 🟢 QED |
| chain13 | 14 / 1 | 14 | 21 s | 17.6 s | 2.0 s | 🟢 QED |
| chain14 | 15 / 1 | 15 | 21 s | 17.7 s | 2.2 s | 🟢 QED |
| chain15 | 16 / 1 | 16 | 19 s | 15.5 s | 1.9 s | 🟢 QED |
| chain | 16 / 17 | 272 | 107 s | 44.2 s | 9.5 s | 🟢 QED |
| fors0 | 1 / 1 | 1 | 184 s | 170.1 s | 112.3 s | 🟢 QED |
| fors1 | 1 / 1 | 1 | 191 s | 171.4 s | 97.9 s | 🟢 QED |
| fors2 | 1 / 1 | 1 | 194 s | 177.4 s | 107.4 s | 🟢 QED |
| fors3 | 1 / 1 | 1 | 199 s | 180.6 s | 107.3 s | 🟢 QED |
| fors4 | 1 / 1 | 1 | 197 s | 180.0 s | 106.8 s | 🟢 QED |
| fors5 | 1 / 1 | 1 | 198 s | 180.2 s | 108.2 s | 🟢 QED |
| fors6 | 1 / 1 | 1 | 201 s | 182.9 s | 108.7 s | 🟢 QED |
| fors7 | 1 / 1 | 1 | 200 s | 181.8 s | 108.2 s | 🟢 QED |
| fors8 | 1 / 1 | 1 | 197 s | 179.6 s | 106.3 s | 🟢 QED |
| fors9 | 1 / 1 | 1 | 199 s | 181.0 s | 109.0 s | 🟢 QED |
| fors10 | 1 / 1 | 1 | 199 s | 181.4 s | 107.0 s | 🟢 QED |
| fors11 | 1 / 1 | 1 | 202 s | 183.2 s | 111.4 s | 🟢 QED |
| fors12 | 1 / 1 | 1 | 204 s | 185.7 s | 109.0 s | 🟢 QED |
| fors13 | 1 / 1 | 1 | 201 s | 181.4 s | 107.4 s | 🟢 QED |
| fors14 | 1 / 1 | 1 | 199 s | 182.2 s | 109.1 s | 🟢 QED |
| fors15 | 1 / 1 | 1 | 187 s | 168.6 s | 95.7 s | 🟢 QED |
| path5a | 1 / 1 | 1 | 24 s | 23.8 s | 23.7 s | 🟢 QED |
| path5b | 1 / 1 | 1 | 24 s | 23.9 s | 23.8 s | 🟢 QED |
| path18 (no hash-cons) | 1 / ? | ? | 248 s | ? s | ? s | 🔴 heap exhausted |
| glue (no hash-cons) | ? / ? | ? | 194 s | ? s | ? s | 🔴 heap exhausted |

- FORS tree: ~70 s hevm-side before the query, ~105 s solver.
- `chain` with all 272 pairs: check-pairs 44 s on `equiv-perf` vs 808 s on main (both `--no-hash-cons`); 378 s with
  hash-consing on.
- Hash-consing costs ~47 s of the 62 s hevm-side time of a chain pair.

## Risks
- Glue proof: ~135 keccaks per side; hevm adds injectivity/congruence/distance axioms for every pair of keccaks
  (`keccakAssumptions`), ~36k pairs. If the stub inputs don't simplify to identical terms on both sides, the query may
  be too big -> improve hevm's keccak pair axioms, or split the glue at the layer boundaries.
- path18 and the glue proof need hash-consing on, which made pair checking ~8x slower on the chain harness, and path18
  sits in build-pairs for minutes -> hash-consing's cost in build-pairs/check-pairs is the next hevm fix.

## Caveats
- Sol side is checked at Yul-source level: harnesses recompile the Yul functions with the same solc and settings, but
  the deployed Sol bytecode inlines them differently. Trust base includes solc for the Sol side.
- geas non-canonical offsets do a self-STATICCALL with `gas()`: needs more gas than Sol; equivalence is modulo gas.

## Log
- Played out differently than feared: Sol's computed-address writes (`byte(and(t,1), 0x283a..)`,
  `calldatacopy(sub(0x62,b),..)`) and keccak inputs built by different store sequences (`mstore8` vs `mstore`,
  overlapping writes) needed no hevm change. hevm didn't fail to simplify them: it forked 1024 ways per FORS tree
  (`--max-mem-arg-split`, default 8). With it 0 the writes stay symbolic-index and the solver proves them equal to
  geas's merged `ITE` form. Optional speedup: an hevm rewrite of such writes to an `ITE` of buffers.
- fixed-digit chain harnesses chain0..15 partition the digit range: together they are the chain lemma, one path each.
- `chain` with all digits at once timed out on main: 272 pairs (16 Sol x 17 geas), most with clashing digit conditions,
  each paying the full query -> path-condition pre-check on `equiv-perf`.
