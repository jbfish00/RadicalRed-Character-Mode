#!/usr/bin/env python3
"""Where a hack keeps the functions and variables of its donor (a decomp build with an .elf), read off the machine code.
usage: find_fn.py <donor.elf> <donor.gba> <hack.gba> name [name ..]      (Thumb; same compiler, else expect few hits)
A function is searched by its bytes with every BL and every pool word that holds an address left open. Each hit then names what
those BLs and pool words mean in the hack: 'name  donor -> hack', functions and variables alike, each with the number of hits
that agree. A name with several hits, or none, is listed as such: nothing here is a guess.
   or: find_fn.py --all <out.sym> <hack.gba> <hack's code size> <donor.elf> <donor.gba> [<donor.elf> <donor.gba> ..]
Every function of the donors: a symbol file 'address votes name' of what one place in the hack got the most votes for."""
import collections
import re
import struct
import subprocess
import sys


def symbols(elf):
    out = subprocess.run(["arm-none-eabi-nm", "-n", "-S", elf], check=True, capture_output=True, text=True).stdout
    s = {}
    for ln in out.splitlines():
        p = ln.split()
        if len(p) == 4:
            s.setdefault(p[3], (int(p[0], 16) & ~1, int(p[1], 16), p[2]))
        elif len(p) == 3:
            s.setdefault(p[2], (int(p[0], 16) & ~1, 0, p[1]))
    return s


def is_addr(v):
    return 0x02000000 <= v < 0x02040000 or 0x03000000 <= v < 0x03008000 or 0x08000000 <= v < 0x0A000000


def pattern(code, base):
    """regex + [(offset, 'bl' | 'word')] of one function's bytes"""
    n, words = len(code) & ~1, set()
    for i in range(0, n, 2):
        h = struct.unpack_from("<H", code, i)[0]
        if h >> 11 == 0b01001:                          # ldr rX, [pc, #]
            w = ((base + i + 4) & ~3) + (h & 0xFF) * 4 - base
            if 0 <= w <= n - 4:
                words.add(w)
    rx, marks, i = [], [], 0
    first_pool = min(words, default=n)
    while i < n:
        if i in words or (i >= first_pool and i % 4 == (-base) % 4 and i + 4 <= n and is_addr(struct.unpack_from("<I", code, i)[0])):
            v = struct.unpack_from("<I", code, i)[0]
            if is_addr(v):
                rx.append(b"[\\s\\S]{4}"); marks.append((i, "word"))
            else:
                rx.append(re.escape(code[i:i + 4]))
            i += 4
            continue
        h = struct.unpack_from("<H", code, i)[0]
        if h >> 11 == 0b11110 and i + 4 <= n and struct.unpack_from("<H", code, i + 2)[0] >> 11 == 0b11111:
            rx.append(b"[\\s\\S][\\xf0-\\xf7][\\s\\S][\\xf8-\\xff]"); marks.append((i, "bl")); i += 4
        else:
            rx.append(re.escape(code[i:i + 2])); i += 2
    return b"".join(rx), marks


def target(b, at, base):
    h, l = struct.unpack_from("<HH", b, at)
    o = ((h & 0x7FF) << 12) | ((l & 0x7FF) << 1)
    return base + at + 4 + (o - 0x800000 if o & 0x400000 else o)


