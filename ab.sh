#!/bin/sh
# One capped hevm equivalence run with extra flags; prints the check-pairs time. Usage: ./ab.sh NAME TAG [FLAGS...]
n=$1; tag=$2; shift 2
nix develop /home/matesoos/development/hevm -c -- timeout -k 30 -s INT ${T:-900} ${HEVM:-./hevm} equivalence \
  --code-a-file ${A:-harness/$n.sol.txt} --code-b-file ${B:-harness/$n.geas.txt} --num-solvers ${SOLVERS:-2} --smt-memory ${SMTMEM:-2000} \
  --progress-log logs/$n-$tag.jsonl "$@" +RTS -N4 -M4g ${RTS:-} -RTS > logs/$n-$tag.log 2>&1
echo "$n $tag exit=$? $(grep -E '^hevm: done check-pairs' logs/$n-$tag.log) $(grep -c 'No discrepancies' logs/$n-$tag.log)"
