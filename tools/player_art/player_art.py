"""Character Mode: puts the chosen character on every screen that shows the player (all GBA hacks share this file).

A hack's own build calls `Unit(rom, cfg).install()` on the finished ROM image (a bytearray). Everything new goes into
one blank window; the engine is changed at a handful of sites, each checked against the bytes it replaces. Without the
call the ROM is the release before it, byte for byte (every build has a CM_NO_PLAYERART control).

Data (../../sprites/player_art, made by game_plans/art_gaps_2026-12-25/gba_style):
  heads.bin        one record per character (heads, colours, town-map head)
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
  walk      [address of the character's walking info or 0], one per name; walk_frames: which of the 18 sheet frames each
            entry of its image table shows; pal_table: the overworld palette table those infos' tags are in
  shape32   (oam, subsprite tables) of a 32x32 overworld sprite
  backs     'tiles' (default) | 'lz' | None
  hooks     see Unit.hooks()"""
import hashlib
import json
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / "sprites/player_art"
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


def unback(b, a):
    """one battle picture out of a ROM (tile list or LZ77)"""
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


def bl(site, target):
    d = target - (site + 4)
    assert -0x400000 <= d < 0x400000, f"BL {site:#x} -> {target:#x} is too far"
    return struct.pack("<HH", 0xF000 | d >> 12 & 0x7FF, 0xF800 | d >> 1 & 0x7FF)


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
        raise SystemExit(f"player art: no window has room for {name} ({len(data)} bytes); used {[len(b) for b in self.blobs]}")

    def patch(self, a, old, new, what):
        o = a - BASE
        assert bytes(self.rom[o:o + len(old)]) == old, f"{what} at {a:#x}: {bytes(self.rom[o:o + len(old)]).hex()}, expected {old.hex()}"
        self.rom[o:o + len(new)] = new
        self.patches.append(dict(at=hex(a), old=old.hex(), new=new.hex(), what=what))

    # ---- data
    def records(self):
        heads = (ART / "heads.bin").read_bytes()
        assert len(heads) == REC * len(self.order)
        names = self.cfg["names"]
        have = [n for n in dict.fromkeys(names) if n in self.order and self.cfg["walk"][names.index(n)]]
        self.chars = have                                   # record number -> name
        assert len(have) < 255 and len(names) < 65536
        self.put("recno", bytes(have.index(n) + 1 if n in have else 0 for n in names))
        self.put("recs", b"".join(heads[self.order[n] * REC:][:REC] for n in have))
        fam = self.cfg["fam"]
        F = self.F = self.art["families"][fam]
        self.put("fam", (ART / f"poses_{fam}.bin").read_bytes())
        fix = (ART / f"fix_{fam}.bin").read_bytes()
        n, tot = F["frames"], len(self.order)
        T = struct.unpack_from(f"<{tot * n + 1}H", fix)
        E = struct.unpack_from(f"<{T[-1]}H", fix, 2 * len(T))
        t, e = [0], []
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
        infos = b""
        for name in self.chars:
            w = c["walk"][names.index(name)] - BASE
            walk = bytes(self.rom[w:w + 36])
            size, wd, ht = struct.unpack_from("<Hhh", walk, 6)
            assert (wd, ht) in ((16, 32), (32, 32)), (name, wd, ht)
            if size < 512:          # the game reserves tiles for this size once: a 32x32 frame must fit in
                self.patch(BASE + w + 6, struct.pack("<H", size), struct.pack("<H", 512), f"{name}: room for 32x32 frames")
            for s, (gids, src, state, frames) in enumerate(c["states"]):
                q = c["gfx_info"](src) - BASE
                x = bytearray(self.rom[q:q + 36])
                x[2:6] = walk[2:6]
                struct.pack_into("<Hhh", x, 6, 512, 32, 32)
                struct.pack_into("<II", x, 0x10, *c["shape32"])
                struct.pack_into("<I", x, 0x1C, tables[s])
                infos += x
        self.put("infos", infos)
        self.put("ids", b"".join(struct.pack("<HH", g, s) for g, s in ids) + b"\xFF\xFF\xFF\xFF")
        self.report.update(states=len(c["states"]), infos=len(self.chars) * len(c["states"]), fam=c["fam"],
                           shown={lab: [state, frames] for lab, (_, _, state, frames) in zip(c["labels"], c["states"])})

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
            fr = [self.put(f"walk_{p.stem}_{k}", d[k * fb:][:fb]) for k in range(18)]
            pal = self.put(f"walk_{p.stem}_pal", p.with_suffix(".gbapal").read_bytes()[:32])
            img = self.put(f"walk_{p.stem}_images", b"".join(struct.pack("<IHH", fr[k], fb, 0) for k in c["walk_frames"]))
            old = self.u32(info + 0x1C)
            for k in range(len(c["walk_frames"])):
                assert struct.unpack_from("<H", self.rom, old - BASE + 8 * k + 4)[0] == fb, (name, k)
            self.patch(info + 0x1C, struct.pack("<I", old), struct.pack("<I", img), f"{name}: corrected walking frames")
            tag, row = struct.unpack_from("<H", self.rom, info - BASE + 2)[0], c["pal_table"]
            while struct.unpack_from("<H", self.rom, row - BASE + 4)[0] != tag:
                row += 8
                assert row < c["pal_table"] + 8 * 2048, name
            self.patch(row, struct.pack("<I", self.u32(row)), struct.pack("<I", pal), f"{name}: corrected walking colours")
            self.report.setdefault("new_walks", []).append(name)

    def backs(self):
        kind = self.cfg.get("backs", "tiles")
        if not kind:
            return
        man = json.loads((ART / "backs/manifest.json").read_text())
        ptr, pal, seen, zero = [], b"", {}, self.put("nothing", b"\0" * 40)
        some = 0
        for n in self.cfg["names"]:
            if n not in man:
                ptr += [0] * 5
                pal += b"\0" * 40
                continue
            some += 1
            raw = (ART / f"backs/{man[n]['stem']}.4bpp").read_bytes()
            assert len(raw) == 10240, n
            for k in range(5):
                f = raw[k * 2048:][:2048]
                if f not in seen:
                    d = lz(f) if kind == "lz" else tile_list(f)
                    seen[f] = self.put(f"back_{len(seen)}", d)
                ptr.append(seen[f])
            pal += lz_stored((ART / f"backs/{man[n]['stem']}.gbapal").read_bytes()[:32])
        self.put("backs", struct.pack(f"<{len(ptr)}I", *ptr))
        self.put("backpals", pal)
        self.put("backimgs", b"".join(struct.pack("<IHH", TAG_BACK | k, 2048, 0) for k in range(5)))
        self.report.update(backs=some, back_frames=len(seen))

    # ---- code
    def veneer(self, name, fn):
        """runs the original: its first 8 bytes, then the rest of it (they must not depend on where they are)"""
        o = fn - BASE
        first = bytes(self.rom[o:o + 8])
        assert fn % 4 == 0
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
        self.records()
        self.overworld()
        self.new_walks()
        self.backs()
        old = {k: self.veneer(k, fn) for k, fn in c["call_original"].items()}
        at, F = self.at, self.F
        defs = dict(CMA_CHARS=len(c["names"]), CMA_RECNO=at["recno"], CMA_RECS=at["recs"], CMA_RECCOUNT=len(self.chars), CMA_FAM=at["fam"],
                    CMA_FAM_OWN=F["own"], CMA_FRAMES=F["frames"], CMA_FAMNO=("fr", "em").index(c["fam"]), CMA_FIX=at["fix"],
                    CMA_IDS=at["ids"], CMA_INFOS=at["infos"], CMA_STATES=len(c["states"]))
        if "backs" in at:
            defs.update(CMA_BACKS=at["backs"], CMA_BACKPALS=at["backpals"], CMA_BACKIMGS=at["backimgs"])
        defs.update({k: old[v[1:]] if isinstance(v, str) and v[:1] == "@" else v for k, v in c["defs"].items()})
        out = Path(c["out"])
        out.mkdir(parents=True, exist_ok=True)
        inc = out / f"{c['stem']}_playerart"
        inc.mkdir(exist_ok=True)
        (inc / "player_art_defs.h").write_text("".join(f"#define {k} {hex(v) if isinstance(v, int) else v}\n" for k, v in defs.items()))
        code = self.put("code", b"\0" * 0x1800, 16)          # room for the code; filled in below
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
        assert len(text) <= 0x1800, f"the code grew to {len(text):#x} bytes"
        for (win, size), blob in zip(c["windows"], self.blobs):
            if win <= code < win + size:
                blob[code - win:code - win + 0x1800] = text.ljust(0x1800, b"\0")
            self.rom[win - BASE:win - BASE + len(blob)] = blob
        self.hooks()
        self.report.update(windows=[[hex(w), s, len(b)] for (w, s), b in zip(c["windows"], self.blobs)], code_size=len(text), code_sha1=hashlib.sha1(text).hexdigest(), originals=self.origs, hooks=self.hooked, pal_table=c["pal_table"], offered=[n for n in c["offered"]], characters=len(self.chars), code=hex(code), patches=self.patches,
                           data={k: hex(v) for k, v in at.items() if not k.startswith(("back_", "walk_"))}, syms={k: hex(v) for k, v in syms.items()},
                           names=self.chars, defs={k: hex(v) if isinstance(v, int) else v for k, v in defs.items()})
        (inc / "report.json").write_text(json.dumps(self.report, indent=1, ensure_ascii=False))
        return self.report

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
                first = first or bytes(self.rom[fn - BASE:fn - BASE + 8])
                self.patch(fn, first, struct.pack("<HHI", 0x4B00, 0x4718, self.syms[sym] | 1), f"{sym} (function start)")
            elif h[0] == "word":
                self.patch(h[1], struct.pack("<I", h[2]), struct.pack("<I", self.syms[h[3]] | 1), f"{h[3]} (pointer)")
            elif h[0] == "call":
                _, home, sym, sites, homeold, *reg = h
                reg = reg[0] if reg else 3      # the register the stub may use (3, or 1 where r3 carries an argument)
                assert home % 4 == 0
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
    return bytes(b)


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


