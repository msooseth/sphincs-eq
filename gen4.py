# Generates harness/reloc_NAME_{a,b}.sol: a Solidity stage at a symbolic signature position (a) against the same stage
# on the same bytes moved to 0xc4, through a call to itself as geas does (b). Usage: python3 -I gen4.py
import os

HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "gen.py")).read().split("H = {}")[0])

P0 = 0xc4
STAGES = {
    "fors": (198, "fors(and(calldataload(0x40), 0x3fff), base, p)"),
    "path5": (90, "path5(calldataload(0x60), and(calldataload(0x40), 31), p, base)"),
    "path18": (324, "path18(calldataload(0x60), and(calldataload(0x40), 0x3ffff), p, base)"),
}

for name, (span, call) in STAGES.items():
    prologue = f"""
            mstore(0, calldataload(0))
            mstore(0x28, calldataload(0x2000))
            mstore(0x48, calldataload(0x2020))
            let base := shl(64, shr(64, calldataload(0x20)))
            let p := calldataload(0x80)
            if or(gt(p, 0xffffffffffffffff), gt(add(p, {span}), calldatasize())) {{ return(0, 0) }}"""
    run = f"""
            mstore(0x28, {call})
            return(0, 0x48)"""
    move = f"""
            if iszero(eq(p, {P0})) {{
                calldatacopy(0x10000, 0, 0x80)
                mstore(0x10080, {P0})
                calldatacopy({0x10000 + P0}, p, {span})
                calldatacopy(0x12000, 0x2000, 0x40)
                if iszero(staticcall(gas(), address(), 0x10000, 0x2040, 0, 0x48)) {{ revert(0, 0) }}
                return(0, 0x48)
            }}"""
    open(os.path.join(OUT, f"reloc_{name}_a.sol"), "w").write(sol_harness(prologue + run))
    open(os.path.join(OUT, f"reloc_{name}_b.sol"), "w").write(sol_harness(prologue + move + run))
    print(name)
