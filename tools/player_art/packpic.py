"""Small pictures for a hack that is out of room (Unbound). Lossless; player_art.c (CMA_PACKED) draws them straight into VRAM.
An image table names a packed picture with the word 0xCB000000 | (address - 0x08000000) / 4 instead of a pointer; + 0x800000 =
the second kind.
  tile list   (walking frames) 1 bit per tile "not empty" (one word per 32 tiles), then those tiles. As fast as a plain copy.
  context     (64x64 battle pictures, less than half the LZ77 size) row by row, eight pixels of a tile at a time (empty tiles are
              left out): first "the same as the eight above?" (4 tables: did the row above say so? are those eight all the colour
              to the left?); if not, every pixel is the number of its colour in a list: the neighbours to the left, above, above
              right, above left, then the picture's other colours, the most frequent first (16 tables, the answers to "left =
              above? above = above left? above = above right? left = above left?"). Coded with tANS, 256 states.
      picture:  2 words tiles, 2 words colours (16 x 4 bits), then the bits (the first 8 = the start state), lowest bit first
      tables:   20 x 256 x u16: number | bits to read << 4 | next state << 8
              Up to most of a screen frame to unpack. The battle pictures it would be too slow for (ahead()) are LZ77 for the
              BIOS instead, under the same tag: their first word is LZ_HEAD, which no tile bits may be."""
import collections
import struct

PACK = 0xCB000000
CTX = 0x00800000
TABLES = 20
BASE = 0x08000000


def tag(addr, ctx=False):
    assert addr % 4 == 0 and BASE <= addr < BASE + 0x2000000, hex(addr)
    return PACK | (CTX if ctx else 0) | (addr - BASE) >> 2


def untag(v):
    """(address, context coded?) or None"""
    return (BASE + (v & 0x7FFFFF) * 4, bool(v & CTX)) if v >> 24 == PACK >> 24 else None


# ---- tile lists
def tiles(frame):
    t = [frame[i:i + 32] for i in range(0, len(frame), 32)]
    words = (len(t) + 31) // 32
    return b"".join(struct.pack("<I", sum(any(x) << i for i, x in enumerate(t[32 * w:32 * w + 32]))) for w in range(words)) + b"".join(x for x in t if any(x))


def untiles(b, o, size):
    n = size // 32
    words = (n + 31) // 32
    m, o, out = struct.unpack_from(f"<{words}I", b, o), o + 4 * words, []
    for t in range(n):
        if m[t >> 5] >> (t & 31) & 1:
            out.append(bytes(b[o:o + 32]))
            o += 32
        else:
            out.append(b"\0" * 32)
    return b"".join(out)


# ---- LZ77 (VRAM safe: never the byte before), the smallest there is
LZ_HEAD = 2048 << 8 | 0x10


def lz(d):
    n, best = len(d), []
    for i in range(n):                      # longest match at i: (length, distance)
        m, at, lo = 0, 0, max(0, i - 4096)
        while m < 18 and i + m < n:
            k = d.rfind(d[i:i + max(m + 1, 3)], lo, i - 2 + max(m + 1, 3))
            if k < 0 or i + max(m + 1, 3) > n:
                break
            m, at = max(m + 1, 3), i - k
        best.append((m, at))
    cost, take = [0] * (n + 1), [1] * n
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i + 1] + 9
        for m in range(3, best[i][0] + 1):
            if cost[i + m] + 17 < cost[i]:
                cost[i], take[i] = cost[i + m] + 17, m
    out, i = bytearray(struct.pack("<I", n << 8 | 0x10)), 0
    while i < n:
        flags, body = 0, b""
        for b in range(8):
            if i >= n:
                break
            m = take[i]
            if m > 1:
                flags |= 0x80 >> b
                body += bytes([(m - 3) << 4 | (best[i][1] - 1) >> 8, best[i][1] - 1 & 255])
            else:
                body += d[i:i + 1]
            i += m
        out += bytes([flags]) + body
    return bytes(out) + b"\0" * (-len(out) % 4)