def fr_states(surf="surf"):
    """FireRed's player graphics ids: bike, surf, field move, fishing, VS Seeker, VS Seeker on the bike"""
    return [([1, 8], 1, "bike", NINE), ([2, 9], 2, surf, SURF), ([3, 10], 3, "item", NINE), ([4, 11], 4, "fish", FISH),
            ([5, 12], 5, "item", NINE)]


FR_LABELS = ["bike", "surf", "field", "fish", "seeker"]


def fr_hooks(near, dead):
    """near: five homes of 8 bytes in reach of the BL sites, dead: address -> their present bytes"""
    n = dict(zip(("sheet", "pal", "mugpal", "muggfx", "card"), near))
    sym = dict(sheet="CMA_IconSheet", pal="CMA_IconPal", mugpal="CMA_MugPal", muggfx="CMA_MugGfx", card="CMA_CardPic")
    return ([("jump", 0x08007610, "CMA_ProcessSpriteCopyRequests", FR_FIRST[0x08007610]),
             ("jump", FR_CALLS["back"], "CMA_SetTrainerBack", None), ("jump", FR_CALLS["lcp"], "CMA_LoadCompressedPalette", None),
             ("jump", FR_CALLS["dpt"], "CMA_DecompressPicFromTable", None)]
            + [("call", n[k], sym[k], [FR_SITES[k]], dead(n[k])) + ((1,) if k == "card" else ()) for k in n])
