#!/bin/sh
# Runs ./ab.sh on several harnesses, 2 at a time. Usage: ./batch.sh TAG "FLAGS" NAME...
tag=$1; flags=$2; shift 2
printf '%s\n' "$@" | xargs -P 2 -I{} sh -c "./ab.sh {} $tag $flags" | tee -a logs/batch-$tag.txt