def unlz(b, o):
    n, o, out = struct.unpack_from("<I", b, o)[0] >> 8, o + 4, bytearray()
    while len(out) < n:
        flags = b[o]
        o += 1
        for k in range(8):
            if len(out) >= n:
                break
            if flags & 0x80 >> k:
                m, at = (b[o] >> 4) + 3, ((b[o] & 15) << 8 | b[o + 1]) + 1
                assert at > 1
                o += 2
                for _ in range(m):
                    out.append(out[-at])
            else:
                out.append(b[o])
                o += 1
    return bytes(out)


# ---- context coded 64x64 pictures
def _rows(frame):
    """64 rows of 64 colours"""
    P = [[0] * 64 for _ in range(64)]
    for t in range(64):
        for y in range(8):
            r, x0 = P[(t >> 3) * 8 + y], (t & 7) * 8
            for x in range(4):
                v = frame[t * 32 + y * 4 + x]
                r[x0 + 2 * x], r[x0 + 2 * x + 1] = v & 15, v >> 4
    return P


def symbols(frame):
    """(tile bits, colour order, [(table, number)])"""
    P = _rows(frame)
    freq = collections.Counter(v for r in P for v in r)
    order = sorted(range(16), key=lambda c: (-freq[c], c))
    mask = [[any(any(P[ty * 8 + y][tx * 8:tx * 8 + 8]) for y in range(8)) for tx in range(8)] for ty in range(8)]
    out, up, same = [], [0] * 66, [1] * 8
    for y in range(64):
        row, m = P[y], mask[y >> 3]
        for t in range(8):
            if not m[t]:
                same[t] = 1
                continue
            x0 = 8 * t
            above, left = up[x0 + 1:x0 + 9], row[x0 - 1] if t else 0
            c, same[t] = 16 | same[t] | (above == [left] * 8) << 1, int(above == row[x0:x0 + 8])
            out.append((c, same[t]))
            if same[t]:
                continue
            for x in range(x0, x0 + 8):
                L, A, AL, AR = row[x - 1] if x else 0, up[x + 1], up[x], up[x + 2]
                v, k = row[x], 0
                if v != L:
                    k = 1
                    seen = {L}
                    for q in (A, AR, AL, *order):
                        if q in seen:
                            continue
                        if q == v:
                            break
                        seen.add(q)
                        k += 1
                out.append(((L == A) | (A == AL) << 1 | (A == AR) << 2 | (L == AL) << 3, k))
        up = [0] + row + [0]
    bits = sum(m[tx] << (ty * 8 + tx) for ty, m in enumerate(mask) for tx in range(8))
    return bits, order, out


def ahead(frame):
    """how many lines the unpacking of a battle picture stays ahead of the screen being drawn. It starts at line 164, the picture is
    drawn from line 48 of the next frame on, top down like the unpacking. The times are a fit to 965 measured ones (error < 2)."""
    bits, _, sy = symbols(frame)
    it, t, least = iter(sy), 8.0, 999.0
    for y in range(64):
        t += 0.554
        for tx in range(8):
            if not bits >> ((y >> 3) * 8 + tx) & 1:
                continue
            t += 0.0368
            if next(it)[1]:                 # the same eight as above
                continue
            t += 0.3218
            for _ in range(8):
                k = next(it)[1]
                t += (0.0056 + 0.01286 * k) if k else 0
        least = min(least, 112 + y - t)
    return least


def normalise(count):
    """16 counts -> 16 shares of 256, at least 1 for everything that comes up"""
    tot = sum(count) or 1
    p = [max(1, round(c * 256 / tot)) if c else 0 for c in count]
    if not any(p):
        p[0] = 256
    while sum(p) != 256:
        d = 1 if sum(p) < 256 else -1
        i = max((i for i in range(16) if p[i] and p[i] + d >= 1), key=lambda i: count[i] / p[i] * d)
        p[i] += d
    return p


