"""Player art, without running the game: reads everything back out of a built ROM.
static_check.py <built.gba> <report.json> <control.gba> <characters_manifest.json> [--tamper]     (exit status 0 = all right)
  1. the ROM minus this unit's own bytes is the CM_NO_PLAYERART build, byte for byte
  2. every character's poses, put together by player_art.c itself (compiled for the PC) from the ROM's data, have the pinned
     fingerprints (sprites/player_art/frames.json), and his colours are his walking picture's
  3. five battle pictures and their colours per character = sprites/player_art/backs
  4. graphics infos, image tables, id list; walking infos have room for 32x32
  5. every hook lands on the function it is meant for; the code is player_art.c compiled now
  6. every character that can be picked has art and a front picture
--tamper: damages copies of the ROM in nine places; each has to be caught by the check that owns it."""
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import player_art as pa  # noqa: E402

B = pa.BASE


class Rom:
    def __init__(self, b):
        self.b = b

    def u32(self, a):
        return struct.unpack_from("<I", self.b, a - B)[0]

    def u16(self, a):
        return struct.unpack_from("<H", self.b, a - B)[0]

    def at(self, a, n):
        return bytes(self.b[a - B:a - B + n])


_exe = {}


def compose(rom, D, n_rec, fam, F, rep, packed=False):
    """every pose of every record in the ROM, drawn by player_art.c"""
    if "x" not in _exe:
        _exe["d"] = tempfile.TemporaryDirectory()
        _exe["x"] = _exe["d"].name + "/host"
        subprocess.run(["gcc", "-O2", "-w", *(["-DCMA_PACKED"] if packed else []), "-o", _exe["x"], str(HERE.parent / "host_test.c")], check=True)
    t, n = Path(_exe["d"].name), F["frames"]
    (t / "h").write_bytes(b"".join(rom.at(rom.u32(D["recs"] + 4 * r), 2048) for r in range(n_rec)) if packed else rom.at(D["recs"], n_rec * pa.REC))
    (t / "p").write_bytes(rom.at(D["fam"], F["own"]))
    (t / "f").write_bytes(pa.fix_block(rom.b, rep, n))
    return subprocess.run([_exe["x"], str(t / "h"), str(t / "p"), str(("fr", "em").index(fam)), str(n), str(t / "f")], check=True, capture_output=True).stdout


def frames_of(rom, rep):
    """name -> every pose of the character as one block, from the data in the ROM"""
    D = {k: int(v, 16) for k, v in rep["data"].items()}
    fam, have = rep["fam"], rep["names"]
    F = json.loads((pa.ART / "player_art.json").read_text())["families"][fam]
    packed = "packed" in rep
    out, n, res = compose(rom, D, len(have), fam, F, rep, packed), F["frames"], {}
    for r, name in enumerate(have):
        own = pa.record_tail(rom.b, rep, r)[32 + 13 + ("fr", "em").index(fam)]
        if own and packed:          # none stored = the hack has its own pictures of him (rep["own"])
            tags = [rom.u32(D["fam_own"] + 4 * ((own - 1) * n + k)) for k in range(n)]
            res[name] = b"".join(pa.packpic.picture(rom.b, v, 512) for v in tags) if any(tags) else None
            continue
        res[name] = rom.at(D["fam"] + F["own"] + (own - 1) * n * 512, n * 512) if own else out[r * n * 512:][:n * 512]
    return res


