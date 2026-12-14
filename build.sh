#!/bin/sh
# Compiles harness/NAME.{sol,eas} to harness/NAME.{sol,geas}.txt (runtime hex). Usage: ./build.sh [NAME...]
set -e
cd "$(dirname "$0")"
names=${*:-$(ls harness/*.eas | sed 's|harness/||; s|\.eas$||')}
for n in $names; do
  ./solc-0.8.33 --via-ir --optimize --optimize-runs 1000000 --evm-version cancun --metadata-hash none \
    --bin-runtime harness/$n.sol 2>/dev/null | awk '/Binary of the runtime part/{getline; print}' > harness/$n.sol.txt
  ./geas -a -no-nl -o harness/$n.geas.txt harness/$n.eas
  echo "$n: sol $(wc -c < harness/$n.sol.txt) geas $(wc -c < harness/$n.geas.txt) hex chars"
done
