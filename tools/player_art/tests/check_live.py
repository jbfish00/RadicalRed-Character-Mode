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
    want, wmap = int(opt("--want", "0")), json.loads(opt("--walk"))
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
            cache[name] = (frames(d, len(d) // 18), w.with_suffix(".gbapal").read_bytes()[:32], frames(poses[name], 512))
        return cache[name]

    def picture(name, st, k):
        walk, _, pose = art(name)
        if st == "walk":
            return walk[wmap[k]]
        s, fr = SH[st]
        return pose[ST[s][0] + fr[k]]

    def u32(a):
        return struct.unpack_from("<I", rom, a - pa.BASE)[0]

    def backs(w):
        at = int(rep["data"]["backs"], 16) + 20 * (w - 1)
        q = int(rep["data"]["backpals"], 16) - pa.BASE + 40 * (w - 1)
        return [pa.unback(rom, u32(at + 4 * k)) for k in range(5)], pa.unlz(rom[q:q + 40])

    def front(w):
        at = int(str(rep["defs"]["CMA_FRONTS"]), 0) + 8 * (w - 1)
        return tuple(pa.unlz(rom[u32(at + 4 * k) - pa.BASE:][:4096]) for k in (0, 1))

    n, got, throw = 0, {}, defaultdict(set)
    rom = Path(files.pop(0)).read_bytes()
    # the poses are put together from the ROM's data and must be the drawn ones (sprites/player_art/frames.json)
    poses = static_check.frames_of(static_check.Rom(rom), rep)
    pin = json.loads((ART / "player_art/frames.json").read_text())[fam]
    assert all(hashlib.sha1(poses[x]).hexdigest() == pin[x] for x in rep["names"]), "the ROM's poses are not the drawn ones"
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
                    elif lab == "map":
                        r = rep["names"].index(name)
                        rec = rom[int(rep["data"]["recs"], 16) - pa.BASE + r * pa.REC:][:pa.REC]
                        ok = t == rec[1640:1768] and pal[2:] == rec[1610:1640]
                    else:
                        g, colours = front(w)
                        ok = t == g[:len(t)] and pal[2:] == colours[2:]
                    hits[lab] += ok
                    got[cid, lab] |= ok and lab != "back"
                    if ok and not cid:
                        bad.append((0, name, lab, "a character's picture in the original's place"))
                continue
            st, k, mirror = lab.split(".")
            k = int(k)
            if off:
                if any(t == picture(x, st, k) for x in names if x in rep["names"]):
                    bad.append((cid, lab, "a character's picture with Character Mode off"))
                continue
            name = names[cid - 1]
            what = [w for w, ok in (("picture", t == picture(name, st, k)), ("colours", pal[2:] == art(name)[1][2:]),
                                    ("mirroring", int(mirror) == a1 >> 12 & 1)) if not ok]
            for w in what:
                bad.append((cid, name, lab, w))
            hits[st] += not what
            kinds[cid].add(lab)
    shapes = Counter(len(v) for v in kinds.values())
    for (cid, lab), ok in got.items():
        if cid and not ok:
            bad.append((cid, names[cid - 1], lab, "his picture(s) never turned up"))
    if kinds and not off and (len(shapes) != 1 or set(kinds[next(iter(kinds))]) != set.union(*kinds.values())):
        bad.append(("characters with different sets of pictures", dict(shapes)))
    m = len(set(kinds) | {c for c, _ in got})
    if want and m != want:
        bad.append((f"{m} characters, expected {want}",))
    print(n, "records,", m, "characters,", dict(shapes) or "", "right:", dict(hits))
    for x in bad[:12]:
        print("  BAD", *x)
    if control:                             # the same records of a build without the feature: nothing of it may be found
        seen = {lab.split(".")[0] for v in kinds.values() for lab in v} | {lab for _, lab in got}
        want = set(rep["shown"]) | {"walk", "back", "card", "map", "mugshot", "fame"}
        found = {k for k, v in hits.items() if v and k != "walk"}
        ok = seen >= want and not found and hits["walk"]
        print("CONTROL:", "PASS, the build without the feature is recognised" if ok else f"FAIL, not looked at {sorted(want - seen)}, found {sorted(found)}")
        return not ok
    print("RESULT:", "FAIL" if bad or not n else "PASS", len(bad), "problems")
    return bool(bad or not n)


if __name__ == "__main__":
    sys.exit(main())
