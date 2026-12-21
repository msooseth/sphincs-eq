# Pairs up keccak inputs of one length in an hevm SMT dump and diffs their write chains.
# Usage: python3 -I bufchain.py QUERY.smt2 LEN [N]  (prints the first N pairs that differ)
import re, sys

def parse(s, i=0):
    while s[i].isspace(): i += 1
    if s[i] == "(":
        out, i = [], i + 1
        while True:
            while s[i].isspace(): i += 1
            if s[i] == ")": return out, i + 1
            x, i = parse(s, i)
            out.append(x)
    j = i
    while j < len(s) and not s[j].isspace() and s[j] not in "()": j += 1
    return s[i:j], j

def show(x):
    return x if isinstance(x, str) else "(" + " ".join(show(y) for y in x) + ")"

text = open(sys.argv[1]).read()
defs = {}
for m in re.finditer(r"^\(define-fun (buf\d+)\(\) Buf ", text, re.M):
    body, _ = parse(text, m.end())
    defs[m.group(1)] = body

def chain(b, env=None):
    env = env or {}
    out = []
    while True:
        if isinstance(b, str):
            if b in env: b = env[b]; continue
            if b in defs: b = defs[b]; continue
            out.append(("base", "", b)); return out
        h = b[0]
        if h == "let":
            env = dict(env); env.update({n: v for n, v in b[1]}); b = b[2]
        elif h == "writeWord":
            out.append(("word", show(b[1]), show(b[2]))); b = b[3]
        elif h == "store":
            out.append(("byte", show(b[2]), show(b[3]))); b = b[1]
        else:
            out.append(("base", "", show(b))); return out

L = sys.argv[2]
names = re.findall(r"^\(assert \(= \(keccak (buf\d+) buf\d+_length\) \(keccak!in" + L + " ", text, re.M)
chains = {n: chain(n) for n in names}
flat = {n: {(k, i): v for k, i, v in reversed(c)} for n, c in chains.items()}
print(len(names), "inputs of length", L)
shown = 0
for a in range(len(names)):
    for b in range(a + 1, len(names)):
        fa, fb = flat[names[a]], flat[names[b]]
        same = sum(1 for k in fa if fb.get(k) == fa[k])
        if same >= 0.8 * max(len(fa), len(fb)) and fa != fb and shown < int(sys.argv[3] if len(sys.argv) > 3 else 1):
            shown += 1
            print("==", names[a], "vs", names[b], f"({same} of {len(fa)}/{len(fb)} entries equal)")
            for k in sorted(set(fa) | set(fb)):
                if fa.get(k) != fb.get(k):
                    print("  ", k, "\n     A:", (fa.get(k) or "-")[:300], "\n     B:", (fb.get(k) or "-")[:300])
