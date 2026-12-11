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
local H = dofile("tools/mgba_scripts/harness.lua")
local K = H.KEY
local CASE = os.getenv("CASE") or "taunt"
local SEED = tonumber(os.getenv("SEED") or "1")
local MONS, DS, DSZ = 0x02023BE4, 0x02023E0C, 0x1C
local OFF = {taunt = 0x13, encore = 0x0E, disable = 0x0B}
local MOVE = {taunt = 269, encore = 227, disable = 50, anger = 163, sticky = 168}
local ABIL = tonumber(os.getenv("ABIL") or (CASE == "anger" and "187" or "60"))
local NOSUB = os.getenv("NOSUB") ~= nil
assert(MOVE[CASE], "CASE must be disable, taunt, encore, anger or sticky")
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
        if t > 60 and t < 3000 then
            emu:write16(MONS + 0x0C, done and 33 or MOVE[CASE]); emu:write8(MONS + 0x24, 35)
            if not done and not hitAt and CASE == "sticky" then
                emu:write8(W + 0x20, ABIL); emu:write16(W + 0x2E, 13); emu:write16(MONS + 0x2E, 0)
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
            else
                local b = emu:read8(DS + DSZ + OFF[CASE]) & 0x0F
                if b ~= 0 then result = b; done = true; H.log("TIMER " .. CASE .. " " .. b .. " (seed " .. SEED .. ")") end
            end
        end
        if t % 40 == 0 then emu:addKey(K.A) elseif t % 40 == 8 then emu:clearKey(K.A) end
        if t > 120 and not inb then endAt = f; emu:clearKey(K.A) end
    end
    if (endAt and f == endAt + 30) or f == 12000 then
        H.assertTrue("the battle started and ended", battleAt ~= nil and endAt ~= nil)
        H.assertTrue("the card's value was read in battle", result ~= nil)
        local want = tonumber(os.getenv("WANT_TIMER") or os.getenv("WANT_VALUE") or "")
        if want then H.assertEq(CASE .. " value", result, want) end
        H.finish()
    end
end)
