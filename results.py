# Prints the README "Results" table from logs/NAME-TAG.log. Usage: python3 -I results.py NAME-TAG...
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def grab(pat, text, default="?"):
    m = re.search(pat, text)
    return m.group(1) if m else default


print("| Lemma | Paths Sol / geas | Pairs | Total | Check-pairs | Slowest query | Result |")
print("|---|---|---|---|---|---|---|")
for run in sys.argv[1:]:
    t = open(os.path.join(HERE, "logs", run + ".log"), errors="replace").read()
    pa = grab(r"done explore A [\d.]+s \| paths (\d+)", t)
    pb = grab(r"done explore B [\d.]+s \| paths (\d+)", t)
    pairs = grab(r"done build-pairs [\d.]+s \| toCheck (\d+)", t)
    cp = grab(r"done check-pairs ([\d.]+)s", t)
    slow = grab(r"slowest ([\d.]+)s", t)
    if slow == "?":
        evs = [json.loads(l) for l in open(os.path.join(HERE, "logs", run + ".jsonl"))]
        secs = [e["secs"] for e in evs if e.get("ev") == "query-end"]
        slow = f"{max(secs):.1f}" if secs else "?"
    if "No discrepancies found" in t:
        res = "🟢 QED"
    elif "Heap exhausted" in t:
        res = "🔴 heap exhausted"
    elif re.search(r"not equivalent|Counterexample", t, re.I):
        res = "🔴 counterexample"
    else:
        res = "🟡 unfinished"
    total = "?"
    jl = os.path.join(HERE, "logs", run + ".jsonl")
    if os.path.exists(jl):
        ends = [l for l in open(jl) if '"ev":"end"' in l]
        if ends:
            total = str(round(float(re.search(r'"t":([\d.eE+-]+)', ends[-1]).group(1))))
    name = run.split("-", 1)[0]
    if run.split("-", 1)[1].startswith("full"):
        name += ", any calldata"
    print(f"| {name} | {pa} / {pb} | {pairs} | {total} s | {cp} s | {slow} s | {res} |")
