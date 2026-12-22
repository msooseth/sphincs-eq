# Generates harness/glue{,pre}.{sol,eas}: the verifiers with chain ladder, FORS tree bodies and path bodies replaced
# by identical stubs (keccak of everything the stage reads), for the glue proof. Usage: python3 -I gen2.py
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "lean-sphincs", "evm")
OUT = os.path.join(HERE, "harness")

MASK18 = ((1 << 144) - 1) << 112
P8 = ((1 << 64) - 1) << 192
MASK7 = ((1 << 56) - 1) << 200
LOW64 = (1 << 64) - 1
NOT18 = ((1 << 256) - 1) ^ MASK18

sol = open(os.path.join(SRC, "src", "LeanSphincs.sol")).read().splitlines()
eas = open(os.path.join(SRC, "geas", "LeanSphincs.eas")).read().splitlines()


def replace_sol_body(lines, header, body):
    i = next(k for k, l in enumerate(lines) if header in l)
    depth, j = 0, i
    while True:
        depth += lines[j].count("{") - lines[j].count("}")
        if depth == 0:
            break
        j += 1
    indent = re.match(r"\s*", lines[i]).group(0)
    new = [lines[i]] + [indent + "    " + b for b in body.strip().splitlines()] + [indent + "}"]
    return lines[:i] + new + lines[j + 1:]


# gen4.py's conditions on the signature position p
def sig_bounds(span):
    return f"if or(gt(p, 0xffffffffffffffff), gt(add(p, {span}), calldatasize())) {{ invalid() }}"


# Sol junk is not(h), geas junk is h + 1: if the glue read either, the two sides would differ.
SOL_JUNK = "mstore(0x08, not(h)) mstore(0x28, not(h)) mstore(0x3a, not(h))"

sol = replace_sol_body(sol, "function chain(d, v) -> h {", f"""
mstore(0x1000, mload(0))
mstore(0x1020, and(mload(0x20), {hex(MASK7)}))
mstore(0x1040, shr(252, d))
mstore(0x1060, and(v, {hex(MASK18)}))
h := keccak256(0x1000, 0x80)
mstore(0x27, not(h)) mstore(0x28, not(h))
h := or(and(h, {hex(MASK18)}), and(not(h), {hex(NOT18)}))
""")

fors_bases = "\n".join(f"mstore({hex(0x1040 + 0x20 * z)}, add(base, {hex(z << 32)}))" for z in range(10))
sol = replace_sol_body(sol, "function fors(t, base, p) -> h {", f"""
if and(base, {hex(LOW64)}) {{ invalid() }}
if iszero(lt(t, 0x4000)) {{ invalid() }}
{sig_bounds(198)}
mstore(0x1000, and(mload(0), {hex(P8)}))
mstore(0x1020, t)
{fors_bases}
calldatacopy(0x1180, p, 198)
h := keccak256(0x1000, 0x246)
{SOL_JUNK}
""")

for name, height in [("path5", 5), ("path18", 18)]:
    sol = replace_sol_body(sol, f"function {name}(h0, e, p, base) -> h {{", f"""
if and(base, {hex(LOW64)}) {{ invalid() }}
if iszero(lt(e, {hex(1 << height)})) {{ invalid() }}
{sig_bounds(18 * height)}
mstore(0x1000, and(mload(0), {hex(P8)}))
mstore(0x1020, base)
mstore(0x1040, e)
mstore(0x1060, and(h0, {hex(MASK18)}))
calldatacopy(0x1080, p, {18 * height})
h := keccak256(0x1000, {hex(0x80 + 18 * height)})
{SOL_JUNK}
""")


def replace_macro(lines, header, body):
    i = next(k for k, l in enumerate(lines) if l.startswith(header))
    j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith("}"))
    return lines[:i + 1] + body.strip("\n").splitlines() + lines[j:]


GEAS_JUNK = """
    dup1
    push 1
    add
    dup1
    push 0x08
    mstore
    dup1
    push 0x28
    mstore
    push 0x3a
    mstore"""

fors_store_b = "\n".join(f"    dup{10 - z}\n    push {hex(0x1040 + 0x20 * z)}\n    mstore" for z in range(10))
eas = replace_macro(eas, "#define %fors_tree_body(c, base_off) {", f"""
    push 0
    mload
    push {hex(P8)}
    and
    push 0x1000
    mstore
    push 0x1020
    mstore
{fors_store_b}
    push 198
    push $base_off
    push 0x1180
    calldatacopy
    push 0x246
    push 0x1000
    keccak256
{GEAS_JUNK}
    push LEAF_OUT + (18 * $c)
    mstore
""")