def check(b, rep, control, names, offered, quiet=False):
    rom, bad = Rom(b), []
    D = {k: int(v, 16) for k, v in rep["data"].items()}
    df = {k: int(v, 0) if isinstance(v, str) and v[:2] == "0x" and "," not in v else v for k, v in rep["defs"].items()}
    art, fam, have = json.loads((pa.ART / "player_art.json").read_text()), rep["fam"], rep["names"]
    F, stem = art["families"][fam], dict(art["characters"])
    # 1
    try:
        if pa.off_view(b, rep) != control:
            o = pa.off_view(b, rep)
            bad.append((1, "without the unit the ROM is not the control build", hex(B + next(i for i in range(len(o)) if o[i] != control[i]))))
    except AssertionError as e:
        bad.append((1, "a patched site does not hold what the report says", str(e)[:120]))
    # 2
    pin = json.loads((pa.ART / "frames.json").read_text())[fam]
    poses, n = frames_of(rom, rep), F["frames"]
    for r, name in enumerate(have):
        tail = pa.record_tail(b, rep, r)
        if name not in rep.get("own", {}) if poses[name] is None else hashlib.sha1(poses[name]).hexdigest() != pin[name]:
            bad.append((2, name, "poses"))
        w = names.index(name)
        if rom.at(D["recno"] + w, 1)[0] != r + 1:
            bad.append((2, name, "record number"))
        info = rom.u32(df["CMA_WALK"] + 4 * w)
        row, tag = rep["pal_table"], rom.u16(info + 2)
        if "pal_rows" in rep:       # pointers by tag
            row += 4 * (tag - rep["pal_rows"])
        while "pal_rows" not in rep and rom.u16(row + 4) not in (tag, 0x11FF):
            row += 8
        own = rep.get("own", {}).get(name)      # the hack draws this one itself
        if "pal_rows" not in rep and rom.u16(row + 4) != tag or not own and rom.at(rom.u32(row) + 2, 30) != tail[74:104]:
            bad.append((2, name, "colours are not the walking picture's"))
        # 4
        if rom.u16(info + 6) != 512:
            bad.append((4, name, "no room for 32x32 frames in the walking info"))
        if "reflect" in rep and rom.u16(info + 4) != rep["reflect"][0]:
            bad.append((4, name, "no reflection"))
        for s, (lab, (state, frames)) in enumerate(rep["shown"].items()):
            x = pa.info_at(b, rep, r, s)
            if own:
                if rom.at(x, 36) != rom.at(own["infos"][s], 36) or rom.at(x + 2, 2) != rom.at(info + 2, 2):
                    bad.append((4, name, lab, "graphics info is not the hack's own"))
                continue
            if rom.at(x + 2, 2) != rom.at(info + 2, 2) or rom.u16(x + 4) != (rep["reflect"][1 + s] if "reflect" in rep else rom.u16(info + 4)) or rom.at(x + 6, 6) != struct.pack("<3H", 512, 32, 32) or rom.u32(x + 0x1C) != D[f"images_{s}"]:
                bad.append((4, name, lab, "graphics info"))
            h = rep["info_from"][s]             # everything else is the hero's: flags, way of moving, animations; the shapes are the 32x32 ones
            if rom.at(x, 2) != rom.at(h, 2) or rom.at(x + 0xD, 3) != rom.at(h + 0xD, 3) or rom.at(x + 0x10, 8) != struct.pack("<2I", *rep["shape32"]) or rom.at(x + 0x18, 4) != rom.at(h + 0x18, 4) or rom.at(x + 0x20, 4) != rom.at(h + 0x20, 4):
                bad.append((4, name, lab, "graphics info: shapes, animations or flags"))
    for s, (lab, (state, frames)) in enumerate(rep["shown"].items()):
        want = b"".join(struct.pack("<IHH", pa.TAG_POSE | F["states"][state][0] + k, 512, 0) for k in frames)
        if rom.at(D[f"images_{s}"], len(want)) != want:
            bad.append((4, lab, "image table"))
    for name in rep.get("new_walks", []):       # the corrected walking sheets
        d, img = (pa.ART / f"walk/{stem[name]}.4bpp").read_bytes(), rom.u32(rom.u32(df["CMA_WALK"] + 4 * names.index(name)) + 0x1C)
        fb, table = len(d) // 18, rep["packed"]["table"] if "packed" in rep else 0
        for i, k in enumerate(rep["walk_frames"]):
            p = rom.u32(img + 8 * i)
            try:
                got = pa.packpic.picture(rom.b, p, fb) if "packed" in rep else rom.at(p, fb)
            except IndexError:
                got = None
            if got != d[k * fb:][:fb]:
                bad.append((2, name, f"walking picture {i}"))
    # 3
    if "backs" in D:
        man, table = json.loads((pa.ART / "backs/manifest.json").read_text()), rep["packed"]["table"] if "packed" in rep else 0
        for w, name in enumerate(names):
            if name not in man or rep.get("only_offered") and name not in offered:
                continue
            raw = (pa.ART / f"backs/{man[name]['stem']}.4bpp").read_bytes()
            for k in range(5):
                p = rom.u32(D["backs"] + 4 * (5 * w + k))
                try:
                    got = pa.unback(rom.b, p, table)
                except IndexError:              # damaged LZ data
                    got = None
                if got != raw[k * 2048:][:2048]:
                    bad.append((3, name, f"battle picture {k}"))
            if (rom.at(D["backpals"] + 32 * w, 32) if rep.get("raw_pals") else pa.unlz(rom.at(D["backpals"] + 40 * w, 40))) != (pa.ART / f"backs/{man[name]['stem']}.gbapal").read_bytes()[:32]:
                bad.append((3, name, "battle colours"))
    if "backanims" in D:                # standing = picture 0; the throw shows all five and ends
        a = [rom.u32(D["backanims"] + 4 * k) for k in (0, 1)]
        if any(rom.u32(D["backanims"] + 8 + 4 * k) != a[1] for k in range(rep.get("more_throws", 0))):
            bad.append((3, "the other ways to throw"))
        throw = [struct.unpack("<HH", rom.at(a[1] + 4 * k, 4)) for k in range(6)]
        if rom.at(a[0], 6) != b"\0\0\0\0\xff\xff" or sorted(k for k, _ in throw[:5]) != list(range(5)) or throw[5][0] != 0xFFFF or not all(t for _, t in throw[:5]):
            bad.append((3, "the throw's order"))
        if "backanim_cmds2" in D:       # the game asks for a third one
            q = [struct.unpack("<HH", rom.at(D["backanim_cmds2"] + 4 * k, 4)) for k in range(6)]
            if rom.u32(D["backanims"] + 8) != D["backanim_cmds2"] or q[:5] != pa.EXP_SLIDE or q[5][0] != 0xFFFF:
                bad.append((3, "the third animation"))
    # 5
    syms = {k: int(v, 16) for k, v in rep["syms"].items()}
    for h in rep["hooks"]:
        site = int(h["at"], 16)
        dest = (rom.u32(site) if h["kind"] == "word" else rom.u32(site + 8) if h["kind"] == "jump4" and rom.at(site, 8) == bytes.fromhex("03b40148019001bd") else rom.u32(site + 4) if rom.at(site, 4) in (bytes.fromhex("004b1847"), bytes.fromhex("00490847"), bytes.fromhex("00480047"), bytes.fromhex("004c2047"), bytes.fromhex("004f3847")) else 0)
        if dest != syms[h["sym"]] | 1:
            bad.append((5, h["sym"], "hook"))
        for c in h.get("calls", []):
            if rom.at(int(c, 16), 4) != pa.bl(int(c, 16), site):
                bad.append((5, h["sym"], "call", c))
    for v in rep["originals"].values():
        a, fn = int(v[0], 16), int(v[1], 16)
        if rep.get("move_loads"):
            want = pa.moved(control, fn, 12 if any(h["kind"] == "jump4" and int(h["at"], 16) == fn for h in rep["hooks"]) else 8)
            if rom.at(a, len(want)) != want:
                bad.append((5, "the way back into the original function", v[0]))
        elif rom.at(a, 8) != control[fn - B:fn - B + 8] or rom.u32(a + 20) != fn + 9 or rom.at(a + 8, 12) != bytes.fromhex("08b4024b9c4608bc6047c046"):
            bad.append((5, "the way back into the original function", v[0]))
    if hashlib.sha1(rom.at(int(rep["code"], 16), rep["code_size"])).hexdigest() != rep["code_sha1"]:
        bad.append((5, "the code is not the compiled file"))
    # 6
    for name in offered:
        w = names.index(name)
        if name not in have:
            bad.append((6, name, "can be picked but has no poses"))
        if "backs" in D and not rom.u32(D["backs"] + 20 * w):
            bad.append((6, name, "no battle back"))
        if "CMA_FRONTS" in df and not rom.u32(df["CMA_FRONTS"] + 8 * w):
            bad.append((6, name, "no front picture"))
    if not quiet:
        print(f"{len(have)} characters x {n} poses, {len(offered)} can be picked, {len(rep['hooks'])} hooks, {len(rep['patches'])} changed places")
        for x in bad[:12]:
            print("  BAD", *x)
    return bad