class Finder:
    def __init__(self, elf, gba, hack):
        self.sym, self.d, self.h = symbols(elf), open(gba, "rb").read(), open(hack, "rb").read()
        self.at = sorted((a, n) for n, (a, _, t) in self.sym.items() if t in "tT" and a >= 0x08000000)
        self.name = {}
        for n, (a, _, t) in self.sym.items():
            if a not in self.name or self.name[a].startswith(("$", ".")):
                self.name[a] = n
        self.votes = collections.defaultdict(collections.Counter)
        self.done = {}

    def size(self, n):
        a, s, _ = self.sym[n]
        if s:
            return s
        nxt = next((x for x, m in self.at if x > a and not m.startswith(("$", "."))), a + 64)
        return nxt - a

    def look(self, n):
        """[addresses in the hack]"""
        if n in self.done:
            return self.done[n]
        a = self.sym[n][0]
        code = self.d[a - 0x08000000:a - 0x08000000 + self.size(n)]
        while code[-2:] == b"\0\0" and len(code) > 4:
            code = code[:-2]
        rx, marks = pattern(code, a)
        hits = [m.start() for m in re.finditer(rx, self.h) if m.start() % 2 == 0]
        self.done[n] = [0x08000000 + x for x in hits]
        if len(hits) == 1:
            self.votes[n][0x08000000 + hits[0]] += 1
            for i, k in marks:
                if k == "bl":
                    x, y = target(self.d, a - 0x08000000 + i, 0x08000000), target(self.h, hits[0] + i, 0x08000000)
                else:
                    x, y = struct.unpack_from("<I", self.d, a - 0x08000000 + i)[0], struct.unpack_from("<I", self.h, hits[0] + i)[0]
                m = self.name.get(x & ~1 if x >= 0x08000000 else x)
                if m:
                    self.votes[m][y & ~1 if y >= 0x08000000 and self.sym[m][2] in "tT" else y] += 1
        return self.done[n]


def part(job):
    elf, gba, hack, size, k, n = job
    f = Finder(elf, gba, hack)
    f.h = f.h[:size]
    for name in sorted(x for x in f.sym if f.sym[x][2] in "tT" and f.sym[x][0] >= 0x08000000 and not x.startswith(("$", ".")))[k::n]:
        if f.size(name) >= 12:
            f.look(name)
    return {n: dict(v) for n, v in f.votes.items() if v}


def everything(out, hack, size, donors, jobs=12):
    from multiprocessing import Pool
    votes = collections.defaultdict(collections.Counter)
    with Pool(jobs) as pool:
        for r in pool.imap_unordered(part, [(e, g, hack, int(size, 0), k, jobs) for e, g in zip(donors[::2], donors[1::2]) for k in range(jobs)]):
            for n, v in r.items():
                votes[n].update(v)
    lines = []
    for n, v in votes.items():
        (a, c), *rest = v.most_common(2)
        if not rest or c >= 2 * rest[0][1]:
            lines.append((a, c, n))
    with open(out, "w") as f:
        f.writelines(f"{a:08x} {c} {n}\n" for a, c, n in sorted(lines))
    print(len(lines), "names ->", out)


def main():
    if sys.argv[1] == "--all":
        return everything(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    f = Finder(*sys.argv[1:4])
    want = sys.argv[4:]
    for n in want:
        if n in f.sym and f.sym[n][2] in "tT":
            f.look(n)
    for n in want:                      # what is still open: through the functions that use it
        if n in f.sym and not f.votes[n]:
            a = f.sym[n][0]
            users = [m for m in list(f.sym) if f.sym[m][2] in "tT" and f.sym[m][0] >= 0x08000000 and m not in f.done and uses(f, m, a)]
            for m in users[:40]:
                f.look(m)
    for n in want:
        if n not in f.sym:
            print(f"{n:45} not in the donor"); continue
        v = f.votes[n].most_common(3)
        print(f"{n:45} {f.sym[n][0]:#010x} -> " + (", ".join(f"{a:#010x} x{c}" for a, c in v) if v else f"? ({len(f.done.get(n, []))} hits)"))


def uses(f, m, a):
    o, s = f.sym[m][0] - 0x08000000, f.size(m)
    b = f.d[o:o + s]
    if struct.pack("<I", a) in b or struct.pack("<I", a | 1) in b:
        return True
    return any(b[i + 1] >> 3 == 0x1E and b[i + 3] >> 3 == 0x1F and target(f.d, o + i, 0x08000000) == a for i in range(0, len(b) - 3, 2)) if a >= 0x08000000 else False


if __name__ == "__main__":
    main()