class Model:
    """the tables, made from the pictures they are for"""

    def __init__(self, shares):
        self.shares, self.dec, self.enc = shares, [], []
        for p in shares:
            assert sum(p) == 256
            spread, pos = [0] * 256, 0
            for s in range(16):
                for _ in range(p[s]):
                    spread[pos] = s
                    pos = (pos + 163) & 255
            nxt, dec, enc = list(p), [], {}
            for st in range(256):
                s = spread[st]
                x = nxt[s]
                nxt[s] += 1
                nb = 8 - (x.bit_length() - 1)
                dec.append((s, nb, (x << nb) - 256))
                enc[s, x] = st
            self.dec.append(dec)
            self.enc.append(enc)

    @classmethod
    def of(cls, symbol_lists):
        n = [[0] * 16 for _ in range(TABLES)]
        for sy in symbol_lists:
            for c, k in sy:
                n[c][k] += 1
        return cls([normalise(c) for c in n])

    def table(self):
        return struct.pack(f"<{256 * TABLES}H", *(s | nb << 4 | b << 8 for d in self.dec for s, nb, b in d))

    def pack(self, frame):
        bits, order, sy = symbols(frame) if isinstance(frame, (bytes, bytearray)) else frame
        st, parts = 0, []                       # st: 0..255 stands for the state 256..511
        for c, k in reversed(sy):
            p, x, nb = self.shares[c][k], st + 256, 0
            while x >> nb >= 2 * p:
                nb += 1
            parts.append((x & (1 << nb) - 1, nb))
            st = self.enc[c][k, x >> nb]
        acc, at = st, 8
        for v, nb in reversed(parts):
            acc |= v << at
            at += nb
        data = acc.to_bytes((at + 7) // 8, "little")
        assert bits & 0xFFFFFFFF != LZ_HEAD
        return struct.pack("<QQ", bits, sum(c << 4 * i for i, c in enumerate(order))) + data + b"\0" * (-len(data) % 4)

    def battle(self, frame):
        """the packed picture for a battle: small if there is time for it"""
        return lz(frame) if ahead(frame) < 5 else self.pack(frame)

    def unpack(self, b, o):
        if struct.unpack_from("<I", b, o)[0] == LZ_HEAD:
            return unlz(b, o)
        bits, orders = struct.unpack_from("<QQ", b, o)
        order = [orders >> 4 * i & 15 for i in range(16)]
        n = sum(bits >> i & 1 for i in range(64)) * 72
        acc, at = int.from_bytes(b[o + 16:o + 24 + n], "little"), 8
        st, out, up, same = acc & 255, bytearray(2048), [0] * 66, [1] * 8

        def number(c):
            nonlocal st, at
            k, nb, base = self.dec[c][st]
            st = base + (acc >> at & (1 << nb) - 1)
            at += nb
            return k
        for y in range(64):
            row = [0] * 64
            for t in range(8):
                if not bits >> ((y >> 3) * 8 + t) & 1:
                    same[t] = 1
                    continue
                x0 = 8 * t
                above = up[x0 + 1:x0 + 9]
                same[t] = number(16 | same[t] | (above == [row[x0 - 1] if t else 0] * 8) << 1)
                if same[t]:
                    row[x0:x0 + 8] = above
                for x in range(x0, x0 + 8):
                    if not same[t]:
                        L, A, AL, AR = row[x - 1] if x else 0, up[x + 1], up[x], up[x + 2]
                        k = number((L == A) | (A == AL) << 1 | (A == AR) << 2 | (L == AL) << 3)
                        v = L
                        if k:
                            seen = {L}
                            for q in (A, AR, AL, *order):
                                if q in seen:
                                    continue
                                seen.add(q)
                                k -= 1
                                if not k:
                                    v = q
                                    break
                        row[x] = v
                    out[((y >> 3) * 8 + t) * 32 + (y & 7) * 4 + (x >> 1 & 3)] |= row[x] << 4 * (x & 1)
            up = [0] + row + [0]
        return bytes(out)

    @classmethod
    def from_table(cls, t):
        """the decoder alone, read out of a ROM"""
        m = cls.__new__(cls)
        w = struct.unpack(f"<{256 * TABLES}H", t)
        m.dec = [[(v & 15, v >> 4 & 15, v >> 8) for v in w[256 * c:256 * c + 256]] for c in range(TABLES)]
        return m


# ---- making room: a hack's own pictures, packed where they are named by image tables only
def ranges(iv):
    """[(start, end)] -> sorted, joined"""
    out = []
    for s, e in sorted(iv):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        elif e > s:
            out.append([s, e])
    return [tuple(x) for x in out]


def without(iv, cut):
    out, cut = [], ranges(cut)
    for s, e in ranges(iv):
        for a, b in cut:
            if b <= s or a >= e:
                continue
            if a > s:
                out.append((s, a))
            s = max(s, b)
            if s >= e:
                break
        if s < e:
            out.append((s, e))
    return out


class Repack:
    """pictures: {(address, size): [addresses of the image table entries that name it]}, all of them packed; pieces: blank runs
    [(start, end)] (addresses) that may be used too; battle: the keys of the battle pictures (a map's go in as tile lists). Afterwards self.pieces is what is left, self.report what undo() needs."""

    def __init__(self, rom, pictures, pieces, model=None, battle=()):
        self.rom, self.model = rom, model
        raw = {k: bytes(rom[k[0] - BASE:k[0] - BASE + k[1]]) for k in pictures}
        self.blank = ranges(pieces)
        for s, e in self.blank:
            assert bytes(rom[s - BASE:e - BASE]) == b"\xFF" * (e - s), hex(s)
        for (a, n), entries in pictures.items():
            for t in entries:
                assert struct.unpack_from("<IHH", rom, t - BASE) == (a, n, 0), hex(t)
        for a, n in pictures:
            rom[a - BASE:a - BASE + n] = b"\xFF" * n
        self.pieces = [list(x) for x in ranges([*self.blank, *((a, a + n) for a, n in pictures)])]
        self.table = self.put(model.table()) if model else 0
        done, moved = {}, []
        for k in sorted(pictures, key=lambda k: (-k[1], k[0])):
            f = raw[k], k in battle
            if f not in done:
                d = model.battle(f[0]) if f[1] else tiles(f[0])
                assert (model.unpack(d, 0) if f[1] else untiles(d, 0, k[1])) == f[0], hex(k[0])
                done[f] = tag(self.put(d), f[1])
            for t in pictures[k]:
                struct.pack_into("<I", rom, t - BASE, done[f])
            moved.append([k[0], k[1], done[f], pictures[k]])
        self.report = dict(blank=[list(x) for x in self.blank], moved=moved, table=self.table, pictures=len(done), before=sum(n for _, n in pictures))

    def put(self, d):
        """the smallest piece it fits into"""
        fit = [p for p in self.pieces if ((p[0] + 3) & ~3) + len(d) <= p[1]]
        assert fit, f"no room for {len(d)} bytes"
        p = min(fit, key=lambda p: p[1] - p[0])
        a = (p[0] + 3) & ~3
        self.rom[a - BASE:a - BASE + len(d)] = d
        p[0] = a + len(d)
        return a

    def windows(self, least=64):
        """what is left, for Unit's cfg"""
        w = [((s + 15) & ~15, e & ~15) for s, e in self.pieces]
        return [(s, e - s) for s, e in w if e - s >= least]


def picture(rom, v, size, table=0):
    """the raw picture an image table entry names"""
    t = untag(v)
    if not t:
        return bytes(rom[v - BASE:v - BASE + size])
    return Model.from_table(bytes(rom[table - BASE:table - BASE + 512 * TABLES])).unpack(rom, t[0] - BASE) if t[1] else untiles(rom, t[0] - BASE, size)


def undo(rom, rep):
    """the ROM before Repack, every picture unpacked from what is in it now"""
    b, m = bytearray(rom), None
    if rep["table"]:
        m = Model.from_table(bytes(rom[rep["table"] - BASE:rep["table"] - BASE + 512 * TABLES]))
    seen, raw = {}, []
    for a, n, v, entries in rep["moved"]:
        if (v, n) not in seen:
            o, ctx = untag(v)
            seen[v, n] = m.unpack(rom, o - BASE) if ctx else untiles(rom, o - BASE, n)
        raw.append((a, seen[v, n]))
        for t in entries:
            assert struct.unpack_from("<IHH", b, t - BASE) == (v, n, 0), hex(t)
            struct.pack_into("<I", b, t - BASE, a)
    for s, e in rep["blank"]:
        b[s - BASE:e - BASE] = b"\xFF" * (e - s)
    for a, d in raw:
        b[a - BASE:a - BASE + len(d)] = d
    for q in reversed(rep.get("pre", [])):          # changes the hack made before Repack (Soul Gold: tables written out)
        o, new, old = int(q["at"], 16) - BASE, bytes.fromhex(q["new"]), bytes.fromhex(q["old"])
        assert b[o:o + len(new)] == new, q["what"]
        b[o:o + len(old)] = old
    return bytes(b)