def main():
    a = [x for x in sys.argv[1:] if x != "--tamper"]
    b, control = Path(a[0]).read_bytes(), Path(a[2]).read_bytes()
    rep = json.load(open(a[1]))
    rep = rep.get("player_art", rep)
    man = json.load(open(a[3]))["characters"]
    names = [c["character"] for c in man]
    offered = [c["character"] for c in man if not c["hidden"]]
    assert offered == rep["offered"], "the build offers other characters than the manifest"
    bad = check(b, rep, control, names, offered)
    print("RESULT:", "FAIL" if bad else "PASS")
    if "--tamper" not in sys.argv or bad:
        return bool(bad)
    D = {k: int(v, 16) - B for k, v in rep["data"].items()}
    u = lambda o: struct.unpack_from("<I", b, o)[0]
    nr = len(rep["names"])
    word = next((h for h in rep["hooks"] if h["kind"] == "word"), rep["hooks"][0])
    call = next((h for h in rep["hooks"] if h.get("calls")), None)
    back0, packed = u(D["backs"]) if "backs" in D else None, "packed" in rep
    if back0 is not None:
        back0 = (pa.packpic.untag(back0) or (back0,))[0] - B
    nf = json.loads((pa.ART / "player_art.json").read_text())["families"][rep["fam"]]["frames"]
    tail = lambda r: u(D["recs"] + 4 * r) - B if packed else D["recs"] + r * pa.REC + 1536
    T = [("a pixel of a head", 2, tail(nr // 2) + (296 + 20 + 60 if packed else 512 + 200 - 1536), None),
         ("a clothing colour", 2, tail(nr // 3) + 16 * ("fr", "em").index(rep["fam"]) + 12, None),
         ("a repaired pixel", 2, (max((u(D["fix"] + 4 * r) - B for r in range(nr)), key=lambda o: struct.unpack_from("<H", b, o + 2 * nf)[0]) + 2 * nf + 3 if packed else D["fix"] + 2 * (nr * nf + 1) + 1), None),
         ("a graphics info's colours", 4, pa.info_at(b, rep, 1, 1) - B + 2, None),
         ("an image table", 4, D["images_1"] + 8, None),
         ("a hook", 5, int(word["at"], 16) - B + (0 if word["kind"] == "word" else 4), None),
         ("a byte somewhere else", 1, 0x100000, None)]
    if back0 is not None:
        T += [("a battle picture", 3, back0 + (40 if packed else 9), None), ("the order of two battle pictures", 3, D["backs"], b[D["backs"] + 8:D["backs"] + 12])]
    T.append(("a graphics info's animations", 4, pa.info_at(b, rep, 1, 1) - B + 0x18, None))
    T.append(("a graphics info's shapes", 4, pa.info_at(b, rep, 2, 1) - B + 0x14, None))
    for name in rep.get("new_walks", [])[:1]:
        at = u(u(u(int(str(rep["defs"]["CMA_WALK"]), 0) - B + 4 * names.index(name)) - B + 0x1C) - B)
        T.append(("a pixel of a corrected walking sheet", 2, (pa.packpic.untag(at) or (at,))[0] - B + (40 if packed else 200), None))
    if "reflect" in rep:
        T.append(("a character's reflection", 4, D["infos"] + 36 * 9 + 4, None))
    if packed:
        T.append(("a picture of the hack's own", 1, pa.packpic.untag(rep["packed"]["moved"][len(rep["packed"]["moved"]) // 2][2])[0] - B + 12, None))
    if packed and rep["packed"]["table"]:
        T.append(("the table for battle pictures", 3, rep["packed"]["table"] - B + 5 * 512 + 40, None))
    if "backanims" in D:
        T.append(("the throw's order", 3, D["backanim_cmds"] + 12, None))
    if "backanim_cmds2" in D:
        T.append(("the third animation's pointer", 3, D["backanims"] + 9, None))
    if call:
        T.append(("a retargeted call", 5, int(call["calls"][0], 16) - B, b"\x00\xF0\x00\xF8"))
    fail = 0
    for what, owner, o, new in T:
        c = bytearray(b)
        c[o:o + (len(new) if new else 1)] = new or bytes([c[o] ^ 0x21])
        got = {x[0] for x in check(bytes(c), rep, control, names, offered, quiet=True)}
        ok = owner in got
        fail += not ok
        print("  tamper:", what, "-> caught by check", sorted(got), "" if ok else f"but NOT by check {owner}")
    print("TAMPERS:", "FAIL" if fail or len(T) < 8 else "PASS", len(T))
    return bool(fail or len(T) < 8)


if __name__ == "__main__":
    sys.exit(main())
