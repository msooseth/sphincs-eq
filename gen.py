# Generates stage harnesses (harness/NAME.sol, harness/NAME.eas) from the original sources.
# Usage: python3 -I gen.py
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "lean-sphincs", "evm")
OUT = os.path.join(HERE, "harness")

sol = open(os.path.join(SRC, "src", "LeanSphincs.sol")).read().splitlines()
eas = open(os.path.join(SRC, "geas", "LeanSphincs.eas")).read().splitlines()

s0 = next(i for i, l in enumerate(sol) if "function fors(" in l)
s1 = next(i for i, l in enumerate(sol) if "if iszero(eq(sig.length" in l)
SOL_FUNCS = "\n".join(sol[s0:s1])
e1 = next(i for i, l in enumerate(eas) if l.startswith(";;; MAIN ENTRY"))
EAS_DEFS = "\n".join(eas[:e1 - 1])


def sol_harness(body):
    return f"""// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
contract H {{
    fallback() external payable {{
        assembly {{
{SOL_FUNCS}
{body}
        }}
    }}
}}
"""


def eas_harness(body):
    return f"{EAS_DEFS}\n\n;;; HARNESS\n{body}\n"


H = {}

# chain(d, v) vs jump into %inline_chain_ladder.
# cd: [0x00,0x28) P||ADRS, [0x28,0x48) Sol scratch junk, [0x48,0x68) geas scratch junk, 0x68 d, 0x88 v.
# Returns mem[0,0x28) ++ h.
H["chain"] = (
    """
            calldatacopy(0, 0, 0x28)
            mstore(0x28, calldataload(0x28))
            let h := chain(calldataload(0x68), calldataload(0x88))
            mstore(0x28, h)
            return(0, 0x48)
""",
    """
    push 0x28
    push 0
    push 0
    calldatacopy
    push 0x48
    calldataload
    push PL
    mstore
    push 0                          ; hi (unused)
    push 0                          ; lo (unused)
    push AD_STEP_LO
    push PL
    push STEP_LEN
    push REL_TABLE                  ; [rel, 0x3a, 0x28, 0x27, lo, hi]
    push 0x88
    calldataload                    ; [v, rel, ..]
    dup2                            ; [rel, v, ..]
    push 0x68
    calldataload
    push 252
    shr                             ; [n, rel, v, ..]
    byte                            ; [rel_off, v, ..]
    pc
    add
    jump
    %inline_chain_ladder            ; [v_end, ..]
    push PL
    mstore
    push 0x48
    push 0
    return
""",
)

# fors(t, base, p) vs %fors_tree_body(c, off), FORS tree c.
# cd: 0x00 P, 0x20 base (low 64 bits forced 0, as in the verifier), 0x40 idx (10 bits),
# sig at 0xc4 as in canonical calldata, Sol junk 0x2000/0x2020, geas junk 0x2040/0x2060.
# Returns mem[0,0x28) ++ root.
for c in range(16):
    H[f"fors{c}"] = (
        f"""
            mstore(0, calldataload(0))
            mstore(0x28, calldataload(0x2000))
            mstore(0x48, calldataload(0x2020))
            let base := shl(64, shr(64, calldataload(0x20)))
            let t := or({c << 10}, and(calldataload(0x40), 0x3ff))
            let h := fors(t, base, {0xc4 + 18 + 198 * c})
            mstore(0x28, h)
            return(0, 0x48)
""",
        f"""
    push 0
    calldataload
    push 0
    mstore
    push 0x2040
    calldataload
    push PL
    mstore
    push 0x2060
    calldataload
    push 0x48
    mstore
    push 0x20
    calldataload
    push 64
    shr
    push 64
    shl                             ; [base_0]
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add
    dup1
    push 1 << 32
    add                             ; b9 .. b0 on stack
    push 0x40
    calldataload
    push 0x3ff
    and
    push {c} << 10
    or                              ; t, then b9 .. b0
    %fors_tree_body({c}, SIG_CD_OFF + AT_FORS + (198 * {c}))
    push LEAF_OUT + (18 * {c})
    mload
    push PL
    mstore
    push 0x48
    push 0
    return
""",
    )

# path5/path18(h0, e, p, base) vs %path5/%path18(at). Preconditions: e < 2^height, base low 64 bits 0.
# cd: 0x00 P, 0x20 base, 0x40 e, 0x60 h0, sig at 0xc4, junk as for fors. Returns mem[0,0x28) ++ root.
for name, fn, at, bits in [("path5a", "path5", 3838, 5), ("path5b", "path5", 4580, 5), ("path18", "path18", 5322, 18)]:
    H[name] = (
        f"""
            mstore(0, calldataload(0))
            mstore(0x28, calldataload(0x2000))
            mstore(0x48, calldataload(0x2020))
            let base := shl(64, shr(64, calldataload(0x20)))
            let e := and(calldataload(0x40), {(1 << bits) - 1})
            let h := {fn}(calldataload(0x60), e, {0xc4 + at}, base)
            mstore(0x28, h)
            return(0, 0x48)
""",
        f"""
    push 0
    calldataload
    push 0
    mstore
    push 0x2040
    calldataload
    push PL
    mstore
    push 0x2060
    calldataload
    push 0x48
    mstore
    push 0x20
    calldataload
    push 64
    shr
    push 64
    shl
    push 0x40
    calldataload
    push {(1 << bits) - 1}
    and
    push 0x60
    calldataload                    ; h, leaf, base
    %{fn}({at})
    push PL
    mstore
    push 0x48
    push 0
    return
""",
    )

# WOTS+C digit-sum check, copied from both sources. cd: 0x00 digits. Returns ok (Sol) / 0 or 1 (geas).
i = next(k for k, l in enumerate(sol) if "let d := shr(112, digits)" in l)
j = next(k for k in range(i, len(sol)) if "ok := eq(" in sol[k])
SOL_SUM = "\n".join(sol[i:j + 1])
i = next(k for k, l in enumerate(eas) if "SWAR digit sum check" in l or "Split digits into lo" in l)
j = next(k for k in range(i, len(eas)) if eas[k].strip().startswith("jumpi @return_false"))
EAS_SUM = "\n".join(eas[i + 1:j])
H["digitsum"] = (
    f"""
            let digits := calldataload(0)
            let ok
            {{
{SOL_SUM}
            }}
            mstore(0, ok)
            return(0, 0x20)
""",
    f"""
    push 0
    push 0
    calldataload                    ; [digits, sig_off]
{EAS_SUM}
    jumpi @bad
    push 1
    push 0
    mstore
    push 0x20
    push 0
    return
bad:
    push 0
    push 0
    mstore
    push 0x20
    push 0
    return
""",
)

# chain with the digit fixed to N (one path per side), for timing.
for n in range(16):
    sb, eb = H["chain"]
    fix = f"or({n << 252}, and(calldataload(0x68), {(1 << 252) - 1}))"
    H[f"chain{n}"] = (sb.replace("calldataload(0x68)", fix, 1),
                      eb.replace("    push 0x68\n    calldataload\n    push 252\n    shr", f"    push {n}", 1))
    assert H[f"chain{n}"][1] != eb

os.makedirs(OUT, exist_ok=True)
for name, (sb, eb) in H.items():
    open(os.path.join(OUT, name + ".sol"), "w").write(sol_harness(sb))
    open(os.path.join(OUT, name + ".eas"), "w").write(eas_harness(eb))
    print(name)
