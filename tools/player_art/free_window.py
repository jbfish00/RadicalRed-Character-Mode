"""Where a hack still has room: blank (0xFF) runs in the built ROM, and which real references of the base ROM point into them.
free_window.py <built.gba> <base.gba> [min bytes] [code end]     (needs numpy)
A reference counts when it is a Thumb/ARM literal load in real code (the vanilla code range or a 1 KB chunk that looks like
code) or an entry of a run of 4+ pointers; same rule as intake/FREE_SPACE.md. For each run it lists the largest stretches
between references (each reference is taken to need 4 KB)."""
import sys
import numpy as np


def refs(b, code_end):
    a = np.frombuffer(b, dtype=np.uint8)
    h = np.frombuffer(b[:len(b) & ~1], dtype="<u2").astype(np.int64)
    w = np.frombuffer(b[:len(b) & ~3], dtype="<u4").astype(np.int64)
    n = len(h)
    hi = h >> 8
    good = ((hi == 0xB5) & ((h & 255) != 0)) | (hi == 0xBD) | (h == 0x4770)
    pair = np.zeros(n, bool)
    pair[:-1] = ((h[:-1] & 0xF800) == 0xF000) & (((h[1:] & 0xF800) == 0xF800) | ((h[1:] & 0xF800) == 0xE800))
    m = n // 512 * 512
    score = (good | pair)[:m].reshape(-1, 512).sum(1)
    def real(off):
        return (off < code_end) | (score[np.minimum(off // 1024, len(score) - 1)] >= 20)
    isp = (w >= 0x08000000) & (w < 0x0A000000)
    i = np.flatnonzero((h & 0xF800) == 0x4800) * 2
    p = ((i + 4) & ~3) + ((h[i // 2] & 0xFF) << 2)
    k = p + 4 <= len(w) * 4
    i, p = i[k], p[k]
    k = isp[p // 4] & real(i)
    out = [(int(w[q // 4]), int(s), "ldr") for q, s in zip(p[k], i[k])]
    i = np.flatnonzero(((w & 0x0F7F0000) == 0x051F0000) & (w >> 28 == 0xE)) * 4
    imm = w[i // 4] & 0xFFF
    p = i + 8 + np.where(w[i // 4] & 0x00800000, imm, -imm)
    k = (p >= 0) & (p <= len(w) * 4 - 4) & (p % 4 == 0)
    i, p = i[k], p[k]
    k = isp[p // 4] & real(i)
    out += [(int(w[q // 4]), int(s), "arm") for q, s in zip(p[k], i[k])]
    d = np.diff(np.concatenate(([0], isp.astype(np.int8), [0])))
    for s, t in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
        if t - s >= 4:
            v = w[s:t]
            if v.max() - v.min() > 0x01C00000 or len(set(v.tolist())) < max(2, (t - s) // 8):
                continue                    # the same word over and over: a fill, a palette
            out += [(int(x), int((s + j) * 4), "table") for j, x in enumerate(v)]
    return sorted(out)


def blank(b, mn):
    d = np.diff(np.concatenate(([0], (np.frombuffer(b, dtype=np.uint8) == 255).astype(np.int8), [0])))
    return [(int(s), int(t)) for s, t in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if t - s >= mn]


if __name__ == "__main__":
    built, base = (open(x, "rb").read() for x in sys.argv[1:3])
    mn = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x40000
    R = refs(base, int(sys.argv[4], 0) if len(sys.argv) > 4 else 0x160400)
    print(len(base), "bytes,", len(R), "references")
    for s, t in blank(built, mn):
        r = [x for x in R if s <= x[0] - 0x08000000 < t]
        edge = [s] + sorted({(x[0] - 0x08000000) & ~0xFFF for x in r}) + [t]
        gaps = sorted(((edge[i] + (0x1000 if i else 0), edge[i + 1]) for i in range(len(edge) - 1)), key=lambda g: g[0] - g[1])[:4]
        print(f"{0x08000000 + s:#x}-{0x08000000 + t:#x} {(t - s) / 1048576:.2f} MB, {len(r)} references", [(hex(v), hex(0x08000000 + o), k) for v, o, k in r[:5]],
              "widest clear:", [f"{0x08000000 + g[0]:#x}-{0x08000000 + g[1]:#x} {(g[1] - g[0]) / 1048576:.2f} MB" for g in gaps])
