"""Character Mode: puts the chosen character on every screen that shows the player (all GBA hacks share this file).

A hack's own build calls `Unit(rom, cfg).install()` on the finished ROM image (a bytearray). Everything new goes into
one blank window; the engine is changed at a handful of sites, each checked against the bytes it replaces. Without the
call the ROM is the release before it, byte for byte (every build has a CM_NO_PLAYERART control).

Data (../../sprites/player_art, made by game_plans/art_gaps_2026-12-25/gba_style):
  heads.bin        one record per character (heads, colours, town-map head)
  heads_fr.json    {character: [[place in the record, value], ..]}: what differs for the FireRed poses
  poses_<fam>.bin  the shared bodies for FireRed ('fr') or Emerald ('em') poses
  fix_<fam>.bin    repaired pixels per character and frame
  backs/           five battle poses per character

cfg:
  fam       'fr' | 'em'
  offered   the names a player can pick
  names     character names, id 1 first (None or a name without art = that slot keeps the hack's pictures)
  windows   [(address, size)] of blank (0xFF) runs nothing points into (free_window.py); each piece goes to the first it fits
  out       folder for the compiled files, stem: their name
  defs      engine addresses and hack constants for player_art.c (CMA_..)
  states    [(graphics ids, info id to copy, pose state, [frames])], what each graphics id shows; labels: their names in the
            live test's records
  gfx_info  function id -> address of the hack's own ObjectEventGraphicsInfo
  walk      [address of the character's walking info or 0], one per name (walk_ids: their graphics ids, CFRU); walk_frames: which of the 18 sheet frames each
            entry of its image table shows; pal_table: the overworld palette table those infos' tags are in
  shape32   (oam, subsprite tables) of a 32x32 overworld sprite
  backs     'tiles' (default) | 'lz' | None
  own       optional, characters the hack itself draws in every state (Radical Red's wardrobe): name -> dict(infos=[address of the
            hack's graphics info per entry of `states`], back=(image table, palette, frames) or None, fronts=[per gender (picture,
            palette) or None]). Their pictures stay the hack's; `back` and `fronts` only tell the checks what to expect
  reflect   optional (Emerald, Ruby): the walking infos get this reflection tag and every state keeps its own; without it the
            game never loads a character's reflection
  heropal   optional (Emerald, Ruby): dict(table, ids, words) for what the game paints with palette 0 besides the hero: the table of
            object palettes, the two heroes' graphics ids and [(address, old value, symbol)] of the pointers to take over
  hero_pals optional (expansion): addresses of the heroes' own colours, where the engine itself paints things with them (for the live test)
  base      optional: the original game's ROM. Every place a call stub or a jump goes to must still hold ITS bytes, not only those of the build
            so far: an older part of the hack may have put a stub of its own there (ROWE 2, 2026-12-26)
  backanims optional: the throw as [(picture, ticks)], for games whose own throw has fewer than five pictures
  backanims2 optional (expansion): a third animation, for when the Pokemon already walks behind the player and is not thrown
  only_offered optional: no battle pictures for names a player cannot pick
  more_throws optional: how many animations the hack has after the throw (pokeemerald-expansion: 1, sending out a follower); they throw too
  move_loads optional: the functions of `call_original` may begin with loads of constants
  bytes     optional [(address, old, new, what)]
  raw_pals  optional (ROWE 2): the battle pictures' colours are stored uncompressed
  tables    optional (ROWE 2): function(unit) -> more defs; runs before the code is compiled, may `put` and `patch`
  packed    optional, for a ROM without room (Unbound): dict(repack=a packpic.Repack that has run on this ROM). The records, bodies and
            battle pictures are stored in packpic.py's formats and the hack's own packed pictures get drawn; `windows` can be many
  hooks     see Unit.hooks()"""
import hashlib
import json
import struct
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / "sprites/player_art"
sys.path.insert(0, str(HERE))
import packpic  # noqa: E402

REC = 1832
BASE = 0x08000000
TAG_POSE, TAG_BACK, TAG_WALK = 0xCA000000, 0xCA010000, 0xCA020000


def lz(data):
    """GBA LZ77 (type 0x10), safe for VRAM (no distance of 1)."""
    out, i, n, table = bytearray(struct.pack("<I", 0x10 | len(data) << 8)), 0, len(data), {}
    while i < n:
        flag = len(out)
        out.append(0)
        for bit in range(8):
            if i >= n:
                break
            best, dist = 0, 0
            for j in reversed(table.get(bytes(data[i:i + 3]), [])[-256:]):
                if i - j < 2:
                    continue
                if i - j > 4096:
                    break
                k = 3
                while k < 18 and i + k < n and data[j + k] == data[i + k]:
                    k += 1
                if k > best:
                    best, dist = k, i - j
                    if k == 18:
                        break
            step = best if best >= 3 and i + 3 <= n else 1
            if step > 1:
                out[flag] |= 0x80 >> bit
                out += bytes([(best - 3) << 4 | (dist - 1) >> 8, (dist - 1) & 255])
            else:
                out.append(data[i])
            for k in range(i, i + step):
                table.setdefault(bytes(data[k:k + 3]), []).append(k)
            i += step
    return bytes(out) + b"\0" * (-len(out) % 4)


class LzCache:
    """lz() of the battle pictures, kept in the build folder (packing 1,000 of them takes a minute, and every control build needs them)"""
    def __init__(self, out):
        self.path, self.have, self.new = Path(out) / "playerart_lz.cache", {}, False
        b, i = self.path.read_bytes() if self.path.exists() else b"", 0
        while i < len(b):
            n = struct.unpack_from("<I", b, i + 20)[0]
            self.have[b[i:i + 20]] = b[i + 24:i + 24 + n]
            i += 24 + n

    def __call__(self, raw):
        k = hashlib.sha1(b"lz 1" + raw).digest()
        if k not in self.have:
            self.have[k], self.new = lz(raw), True
        return self.have[k]

    def save(self):
        if self.new:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            t = self.path.with_suffix(f".{os.getpid()}")
            t.write_bytes(b"".join(k + struct.pack("<I", len(d)) + d for k, d in self.have.items()))
            os.replace(t, self.path)


def unlz(b):
    n, out, i = struct.unpack_from("<I", b)[0] >> 8, bytearray(), 4
    while len(out) < n:
        f, i = b[i], i + 1
        for bit in range(8):
            if len(out) >= n:
                break
            if f & 0x80 >> bit:
                v, i = b[i] << 8 | b[i + 1], i + 2
                for _ in range((v >> 12) + 3):
                    out.append(out[-(v & 0xFFF) - 1])
            else:
                out.append(b[i])
                i += 1
    return bytes(out)


