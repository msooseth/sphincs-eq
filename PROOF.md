# Why the two verifiers agree

**Claim.** For every calldata and call value, the runtime code of `LeanSphincs.sol` (solc 0.8.33) and of
`LeanSphincs.eas` (geas), both at the commits [below](#versions), either both revert, or both return, with the same bytes. Gas is not compared, and keccak is
assumed collision-free on 256-bit outputs.

Each step below was checked with `hevm equivalence`, except where marked **by hand**. The runs, their logs and their
times are in the README's [Results](README.md#results).

## The split
Both verifiers have the same shape:
1. **Input handling**: the selector, `callvalue`, the ABI decoding of `verify(P, root, m0, m1, sig)`, the length check
   of `sig`. For a signature at any offset but the canonical one, geas calls itself with calldata rebuilt in canonical
   form. Solidity reads the signature wherever it is.
2. **Glue**: the message digest, the tree and leaf indices taken from it, the addresses, the WOTS+C encoding and its
   hash, the routing of digits and signature bytes to the stages, the FORS-roots and WOTS public-key hashes, and the
   final comparison with `root`.
3. **Stages**, the expensive parts that the glue calls:
   - `chain`: one WOTS hash chain, 108 calls;
   - `fors`: one FORS tree, 16 calls;
   - `path5`, `path18`: the Merkle path of one hypertree layer, 3 calls;
   - the WOTS+C digit-sum check, once per layer.

## Step 1: each stage, on both sides
For each stage, a test contract per side runs the stage's original source text on symbolic inputs: the Yul function
on the Solidity side, the macro on the geas side. hevm proves both return the same result and leave the same values in
the memory the glue reads afterwards (`P` and the address, `mem[0, 0x28)`). The memory the stage must not read holds
symbolic junk, different on each side, so the result is a function of the stage's declared inputs only.
- `chain(d, v)` against `%inline_chain_ladder`: for every digit and value. One lemma covers all 108 chains, as they
  run the same code.
- `fors(t, base, p)` against `%fors_tree_body`: for each of the 16 trees, any leaf index, and any `base` whose low 64
  bits are zero.
- `path5`, `path18` against `%path5`, `%path18`: for any leaf index below `2^5` or `2^18` and the same `base`.
- the digit-sum check: for any 36 digits.

In these lemmas the signature sits at its canonical place, offset `0xc4` of the calldata.

## Step 2: the Solidity stages at any signature position
geas's stages always see the signature at `0xc4`, as geas rebuilds non-canonical calldata before running its core.
Solidity's `fors`, `path5` and `path18` read it at the offset the caller gave. `gen4.py` builds, for each of the
three, a contract running the stage at a symbolic position `p`, against one that copies the same bytes to `0xc4` and
calls itself, as geas does. hevm proves the two equal for every `p` up to `2^64 - 1` with the stage's bytes inside the
calldata (**reloc_fors**, **reloc_path5**, **reloc_path18**: QED, under a second each; with the copy one byte off, hevm finds
the counterexample). Since this holds at Step 1's own positions too, a Solidity stage at any position equals the
geas stage on the same bytes.

The glue meets the relocation lemma's conditions at every call: the stubs of Step 3 check them. `chain` and the
digit-sum check take their inputs as values, not from calldata.

## Step 3: the glue and the input handling, with the stages stubbed
`gen2.py` replaces every stage call, on both sides, by the same stub. The stub hashes everything the stage reads,
returns that hash in the stage's result, and writes junk, different per side, to the memory the real stage uses as
scratch. Everything else is the programs' real code, input handling included. On fully symbolic calldata, hevm proves:
- **gluepre**: the two stubbed programs, each with the same check prepended that returns false when the padding of
  `P` or `m1` is nonzero, are equivalent.
- **padsol**, **padgeas**: each stubbed program is equivalent to itself with that check prepended. Both programs
  reject nonzero padding anyway.

Together: the stubbed programs are equivalent on every calldata.

The Solidity stubs also stop with `invalid` when a stage's precondition fails: a `base` with nonzero low 64 bits, a
leaf index out of range, or a signature position above `2^64 - 1` or with the stage's bytes not all inside the calldata.
The geas stubs never do. So the equivalence also shows that the glue meets the preconditions of Steps 1 and 2 at every
call.

**Is the position check vacuous?** No. We made it wrong on purpose, the FORS stub demanding 5646 bytes after its position
instead of 198, and compared with the unchanged geas side:
- On the concrete calldata in `cd-valid0.txt`, hevm finds a counterexample and confirms it by concrete replay: the
  Solidity stub hits `invalid` where geas returns 0. With the right check, the two agree on this calldata.
- On any calldata, 37 of the first 119 queries had a counterexample; we stopped the run there. With the right check,
  all 264 pairs of **gluepre** and all 586 of **padsol** are QED.

The **inputs** lemma (`gen3.py`) stubs everything after the input checks. It is subsumed by the glue on any calldata,
but it isolates the input handling and runs in 2 s.

## Step 4: putting the stages back (by hand)
Take the real programs, and run them side by side up to the first stage call.

- By Steps 1 and 2, if both sides call the stage on the same inputs, they get the same result and the same memory
  wherever the glue reads.
- The stubbed proof covers the glue with each stage's result being any value computed from exactly the stage's
  inputs. The junk, different per side, shows the glue never reads the stage's scratch memory.
- So replacing each stub by the real stage keeps the two sides equal, one stage call at a time.

The gap in this argument: hevm models keccak as an injective function, so the stubbed proof treats each stage's
result as **injective** in the stage's inputs. The real stages are not: their hashes pass through values cut to
18 bytes. So the argument also assumes the glue's agreement never depends on two different stage inputs giving
different results. A glue run with stubs whose results can be any function of the stage's inputs would remove this
assumption: for example, the high half of one hash of the inputs joined with the high half of another, so that the
dropped halves leave the solver free to pick any value.

## What is trusted
- **Compilers.** The lemmas run on bytecode compiled from edited sources: Solidity's stage functions recompiled in
  test contracts, the stubbed programs recompiled whole, and likewise geas macros reassembled. Neither the deployed
  Solidity bytecode nor the deployed geas bytecode is checked as a whole. solc and geas are trusted to compile the
  untouched parts the same way.
- **The generators.** `gen.py`, `gen2.py`, `gen3.py` and `gen4.py` cut the sources by text. They assert that each cut
  matched, but the stubs' read sets were written by hand, from the stage code.
- **hevm and bitwuzla.** The EVM semantics and the SMT encoding, including keccak as an injective function.
- **Gas and call depth.** For a non-canonical offset, geas calls itself with `gas()`. With too little gas, or at call
  depth 1024, that call fails and geas reverts, where the Solidity verifier would still answer.

## Versions
lean-sphincs PR 26 at [2dc93d8](https://github.com/ethereum/lean-sphincs/commit/2dc93d8), geas at
[b2e2b00](https://github.com/fjl/geas/commit/b2e2b00), solc 0.8.33.
