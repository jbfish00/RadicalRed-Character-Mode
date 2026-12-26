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


def compose(rom, D, n_rec, fam, F):
    """every pose of every record in the ROM, drawn by player_art.c"""
    if "x" not in _exe:
        _exe["d"] = tempfile.TemporaryDirectory()
        _exe["x"] = _exe["d"].name + "/host"
        subprocess.run(["gcc", "-O2", "-w", "-o", _exe["x"], str(HERE.parent / "host_test.c")], check=True)
    t, n = Path(_exe["d"].name), F["frames"]
    (t / "h").write_bytes(rom.at(D["recs"], n_rec * pa.REC))
    (t / "p").write_bytes(rom.at(D["fam"], F["own"]))
    k = rom.u16(D["fix"] + 2 * n_rec * n)
    (t / "f").write_bytes(rom.at(D["fix"], 2 * (n_rec * n + 1) + 2 * k))
    return subprocess.run([_exe["x"], str(t / "h"), str(t / "p"), str(("fr", "em").index(fam)), str(n), str(t / "f")], check=True, capture_output=True).stdout


def frames_of(rom, rep):
    """name -> every pose of the character as one block, from the data in the ROM"""
    D = {k: int(v, 16) for k, v in rep["data"].items()}
    fam, have = rep["fam"], rep["names"]
    F = json.loads((pa.ART / "player_art.json").read_text())["families"][fam]
    out, n, res = compose(rom, D, len(have), fam, F), F["frames"], {}
    for r, name in enumerate(have):
        own = rom.at(D["recs"] + r * pa.REC + 1568 + 13 + ("fr", "em").index(fam), 1)[0]
        res[name] = rom.at(D["fam"] + F["own"] + (own - 1) * n * 512, n * 512) if own else out[r * n * 512:][:n * 512]
    return res