def tile_list(frame):
    """64 bits "tile is not empty", then those tiles (player_art.c CMA_Tiles)."""
    t = [frame[i:i + 32] for i in range(0, 2048, 32)]
    m = [sum(any(t[32 * w + i]) << i for i in range(32)) for w in range(2)]
    assert not (m[0] & 255 == 0x10 and m[0] >> 8 == 2048), "looks like LZ data"
    return struct.pack("<II", *m) + b"".join(x for x in t if any(x))


def unback(b, a, table=0):
    """one battle picture out of a ROM (tile list or LZ77)"""
    if packpic.untag(a):
        return packpic.picture(b, a, 2048, table)
    o = a - BASE
    if struct.unpack_from("<I", b, o)[0] == 0x10 | 2048 << 8:
        return unlz(b[o:o + 4096])
    m, o, out = struct.unpack_from("<II", b, o), o + 8, b""
    for t in range(64):
        if m[t >> 5] >> (t & 31) & 1:
            out, o = out + b[o:o + 32], o + 32
        else:
            out += b"\0" * 32
    return bytes(out)


def box(pic):
    """a linear 32x32 picture -> ((first row, end, first word, end), the words in there)"""
    w = [struct.unpack_from("<4I", pic, 16 * y) for y in range(32)]
    ys, qs = [y for y in range(32) if any(w[y])], [q for q in range(4) if any(r[q] for r in w)]
    if not ys:
        return (0, 0, 0, 0), b""
    b = ys[0], ys[-1] + 1, qs[0], qs[-1] + 1
    return b, b"".join(struct.pack("<I", w[y][q]) for y in range(b[0], b[1]) for q in range(b[2], b[3]))


