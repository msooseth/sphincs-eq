# Top cost-centre stacks from `ghc-events show` output: python3 -I ccs.py EVENTS.txt [N]
import re, sys, collections
names, stacks = {}, collections.Counter()
for l in open(sys.argv[1]):
    m = re.match(r"\d+: cost centre (\d+) (\S+) in (\S+) at (.*)", l)
    if m: names[m.group(1)] = f"{m.group(3)}.{m.group(2)}  ({m.group(4).replace('src/','')})"; continue
    m = re.search(r"prof sample \d+, cost centre stack (.*)", l)
    if m: stacks[m.group(1)] += 1
print("samples", sum(stacks.values()))
for s, n in stacks.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 2):
    print(f"--- {n} samples")
    for c in s.split(", ")[:14]: print("  ", names.get(c, c))
