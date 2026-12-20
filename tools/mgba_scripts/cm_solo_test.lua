-- Live layer: Solo Mode (2026-11-30; src/solo_mode.c). ROMs from tools/tests/build_solo_testrom.py <mode> [--off],
-- run from the bedroom checkpoint (/tmp/rr_ss_bedroom.ss, empty party). The layer faces the console, answers Yes,
-- and the console runs the mode's test script. RR keeps party Pokemon unencrypted (CFRU): species +0x20, EXP +0x24,
-- level +0x54, HP +0x56.
-- Env: MODE, SOLO_ON (1/0), KEYS (pick: comma list of UP/DOWN/LEFT/RIGHT/L/R/A/B for the picker), EXPECT_SPECIES,
--      PREFILL (pick: 1 = a Pokemon in the party first -> refused), OLD_EVO (evo: the no-remap control ROM),
--      CM_EXPECT_CHECKS, SHOTS (dir, optional).
local H = dofile("tools/mgba_scripts/harness.lua")
local K = H.KEY
local MODE = os.getenv("MODE")
local ON = os.getenv("SOLO_ON") == "1"
local SHOTS = os.getenv("SHOTS")
local P, MON = H.gPlayerParty, 100
local IN_BATTLE = 0x03003529
local RESULT = 0x020370D0
local BTF = 0x02022B4C
local keys, seq = {}, {}
for k in string.gmatch(os.getenv("KEYS") or "", "[^,]+") do seq[#seq + 1] = K[k] end
local bf, bflags, mid, ended, exp0 = nil, nil, nil, nil, {}
local cb2, bagAt = nil, nil

local function press(k, at, len) keys[#keys + 1] = {k, at, at + (len or 12)} end
local function shot(n) if SHOTS then emu:screenshot(string.format("%s/%s_%s.png", SHOTS, MODE, n)) end end
local function sp(s) return emu:read16(P + s * MON + 0x20) end
local function exp(s) return emu:read32(P + s * MON + 0x24) end
local function lvl(s) return emu:read8(P + s * MON + 0x54) end
local function party()
    local t = {}
    for s = 0, 5 do if sp(s) ~= 0 then t[#t + 1] = sp(s) end end
    return t
end

local function solo_var_addr() return H.VAR_ADDR + 2 * (0x51F8 - 0x51FD) end   -- RR's expanded vars (CFRU), 0x51FD = H.VAR_ADDR
local varBefore = nil
local pickAt = nil
if os.getenv("FREE_BP") then
    emu:setBreakpoint(function()
        local t = {}
        for i = 0, 5 do t[#t + 1] = sp(i) end
        H.log("FreeResetData_Return entry: party " .. table.concat(t, ",") .. " frame " .. H.frame() .. " lr=" .. string.format("%08x", emu:readRegister("lr")))
    end, 0x08015A30)
end
local w2last = -1
if os.getenv("WATCH2") then       -- debug: who writes party slot 2's species
    emu:setWatchpoint(function()
        local v = emu:read16(P + 2 * MON + 0x20)
        if v ~= w2last then w2last = v; H.log(string.format("slot2 species -> %d pc=%08x lr=%08x frame %d", v, emu:readRegister("pc"), emu:readRegister("lr"), H.frame())) end
    end, P + 2 * MON + 0x20, C.WATCHPOINT_TYPE.WRITE)
    local last10 = 0
    emu:setWatchpoint(function()
        local v = emu:read32(P + 2 * MON + 0x10)
        if v ~= last10 then last10 = v; H.log(string.format("slot2+0x10 -> %08x pc=%08x lr=%08x r0=%08x r1=%08x frame %d", v, emu:readRegister("pc"), emu:readRegister("lr"), emu:readRegister("r0"), emu:readRegister("r1"), H.frame())) end
    end, P + 2 * MON + 0x10, C.WATCHPOINT_TYPE.WRITE)
end
if os.getenv("FIN_BP") then       -- debug: the battle copy's party at CM_SoloFinishBattle's entry
    emu:setBreakpoint(function()
        local b = (emu:read16(H.VAR_ADDR + 2 * (0x51F9 - 0x51FD)) << 16) | emu:read16(H.VAR_ADDR + 2 * (0x51EC - 0x51FD))
        local t = {}
        for i = 0, 5 do t[#t + 1] = emu:read16(b + i * MON + 0x20) end
        local raw = {}
        for i = 0, 99, 4 do raw[#raw + 1] = string.format("%08x", emu:read32(b + 2 * MON + i)) end
        H.log("FinishBattle b->party[2] raw: " .. table.concat(raw, " ") .. " frame " .. H.frame())
        H.log(string.format("FinishBattle: b=%08x copy party %s n=%d pad=%d", b, table.concat(t, ","), emu:read8(b + 606), emu:read8(b + 607)))
    end, tonumber(os.getenv("FIN_BP")) & ~1)
end
if os.getenv("PICKER_OPEN") then
    emu:setBreakpoint(function()
        if not pickAt then pickAt = H.frame(); H.log("picker opened at frame " .. pickAt) end
    end, tonumber(os.getenv("PICKER_OPEN")) & ~1)
end
-- the vanilla CB2_InitBattle entry: reached before CM_SoloResetHeap's family copy (its first BL)
emu:setBreakpoint(function()
    if bf then return end
    bf = H.frame()
    if MODE == "evo" then emu:write32(P + MON + 0x24, 995) end        -- Metapod: Lv10 (Butterfree) is 1,000
    exp0 = {exp(0), exp(1)}
    varBefore = emu:read16(solo_var_addr())
    H.log("party at battle start " .. table.concat(party(), ",") .. " var " .. tostring(varBefore))
    H.log(string.format("battle start frame %d, exp before %d / %d", bf, exp0[1], exp0[2]))
end, 0x0800FD9C)


local function finish()
    local p = party()
    H.log("party " .. table.concat(p, ","))
    if os.getenv("FIN_BP") then local raw = {} for i = 0, 99, 4 do raw[#raw + 1] = string.format("%08x", emu:read32(P + 2 * MON + i)) end H.log("final slot2 raw: " .. table.concat(raw, " ")) end
    if MODE == "pick" then
        if os.getenv("PREFILL") == "1" then
            H.assertEq("refused (VAR_RESULT 2)", emu:read16(RESULT), 2)
            H.assertEq("party unchanged (the prefilled mon only)", #p, 1)
        else
            H.assertTrue("not refused (VAR_RESULT is givemon's 0, not 2)", emu:read16(RESULT) ~= 2)
            H.assertEq("party = the chosen Pokemon", #p == 1 and p[1] == tonumber(os.getenv("EXPECT_SPECIES")) and 1 or 0, 1)
            H.assertEq("level 5", lvl(0), 5)
        end
    elseif MODE == "battle" then
        H.log(string.format("exp Pidgey %d -> %d, Ivysaur %d -> %d", exp0[1], exp(0), exp0[2], exp(1)))
        H.assertEq("party after: [Pidgey, Ivysaur]", #p == 2 and p[1] == 16 and p[2] == 2 and 1 or 0, 1)
        H.assertEq("battle party count", mid and mid[1], ON and 1 or 2)
        H.assertEq("battle lead", mid and mid[2], ON and 2 or 16)
        H.assertTrue("exp baseline read from the full party", exp0[1] > 0 and exp0[2] > 0)
        H.assertEq("Pidgey (not family) gained exp", exp(0) > exp0[1] and 1 or 0, ON and 0 or 1)
        if ON then H.assertEq("Ivysaur (the family) gained exp", exp(1) > exp0[2] and 1 or 0, 1) end
    elseif MODE == "white" then
        -- Solo: the battle party is [Bulbasaur] alone, so its faint LOSES the battle although Pidgey is alive; the
        -- whiteout then heals the whole party. Off: Pidgey is switched in, no whiteout (Bulbasaur stays at 0 HP).
        local hp0, hp1 = emu:read16(P + 0x56), emu:read16(P + MON + 0x56)
        H.log(string.format("hp Bulbasaur %d Pidgey %d ended %s", hp0, hp1, tostring(ended)))
        H.assertEq("battle party count", mid and mid[1], ON and 1 or 2)
        H.assertEq("battle ended", ended and 1 or 0, ON and 1 or 0)
        H.assertEq("whiteout healed Bulbasaur (HP > 0)", hp0 > 0 and 1 or 0, ON and 1 or 0)
        H.assertEq("Pidgey (not family) still alive", hp1 > 0 and 1 or 0, 1)
        H.assertEq("party kept", #p, 2)
    elseif MODE == "two" then
        -- a forced two-opponent double, Solo = Bulbasaur: ONE family member vs two trainers (user 2026-12-07: fine).
        -- ALONE=1: the party is [Ivysaur] only; else [Pidgey, Ivysaur] and Pidgey (not family) must not fight.
        local alone = os.getenv("ALONE") == "1"
        local ivy = alone and 0 or 1
        H.log(string.format("exp Ivysaur %d -> %d", exp0[ivy + 1] or -1, exp(ivy)))
        H.assertTrue("trainer battle started", bf ~= nil)
        -- ALONE: CFRU itself turns the two-opponent fight into a single trainer battle when only one mon is viable
        -- (measured 2026-12-08, flags 0x0c: no double, no two-opponent bit), so there is no clone to hide.
        local dbl = not alone
        H.assertEq("double + two opponents iff 2 mons in the party", bflags and ((bflags & 0x00200001) == 0x00200001) and 1 or 0, dbl and 1 or 0)
        H.assertEq("party after: own slots, the clone not merged", alone and (#p == 1 and p[1] == 2 and 1 or 0) or
            (#p == 2 and p[1] == 16 and p[2] == 2 and 1 or 0), 1)
        H.assertEq("VAR_SOLO kept", emu:read16(solo_var_addr()), ON and 1 or 0)
        H.assertEq("VAR_SOLO was set before the battle", varBefore, ON and 1 or 0)
        H.assertEq("battle party count (family + the fainted clone)", mid and mid[1], dbl and 2 or 1)
        H.assertEq("battle lead", mid and mid[2], (ON or alone) and 2 or 16)
        H.assertEq("battle slot 1 (the clone) has 0 HP", (ON and dbl) and (mid and mid[4]) or 0, 0)
        H.assertEq("the clone is the family mon (Ivysaur)", (ON and dbl) and (mid and mid[5]) or 2, 2)
        if ON and not alone then H.assertEq("Pidgey (not family) gained no exp", exp(0) > exp0[1] and 1 or 0, 0) end
        H.assertEq("Ivysaur exp not lost", exp(ivy) >= exp0[ivy + 1] and 1 or 0, 1)
        H.assertTrue("battle ended and returned (not in battle)", ended ~= nil)
    elseif MODE == "evo" then
        local old = os.getenv("OLD_EVO") == "1"
        H.assertEq("party count", #p, 2)
        H.assertEq("slot 0: Kakuna Lv10 (not family; would evolve at 10)", p[1], old and 15 or 14)
        H.assertEq("slot 1: Metapod, the family mon that levelled", p[2], old and 11 or 12)
    elseif MODE == "catch" then
        H.assertEq("caught (party count)", #p, ON and 2 or 1)
        if ON then H.assertEq("Mewtwo in slot 1", p[2], 150) end
    elseif MODE == "gift" or MODE == "egg" then
        H.assertEq("party count (the second gift / scripted egg boxed with Solo on)", #p, ON and 1 or 2)
    elseif MODE == "eggcopy" then
        H.assertEq("slot 5 (the Daycare egg's slot): empty with Solo on, the egg with Solo off", sp(5), ON and 0 or 16)
    elseif MODE == "double" then
        H.assertEq("trainer battle started", bf and 1 or 0, ON and 1 or 0)
        if ON then
            H.assertEq("fought as a single (one family member alive)", (bflags or 1) & 1, 0)
            H.assertEq("battle party = the family (1)", mid and mid[1], 1)
        end
    end
    H.finish()
end

H.onFrame(function(f)
    for _, k in ipairs(keys) do
        if f == k[2] then emu:addKey(k[1]) elseif f == k[3] then emu:clearKey(k[1]) end
    end
    if f == 5 then
        H.cmOff()
        if os.getenv("PREFILL") == "1" then                       -- a Pidgey already in the party
            for i = 0, 99 do emu:write8(P + i, 0) end
            emu:write16(P + 0x20, 16); emu:write8(P + 0x54, 5); emu:write16(P + 0x56, 20)
            emu:write8(H.gPlayerPartyCount, 1)
        end
        press(K.UP, 20); press(K.A, 70); press(K.A, 200)                    -- face the console, talk, Yes
        if MODE ~= "pick" then press(K.A, 330) end                          -- (pick: an A here would choose No. 001)
    end
    if MODE == "pick" then
        if not pickAt then                       -- A (talk / Yes) until the picker opens (breakpoint below)
            if f > 400 and f % 60 == 0 then press(K.A, f + 1) end
            if f > 3000 then H.assertTrue("picker opened", false); H.finish() end
            return
        end
        local t0 = pickAt + 60
        for i, k in ipairs(seq) do
            if f == t0 + 30 * i then press(k, f + 1) end    -- next frame: this frame's key loop already ran
            if SHOTS and f == t0 + 30 * i + 20 then shot("k" .. i) end
        end
        local tEnd = t0 + 30 * (#seq + 1)
        if f > tEnd + 60 and f < tEnd + 600 and f % 40 == 0 then press(K.B, f + 1) end   -- the confirmation message
        if f == tEnd + 700 then shot("end"); finish() end
        return
    end
    if MODE == "gift" or MODE == "egg" or MODE == "eggcopy" then
        if f > 400 and f < 1200 and f % 40 == 0 then press(K.B, f + 1) end
        if f == 1300 then finish() end
        return
    end
    if not bf then
        -- B through the intro or refusal text (an A here would talk to the console again and re-run the scene)
        if f > 400 and f < 2500 and f % 60 == 0 then press(K.B, f + 1) end
        if f > 3000 then
            if MODE == "double" and not ON then finish() return end
            H.assertTrue("battle started", false); H.finish()
        end
        return
    end
    local b = f - bf
    local inBattle = (emu:read8(IN_BATTLE) >> 1) & 1 == 1
    if b > 60 and b < 900 and b % 30 == 0 then press(K.B, f + 1) end   -- intro texts (B is a no-op on the action menu)
    if b == 950 then
        mid = {emu:read8(H.gPlayerPartyCount), sp(0), nil, emu:read16(P + MON + 0x56), sp(1)}
        bflags = emu:read32(BTF)
        mid[3] = bflags
        H.log(string.format("battle party %d lead %d flags %08x", mid[1], mid[2], bflags))
        shot("menu")
    end
    if MODE == "wilddouble" and b == 960 then        -- [Pidgey, Ivysaur], two wild Zigzagoon
        H.assertEq("battle party", mid[1], ON and 1 or 2)
        H.assertEq("battle lead", mid[2], ON and 2 or 16)
        H.assertEq("double battle (flags bit 0)", bflags & 1, ON and 0 or 1)
        H.finish()
    end
    if MODE == "catch" then
        -- as cm_sure_catch_test.lua: BAG (gActionSelectionCursor[0] = 1, A) until callback2 changes, then
        -- Items -> Key Items -> Poke Balls, A (the ball), A (Use), B through the texts
        if b == 900 then cb2 = emu:read32(0x030030F4) end
        if cb2 and not bagAt and b > 900 then
            if emu:read32(0x030030F4) ~= cb2 then bagAt = f; H.log("bag opened at frame " .. f)
            elseif b % 120 == 0 then emu:write8(0x02023FF8, 1); press(K.A, f + 1) end
        end
        if bagAt and f == bagAt + 1 then
            press(K.RIGHT, f + 60); press(K.RIGHT, f + 120); press(K.A, f + 300); press(K.A, f + 380)
            for t = f + 800, f + 3400, 80 do press(K.B, t) end
        end
    else
        -- FIGHT, first move; then texts. evo: A only (B would cancel the evolution)
        local dbl = MODE == "two"
        local lim = dbl and 30000 or 9000
        if b > 950 and b < lim and not ended and (b - 950) % 240 == 0 then
            press(K.A, f + 1); press(K.A, f + 40)
            if dbl then press(K.A, f + 80) end               -- a double asks for the target too
        end
        if b > 1100 and b < lim and b % 40 == (dbl and 30 or 20) and (not dbl or (b - 950) % 240 > 120) then
            press(MODE == "evo" and K.A or K.B, f)
        end
    end
    if not ended and b > 1000 and not inBattle then ended = f; H.log("battle over at frame " .. f) end
    if ended and f == ended + (MODE == "evo" and 1500 or (MODE == "white" and 2500 or 400)) then shot("end"); finish() end
    if os.getenv("PTRACE") and b % 100 == 0 then H.log(string.format("b=%d party %s count %d inBattle %s", b, table.concat(party(), ","), emu:read8(H.gPlayerPartyCount), tostring(inBattle))) end
    if os.getenv("TRACE") and b % 600 == 0 then shot("t" .. b) end
    if b == (MODE == "two" and 32000 or 12000) then H.log("timeout"); finish() end
end)