def boxes(pics):
    head, data = b"", b""
    for p in pics:
        b, d = box(p)
        head += struct.pack("<H4B", len(data) // 4, *b)
        data += d
    return head + b"\0" * (-len(head) % 4), data


def pack_record(rec):
    """player_art.c, CMA_PACKED: everything behind the heads, three boxes, their data"""
    h, d = boxes([rec[512 * k:][:512] for k in range(3)])
    return rec[1536:] + h + d


def pack_family(poses, F):
    """the frames' list, how many boxes, boxes (frames, then the things in front), data"""
    n = F["frames"] + F["nfront"]
    h, d = boxes([poses[F["bodies"] + 512 * k:][:512] for k in range(n)])
    return poses[:4 * F["frames"]] + struct.pack("<I", n) + h + d


def record_tail(rom, rep, r):
    """bytes 1536.. of a character's record, read out of a ROM"""
    at = int(rep["data"]["recs"], 16) - BASE
    at = struct.unpack_from("<I", rom, at + 4 * r)[0] - BASE if "packed" in rep else at + r * REC + 1536
    return bytes(rom[at:at + REC - 1536])


def fix_block(rom, rep, n):
    """the repaired pixels of all characters as fix_<fam>.bin has them (n frames), read out of a ROM"""
    at, N = int(rep["data"]["fix"], 16) - BASE, len(rep["names"])
    if "packed" not in rep:
        k = struct.unpack_from("<H", rom, at + 2 * N * n)[0]
        return bytes(rom[at:at + 2 * (N * n + 1) + 2 * k])
    t, e = [0], b""
    for q in range(N):
        o = struct.unpack_from("<I", rom, at + 4 * q)[0] - BASE
        x = struct.unpack_from(f"<{n + 1}H", rom, o)
        t += [t[-1] + v for v in x[1:]]
        e += bytes(rom[o + 2 * (n + 1):][:2 * x[n]])
    return struct.pack(f"<{len(t)}H", *t) + e


def info_at(rom, rep, r, s):
    """address of the graphics info of record r in state s"""
    at = int(rep["data"]["infos"], 16)
    n = len(rep["shown"])
    return struct.unpack_from("<I", rom, at - BASE + 4 * r)[0] + 36 * s if "packed" in rep else at + (r * n + s) * 36


def bl(site, target):
    d = target - (site + 4)
    assert -0x400000 <= d < 0x400000, f"BL {site:#x} -> {target:#x} is too far"
    return struct.pack("<HH", 0xF000 | d >> 12 & 0x7FF, 0xF800 | d >> 1 & 0x7FF)


def moved(rom, fn, size=8):
    """cfg move_loads: runs a function that starts in our code now. Its first 8 bytes may load constants (they come along), and no
    register is lost on the way back. At 8: push {r0, r1}, ldr r0, =rest, str r0, [sp, #4], pop {r0, pc}; at 16: rest, constants
    (hooked with a "jump4": 12 bytes, so everything lies 4 further on)"""
    code, pool = [], [(fn + size) | 1]
    for i, h in enumerate(struct.unpack_from(f"<{size // 2}H", rom, fn - BASE)):
        if h >> 11 == 9:
            pool.append(struct.unpack_from("<I", rom, ((fn + 2 * i + 4) & ~3) + 4 * (h & 255) - BASE)[0])
            h = h & 0xFF00 | (size + 8 + 4 * (len(pool) - 1) - ((2 * i + 4) & ~3)) // 4
        assert h >> 11 not in (0x14, 0x1C, 0x1E, 0x1F) and h >> 12 != 0xD and h >> 8 != 0x47, f"{fn:#x}: {h:#06x} cannot move"
        assert h >> 8 not in (0x44, 0x46) or (h & 0x78) != 0x78 and (h & 0x87) != 0x87, f"{fn:#x}: {h:#06x} uses pc"
        code.append(h)
    return struct.pack(f"<{size // 2 + 4}H", *code, 0xB403, 0x4801, 0x9001, 0xBD01) + struct.pack(f"<{len(pool)}I", *pool)


class Unit:
    def __init__(self, rom, cfg):
        self.rom, self.cfg, self.at, self.patches = rom, cfg, {}, []
        self.blobs = [bytearray() for _ in cfg["windows"]]
        self.art = json.loads((ART / "player_art.json").read_text())
        self.order = {n: i for i, (n, _) in enumerate(self.art["characters"])}
        self.stem = dict(self.art["characters"])
        self.report = {}

    # ---- helpers
    def u32(self, a):
        return struct.unpack_from("<I", self.rom, a - BASE)[0]

    def put(self, name, data, align=4):
        for (win, size), blob in zip(self.cfg["windows"], self.blobs):
            pad = -len(blob) % align
            if len(blob) + pad + len(data) <= size:
                blob += b"\0" * pad
                self.at[name] = win + len(blob)
                blob += data
                return self.at[name]
        raise SystemExit(f"player art: no window has room for {name} ({len(data)} bytes); the most room is {max(z - len(b) for (_, z), b in zip(self.cfg['windows'], self.blobs))} bytes")

    def patch(self, a, old, new, what):
        o = a - BASE
        assert bytes(self.rom[o:o + len(old)]) == old, f"{what} at {a:#x}: {bytes(self.rom[o:o + len(old)]).hex()}, expected {old.hex()}"
        self.rom[o:o + len(new)] = new
        self.patches.append(dict(at=hex(a), old=old.hex(), new=new.hex(), what=what))

    # ---- data
    def records(self):
        heads = bytearray((ART / "heads.bin").read_bytes())
        if self.cfg["fam"] == "fr":                                         # clothes set by eye for the FireRed poses only (2026-12-26); the other family's records stay as released
            for name, changes in json.loads((ART / "heads_fr.json").read_text()).items():
                for at, v in changes:
                    heads[self.order[name] * REC + at] = v
        heads = bytes(heads)
        assert len(heads) == REC * len(self.order)
        names = self.cfg["names"]
        have = [n for n in dict.fromkeys(names) if n in self.order and self.cfg["walk"][names.index(n)]]
        self.chars = have                                   # record number -> name
        assert len(have) < 255 and len(names) < 65536
        self.put("recno", bytes(have.index(n) + 1 if n in have else 0 for n in names))
        fam = self.cfg["fam"]
        F = self.F = self.art["families"][fam]
        poses = (ART / f"poses_{fam}.bin").read_bytes()
        if "packed" in self.cfg:
            self.put("recs", b"".join(struct.pack("<I", self.put(f"rec_{k}", pack_record(heads[self.order[n] * REC:][:REC]))) for k, n in enumerate(have)))
            self.put("fam", pack_family(poses[:F["own"]], F))
            shown = [n for n in self.art["own"][fam] if n in have and n not in self.cfg.get("own", {})]
            self.put("fam_own", b"".join(struct.pack("<I", packpic.tag(self.put(f"own_{n}_{k}", packpic.tiles(poses[F["own"] + (i * F["frames"] + k) * 512:][:512]))) if n in shown else 0)
                                         for i, n in enumerate(self.art["own"][fam]) for k in range(F["frames"])))
        else:
            self.put("recs", b"".join(heads[self.order[n] * REC:][:REC] for n in have))
            self.put("fam", poses)
        fix = (ART / f"fix_{fam}.bin").read_bytes()
        n, tot = F["frames"], len(self.order)
        T = struct.unpack_from(f"<{tot * n + 1}H", fix)
        E = struct.unpack_from(f"<{T[-1]}H", fix, 2 * len(T))
        t, e = [0], []
        if "packed" in self.cfg:            # a list per character
            ptr = []
            for q, name in enumerate(have):
                i = self.order[name] * n
                e = E[T[i]:T[i + n]]
                ptr.append(self.put(f"rec_fix{q}", struct.pack(f"<{n + 1 + len(e)}H", *(x - T[i] for x in T[i:i + n + 1]), *e)))
            self.put("fix", struct.pack(f"<{len(ptr)}I", *ptr))
            return
        for name in have:
            for k in range(n):
                i = self.order[name] * n + k
                e += E[T[i]:T[i + 1]]
                t.append(len(e))
        self.put("fix", struct.pack(f"<{len(t)}H", *t) + struct.pack(f"<{len(e)}H", *e))

    def overworld(self):
        """one graphics info per character and state; the walking infos get room for the bigger frames"""
        c, names = self.cfg, self.cfg["names"]
        tables, ids = [], []
        for s, (gids, src, state, frames) in enumerate(c["states"]):
            a, n = self.F["states"][state]
            assert all(f < n for f in frames), state
            tables.append(self.put(f"images_{s}", b"".join(struct.pack("<IHH", TAG_POSE | a + f, 512, 0) for f in frames)))
            ids += [(g, s) for g in gids]
        infos, own = b"", c.get("own", {})
        for name in self.chars:
            w = c["walk"][names.index(name)] - BASE
            walk = bytes(self.rom[w:w + 36])
            size, wd, ht = struct.unpack_from("<Hhh", walk, 6)
            assert (wd, ht) in ((16, 32), (32, 32)), (name, wd, ht)
            if "reflect" in c:
                self.patch(BASE + w + 4, walk[4:6], struct.pack("<H", c["reflect"]), f"{name}: has a reflection")
            if size < 512:          # the game reserves tiles for this size once: a 32x32 frame must fit in
                self.patch(BASE + w + 6, struct.pack("<H", size), struct.pack("<H", 512), f"{name}: room for 32x32 frames")
            for s, (gids, src, state, frames) in enumerate(c["states"]):
                if name in own:
                    q = own[name]["infos"][s] - BASE
                    infos += self.rom[q:q + 36]
                    continue
                q = c["gfx_info"](src) - BASE
                x = bytearray(self.rom[q:q + 36])
                x[2:4 if "reflect" in c else 6] = walk[2:4 if "reflect" in c else 6]
                x[0x0C] = x[0x0C] & 0xF0 | walk[0x0C] & 0x0F        # the palette slot: Light Platinum's hero has another one on the Acro Bike
                struct.pack_into("<Hhh", x, 6, 512, 32, 32)
                struct.pack_into("<II", x, 0x10, *c["shape32"])
                struct.pack_into("<I", x, 0x1C, tables[s])
                infos += x
        if "packed" in c:
            z = 36 * len(c["states"])
            infos = b"".join(struct.pack("<I", self.put(f"rec_info{k}", infos[k * z:][:z])) for k in range(len(self.chars)))
        self.put("infos", infos)
        self.put("ids", b"".join(struct.pack("<HH", g, s) for g, s in ids) + b"\xFF\xFF\xFF\xFF")
        self.report.update(states=len(c["states"]), infos=len(self.chars) * len(c["states"]), fam=c["fam"],
                           shown={lab: [state, frames] for lab, (_, _, state, frames) in zip(c["labels"], c["states"])})
        self.report.update(info_from=[c["gfx_info"](src) for _, src, _, _ in c["states"]], shape32=list(c["shape32"]))
        if own:
            self.report["own"] = own
        if "hero_pals" in c:
            self.report["hero_pals"] = c["hero_pals"]
        if "reflect" in c:
            self.report["reflect"] = [c["reflect"]] + [struct.unpack_from("<H", self.rom, c["gfx_info"](src) - BASE + 4)[0] for _, src, _, _ in c["states"]]

    def new_walks(self):
        """walking sheets corrected after a hack's own overworld block was laid out (sprites/player_art/walk: Ash's side
        view, Steven's hair): new frames and colours here, two pointers there"""
        c = self.cfg
        for p in sorted((ART / "walk").glob("*.4bpp")):
            name = next(n for n, st in self.stem.items() if st == p.stem)
            if name not in self.chars:
                continue
            info = c["walk"][c["names"].index(name)]
            size, wd, ht = struct.unpack_from("<Hhh", self.rom, info - BASE + 6)
            d, fb = p.read_bytes(), wd * ht // 2
            assert len(d) == 18 * fb, (name, wd, ht)
            if "packed" in c:
                fr = [packpic.tag(self.put(f"walk_{p.stem}_{k}", packpic.tiles(d[k * fb:][:fb]))) for k in range(18)]
            else:
                fr = [self.put(f"walk_{p.stem}_{k}", d[k * fb:][:fb]) for k in range(18)]
            pal = self.put(f"walk_{p.stem}_pal", p.with_suffix(".gbapal").read_bytes()[:32])
            img = self.put(f"walk_{p.stem}_images", b"".join(struct.pack("<IHH", fr[k], fb, 0) for k in c["walk_frames"]))
            old = self.u32(info + 0x1C)
            for k in range(len(c["walk_frames"])):
                assert struct.unpack_from("<H", self.rom, old - BASE + 8 * k + 4)[0] == fb, (name, k)
            self.patch(info + 0x1C, struct.pack("<I", old), struct.pack("<I", img), f"{name}: corrected walking frames")
            tag, row = struct.unpack_from("<H", self.rom, info - BASE + 2)[0], c["pal_table"]
            if "pal_rows" in c:         # a list of pointers by tag, from tag pal_rows on, instead of the engine's table
                row += 4 * (tag - c["pal_rows"])
            while "pal_rows" not in c and struct.unpack_from("<H", self.rom, row - BASE + 4)[0] != tag:
                row += 8
                assert row < c["pal_table"] + 8 * 2048, name
            self.patch(row, struct.pack("<I", self.u32(row)), struct.pack("<I", pal), f"{name}: corrected walking colours")
            self.report.setdefault("new_walks", []).append(name)
            self.report["walk_frames"] = list(c["walk_frames"])

    def backs(self):
        kind = self.cfg.get("backs", "tiles")
        if not kind:
            return
        man = json.loads((ART / "backs/manifest.json").read_text())
        ptr, pal, seen, zero = [], b"", {}, self.put("nothing", b"\0" * 40)
        some = 0
        packed = LzCache(self.cfg["out"]) if kind == "lz" else None
        for n in self.cfg["names"]:
            if n not in man or self.cfg.get("only_offered") and n not in self.cfg["offered"]:
                ptr += [0] * 5
                pal += b"\0" * (32 if self.cfg.get("raw_pals") else 40)
                continue
            some += 1
            raw = (ART / f"backs/{man[n]['stem']}.4bpp").read_bytes()
            assert len(raw) == 10240, n
            for k in range(5):
                f = raw[k * 2048:][:2048]
                if f not in seen:
                    if "packed" in self.cfg:
                        m = self.cfg["packed"]["repack"].model          # none: tile lists, three times as big, drawn in time
                        seen[f] = packpic.tag(self.put(f"back_{len(seen)}", m.battle(f) if m else packpic.tiles(f)), bool(m))
                    else:
                        d = packed(f) if kind == "lz" else tile_list(f)
                        seen[f] = self.put(f"back_{len(seen)}", d)
                ptr.append(seen[f])
            q = (ART / f"backs/{man[n]['stem']}.gbapal").read_bytes()[:32]
            pal += q if self.cfg.get("raw_pals") else lz_stored(q)
        if packed:
            packed.save()
        self.put("backs", struct.pack(f"<{len(ptr)}I", *ptr))
        self.put("backpals", pal)
        self.put("backimgs", b"".join(struct.pack("<IHH", TAG_BACK | k, 2048, 0) for k in range(5)))
        if "backanims" in self.cfg:         # anim 0: standing, anim 1: the throw
            q = self.put("backanim_cmds", struct.pack("<HHHH", 0, 0, 0xFFFF, 0) + b"".join(struct.pack("<HH", k, t) for k, t in self.cfg["backanims"]) + struct.pack("<HH", 0xFFFF, 0))
            three = b""
            if "backanims2" in self.cfg:
                three = struct.pack("<I", self.put("backanim_cmds2", b"".join(struct.pack("<HH", k, t) for k, t in self.cfg["backanims2"]) + struct.pack("<HH", 0xFFFF, 0)))
            self.put("backanims", struct.pack("<II", q, q + 8) + (three or struct.pack("<I", q + 8) * self.cfg.get("more_throws", 0)))
        if self.cfg.get("only_offered"):
            self.report["only_offered"] = True
        if self.cfg.get("more_throws"):
            self.report["more_throws"] = self.cfg["more_throws"]
        self.report.update(backs=some, back_frames=len(seen), **({"raw_pals": True} if self.cfg.get("raw_pals") else {}))

    # ---- code
    def veneer(self, name, fn):
        """runs the original: its first 8 bytes, then the rest of it (they must not depend on where they are)"""
        o = fn - BASE
        first = bytes(self.rom[o:o + 8])
        assert fn % 4 == 0
        if self.cfg.get("move_loads"):
            a = self.put(f"orig_{name}", moved(self.rom, fn, 12 if any(h[0] == "jump4" and h[1] == fn for h in self.cfg["hooks"]) else 8))
            self.origs[name] = (hex(a), hex(fn))
            return a
        for h in struct.unpack("<4H", first):
            assert h >> 11 not in (0x09, 0x14, 0x1C, 0x1E, 0x1F) and h >> 12 != 0xD and h >> 8 != 0x47, f"{name}: {h:#06x} cannot move"
        a = self.put(f"orig_{name}", first + struct.pack("<HHHHHHI", 0xB408, 0x4B02, 0x469C, 0xBC08, 0x4760, 0x46C0, (fn + 8) | 1))
        self.origs[name] = (hex(a), hex(fn))
        return a

    def install(self):
        c = self.cfg
        for win, size in c["windows"]:
            assert win % 16 == 0 and size % 16 == 0 and bytes(self.rom[win - BASE:win - BASE + size]) == b"\xFF" * size, f"window {win:#x} is not blank"
        self.origs = {}
        if c.get("move_loads"):
            self.report["move_loads"] = True
        room = c.get("code_room", 0x1800)
        early = self.put("code", b"\0" * room, 16) if "packed" in c else 0       # while there still is a piece that big
        if "pal_rows" in c:
            self.report["pal_rows"] = c["pal_rows"]
        self.records()
        self.overworld()
        self.new_walks()
        self.backs()
        more = c["tables"](self) if "tables" in c else {}
        old = {k: self.veneer(k, fn) for k, fn in c["call_original"].items()}
        at, F = self.at, self.F
        defs = dict(CMA_CHARS=len(c["names"]), CMA_RECNO=at["recno"], CMA_RECS=at["recs"], CMA_RECCOUNT=len(self.chars), CMA_FAM=at["fam"],
                    CMA_FAM_OWN=F["own"], CMA_FRAMES=F["frames"], CMA_FAMNO=("fr", "em").index(c["fam"]), CMA_FIX=at["fix"],
                    CMA_IDS=at["ids"], CMA_INFOS=at["infos"], CMA_STATES=len(c["states"]))
        if "backs" in at:
            defs.update(CMA_BACKS=at["backs"], CMA_BACKPALS=at["backpals"], CMA_BACKIMGS=at["backimgs"])
        if "packed" in c:
            defs.update(CMA_PACKED=1, CMA_PACKTAB=c["packed"]["repack"].table, CMA_FAM_OWN=at["fam_own"])
            self.report["packed"] = c["packed"]["repack"].report
        if "heropal" in self.cfg:
            h, by = self.cfg["heropal"], {}
            for k in range(200):
                data, tag = struct.unpack_from("<IH", self.rom, h["table"] - BASE + 8 * k)
                if not data:
                    break
                by[tag] = data
            for g, gid in zip("MF", h["ids"]):
                defs[f"CMA_HEROPAL_{g}"] = by[struct.unpack_from("<H", self.rom, self.cfg["gfx_info"](gid) - BASE + 2)[0]]
        if "backanims" in at:
            defs["CMA_BACKANIMS"] = at["backanims"]
        defs.update(more)
        defs.update({k: old[v[1:]] if isinstance(v, str) and v[:1] == "@" else v for k, v in c["defs"].items()})
        if "CMA_WALK" not in defs:          # a hack without a list of its walking infos
            defs["CMA_WALK"] = self.put("walkinfos", struct.pack(f"<{len(c['walk'])}I", *c["walk"]))
        if "walk_ids" in c:                 # CFRU: the walking picture's graphics id per name
            defs["CMA_WALKIDS"] = self.put("walkids", struct.pack(f"<{len(c['walk_ids'])}H", *c["walk_ids"]))
        out = Path(c["out"])
        out.mkdir(parents=True, exist_ok=True)
        final = out / f"{c['stem']}_playerart"
        final.mkdir(exist_ok=True)
        inc = out / f"{c['stem']}_playerart.{os.getpid()}"        # moved to `final` when done: several builds run at once
        inc.mkdir()
        (inc / "player_art_defs.h").write_text("".join(f"#define {k} {hex(v) if isinstance(v, int) else v}\n" for k, v in defs.items()))
        code = early or self.put("code", b"\0" * room, 16)          # room for the code; filled in below
        o, elf, binf = inc / "player_art.o", inc / "player_art.elf", inc / "player_art.bin"
        subprocess.run(["arm-none-eabi-gcc", "-c", "-mthumb", "-mcpu=arm7tdmi", "-O2", "-ffreestanding", "-fno-builtin", "-fno-pic", "-fno-toplevel-reorder", "-fno-strict-aliasing",
                        "-Wall", "-Werror", "-Wno-unused", f"-I{inc}", str(HERE / "player_art.c"), "-o", str(o)], check=True)
        libgcc = subprocess.run(["arm-none-eabi-gcc", "-mthumb", "-mcpu=arm7tdmi", "-print-libgcc-file-name"], check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(["arm-none-eabi-ld", "-Ttext", hex(code), "-e", "0", str(o), libgcc, "-o", str(elf)], check=True)
        sec = subprocess.run(["arm-none-eabi-size", "-A", str(elf)], check=True, capture_output=True, text=True).stdout
        assert not any(int(ln.split()[1]) for ln in sec.splitlines() if ln.split()[:1] and ln.split()[0] in (".data", ".bss")), "the code wants RAM"
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", "--only-section=.text", "--only-section=.rodata*", str(elf), str(binf)], check=True)
        syms = {}
        for ln in subprocess.run(["arm-none-eabi-nm", str(elf)], check=True, capture_output=True, text=True).stdout.splitlines():
            p = ln.split()
            if len(p) == 3 and p[1] in "tT":
                syms[p[2]] = int(p[0], 16)
        self.syms = syms
        text = binf.read_bytes()
        assert len(text) <= room, f"the code grew to {len(text):#x} bytes"
        for (win, size), blob in zip(c["windows"], self.blobs):
            if win <= code < win + size:
                blob[code - win:code - win + room] = text.ljust(room, b"\0")
            self.rom[win - BASE:win - BASE + len(blob)] = blob
        self.hooks()
        for a, o, n, what in c.get("bytes", []):
            self.patch(a, o, n, what)
        self.report.update(windows=[[hex(w), s, len(b)] for (w, s), b in zip(c["windows"], self.blobs)], code_size=len(text), code_sha1=hashlib.sha1(text).hexdigest(), originals=self.origs, hooks=self.hooked, pal_table=c["pal_table"], offered=[n for n in c["offered"]], characters=len(self.chars), code=hex(code), patches=self.patches,
                           data={k: hex(v) for k, v in at.items() if not k.startswith(("back_", "walk_", "rec_", "own_"))}, syms={k: hex(v) for k, v in syms.items()},
                           names=self.chars, defs={k: hex(v) if isinstance(v, int) else v for k, v in defs.items()})
        (inc / "report.json").write_text(json.dumps(self.report, indent=1, ensure_ascii=False))
        for x in inc.iterdir():
            os.replace(x, final / x.name)
        inc.rmdir()
        return self.report

    def untouched(self, a, n, what):
        b = self.cfg.get("base")
        assert b is None or bytes(self.rom[a - BASE:a - BASE + n]) == bytes(b[a - BASE:a - BASE + n]), f"{what} at {a:#x}: the original game's bytes are gone"

    def hooks(self):
        """cfg['hooks']: ('jump', function, symbol, expected first bytes or None)   the function starts in our code instead
                         ('word', address, old value, symbol)                       a pointer
                         ('call', near home, symbol, [(site, old target)])          BL sites through a small stub at `near home`; + register"""
        self.hooked = []
        for h in self.cfg["hooks"]:
            self.hooked.append(dict(kind=h[0], at=hex(h[1]), sym=h[3] if h[0] == "word" else h[2]))
            if h[0] == "jump":
                _, fn, sym, first = h
                assert fn % 4 == 0
                self.untouched(fn, 8, sym)
                first = first or bytes(self.rom[fn - BASE:fn - BASE + 8])
                self.patch(fn, first, struct.pack("<HHI", 0x4B00, 0x4718, self.syms[sym] | 1), f"{sym} (function start)")
            elif h[0] == "jump4":       # for a function with four arguments or more: r3 stays. push {r0, r1}, ldr r0, =ours, str r0, [sp, #4], pop {r0, pc}
                assert h[1] % 4 == 0
                self.patch(h[1], h[3] or bytes(self.rom[h[1] - BASE:h[1] - BASE + 12]), struct.pack("<4HI", 0xB403, 0x4801, 0x9001, 0xBD01, self.syms[h[2]] | 1), f"{h[2]} (function start)")
            elif h[0] == "word":
                self.patch(h[1], struct.pack("<I", h[2]), struct.pack("<I", self.syms[h[3]] | 1), f"{h[3]} (pointer)")
            elif h[0] == "call":
                _, home, sym, sites, homeold, *reg = h
                reg = reg[0] if reg else 3      # the register the stub may use (3, or 1 where r3 carries an argument)
                assert home % 4 == 0
                self.untouched(home, 8, sym)
                self.patch(home, homeold, struct.pack("<HHI", 0x4800 | reg << 8, 0x4700 | reg << 3, self.syms[sym] | 1), f"{sym} (stub)")
                self.hooked[-1]["calls"] = [hex(x) for x, _ in sites]
                for site, target in sites:
                    self.patch(site, bl(site, target), bl(site, home), f"{sym} (call)")
            else:
                raise SystemExit(h[0])


def off_view(rom, report):
    """the ROM without this unit: must be the CM_NO_PLAYERART build, byte for byte"""
    b = bytearray(rom)
    for q in reversed(report["patches"]):
        o, new, old = int(q["at"], 16) - BASE, bytes.fromhex(q["new"]), bytes.fromhex(q["old"])
        assert b[o:o + len(new)] == new, q
        b[o:o + len(old)] = old
    for win, size, used in report["windows"]:
        o = int(win, 16) - BASE
        b[o:o + used] = b"\xFF" * used
    return packpic.undo(b, report["packed"]) if "packed" in report else bytes(b)


def lz_stored(b):
    """32 colours' bytes as LZ77 without compression, always 40 bytes"""
    assert len(b) == 32
    return struct.pack("<I", 0x10 | 32 << 8) + b"".join(b"\0" + b[i:i + 8] for i in range(0, 32, 8))


# ---------------------------------------------------------------- FireRed engine addresses (pret pokefirered; the kit's
# vanilla-derived hacks, Radical Red and Unbound keep these functions where FireRed has them)
FR = dict(
    CMA_FLAGGET=0x0806E6D0, CMA_VARGET=0x0806E568, CMA_CPUSET=0x081E3B64, CMA_LZVRAM=0x081E3B6C, CMA_LZWRAM=0x081E3B70,
    CMA_REQ_GO=0x02021840, CMA_REQ_COUNT=0x02021841, CMA_REQS=0x02021844, CMA_GFXID_T="u8",
    CMA_BATTLETYPE=0x02022B4C, CMA_LINKBATTLE=2, CMA_GMAIN=0x030030F0, CMA_SB2=0x0300500C, CMA_LINKED=0x03003F64,
    CMA_TEMPLATE=0x020244DC, CMA_BACKANIMS=0x08239F44, CMA_BACKPALS_OLD=0x08239FD4,
    CMA_FRONTPIC_M=0x0823957C + 135 * 8, CMA_FRONTPIC_F=0x0823957C + 136 * 8,
    CMA_FRONTPAL_M=0x08239A1C + 135 * 8, CMA_FRONTPAL_F=0x08239A1C + 136 * 8,
    CMA_LSS=0x080086DC, CMA_LSP=0x08008928, CMA_MUGPAL=0x0800EC5C, CMA_MUGGFX=0x0800EC00, CMA_CARDPIC=0x0810C330, CMA_ICONS=1)
FR_CALLS = dict(back=0x0803F864, lcp=0x080703A8, dpt=0x0800EC8C)
FR_FIRST = {0x08007610: bytes.fromhex("f0b5134800780028"), 0x0803F864: None, 0x080703A8: None, 0x0800EC8C: None}
FR_SITES = dict(sheet=(0x080C42AC, 0x080086DC), pal=(0x080C42B2, 0x08008928), mugpal=(0x0808388A, 0x0800EC5C), muggfx=(0x08083896, 0x0800EC00), card=(0x0808B934, 0x0810C330))
FISH, NINE, SURF = list(range(12)), list(range(9)), [0, 1, 2, 0, 0, 1, 1, 2, 2, 0, 1, 2]


def fr_states(surf="surf", vsbike=False):
    """FireRed's player graphics ids: bike, surf, field move, fishing, VS Seeker, VS Seeker on the bike (vsbike=True; labels then
    FR_LABELS + ["vsbike"])"""
    return [([1, 8], 1, "bike", NINE), ([2, 9], 2, surf, SURF), ([3, 10], 3, "item", NINE), ([4, 11], 4, "fish", FISH),
            ([5, 12], 5, "item", NINE)] + ([([6, 13], 6, "vsbike", list(range(6)))] if vsbike else [])


FR_LABELS = ["bike", "surf", "field", "fish", "seeker"]


def fr_credits(walk_frames):
    """defs for the hero who runs across the end credits (six pictures of 8 ticks; frames 16, 11, 17 = running to the left)"""
    return dict(CMA_LOADPAL=0x080703EC, CMA_TILESTART=0x08008804, CMA_CREDPAL_M=0x08410E10, CMA_CREDPAL_F=0x08411BF8, CMA_CREDTAG=0x2000,
                CMA_RUNFRAMES=",".join(str(walk_frames.index(k)) for k in (16, 16, 11, 17, 17, 11)))


def fr_hooks(near, dead, credits=None):
    """near: five homes of 8 bytes in reach of the BL sites, dead: address -> their present bytes; credits: a sixth home, for the end
    credits (then the defs need fr_credits too)"""
    n = dict(zip(("sheet", "pal", "mugpal", "muggfx", "card"), near))
    sym = dict(sheet="CMA_IconSheet", pal="CMA_IconPal", mugpal="CMA_MugPal", muggfx="CMA_MugGfx", card="CMA_CardPic")
    return ([("jump", 0x08007610, "CMA_ProcessSpriteCopyRequests", FR_FIRST[0x08007610]),
             ("jump", FR_CALLS["back"], "CMA_SetTrainerBack", None), ("jump", FR_CALLS["lcp"], "CMA_LoadCompressedPalette", None),
             ("jump", FR_CALLS["dpt"], "CMA_DecompressPicFromTable", None)]
            + [("call", n[k], sym[k], [FR_SITES[k]], dead(n[k])) + ((1,) if k == "card" else ()) for k in n]
            + ([("call", credits, "CMA_CreditsPal", [(0x080F4A3C, 0x080703EC)], dead(credits))] if credits else []))


# ---------------------------------------------------------------- Emerald engine addresses (pret pokeemerald)
EM = dict(
    CMA_FLAGGET=0x0809D790, CMA_VARGET=0x0809D694, CMA_CPUSET=0x082E7084, CMA_LZVRAM=0x082E708C, CMA_LZWRAM=0x082E7090,
    CMA_REQ_GO=0x02021834, CMA_REQ_COUNT=0x02021835, CMA_REQS=0x02021838, CMA_GFXID_T="u8",
    CMA_BATTLETYPE=0x02022FEC, CMA_LINKBATTLE=0x02000002, CMA_GMAIN=0x030022C0, CMA_SB2=0x03005D90, CMA_LINKED=0x03003124,
    CMA_SPEECH_LO=0x0802F6B0, CMA_SPEECH_HI=0x08032654,       # main_menu.o: the new game's first scene (the old save is still in memory there)
    CMA_TEMPLATE=0x0202499C, CMA_BACKPALS_OLD=0x08305D8C, CMA_FRONTPALS=0x0830593C,
    CMA_FRONTPIC_M=0x08305654 + 71 * 8, CMA_FRONTPIC_F=0x08305654 + 72 * 8, CMA_FRONTPAL_M=0x0830593C + 71 * 8, CMA_FRONTPAL_F=0x0830593C + 72 * 8,
    CMA_LSS=0x080084F8, CMA_LSP=0x08008744, CMA_MUGPAL=0x080345C0, CMA_MUGGFX=0x08034564, CMA_ICONS=1,
    CMA_PARTNER=0x0805DF38, CMA_MONGFX=0x020244D4, CMA_POSITIONS=0x02024076, CMA_LCSP=0x0803458C,
    CMA_LOADPAL=0x080A1938, CMA_TILESTART=0x08008620, CMA_PALSLOT=0x08008804, CMA_LSPS=0x08008790, CMA_PASSHEAD=0x08034530,
    CMA_PLTT=0x02037714, CMA_WEATHERPAL=0x080ABE18, CMA_SPRITES=0x02020630, CMA_SURFBLOB_OLD=0x08155658, CMA_EMOTE_OLD=0x080B4724,
    CMA_BIRDOUT_OLD=0x080B957C, CMA_BIRDIN_OLD=0x080B963C, CMA_BIRDNPC_OLD=0x080B9128, CMA_CRUMBLE_OLD=0x081BEAD8, CMA_REFLECTED_OLD=0x081540A8,
    CMA_GFXTABLE=0x08505620, CMA_RIVAL_M=101, CMA_RIVAL_F=106, CMA_CREDTAG=1002, CMA_BICYCLETAG=1001, CMA_BICYCLESIZE=0x1000, CMA_RIDE=0)
EM_CALLS = dict(back=0x0806A12C, lcp=0x080A18F4, dpt=0x080345F0, reflect=0x0808E9C8)
EM_NEAR = dict(        # what the stub calls, its BL sites, the function they called
    sheet=("CMA_IconSheet", [0x08124318], 0x080084F8), pal=("CMA_IconPal", [0x0812431E], 0x08008744),
    mugpal=("CMA_MugPal", [0x080B5E9E], 0x080345C0), muggfx=("CMA_MugGfx", [0x080B5EAA], 0x08034564),
    partner=("CMA_PartnerFront", [0x0805B686], 0x0805DF38), credits=("CMA_CreditsPals", [0x08176B72, 0x08176BEC], 0x08008790),
    head=("CMA_PassHead", [0x080C6AF4], 0x08034530))
EM_PROCESS = 0x0800742C
EM_THROW = [(1, 20), (2, 6), (3, 6), (4, 24), (0, 1)]       # FireRed's throw
EXP_SLIDE = [(0, 9), (1, 9), (3, 24), (3, 24), (0, 50)]     # expansion's for FireRed's heroes: nothing is thrown
EM_CABLECAR = (0x085CDBE4, bytes([100, 105]), bytes([0, 89]), "the cable car shows the hero's own walking picture")
EM_HEROPAL = dict(table=0x0850BBC8, ids=(0, 89), words=[     # callbacks of what is painted with palette 0
    (0x0850CBD8, 0x08155659, "CMA_SurfBlob"), (0x0850CC70, 0x08007429, "CMA_Still"), (0x085507C8, 0x080B4725, "CMA_Emote"),
    (0x080B9504, 0x080B957D, "CMA_BirdOut"), (0x080B955C, 0x080B963D, "CMA_BirdIn"), (0x080B9120, 0x080B9129, "CMA_BirdNpc"),
    (0x08617E48, 0x081BEAD9, "CMA_Crumble"), (0x08617E74, 0x081BEAD9, "CMA_Crumble"), (0x08153F88, 0x081540A9, "CMA_Reflected")])
UNDER = [0, 1, 2, 0, 0, 1, 1, 2, 2]
RIDE_SURF = [0, 2, 4, 0, 0, 2, 2, 4, 4, 1, 3, 5]


def em_states():
    """Emerald's player graphics ids: Mach Bike, Acro Bike, surf, dive, field move, fishing, watering, decorating"""
    return [([1, 90], 1, "acro", NINE), ([63, 91], 63, "acro", list(range(27))), ([2, 92], 2, "surf", RIDE_SURF), ([111, 112], 111, "under", UNDER),
            ([3, 93], 3, "field", list(range(5))), ([137, 138], 137, "fish", FISH), ([191, 192], 191, "water", [0, 2, 4, 1, 1, 3, 3, 5, 5]),
            ([193, 194], 193, "deco", [0])]


EM_LABELS = ["mach", "acro", "surf", "dive", "field", "fish", "water", "deco"]


def em_hooks(near, dead):
    """near: the first of seven homes of 8 bytes in reach of the BL sites, dead: address -> their present bytes"""
    return ([("jump", EM_PROCESS, "CMA_ProcessSpriteCopyRequests", bytes.fromhex("f0b5134800780028")),
             ("jump", EM_CALLS["back"], "CMA_SetTrainerBack", None), ("jump", EM_CALLS["lcp"], "CMA_LoadCompressedPalette", None),
             ("jump", EM_CALLS["dpt"], "CMA_DecompressPicFromTable", None), ("jump", EM_CALLS["reflect"], "CMA_PlayerReflection", None)]
            + [("call", near + 8 * k, sym, [(x, old) for x in sites], dead(near + 8 * k)) for k, (sym, sites, old) in enumerate(EM_NEAR.values())]
            + [("word", a, old, sym) for a, old, sym in EM_HEROPAL["words"]])


# ---------------------------------------------------------------- Ruby engine addresses (pret pokeruby; all of these functions
# are Ruby's own, at Ruby's places, in Light Platinum). The pictures' order is Emerald's: fam 'em', em_states()
RS = dict(
    CMA_FLAGGET=0x08069340, CMA_VARGET=0x08069254, CMA_CPUSET=0x081E07EC, CMA_LZVRAM=0x081E07F0, CMA_LZWRAM=0x081E07F4,
    CMA_REQ_GO=0x030028F0, CMA_REQ_COUNT=0x030024DC, CMA_REQS=0x030024E0, CMA_GFXID_T="u8",
    CMA_BATTLETYPE=0x020239F8, CMA_LINKBATTLE=2, CMA_GMAIN=0x03001770, CMA_SPEECH_LO=0x080096C4, CMA_SPEECH_HI=0x0800B858, CMA_INBATTLE=0x03001770 + 0x43D, CMA_SB2=0x02024EA4, CMA_SB2_FIXED=1, CMA_LINKED=0x03002FA4,
    CMA_TEMPLATE=0x02024E8C, CMA_BACKPALS_OLD=0x081ECAFC,
    CMA_FRONTPIC_M=0x081EC53C, CMA_FRONTPIC_F=0x081EC53C + 8, CMA_FRONTPAL_M=0x081EC7D4, CMA_FRONTPAL_F=0x081EC7D4 + 8,
    CMA_LSS=0x080022A8, CMA_LSP=0x08002600, CMA_MUGPAL=0x0800D2D8, CMA_MUGGFX=0x0800D27C, CMA_ICONS=1,
    CMA_LOADPAL=0x08073A58, CMA_TILESTART=0x08002480, CMA_PALSLOT=0x080026C0, CMA_LSPS=0x0800264C,
    CMA_PLTT=0x0202EAC8, CMA_WEATHERPAL=0x0807D78C, CMA_SPRITES=0x02020004, CMA_SURFBLOB_OLD=0x08127F7C, CMA_EMOTE_OLD=0x080848E0,
    CMA_BIRDOUT_OLD=0x08089018, CMA_BIRDIN_OLD=0x080890D8, CMA_BIRDNPC_OLD=0x08088BC4, CMA_REFLECTED_OLD=0x081269E0,
    CMA_GFXTABLE=0x0836DC58, CMA_RIVAL_M=101, CMA_RIVAL_F=106, CMA_CREDTAG=1002, CMA_BICYCLETAG=1001, CMA_BICYCLESIZE=0x1000, CMA_RIDE=0)
RS_CALLS = dict(back=0x0803C5A0, lcp=0x08073A14, dpt=0x0800D308, reflect=0x0805BF2C)
RS_NEAR = dict(
    sheet=("CMA_IconSheet", [0x080FBD44], 0x080022A8), pal=("CMA_IconPal", [0x080FBD4A], 0x08002600),
    mugpal=("CMA_MugPal", [0x080859EE], 0x0800D2D8), muggfx=("CMA_MugGfx", [0x080859FA], 0x0800D27C),
    credits=("CMA_CreditsPals", [0x08144F78, 0x08144FF4], 0x0800264C), card=("CMA_CardGfx", [0x08085A72], 0x0800D244))
RS_PROCESS = 0x08001214
RS_CABLECAR = (0x08401D88, bytes([100, 105]), bytes([0, 89]), "the cable car shows the hero's own walking picture")
RS_HEROPAL = dict(table=0x0837377C, ids=(0, 89), words=[
    (0x0837473C, 0x08127F7D, "CMA_SurfBlob"), (0x083747D4, 0x08001211, "CMA_Still"), (0x0839B524, 0x080848E1, "CMA_Emote"),
    (0x08088FA0, 0x08089019, "CMA_BirdOut"), (0x08088FF8, 0x080890D9, "CMA_BirdIn"), (0x08088BBC, 0x08088BC5, "CMA_BirdNpc"),
    (0x081268C0, 0x081269E1, "CMA_Reflected")])


def rs_hooks(near, dead):
    """near: the first of six homes of 8 bytes in reach of the BL sites, dead: address -> their present bytes"""
    return ([("jump", RS_PROCESS, "CMA_ProcessSpriteCopyRequests", None), ("jump", RS_CALLS["back"], "CMA_SetTrainerBack", None),
             ("jump", RS_CALLS["lcp"], "CMA_LoadCompressedPalette", None), ("jump", RS_CALLS["dpt"], "CMA_DecompressPicFromTable2", None),
             ("jump", RS_CALLS["reflect"], "CMA_PlayerReflection", None)]
            + [("call", near + 8 * k, sym, [(x, old) for x in sites], dead(near + 8 * k)) for k, (sym, sites, old) in enumerate(RS_NEAR.values())]
            + [("word", a, old, sym) for a, old, sym in RS_HEROPAL["words"]])