for name, height in [("path5", 5), ("path18", 18)]:
    eas = replace_macro(eas, f"#define %{name}(path_at) {{", f"""
    push 0
    mload
    push {hex(P8)}
    and
    push 0x1000
    mstore
    push {hex(MASK18)}
    and
    push 0x1060
    mstore
    push 0x1040
    mstore
    push 0x1020
    mstore
    push {18 * height}
    push SIG_CD_OFF + $path_at
    push 0x1080
    calldatacopy
    push {hex(0x80 + 18 * height)}
    push 0x1000
    keccak256
{GEAS_JUNK}
""")

# Digit-sum check (proved in gen.py's digitsum) becomes one bit of a hash of the digits.
i = next(k for k, l in enumerate(sol) if "let d := shr(112, digits)" in l)
j = next(k for k in range(i, len(sol)) if "ok := eq(" in sol[k])
indent = re.match(r"\s*", sol[i]).group(0)
sol = sol[:i] + [indent + "mstore(0x1000, digits)", indent + "ok := iszero(and(keccak256(0x1000, 0x20), 1))"] + sol[j + 1:]
i = next(k for k, l in enumerate(eas) if "Split digits into lo" in l)
j = next(k for k in range(i, len(eas)) if eas[k].strip().startswith("jumpi @return_false"))
eas = eas[:i + 1] + """    dup1
    push 0x1000
    mstore
    push 0x20
    push 0x1000
    keccak256
    push 1
    and
    jumpi @return_false
    push 112
    shr
    dup1
    push MASK_NIBBLE
    and
    swap1
    push 4
    shr
    push MASK_NIBBLE
    and""".splitlines() + eas[j + 1:]

# In the chain macros, the second `byte` through `%inline_chain_ladder` (rel_off, pc, add, jump, ladder) becomes the stub.
out, k = [], 0
while k < len(eas):
    if eas[k].strip().startswith("%inline_chain_ladder") and not eas[k].startswith("#define"):
        prev = [l.split(";")[0].strip() for l in out[-4:]]
        assert prev == ["byte", "pc", "add", "jump"], prev
        out = out[:-4] + ["    %chain_stub"]
    else:
        out.append(eas[k])
    k += 1
eas = out
n_stub = sum(1 for l in eas if l.strip() == "%chain_stub")
assert n_stub == 3, n_stub

e1 = next(i for i, l in enumerate(eas) if l.startswith(";;; MAIN ENTRY"))
eas = eas[:e1 - 1] + [f"""
;; stub: [d, rel, v, ..] -> [h, ..]
#define %chain_stub {{
    push 0
    mload
    push 0x1000
    mstore
    push 0x20
    mload
    push {hex(MASK7)}
    and
    push 0x1020
    mstore
    push 0x1040
    mstore
    pop
    push {hex(MASK18)}
    and
    push 0x1060
    mstore
    push 0x80
    push 0x1000
    keccak256
    dup1
    push 1
    add
    dup1
    push 0x27
    mstore
    push 0x28
    mstore
    dup1
    push {hex(MASK18)}
    and
    swap1
    push 1
    add
    push {hex(NOT18)}
    and
    or
}}
"""] + eas[e1 - 1:]

# gluepre: both return false early on nonzero padding of P or m1, which their final checks reject
i = next(k for k, l in enumerate(sol) if "if iszero(eq(sig.length, 5646))" in l)
indent = re.match(r"\s*", sol[i]).group(0)
sol_pre = sol[:i + 1] + [indent + "if or(shl(144, P), shl(32, m1)) { mstore(0, 0) return(0, 32) }"] + sol[i + 1:]
i = next(k for k, l in enumerate(eas) if l.split(";")[0].strip() == "push SIG_CD_OFF"
         and eas[k + 1].split(";")[0].strip() == "calldataload" and "[R]" in eas[k + 1])
eas_pre = eas[:i] + [f"    {op}" for op in
                     ["push 0x64", "calldataload", "push 32", "shl", "push 0x04", "calldataload", "push 144", "shl",
                      "or", "jumpi @return_false"]] + eas[i:]

os.makedirs(OUT, exist_ok=True)
for name, sl, el in [("glue", sol, eas), ("gluepre", sol_pre, eas_pre)]:
    open(os.path.join(OUT, name + ".sol"), "w").write("\n".join(sl) + "\n")
    open(os.path.join(OUT, name + ".eas"), "w").write("\n".join(el) + "\n")
print("ok")
