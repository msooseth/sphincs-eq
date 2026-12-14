# Working in this directory

## Memory discipline (box has ~10 GB to spare, no swap; earlyoom kills the user's apps)
- every hevm run: `timeout -k 30 -s INT N hevm ... +RTS -M4g -RTS`, `--num-solvers 2`; at most 2 runs at once
- solvers are outside `-M`: systemd-run scope fails in the sandbox, so `--smt-memory 2000 --num-solvers 2` and
  `+RTS -M4g` (~8 GB total per run); check `free -m` before each batch
- `+RTS -N4`: the hevm exe otherwise uses every hardware thread
- never build and run hevm at the same time
- `./ab.sh` (one run) and `./batch.sh` (two at a time) already apply these limits
- bitwuzla's memory cap can always be raised if a query needs it (`bad_alloc` in the log): fewer solvers with more
  memory each, e.g. `SOLVERS=1 SMTMEM=12000 ./ab.sh ...`, and run nothing else alongside; check the "available"
  column of `free -m` first

## Results
- runs: `hevm equivalence` with bitwuzla, `--max-mem-arg-split 0 --no-hash-cons` (path18: hash-consing on, its
  merged `ITE`s need sharing), `--num-solvers 2 --smt-memory 2000`, `+RTS -N4 -M4g`; hevm main for chain0..15, fors,
  path5, `equiv-perf` from `chain` (all 272 pairs) on. path18: `equiv-perf` ad56b755, `SOLVERS=1 SMTMEM=12000`
  (bitwuzla used ~3 GB)
- a run that goes in the README Results table: add it to `results-runs.txt`, regenerate the table with
  `python3 -I results.py $(cat results-runs.txt)`, and `git add -f` its `logs/RUN.log` and `logs/RUN.jsonl`

## hevm internals that matter here
- Hash-consing (on by default; off with `--no-hash-cons`) is needed for path18 and the glue proof. path18: geas's merged
  `ITE(bit, sib, h)` / `ITE(bit, h, sib)` use `h` twice per level, so without sharing the term doubles 18 times. Glue:
  each stub hashes memory holding earlier stub hashes, so without sharing the terms grow exponentially. Both ran out of
  heap without it.
- Hash-consing is slow in build-pairs/check-pairs: ~47 s of the 62 s hevm spends preparing one chain pair; pair checking
  ~8x slower on the chain harness; path18 spent minutes preparing its single pair. perf: `threadPaused` 42%,
  `StableName` table upkeep ~22% (`lookupHashTable`, `isAlive`, `gcStableNameTable`). Not fixed by `-A256m` (77 s) or
  `-C1` (67 s) or `-kc16m` (68 s) on chain0 (baseline ~70 s).
- Glue, geas side hung after the digit-sum `JUMPI` (pc 3323) in `concKeccakSimpProps`' fixpoint `==`: fixed on
  `equiv-perf` (da11a0e2). Fixes are only effective together (keyed `JoinBytes` alone: still hangs).
- Profiling a hang: a hung hevm ignores SIGINT and never writes `.prof`, and gdb can't attach (`ptrace_scope` 1).
  Build with `cabal build -j4 --enable-profiling --builddir dist-prof "--ghc-options=-fprof-auto-top -rtsopts"
  exe:hevm` (binary under `dist-prof/.../ghc-9.12.3/...`), run with `+RTS -N1 -p -l-au -ol./X.eventlog
  --eventlog-flush-interval=1`, then `ghc-events show X.eventlog > X.txt; python3 -I ccs.py X.txt 3`.
  `./geas-only.sh CODEFILE TAG` (`HEVM=` to pick the binary) explores one program alone.

## Next (2026-12-14)
- glue: both sides explore (13 / 19 paths), then build-pairs makes no progress (0/247 after 5 min, one core).
  A profile of it was recorded in `prof/glue5.eventlog` (`ghc-events show` it, then `ccs.py`); read that first.
- path18: build-pairs 22 s, pre-check query done, then heap exhausted (4 GB) building the full query.
- hevm suite + eq-fuzz not yet run on `equiv-perf` da11a0e2; no regression test for it yet.
