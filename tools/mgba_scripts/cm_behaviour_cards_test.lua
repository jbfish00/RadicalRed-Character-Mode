-- Live layer (behaviour cards round 3, 2026-12-11; tools/tests/run_behaviour_cards_e2e.sh). On a
-- build/radicalred_cm_exprate_<tag>.gba test ROM (tools/tests/build_exprate_testrom.py: bedroom console -> Pikachu L10 +
-- Magikarp L5, wild Magikarp L2) from its bedroom checkpoint. CASE = disable / taunt / encore: the RNG (gRngValue
-- 0x03005000) is set to SEED at battle start, the lead's move 1 is forced to Disable (50) / Taunt (269) / Encore (227)
-- until the wild Magikarp's timer nibble in gDisableStructs[1] (0x02023E0C + 0x1C; disableTimer +0x0B, encoreTimer +0x0E,
-- tauntTimer +0x13) is set; logs "TIMER <case> <n>"; WANT_TIMER pins it. Then move 1 goes back to Tackle and A is mashed
-- until the battle ends. Disable / Encore need the target's last move, so the forced move repeats until it lands.
-- Round 4 (2026-12-11; CFRU ability ids: Anger Point 0xBB, Sticky Hold 0x3C, Weak Armor 0xC1):
--   anger  : the wild Magikarp gets ABIL (default Anger Point) and, unless NOSUB, a 200 HP Substitute; the lead gets Focus
--            Energy and Slash (163: stage >= 3, always a crit). 120 frames after the first hit logs "ANGER atk stage <n>"
--            (WANT_VALUE pins it; 6 = unchanged, 12 = maxed) and "STAGES atk def spe".
--   sticky : the wild Magikarp gets ABIL (default Sticky Hold) and a Potion; the lead (no item) uses Thief (168), a sure KO.
--            120 frames after it faints logs "STICKY wild item <n>" (WANT_VALUE: 13 = kept, 0 = taken).
-- Round 5 (2026-12-21, CFRU ability ids: Magic Guard 0x73, Illuminate 0x23, Shadow Tag 0x17, Arena Trap 0x47):
--   magicpara : the lead is paralysed (status1 0x40, re-asserted every frame) with ABIL (default Magic Guard) and Tackles a
--            400 HP wild Magikarp for 4800 frames (RNG reseeded every 100): "MAGICPARA moves <n>" = PP used (set once).
--   magictspk : one layer of Toxic Spikes on the player's side (gSideTimers 0x02023DE4 + 10, bits 2-3); the 1 HP lead is
--            KO'd by the wild Magikarp's Tackle; the party Magikarp switches in (Right in the party menu) with ABIL
--            (default Magic Guard): 150 frames later "MAGICTSPK poisoned <0|1>".
--   thrash : the lead Thrashes (MOVE=80 for Petal Dance) a 400 HP wild Magikarp; once the rampage is on, its counter is
--            poked to 2 (it hits 0 on the next turn) and the wild mon turned Ghost (that last turn has no effect), ONCE.
--            When the rampage ends: "THRASH confused <0|1>" (Gen III: a failed last turn ends it with no confusion).
--   explosion : the lead uses Explosion (153) on a wild Magikarp behind a 1 HP Substitute (NOSUB: no Substitute, 400 HP):
--            "EXPLOSION fainted <0|1>" for the lead (Gen I: breaking a Substitute doesn't faint the user).
--   brick : Reflect (5 turns) on the wild side, the wild Magikarp Ghost-typed (NOGHOST: not), the lead uses Brick Break
--            (280): 120 frames after it "BRICK reflect <0|1>" (Gen III: breaks screens on an immune target).
--   illumdrop : the wild Magikarp uses Kinesis (accuracy -1) on the lead (ABIL, default Illuminate): at t=1500 "ILLUM acc stage <n>".
--   illumacc : the wild Magikarp's evasion is held at +6; the lead (ABIL, default Illuminate) Tackles it (HP held at 400):
--            at t=4800 "ILLUM misses <n>" = PP used - hits.
--   switch : the player tries to switch to the party Magikarp whenever the battle menu is up (POKeMON; in the party menu Right, A, A); TRAP=shadow (both
--            Shadow Tag) / arena (lead Ghost-typed, wild Arena Trap) / meanlook (lead Ghost-typed + STATUS2_ESCAPE_PREVENTION)
--            / plain (lead Stench, wild Shadow Tag): "SWITCH trapped <0|1>" (1 = the lead is still Pikachu at t=2400).
--            (Radical Red's RUN check, 0x09090474, has no ability trapping at all, so the card is seen on switching.)
--   intrepid : on build/radicalred_cm_exprate_intrepid.gba / _dauntless.gba (the party Magikarp's three ability slots =
--            Intrepid Sword 0xEE / Dauntless Shield 0xEF; tools/tests/run_behaviour_cards_e2e.sh writes them) the player
--            switches Pikachu -> Magikarp -> Pikachu -> Magikarp with the switch keys; 300 frames after each Magikarp entry
--            its Attack (STAT=def: Defense) stage is logged; "INTREPID second entry stage <n>" (native, no once flag: 7).
local H = dofile("tools/mgba_scripts/harness.lua")
local K = H.KEY
local CASE = os.getenv("CASE") or "taunt"
local SEED = tonumber(os.getenv("SEED") or "1")
local MONS, DS, DSZ = 0x02023BE4, 0x02023E0C, 0x1C
local OFF = {taunt = 0x13, encore = 0x0E, disable = 0x0B}
local MOVE = {taunt = 269, encore = 227, disable = 50, anger = 163, sticky = 168, magicpara = 33, magictspk = 150,
    thrash = tonumber(os.getenv("MOVE") or "37"), explosion = 153, brick = 280, illumdrop = 150, illumacc = 33, switch = 150, intrepid = 150}
local DEFAB = {anger = "187", magicpara = "115", magictspk = "115", illumdrop = "35", illumacc = "35"}
local ABIL = tonumber(os.getenv("ABIL") or DEFAB[CASE] or "60")
local TRAP = os.getenv("TRAP") or "shadow"
local SIDE0, SIDES = 0x02023DE4 + 10, 0x02023DDE
local R5 = {magicpara = 1, magictspk = 1, thrash = 1, explosion = 1, brick = 1, illumdrop = 1, illumacc = 1, switch = 1, intrepid = 1}
local lockedAt, hits, lastHp, doneAt, ended = nil, 0, 400, nil, false
local pmAt
local lastSp, entryAt, entries, STOFF = nil, nil, 0, (os.getenv("STAT") == "def" and 0x1A or 0x19)
local NOSUB = os.getenv("NOSUB") ~= nil
assert(MOVE[CASE], "CASE must be disable, taunt, encore, anger, sticky or a round-5 case")
local battleAt, endAt, done, result, hitAt = nil, nil, false, nil, nil
local keys = {}
local function press(k, at) keys[#keys + 1] = {k, at, at + 20} end
press(K.UP, 20); press(K.A, 70); press(K.A, 200); press(K.A, 330)
H.onFrame(function(f)
    for _, k in ipairs(keys) do
        if f == k[2] then emu:addKey(k[1]) elseif f == k[3] then emu:clearKey(k[1]) end
    end
    local inb = (emu:read8(0x03003529) >> 1) & 1 == 1
    if not battleAt and f > 400 and inb then battleAt = f; emu:write32(0x03005000, SEED) end
    if battleAt and not endAt then
        local t = f - battleAt
        local W = MONS + 0x58                                                 -- the wild Magikarp (bank 1)
        local LONG = (CASE == "magicpara" or CASE == "illumacc" or CASE == "magictspk" or CASE == "intrepid" or CASE == "switch") and 9000 or 3000
        if t > 60 and t < LONG then
            emu:write16(MONS + 0x0C, done and 33 or MOVE[CASE])
            if not ((CASE == "magicpara" or CASE == "illumacc" or CASE == "brick") and t > 61) then emu:write8(MONS + 0x24, 35) end
            if done and R5[CASE] and not ended then                                         -- card read: end it fast (ONCE)
                ended = true; emu:write8(MONS + 0x24, 35)
                if CASE == "switch" or CASE == "intrepid" then                              -- move cursor may sit on any slot
                    for i = 0, 3 do emu:write16(MONS + 0x0C + 2 * i, 33); emu:write8(MONS + 0x24 + i, 35) end
                end
                emu:write16(W + 0x28, 1); emu:write8(W + 0x21, 11); emu:write8(W + 0x22, 11)   -- Water again (Tackle lands)
                emu:write8(W + 0x1F, 6)                                                     -- evasion back to 0
            end
            if not done and not hitAt and CASE == "sticky" then
                emu:write8(W + 0x20, ABIL); emu:write16(W + 0x2E, 13); emu:write16(MONS + 0x2E, 0)
            end
            if not done and CASE == "magicpara" then
                emu:write8(MONS + 0x20, ABIL); emu:write32(MONS + 0x4C, emu:read32(MONS + 0x4C) | 0x40)
                emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                if t % 100 == 0 then emu:write32(0x03005000, SEED * 100003 + t * 7919) end
            end
            if not done and CASE == "thrash" then
                if not lockedAt then emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400) end
            end
            if not done and CASE == "explosion" and t < 100 then
                if NOSUB then emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                else
                    emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                    emu:write32(W + 0x50, emu:read32(W + 0x50) | 0x01000000); emu:write8(DS + DSZ + 0x0A, 1)
                end
            end
            if not done and CASE == "brick" and t < 100 then
                emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                if os.getenv("NOGHOST") == nil then emu:write8(W + 0x21, 7); emu:write8(W + 0x22, 7) end
                emu:write16(SIDES + 2, emu:read16(SIDES + 2) | 1); emu:write8(0x02023DE4 + 11, 5)   -- Reflect, timer 5 (side 1)
            end
            if not done and CASE == "illumdrop" then
                emu:write8(MONS + 0x20, ABIL); emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                for i = 0, 3 do emu:write16(W + 0x0C + 2 * i, 134); emu:write8(W + 0x24 + i, 35) end   -- Kinesis (EFFECT_ACCURACY_DOWN 23 in RR)
                emu:write16(MONS + 0x0C, 150)                                                -- lead: Splash
            end
            if not done and CASE == "illumacc" then
                emu:write8(MONS + 0x20, ABIL); emu:write8(W + 0x1F, 12); emu:write16(W + 0x2C, 400)
                local hp = emu:read16(W + 0x28)
                if hp < lastHp then hits = hits + 1 end
                emu:write16(W + 0x28, 400); lastHp = 400
                if t % 100 == 0 then emu:write32(0x03005000, SEED * 100003 + t * 7919) end
            end
            if not done and CASE == "switch" and emu:read16(MONS) == 25 then
                emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                if TRAP == "shadow" then emu:write8(MONS + 0x20, 23); emu:write8(W + 0x20, 23)
                elseif TRAP == "plain" then emu:write8(MONS + 0x20, 1); emu:write8(W + 0x20, 23)
                else
                    emu:write8(MONS + 0x21, 7); emu:write8(MONS + 0x22, 7); emu:write8(MONS + 0x20, 1)
                    if TRAP == "arena" then emu:write8(W + 0x20, 71)
                    else emu:write8(W + 0x20, 1); emu:write32(MONS + 0x50, emu:read32(MONS + 0x50) | 0x04000000) end
                end
            end
            if not done and CASE == "anger" then
                emu:write8(W + 0x20, ABIL)
                emu:write32(MONS + 0x50, emu:read32(MONS + 0x50) | 0x00100000)           -- lead: STATUS2_FOCUS_ENERGY
                if NOSUB then
                    if not hitAt then emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400) end
                elseif not hitAt then
                    emu:write32(W + 0x50, emu:read32(W + 0x50) | 0x01000000)             -- STATUS2_SUBSTITUTE
                    emu:write8(DS + DSZ + 0x0A, 200)                                     -- substituteHP
                end
            end
        end
        if not done and t > 60 then
            if CASE == "anger" then
                if not hitAt and ((NOSUB and emu:read16(W + 0x28) < 400) or (not NOSUB and emu:read8(DS + DSZ + 0x0A) < 200)) then
                    hitAt = t
                end
                if hitAt and t > hitAt + 120 then
                    result = emu:read8(W + 0x19); done = true
                    H.log(string.format("ANGER atk stage %d (STAGES %d %d %d, sub hp %d)", result, emu:read8(W + 0x19),
                        emu:read8(W + 0x1A), emu:read8(W + 0x1B), emu:read8(DS + DSZ + 0x0A)))
                    emu:write32(W + 0x50, emu:read32(W + 0x50) & ~0x01000000)            -- drop the Substitute, then Tackle
                end
            elseif CASE == "sticky" then
                if not hitAt and emu:read16(W + 0x28) == 0 then hitAt = t end
                if hitAt and t > hitAt + 120 then
                    result = emu:read16(W + 0x2E); done = true
                    H.log("STICKY wild item " .. result .. " (lead item " .. emu:read16(MONS + 0x2E) .. ")")
                end
            elseif CASE == "magicpara" then
                if t > 4800 then result = 35 - emu:read8(MONS + 0x24); done = true; H.log("MAGICPARA moves " .. result) end
            elseif CASE == "magictspk" then
                if emu:read16(MONS) == 25 then                                              -- lead still Pikachu: 1 HP, wild Tackle
                    if t < 100 then emu:write16(MONS + 0x28, 1) end
                    for i = 0, 3 do emu:write16(W + 0x0C + 2 * i, 33); emu:write8(W + 0x24 + i, 35) end
                    emu:write8(SIDE0, (emu:read8(SIDE0) & ~0x0C) | 0x04)                   -- one layer of Toxic Spikes
                    emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                elseif not hitAt then
                    hitAt = t; H.log("switched in species " .. emu:read16(MONS) .. " at t=" .. t)
                end
                if hitAt then
                    emu:write8(MONS + 0x20, ABIL)
                    if t > hitAt + 150 then
                        local st = emu:read32(MONS + 0x4C)
                        result = (st & 0x88) ~= 0 and 1 or 0; done = true
                        H.log(string.format("MAGICTSPK poisoned %d (status1 %#x species %d ability %d)", result, st, emu:read16(MONS), emu:read8(MONS + 0x20)))
                    end
                end
            elseif CASE == "thrash" then
                local s2 = emu:read32(MONS + 0x50)
                if not lockedAt and (s2 & 0x1000) ~= 0 then                                 -- rampage on: last turn next, target Ghost
                    lockedAt = t; emu:write32(MONS + 0x50, (s2 & ~0xC00) | 0x800)
                    emu:write8(W + 0x21, 7); emu:write8(W + 0x22, 7)
                    H.log(string.format("THRASH locked at t=%d status2 %#x", t, s2))
                end
                if lockedAt and not hitAt and (emu:read32(MONS + 0x50) & 0x1C00) == 0 then hitAt = t end
                if hitAt and t > hitAt + 60 then
                    local s3 = emu:read32(MONS + 0x50)
                    result = (s3 & 0x7) ~= 0 and 1 or 0; done = true
                    H.log(string.format("THRASH confused %d (status2 %#x move %d)", result, s3, MOVE[CASE]))
                    emu:write32(MONS + 0x50, s3 & ~0x7)
                end
            elseif CASE == "explosion" then
                if not hitAt and t > 100 and (emu:read16(MONS + 0x28) == 0 or (NOSUB and emu:read16(W + 0x28) < 400)
                    or (not NOSUB and emu:read8(DS + DSZ + 0x0A) == 0)) then hitAt = t end
                if hitAt and t > hitAt + 200 then
                    result = emu:read16(MONS + 0x28) == 0 and 1 or 0; done = true
                    H.log(string.format("EXPLOSION fainted %d (lead hp %d, sub hp %d)", result, emu:read16(MONS + 0x28), emu:read8(DS + DSZ + 0x0A)))
                end
            elseif CASE == "brick" then
                if not hitAt and t > 100 and emu:read8(MONS + 0x24) < 35 then hitAt = t end
                if hitAt and t > hitAt + 200 then
                    result = emu:read16(SIDES + 2) & 1; done = true
                    H.log(string.format("BRICK reflect %d (side status %#x)", result, emu:read16(SIDES + 2)))
                end
            elseif CASE == "illumdrop" then
                if t > 1500 then result = emu:read8(MONS + 0x1E); done = true; H.log("ILLUM acc stage " .. result) end
            elseif CASE == "illumacc" then
                if t > 4800 then
                    local used = 35 - emu:read8(MONS + 0x24)
                    result = used - hits; done = true
                    H.log(string.format("ILLUM misses %d (moves %d, hits %d)", result, used, hits))
                end
            elseif CASE == "intrepid" then
                emu:write16(W + 0x28, 400); emu:write16(W + 0x2C, 400)
                local sp = emu:read16(MONS)
                if sp ~= lastSp then lastSp = sp; entryAt = t; if sp == 129 then entries = entries + 1 end end
                if sp == 129 and entryAt and t == entryAt + 300 then
                    H.log(string.format("INTREPID entry %d stage %d", entries, emu:read8(MONS + STOFF)))
                    if entries >= 2 then
                        result = emu:read8(MONS + STOFF); done = true; doneAt = t
                        H.log("INTREPID second entry stage " .. result)
                    end
                end
            elseif CASE == "switch" then
                if emu:read16(MONS) ~= 25 then
                    result = 0; done = true; H.log("SWITCH trapped 0 (" .. TRAP .. ") species " .. emu:read16(MONS) .. " at t=" .. t)
                elseif t > 2400 then result = 1; done = true; doneAt = t; H.log("SWITCH trapped 1 (" .. TRAP .. ")") end
            else
                local b = emu:read8(DS + DSZ + OFF[CASE]) & 0x0F
                if b ~= 0 then result = b; done = true; H.log("TIMER " .. CASE .. " " .. b .. " (seed " .. SEED .. ")") end
            end
        end
        if (CASE == "switch" or CASE == "intrepid") and doneAt and t < doneAt + 400 then                            -- leave the party menu
            if t % 40 == 10 then emu:addKey(K.B) elseif t % 40 == 18 then emu:clearKey(K.B)
            elseif t % 40 == 25 then emu:addKey(K.UP) elseif t % 40 == 33 then emu:clearKey(K.UP) end      -- cursor back to FIGHT
        elseif (CASE == "switch" or CASE == "intrepid") and not done then
            -- party menu (gMain.callback2 == CB2_UpdatePartyMenu 0x0811EBA1): Right to slot 2, A, A, then B if still open.
            -- Elsewhere only Down + A (Right on the action menu would be RUN).
            if emu:read32(0x030030F4) == 0x0811EBA1 then
                pmAt = pmAt or t
                local d, ks = t - pmAt, {[30] = K.RIGHT, [70] = K.A, [110] = K.A, [300] = K.B, [340] = K.B, [380] = K.B}
                for at, k in pairs(ks) do if d == at then emu:addKey(k) elseif d == at + 8 then emu:clearKey(k) end end
            else
                pmAt = nil
                local m = t % 200
                if m == 0 then emu:addKey(K.DOWN) elseif m == 8 then emu:clearKey(K.DOWN)
                elseif m == 50 then emu:addKey(K.A) elseif m == 58 then emu:clearKey(K.A) end
            end
        else
            if (CASE == "magictspk" or CASE == "explosion") and emu:read16(MONS + 0x28) == 0 then   -- fainted lead: Right to slot 2
                if t % 400 == 20 then emu:addKey(K.RIGHT) elseif t % 400 == 28 then emu:clearKey(K.RIGHT) end
            end
            if t % 40 == 0 then emu:addKey(K.A) elseif t % 40 == 8 then emu:clearKey(K.A) end
        end
        if t > 120 and not inb then
            endAt = f; emu:clearKey(K.A)
        end
    end
    if (endAt and f == endAt + 30) or f == 16000 then
        H.assertTrue("the battle started and ended", battleAt ~= nil and endAt ~= nil)
        H.assertTrue("the card's value was read in battle", result ~= nil)
        local want = tonumber(os.getenv("WANT_TIMER") or os.getenv("WANT_VALUE") or "")
        if want then H.assertEq(CASE .. " value", result, want) end
        H.finish()
    end
end)