def check(b, rep, control, names, offered, quiet=False):
    rom, bad = Rom(b), []
    D = {k: int(v, 16) for k, v in rep["data"].items()}
    df = {k: int(v, 0) if isinstance(v, str) and v[:2] == "0x" else v for k, v in rep["defs"].items()}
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
        rec = rom.at(D["recs"] + r * pa.REC, pa.REC)
        if hashlib.sha1(poses[name]).hexdigest() != pin[name]:
            bad.append((2, name, "poses"))
        w = names.index(name)
        if rom.at(D["recno"] + w, 1)[0] != r + 1:
            bad.append((2, name, "record number"))
        info = rom.u32(df["CMA_WALK"] + 4 * w)
        row, tag = rep["pal_table"], rom.u16(info + 2)
        while rom.u16(row + 4) not in (tag, 0x11FF):
            row += 8
        own = rep.get("own", {}).get(name)      # the hack draws this one itself
        if rom.u16(row + 4) != tag or not own and rom.at(rom.u32(row) + 2, 30) != rec[1610:1640]:
            bad.append((2, name, "colours are not the walking picture's"))
        # 4
        if rom.u16(info + 6) != 512:
            bad.append((4, name, "no room for 32x32 frames in the walking info"))
        if "reflect" in rep and rom.u16(info + 4) != rep["reflect"][0]:
            bad.append((4, name, "no reflection"))
        for s, (lab, (state, frames)) in enumerate(rep["shown"].items()):
            x = D["infos"] + (r * len(rep["shown"]) + s) * 36
            if own:
                if rom.at(x, 36) != rom.at(own["infos"][s], 36) or rom.at(x + 2, 2) != rom.at(info + 2, 2):
                    bad.append((4, name, lab, "graphics info is not the hack's own"))
                continue
            if rom.at(x + 2, 2) != rom.at(info + 2, 2) or rom.u16(x + 4) != (rep["reflect"][1 + s] if "reflect" in rep else rom.u16(info + 4)) or rom.at(x + 6, 6) != struct.pack("<3H", 512, 32, 32) or rom.u32(x + 0x1C) != D[f"images_{s}"]:
                bad.append((4, name, lab, "graphics info"))
    for s, (lab, (state, frames)) in enumerate(rep["shown"].items()):
        want = b"".join(struct.pack("<IHH", pa.TAG_POSE | F["states"][state][0] + k, 512, 0) for k in frames)
        if rom.at(D[f"images_{s}"], len(want)) != want:
            bad.append((4, lab, "image table"))
    # 3
    if "backs" in D:
        man = json.loads((pa.ART / "backs/manifest.json").read_text())
        for w, name in enumerate(names):
            if name not in man:
                continue
            raw = (pa.ART / f"backs/{man[name]['stem']}.4bpp").read_bytes()
            for k in range(5):
                p = rom.u32(D["backs"] + 4 * (5 * w + k))
                if pa.unback(rom.b, p) != raw[k * 2048:][:2048]:
                    bad.append((3, name, f"battle picture {k}"))
            if pa.unlz(rom.at(D["backpals"] + 40 * w, 40)) != (pa.ART / f"backs/{man[name]['stem']}.gbapal").read_bytes()[:32]:
                bad.append((3, name, "battle colours"))
    if "backanims" in D:                # standing = picture 0; the throw shows all five and ends
        a = [rom.u32(D["backanims"] + 4 * k) for k in (0, 1)]
        throw = [struct.unpack("<HH", rom.at(a[1] + 4 * k, 4)) for k in range(6)]
        if rom.at(a[0], 6) != b"\0\0\0\0\xff\xff" or sorted(k for k, _ in throw[:5]) != list(range(5)) or throw[5][0] != 0xFFFF or not all(t for _, t in throw[:5]):
            bad.append((3, "the throw's order"))
    # 5
    syms = {k: int(v, 16) for k, v in rep["syms"].items()}
    for h in rep["hooks"]:
        site = int(h["at"], 16)
        dest = (rom.u32(site) if h["kind"] == "word" else rom.u32(site + 4) if rom.at(site, 4) in (bytes.fromhex("004b1847"), bytes.fromhex("00490847")) else 0)
        if dest != syms[h["sym"]] | 1:
            bad.append((5, h["sym"], "hook"))
        for c in h.get("calls", []):
            if rom.at(int(c, 16), 4) != pa.bl(int(c, 16), site):
                bad.append((5, h["sym"], "call", c))
    for v in rep["originals"].values():
        a, fn = int(v[0], 16), int(v[1], 16)
        if rom.at(a, 8) != control[fn - B:fn - B + 8] or rom.u32(a + 20) != fn + 9 or rom.at(a + 8, 12) != bytes.fromhex("08b4024b9c4608bc6047c046"):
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
    back0 = u(D["backs"]) - B if "backs" in D else None
    T = [("a pixel of a head", 2, D["recs"] + (nr // 2) * pa.REC + 512 * 1 + 200, None),
         ("a clothing colour", 2, D["recs"] + (nr // 3) * pa.REC + 1536 + 16 * ("fr", "em").index(rep["fam"]) + 12, None),
         ("a repaired pixel", 2, D["fix"] + 2 * (nr * json.loads((pa.ART / "player_art.json").read_text())["families"][rep["fam"]]["frames"] + 1) + 1, None),
         ("a graphics info's colours", 4, D["infos"] + 36 * 7 + 2, None),
         ("an image table", 4, D["images_1"] + 8, None),
         ("a hook", 5, int(word["at"], 16) - B + (0 if word["kind"] == "word" else 4), None),
         ("a byte somewhere else", 1, 0x100000, None)]
    if back0 is not None:
        T += [("a battle picture", 3, back0 + 9, None), ("the order of two battle pictures", 3, D["backs"], b[D["backs"] + 8:D["backs"] + 12])]
    if "reflect" in rep:
        T.append(("a character's reflection", 4, D["infos"] + 36 * 9 + 4, None))
    if "backanims" in D:
        T.append(("the throw's order", 3, D["backanim_cmds"] + 12, None))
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
