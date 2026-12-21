# Generates harness/inputs.{sol,eas}: the verifiers with everything after the input checks replaced by the same stub
# (low bit of a keccak of P, root, m0, m1 and the signature bytes), for the input-handling proof. Usage: python3 -I gen3.py
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "lean-sphincs", "evm")
OUT = os.path.join(HERE, "harness")
SIG_LEN = 5646

sol = open(os.path.join(SRC, "src", "LeanSphincs.sol")).read().splitlines()
eas = open(os.path.join(SRC, "geas", "LeanSphincs.eas")).read().splitlines()

i = next(k for k, l in enumerate(sol) if "if iszero(eq(sig.length, 5646))" in l)
j = next(k for k, l in enumerate(sol) if k > i and l.strip() == "return(0, 32)")
ind = sol[i][:len(sol[i]) - len(sol[i].lstrip())]
sol_stub = sol[:i + 1] + [ind + l for l in [
    "mstore(0x00, P)", "mstore(0x20, root)", "mstore(0x40, m0)", "mstore(0x60, m1)",
    f"calldatacopy(0x80, sig.offset, {SIG_LEN})",
    f"mstore(0, and(keccak256(0, {0x80 + SIG_LEN}), 1))", "return(0, 32)"]] + sol[j + 1:]

# geas: the stub goes where the digest starts, after the fast-path checks; the self-call of the non-canonical path
# re-enters here with canonical calldata
i = next(k for k, l in enumerate(eas) if l.split(";")[0].strip() == "push SIG_CD_OFF"
         and eas[k + 1].split(";")[0].strip() == "calldataload" and "[R]" in eas[k + 1])
ops = []
for off, at in [(0x04, 0x00), (0x24, 0x20), (0x44, 0x40), (0x64, 0x60)]:
    ops += [f"push {hex(off)}", "calldataload", f"push {hex(at)}", "mstore"]
ops += [f"push {SIG_LEN}", "push SIG_CD_OFF", "push 0x80", "calldatacopy",
        f"push {0x80 + SIG_LEN}", "push 0", "keccak256", "push 1", "and", "push 0", "mstore",
        "push 32", "push 0", "return"]
eas_stub = eas[:i] + [f"    {op}" for op in ops] + eas[i:]

open(os.path.join(OUT, "inputs.sol"), "w").write("\n".join(sol_stub) + "\n")
open(os.path.join(OUT, "inputs.eas"), "w").write("\n".join(eas_stub) + "\n")
print("ok")
