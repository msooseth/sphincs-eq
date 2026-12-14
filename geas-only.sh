#!/bin/sh
# Symbolic run of one program alone: ./geas-only.sh CODEFILE TAG [hevm flags]
f=$1; tag=$2; shift 2
nix develop /home/matesoos/development/hevm -c -- timeout -k 30 -s INT ${T:-300} ${HEVM:-./hevm} symbolic --code-file $f --num-solvers 1 --smt-memory 1500 --progress-log logs/$tag.jsonl "$@" +RTS -N2 -M3g -RTS > logs/$tag.log 2>&1
echo "$tag exit=$? $(grep -c '"ev":"path-end"' logs/$tag.jsonl) path-ends, last t=$(tail -1 logs/$tag.jsonl | grep -o '"t":[0-9.]*')"
