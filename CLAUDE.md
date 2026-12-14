# Working in this directory

## Memory discipline (box has ~10 GB to spare, no swap; earlyoom kills the user's apps)
- every hevm run: `timeout -k 30 -s INT N hevm ... +RTS -M4g -RTS`, `--num-solvers 2`; at most 2 runs at once
- solvers are outside `-M`: systemd-run scope fails in the sandbox, so `--smt-memory 2000 --num-solvers 2` and
  `+RTS -M4g` (~8 GB total per run); check `free -m` before each batch
- `+RTS -N4`: the hevm exe otherwise uses every hardware thread
- never build and run hevm at the same time
- `./ab.sh` (one run) and `./batch.sh` (two at a time) already apply these limits

## Results
- runs: `hevm equivalence` with bitwuzla, `--max-mem-arg-split 0 --no-hash-cons` (path18: hash-consing on, its
  merged `ITE`s need sharing), `--num-solvers 2 --smt-memory 2000`, `+RTS -N4 -M4g`; hevm main for chain0..15, fors,
  path5, `equiv-perf` from `chain` (all 272 pairs) on
- a run that goes in the README Results table: add it to `results-runs.txt`, regenerate the table with
  `python3 -I results.py $(cat results-runs.txt)`, and `git add -f` its `logs/RUN.log` and `logs/RUN.jsonl`
