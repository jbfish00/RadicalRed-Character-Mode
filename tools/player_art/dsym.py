#!/usr/bin/env python3
"""Disassembles a hack's Thumb function with the names of a find_fn.py --all symbol file.
usage: dsym.py <hack.gba> <file.sym> <name | 0xaddress> [bytes]"""
import bisect, re, struct, subprocess, sys
rom, symf, what = sys.argv[1:4]
S = [(int(a, 16), n) for a, _, n in (ln.split() for ln in open(symf))]
by = {}
for a, n in S:
    by.setdefault(a, n)
rev = {n: a for a, n in S}
A = sorted(by)
start = int(what, 0) & ~1 if what.startswith("0x") else rev[what] & ~1
d = open(rom, "rb").read()
fn = [a for a in A if 0x08000000 <= a < 0x08400000]
size = int(sys.argv[4], 0) if len(sys.argv) > 4 else min(next((x for x in fn[bisect.bisect_right(fn, start):] if x % 4 == 0), start + 256) - start, 0x600)


def name(v):
    for x in (v, v & ~1):
        if x in by:
            return by[x]
    i = bisect.bisect_right(A, v) - 1
    return f"{by[A[i]]}+{v - A[i]:#x}" if i >= 0 and v - A[i] < (0x400 if v < 0x08000000 else 0x100) else ""


out = subprocess.run(["arm-none-eabi-objdump", "-D", "-bbinary", "-marm", "-Mforce-thumb", "--adjust-vma=0x08000000", f"--start-address={start:#x}",
                      f"--stop-address={start + size:#x}", rom], capture_output=True, text=True).stdout
print(f"{name(start)} {start:#x} {size:#x}")
for ln in out.splitlines():
    m = re.match(r"\s*([0-9a-f]+):\t([0-9a-f ]+)\t(.*)", ln)
    if not m:
        continue
    a, t = int(m[1], 16), m[3].replace("\t", " ")
    b = re.search(r"\bbl 0x([0-9a-f]+)", t)
    p = re.search(r"\[pc, #\d+\]\s*@ \(?0x([0-9a-f]+)\)?", t)
    if b:
        t = f"bl {name(int(b[1], 16)) or '0x' + b[1]}"
    elif p:
        v = struct.unpack_from("<I", d, int(p[1], 16) - 0x08000000)[0]
        t = re.sub(r"\[pc.*", f"={v:#x} {name(v)}", t)
    print(f"{a:08x}  {t}")
