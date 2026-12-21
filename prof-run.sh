#!/bin/sh
# Profile one equivalence run into the eventlog: ./prof-run.sh NAME SECS (from prof/)
P=/home/matesoos/development/hevm/dist-prof/build/x86_64-linux/ghc-9.12.3/hevm-0.58.0/x/hevm/build/hevm/hevm
nix develop /home/matesoos/development/hevm -c -- timeout -k 10 -s INT $2 $P equivalence --code-a-file ../harness/$1.sol.txt --code-b-file ../harness/$1.geas.txt --num-solvers 2 --smt-memory 1500 --max-mem-arg-split 0 +RTS -N2 -M8g -p -l-au -ol./$1-prof.eventlog --eventlog-flush-interval=1 -RTS > $1-prof.log 2>&1
nix develop /home/matesoos/development/hevm -c -- ghc-events show $1-prof.eventlog 2>/dev/null > $1-prof.events.txt
