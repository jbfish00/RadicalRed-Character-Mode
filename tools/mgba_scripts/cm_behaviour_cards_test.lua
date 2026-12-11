-- Live layer (behaviour cards round 3, 2026-12-11; tools/tests/run_behaviour_cards_e2e.sh). On a
-- build/radicalred_cm_exprate_<tag>.gba test ROM (tools/tests/build_exprate_testrom.py: bedroom console -> Pikachu L10 +
-- Magikarp L5, wild Magikarp L2) from its bedroom checkpoint. CASE = disable / taunt / encore: the RNG (gRngValue
-- 0x03005000) is set to SEED at battle start, the lead's move 1 is forced to Disable (50) / Taunt (269) / Encore (227)
-- until the wild Magikarp's timer nibble in gDisableStructs[1] (0x02023E0C + 0x1C; disableTimer +0x0B, encoreTimer +0x0E,
-- tauntTimer +0x13) is set; logs "TIMER <case> <n>"; WANT_TIMER pins it. Then move 1 goes back to Tackle and A is mashed
-- until the battle ends. Disable / Encore need the target's last move, so the forced move repeats until it lands.
local H = dofile("tools/mgba_scripts/harness.lua")
local K = H.KEY
local CASE = os.getenv("CASE") or "taunt"
local SEED = tonumber(os.getenv("SEED") or "1")
local MONS, DS, DSZ = 0x02023BE4, 0x02023E0C, 0x1C
local OFF = {taunt = 0x13, encore = 0x0E, disable = 0x0B}
local MOVE = {taunt = 269, encore = 227, disable = 50}
assert(OFF[CASE], "CASE must be disable, taunt or encore")
local battleAt, endAt, done, result = nil, nil, false, nil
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
        if t > 60 and t < 3000 then
            emu:write16(MONS + 0x0C, done and 33 or MOVE[CASE]); emu:write8(MONS + 0x24, 35)
        end
        if not done and t > 60 then
            local b = emu:read8(DS + DSZ + OFF[CASE]) & 0x0F
            if b ~= 0 then result = b; done = true; H.log("TIMER " .. CASE .. " " .. b .. " (seed " .. SEED .. ")") end
        end
        if t % 40 == 0 then emu:addKey(K.A) elseif t % 40 == 8 then emu:clearKey(K.A) end
        if t > 120 and not inb then endAt = f; emu:clearKey(K.A) end
    end
    if (endAt and f == endAt + 30) or f == 12000 then
        H.assertTrue("the battle started and ended", battleAt ~= nil and endAt ~= nil)
        H.assertTrue("the timer was read in battle", result ~= nil)
        local want = tonumber(os.getenv("WANT_TIMER") or "")
        if want then H.assertEq(CASE .. " timer", result, want) end
        H.finish()
    end
end)
