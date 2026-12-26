"""Player art, seen running: plays the built ROM in mGBA (headless), many pieces at once, and has check_live.py compare what
the game put on the screen with the art.
run_live.py <built.gba> <control.gba> <build json> <characters_manifest.json> --engine fr --walk <image list> --work <dir>
            [--chars 1,2,3 | --all] [--jobs 8] [--env K=V ..]
Pieces: the map (every picture), a battle's opening, trainer card + town map + Elite Four picture, Hall of Fame, end credits,
and in Emerald the cable car, the Frontier Pass's map and a tag battle;
the same with Character Mode off and as if linked (the original hero has to be there); all of it on the control build (nothing
of the feature may be found). Exit status 0 = all of that is so."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RR = HERE.parents[2]


def main():
    ap = argparse.ArgumentParser()
    for x in ("rom", "control", "report", "manifest"):
        ap.add_argument(x)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--walk", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--chars")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--late", help="for a hack whose own copying of sprite pictures runs past the vertical blank in battle: where that function ends in the control build. "
                    "Then the build may be late about as often as the control, instead of never")
    ap.add_argument("--had", default="", help="what the build before already showed right, comma separated")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--env", nargs="*", default=[])
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    rep = json.load(open(a.report))
    pa = rep.get("player_art", rep)
    names = [c["character"] for c in json.load(open(a.manifest))["characters"]]
    ids = [names.index(n) + 1 for n in pa["names"]]
    some = lambda n: sorted({ids[k * (len(ids) - 1) // (n - 1)] for k in range(n)} | {names.index(x) + 1 for x in ("Red", "Leaf", "Ash", "Steven", *list(pa.get("own", {}))[:2]) if x in pa["names"]})
    ow = [int(x) for x in a.chars.split(",")] if a.chars else ids if a.all else some(24)
    few = ow if a.chars else some(12)
    one = next(i for i in ids if names[i - 1] not in ("Red", "Leaf"))
    elf = Path(a.report).parent / (Path(a.report).name.split(".")[0] + "_playerart/player_art.elf")
    dis = subprocess.run(["arm-none-eabi-objdump", "-d", str(elf), "--disassemble=CMA_ProcessSpriteCopyRequests"], capture_output=True, text=True, check=True).stdout
    done = "0x" + re.findall(r"^\s*([0-9a-f]+):.*\t(?:pop\t\{|bx\t)", dis, re.M)[-1]
    base = dict(os.environ, MGBA_HEADLESS_DEBUGGER="1", PA_ENGINE=str(HERE / f"engine_{a.engine}.lua"), PA_SCRIPTS=str(HERE / f"scripts_{a.engine}.lua"), PA_COPYDONE=done)
    if "flags" in rep:
        base.update(PA_PICKER=rep["syms"]["CM_PickerOpen"], PA_FLAG=rep["flags"]["cm"], PA_VAR=rep["flags"]["var"])
    base.update(x.split("=", 1) for x in a.env)
    mgba = os.environ.get("MGBA_HEADLESS") or str(RR / "tools/mgba_src/build/mgba-headless")
    # each ROM needs its own: the sprites in it hold addresses of the ROM's code
    state = {r: work / ("room_" + hashlib.sha1(Path(r).read_bytes()).hexdigest()[:10] + ".ss") for r in (a.rom, a.control)}

    over = {}

    def play(job):
        name, rom, mode, chars, env = job
        t = time.time()
        p = subprocess.run([mgba, "--script", str(HERE / "live.lua"), rom], env=dict(base, PA_MODE=mode, PA_CHARS=",".join(map(str, chars)), PA_OUT=str(work / name), PA_STATE=str(state[rom]), **env),
                           capture_output=True, text=True, errors="replace", timeout=420)
        said = [x.split("PLAYERART ")[1] for x in p.stdout.splitlines() if "PLAYERART " in x]
        late = [x for x in said if x.startswith("LATEST")]
        over[name] = sum(int(x.split(" OVER ")[1].split()[0]) for x in late) / max(1, len(chars))
        ok = p.returncode == 0 and said[-1:] == ["DONE"] and (not over[name] or bool(a.late) and mode == "battle")
        print(f"  {'ok ' if ok else 'BAD'} {name:12} {len(chars):3} characters {time.time() - t:5.1f} s", *(late if ok else said[-3:]), flush=True)
        return ok

    with ThreadPoolExecutor(2) as ex:
        if not all(list(ex.map(play, [("boot" + n, r, "boot", [0], {}) for n, r in (("", a.rom), ("_control", a.control)) if not state[r].exists()]))):
            return 1
    jobs, n = [], max(1, min(a.jobs, len(ow) // 2))
    for f in work.glob("*"):
        if f.suffix in (".bin", ".png") and not f.name.startswith("boot"):
            f.unlink()
    jobs += [(f"ow{k}", a.rom, "ow", ow[k::n], {}) for k in range(n)]
    jobs += [(f"battle{k}", a.rom, "battle", few[k::3], {}) for k in range(3)] + [(f"screens{k}", a.rom, "screens", few[k::3], {}) for k in range(3)]
    jobs += [("fame", a.rom, "fame", few[:2], {})]
    syms = {h["sym"] for h in pa["hooks"]}
    more = [m for m, k in (("credits", {"CMA_CreditsPal", "CMA_CreditsPals"}), ("pass", {"CMA_PassHead"}), ("tag", {"CMA_PartnerFront"}), ("safari", {"CMA_SafariBack"})) if k & syms]
    more += ["cable"] if "CMA_CableCarHero" in syms or any("cable car" in q["what"] for q in pa["patches"]) else []
    jobs += [(m, a.rom, m, few[:3], {}) for m in more]
    jobs += [("off_" + m, a.rom, m, [0], {}) for m in ("ow", "battle", "screens", "fame", *more)]
    jobs += [("link_" + m, a.rom, m, [one], dict(PA_LINK="1")) for m in ("battle", "screens", "fame")]
    jobs += [("control_" + m, a.control, m, [one], dict(PA_UNWORN="0", PA_BLACK="1", **({"PA_COPYDONE": a.late} if a.late else {}))) for m in ("ow", "battle", "screens", "fame", *more)]
    with ThreadPoolExecutor(a.jobs) as ex:
        ok = all(list(ex.map(play, jobs)))
    if a.late:
        most = max(v for k, v in over.items() if "battle" in k and not k.startswith("control"))
        print(f"battle: copied late in {most:.0f} frames at most, the build without the feature in {over['control_battle']:.0f}")
        ok &= 0 < over["control_battle"] and most <= over["control_battle"] * 1.25 + 2
    f = lambda *p: [str(work / (j[0] + ".bin")) for j in jobs if j[0].startswith(p)]
    chk = lambda *x: subprocess.run([sys.executable, str(HERE / "check_live.py"), a.report, a.manifest, a.rom, *x, "--walk", a.walk]).returncode == 0
    for what, x in (("the characters:", (*f("ow", "battle", "screens", "fame", *more), "--want", str(len(set(ow) | set(few))))), ("Character Mode off, on the map:", (*f("off_ow"), "--off")),
                    ("Character Mode off and linked, other screens:", f(*("off_" + m for m in ("battle", "screens", "fame", *more)), "link")), ("the build without the feature:", (*f("control"), "--control", "--had", a.had))):
        print(what, flush=True)
        ok &= chk(*x)
    print("PLAYER ART LIVE:", "PASS" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main())
