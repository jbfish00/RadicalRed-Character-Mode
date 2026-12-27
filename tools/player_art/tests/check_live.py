"""Reads what live.lua (mode ow) recorded, i.e. the tiles in object memory, the palette and the sprite's shape, and compares
each record with the art, pixel by pixel.
check_live.py <report.json of the player art unit> <characters_manifest.json> <built.gba> <record file>.. --walk <image list>
              [--want N characters] [--off]
A record names the state and the number of the picture in the game's own animation list; exactly that picture of that
character, in his colours, mirrored or not, has to be there. Records of whole screens (battle back, town map,
Hall of Fame, Elite Four picture) and pictures of the card are compared with the art in the ROM; for
character 0 (Character Mode off, or linked) no character's picture may be there. --control: records of the
build without the feature; passes only if nothing of it is found. --off: records of Character Mode off, where no character's picture may be."""
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import player_art as pa  # noqa: E402
import static_check  # noqa: E402

ART = Path(__file__).resolve().parents[3] / "sprites"


def frames(b, n):
    return [b[i:i + n] for i in range(0, len(b), n)]


def on_card(png, tiles, pal):
    """is this 64x64 picture on the screenshot, every pixel of it?"""
    from PIL import Image
    im = Image.open(png).convert("RGB")
    px = im.load()
    rgb = [tuple((v >> s & 31) * 255 // 31 for s in (0, 5, 10)) for v in struct.unpack("<16H", pal[:32])]
    pts = []
    for y in range(64):
        for x in range(64):
            b = tiles[(y // 8 * 8 + x // 8) * 32 + y % 8 * 4 + x % 8 // 2]
            k = b >> 4 if x & 1 else b & 15
            if k:
                pts.append((x, y, rgb[k]))
    near = lambda a, b: all(abs(i - j) <= 8 for i, j in zip(a, b))
    return any(all(near(px[ox + x, oy + y], c) for x, y, c in pts) for oy in range(0, 97) for ox in range(100, 177) if near(px[ox + pts[0][0], oy + pts[0][1]], pts[0][2]))


def opt(k, d=None):
    if k not in sys.argv:
        return d
    i = sys.argv.index(k)
    sys.argv.pop(i)
    return sys.argv.pop(i)


def records(p):
    b, o = open(p, "rb").read(), 0
    while o < len(b):
        cid, n = struct.unpack_from("<HB", b, o)
        lab = b[o + 3:o + 3 + n].decode()
        a0, a1, a2, t = struct.unpack_from("<4H", b, o + 3 + n)
        o += 11 + n
        yield cid, lab, a0, a1, a2, b[o:o + 32], b[o + 32:o + 32 + t * 32]
        o += 32 + t * 32


def main():
    without = set((opt("--without") or "").split(",")) - {""}       # screens this hack does not have
    had = set((opt("--had") or "").split(",")) - {""}        # the build before showed these already
    want, wmap = int(opt("--want", "0")), json.loads(opt("--walk"))
    hero = opt("--hero")                                            # the character whose walking sheet is the game's own hero
    off, control = "--off" in sys.argv, "--control" in sys.argv
    sys.argv = [x for x in sys.argv if x not in ("--off", "--control")]
    rep, man, *files = sys.argv[1:]
    rep = json.load(open(rep))
    rep = rep.get("player_art", rep)
    names = [c["character"] for c in json.load(open(man))["characters"]]
    J = json.loads((ART / "player_art/player_art.json").read_text())
    stem, fam = dict(J["characters"]), rep["fam"]
    ST, SH = J["families"][fam]["states"], rep["shown"]
    cache, bad, hits, kinds = {}, [], Counter(), defaultdict(set)

    def art(name):
        if name not in cache:
            s = stem[name]
            w = ART / f"player_art/walk/{s}.4bpp"
            w = w if w.exists() else ART / f"ow_player/{s}.4bpp"
            d = w.read_bytes()
            cache[name] = (frames(d, len(d) // 18), w.with_suffix(".gbapal").read_bytes()[:32], frames(poses[name] or b"", 512))
        return cache[name]

    OWN = rep.get("own", {})            # characters the hack draws itself (player_art.py, cfg "own"): their pictures are in the ROM

    def pic(a, n, seen={}):
        """a picture an image table names"""
        if (a, n) not in seen:
            seen[a, n] = pa.packpic.picture(rom, a, n, rep["packed"]["table"]) if "packed" in rep else rom[a - pa.BASE:][:n]
        return seen[a, n]

    def rom_info(a):
        """the hack's own graphics info: its pictures (by number) and its colours"""
        n, im, tag, row = struct.unpack_from("<H", rom, a - pa.BASE + 6)[0], u32(a + 0x1C), struct.unpack_from("<H", rom, a - pa.BASE + 2)[0], rep["pal_table"]
        while struct.unpack_from("<H", rom, row - pa.BASE + 4)[0] != tag:
            row += 8
            assert row < rep["pal_table"] + 8 * 2048
        w, h = struct.unpack_from("<hh", rom, a - pa.BASE + 8)
        return lambda k: pic(u32(im + 8 * k), w * h // 2), rom[u32(row) - pa.BASE:][:32]

    def info_of(name, st):
        return u32(int(str(rep["defs"]["CMA_WALK"]), 0) + 4 * names.index(name)) if st == "walk" else OWN[name]["infos"][list(SH).index(st)]

    def picture(name, st, k):
        if name in OWN:
            return rom_info(info_of(name, st))[0](k)
        walk, _, pose = art(name)
        if st == "walk":
            return walk[wmap[k]]
        s, fr = SH[st]
        return pose[ST[s][0] + fr[k]]

    def u32(a):
        return struct.unpack_from("<I", rom, a - pa.BASE)[0]

    raw = rep.get("raw_pals")

    def colours_at(o):
        return rom[o:o + 32] if raw else pa.unlz(rom[o:o + 256])

    def backs(w):
        if (OWN.get(names[w - 1]) or {}).get("back"):
            im, col, n = OWN[names[w - 1]]["back"]
            return [pic(u32(im + 8 * k), 2048) for k in range(n)], pa.unlz(rom[col - pa.BASE:][:200])
        at = int(rep["data"]["backs"], 16) + 20 * (w - 1)
        q = int(rep["data"]["backpals"], 16) - pa.BASE + (32 if raw else 40) * (w - 1)
        return [pic(u32(at + 4 * k), 2048) if "packed" in rep else pa.unback(rom, u32(at + 4 * k)) for k in range(5)], colours_at(q)

    def front(w):
        o = OWN.get(names[w - 1])
        if o and o["fronts"][0]:            # the test's hero is the boy
            return tuple(pa.unlz(rom[a - pa.BASE:][:4096]) for a in o["fronts"][0])
        at = int(str(rep["defs"]["CMA_FRONTS"]), 0) + 8 * (w - 1)
        return pa.unlz(rom[u32(at) - pa.BASE:][:4096]), colours_at(u32(at + 4) - pa.BASE)

    def stage(im, row):
        """a map picture in the middle of a 64x64 one (player_art.c Stage)"""
        w, out = len(im) // 128, bytearray(2048)
        for i in range(4):
            o = ((row + i) * 8 + 4 - w // 2) * 32
            out[o:o + w * 32] = im[i * w * 32:][:w * 32]
        return bytes(out)

    def ride(name):
        """the pictures of the end credits"""
        if fam == "fr":
            run = [int(x) for x in rep["defs"]["CMA_RUNFRAMES"].split(",")]
            return {stage(rom_info(info_of(name, "walk"))[0](k) if name in OWN else art(name)[0][wmap[k]], 4) for k in run}
        return {stage(art(name)[2][ST["acro"][0] + k], 3) for k in (7, 2, 8)}

    def pale(p):
        return b"".join(struct.pack("<H", sum((c + (31 - c) * 3 // 8) << s for s in (0, 5, 10) for c in [v >> s & 31])) for v in struct.unpack("<16H", p))

    def icy(p):
        return b"".join(struct.pack("<H", max(0, (v & 31) - 5) | min(31, (v >> 5 & 31) + 3) << 5 | min(31, (v >> 10 & 31) + 16) << 10) for v in struct.unpack("<16H", p))

    HOOK = {"CMA_CreditsPal": "credits", "CMA_CreditsDetour": "credits", "CMA_CreditsPals": "credits", "CMA_PassHead": "pass", "CMA_SafariBack": "safari", "CMA_PartnerFront": "tag", "CMA_PlayerReflection": "refl", "CMA_SurfBlob": "hero-surf", "CMA_Emote": "hero-emote", "CMA_BirdOut": "hero-bird", "CMA_Still": "hero-arrow", "CMA_Unpack": "pass", "CMA_BattleFront": "tag"}
    EXTRA = {HOOK[h["sym"]] for h in rep["hooks"] if h["sym"] in HOOK} | ({"cable"} if any(h["sym"] == "CMA_CableCarHero" for h in rep["hooks"]) or any("cable car" in q["what"] for q in rep["patches"]) else set())
    n, got, throw = 0, {}, defaultdict(set)
    rom = Path(files.pop(0)).read_bytes()
    # the poses are put together from the ROM's data and must be the drawn ones (sprites/player_art/frames.json)
    poses = static_check.frames_of(static_check.Rom(rom), rep)
    pin = json.loads((ART / "player_art/frames.json").read_text())[fam]
    assert all(hashlib.sha1(poses[x]).hexdigest() == pin[x] for x in rep["names"] if poses[x] is not None), "the ROM's poses are not the drawn ones"
    for f in files:
        for q in sorted(Path(f).parent.glob(Path(f).name[:-4] + "_*_card.png")):
            m = re.fullmatch(r"(\d+)_(\d+)_card", q.stem[len(Path(f).stem) + 1:])
            if not m:
                continue
            n += 1
            rid, cid = int(m[1]), int(m[2])
            have = [w for w in ([cid] if cid else [names.index(x) + 1 for x in rep["names"]]) if on_card(q, *front(w))]
            if bool(have) != bool(rid):
                bad.append((cid, names[(cid or have[0]) - 1], "card", "his picture is not there" if rid else "a character's picture in the original's place"))
            hits["card"] += len(have)
            got[rid, "card"] = True
        for cid, lab, a0, a1, a2, pal, t in records(f):
            n += 1
            if lab.startswith("hero-") or lab == "plain":      # painted with the hero's own colours whoever is chosen; his reflection meanwhile
                own_pals = rep.get("hero_pals") or [int(rep["defs"][f"CMA_HEROPAL_{g}"], 16) for g in "MF"]
                want_pal = {rom[p - pa.BASE:][2:32] for p in own_pals} if lab != "plain" else {art(names[cid - 1])[1][2:]} if cid else None
                ok = want_pal is None or pal[2:] in want_pal
                hits[lab] += ok
                got[cid, lab] = True
                if not ok:
                    bad.append((cid, names[cid - 1], lab, "not the right colours"))
                continue
            if "." not in lab:          # a whole screen: one of its sprites has to be the character's
                got[cid, lab] = got.get((cid, lab), False)
                for name in ([names[cid - 1]] if cid else rep["names"]):
                    w = names.index(name) + 1
                    if lab == "back":
                        p, colours = backs(w)
                        ok = t in p and pal[2:] == colours[2:]
                        if cid and not ok:
                            bad.append((cid, name, lab, "a picture or colours that are not his"))
                        if ok:
                            throw[cid].add(p.index(t))
                            got[cid, lab] = throw[cid] == {p.index(x) for x in p}
                    elif lab == "credits":
                        colours = rom_info(info_of(name, "walk"))[1] if name in OWN else art(name)[1]
                        ok = t in ride(name) and pal[2:] == colours[2:]
                        if ok:
                            throw[cid, lab].add(t)
                            got[cid, lab] = throw[cid, lab] == ride(name)
                    elif lab == "safari":
                        p, colours = backs(w)
                        ok = t == p[0] and pal[2:] == colours[2:]
                    elif lab == "cable":
                        ok = t in art(name)[0] and pal[2:] == art(name)[1][2:]
                    elif lab == "refl":
                        ok = pal[2:] == pale(art(name)[1])[2:]
                        if cid and not ok:
                            bad.append((cid, name, lab, "not his pale colours"))
                    elif lab == "ice":              # expansion: the reflection on ice, worked out by the engine, of his picture on the bike
                        ok = pal[2:] == icy(art(name)[1])[2:] and t in art(name)[2]
                        if cid and not ok:
                            bad.append((cid, name, lab, "not his reflection"))
                    elif lab in ("map", "pass"):
                        r = rep["names"].index(name)
                        rec = pa.record_tail(rom, rep, r)
                        ok = t == rec[104:232] and pal[2:] == rec[74:104]
                    else:
                        g, colours = front(w)
                        ok = t == g[:len(t)] and (pal[2:] == colours[2:] or lab == "newgame")      # (R.O.W.E. colours the hero there by chance)
                    hits[lab] += ok
                    got[cid, lab] |= ok and lab not in ("back", "credits")
                    if ok and not cid:
                        bad.append((0, name, lab, "a character's picture in the original's place"))
                continue
            st, k, mirror = lab.split(".")
            k = int(k)
            if off:
                if any(t == picture(x, st, k) for x in names if x in rep["names"] and not (x == hero and st == "walk")):
                    bad.append((cid, lab, "a character's picture with Character Mode off"))
                continue
            name = names[cid - 1]
            what = [w for w, ok in (("picture", t == picture(name, st, k)), ("colours", pal[2:] == (rom_info(info_of(name, st))[1] if name in OWN else art(name)[1])[2:]),
                                    ("mirroring", int(mirror) == a1 >> 12 & 1)) if not ok]
            for w in what:
                bad.append((cid, name, lab, w))
            hits[st] += not what
            kinds[cid].add(lab)
    shapes = Counter(len(v) for v in kinds.values())
    for (cid, lab), ok in got.items():
        if cid and not ok:
            bad.append((cid, names[cid - 1], lab, "his picture(s) never turned up"))
    groups = [[v for c, v in kinds.items() if (names[c - 1] in OWN) == own] for own in (False, True)]       # the hack's own may have other animations
    if kinds and not off and any(g and any(v != g[0] for v in g) for g in groups):
        bad.append(("characters with different sets of pictures", dict(shapes)))
    m = len(set(kinds) | {c for c, _ in got})
    if want and m != want:
        bad.append((f"{m} characters, expected {want}",))
    print(n, "records,", m, "characters,", dict(shapes) or "", "right:", dict(hits))
    for x in bad[:12]:
        print("  BAD", *x)
    if control:                             # the same records of a build without the feature: nothing of it may be found
        seen = {lab.split(".")[0] for v in kinds.values() for lab in v} | {lab for _, lab in got}
        want = set(rep["shown"]) | {"walk", "back", "card", "map", "mugshot", "fame"} - without | EXTRA
        found = {k for k, v in hits.items() if v and k not in ("walk", "plain")}
        assert had <= found, f"--had {sorted(had - found)}: not so"
        found -= had
        ok = seen >= want and not found and hits["walk"]
        print("CONTROL:", "PASS, the build without the feature is recognised" if ok else f"FAIL, not looked at {sorted(want - seen)}, found {sorted(found)}")
        return not ok
    print("RESULT:", "FAIL" if bad or not n else "PASS", len(bad), "problems")
    return bool(bad or not n)


if __name__ == "__main__":
    sys.exit(main())
