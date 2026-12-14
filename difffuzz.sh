#!/bin/sh
# Concrete differential check of harness pairs on random calldata. Usage: ./difffuzz.sh N NAME...
n=$1; shift
for h in "$@"; do
  bad=0
  for i in $(seq $n); do
    cd=$(python3 -I -c 'import os; print(os.urandom(0x2080).hex())')
    a=$(./hevm exec --code-file harness/$h.sol.txt --calldata 0x$cd +RTS -M1g -RTS 2>&1 | tail -1)
    b=$(./hevm exec --code-file harness/$h.geas.txt --calldata 0x$cd +RTS -M1g -RTS 2>&1 | tail -1)
    [ "$a" = "$b" ] || { bad=$((bad+1)); echo "$h DIFF 0x$cd" >> logs/difffuzz-fail.txt; }
  done
  echo "$h: $bad/$n differ"
done
