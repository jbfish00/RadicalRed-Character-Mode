-- scripts_em.lua for the expansion hacks: the test starts in a town (the first map, whose intro is skipped, is black), no Hall of Fame where the hack has none, and the engine
-- itself takes care of the reflection and of the hero's own colours (surf blob, arrow, bird): both are looked at here
local M = dofile(os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$") .. "/scripts_em.lua")
local K = {A = 0, START = 3}

function M.boot(L)
    local E, open = L.E, nil
    emu:setBreakpoint(function() open = open or L.frame end, tonumber(os.getenv("PA_PICKER")) & ~1)
    while not open do
        emu:addKey(K.A); L.wait(6); emu:clearKey(K.A); L.wait(6)
        emu:addKey(K.START); L.wait(6); emu:clearKey(K.START); L.wait(6)
        assert(L.frame < 90000, "the picker never opened")
    end
    E.var(E.START_VAR, E.START_VALUE or 1)
    L.wait(120); L.press(K.A, 8); L.wait(200); L.cm(0)
    L.call(E.SetWarpDestinationToMapWarp, E.HOME[1], E.HOME[2], E.HOME[3]); L.call(E.DoWarp)      -- a town: that map has no picture
    L.wait(400); L.call(E.FadeScreen, 0, 0); L.wait(60)
    L.call(E.UnlockPlayerFieldControls); L.wait(10)
    L.shot("room")
    assert(emu:saveStateFile(L.STATE, 31), "savestate")
end

local function made(L, t)                   -- the newest sprite made from this template
    for i = 63, 0, -1 do
        local s = L.E.gSprites + i * 0x44
        if emu:read8(s + 0x3E) & 1 == 1 and t(s) then return s end
    end
    error("no such sprite")
end

local function painted(L, id)
    local E, obj, arg = L.E, L.E.object(), L.E.gFieldEffectArguments
    local T = E.gFieldEffectObjectTemplatePointers
    local of = function(k) local t = emu:read32(T + 4 * k); return function(s) return emu:read32(s + 0x14) == t end end
    local shot = function(n) if os.getenv("PA_SHOTS") then L.shot(id .. "_" .. n) end end
    local x, y = emu:read16(obj + 0x10), emu:read16(obj + 0x12)
    L.call(E.SetPlayerAvatarTransitionFlags, 2); L.wait(4)           -- on the bike: his reflection
    emu:write8(obj + 2, emu:read8(obj + 2) | 2)                      -- hasReflection
    L.call(E.SetUpReflection, obj, E.player(), 1); L.wait(3)
    L.record(id, "ice", made(L, function(s) return s ~= E.player() and emu:read32(s + 0x0C) == emu:read32(E.player() + 0x0C) end)); shot("reflection")
    emu:write8(obj + 2, emu:read8(obj + 2) & 0xFD); L.wait(4)
    L.call(E.SetPlayerAvatarTransitionFlags, 8); L.wait(4)
    emu:write32(arg, x - 7); emu:write32(arg + 4, y - 7); emu:write32(arg + 8, emu:read8(E.gPlayerAvatar + 5))
    L.call(E.FldEff_SurfBlob); L.wait(3); L.record(id, "hero-surf", made(L, of(7))); shot("blob"); L.call(E.DestroySprite, made(L, of(7)))
    L.call(E.SetPlayerAvatarTransitionFlags, 1); L.wait(4)
    local n = emu:read8(obj + 0x1B)
    L.call(E.ShowWarpArrowSprite, n, 1, x, y); L.wait(3); L.record(id, "hero-arrow", E.gSprites + n * 0x44); shot("arrow")
    emu:write8(E.gSprites + n * 0x44 + 0x3E, emu:read8(E.gSprites + n * 0x44 + 0x3E) | 4)
    emu:write32(arg, emu:read8(obj + 8)); emu:write32(arg + 4, emu:read8(obj + 9)); emu:write32(arg + 8, emu:read8(obj + 10))
    L.call(E.FldEff_ExclamationMarkIcon); L.wait(8); shot("emote"); L.wait(70)
    n = L.call(E.CreateFlyBirdSprite) & 0xFF; L.wait(12); L.record(id, "hero-bird", E.gSprites + n * 0x44); shot("bird")
    L.call(E.DestroySprite, E.gSprites + n * 0x44)
end

function M.ow_setup(L)
    L.E.more = function(_, id)
        local E = L.E
        painted(L, id)
        local n = L.call(E.CreateObjectGraphicsSprite, 193, E.SpriteCallbackDummy | 1, 60, 60) & 0xFF        -- decorating a Secret Base
        L.wait(3); L.record(id, "deco.0.0", E.gSprites + n * 0x44); L.call(E.DestroySprite, E.gSprites + n * 0x44)
    end
end

function M.safari(L)
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.call(E.LockPlayerFieldControls); L.cm(0); M.mon(L); L.cm(id); emu:write8(E.gNumSafariBalls, 30); L.call(E.SetSafariZoneFlag)
        L.call(E.CreateScriptedWildMon, 19, 3, 0); L.call(E.StartWildBattle)
        local t = 0
        while not E.inBattle() do L.wait(1); t = t + 1; assert(t < 900, "no battle") end
        for i = 1, 24 do
            L.wait(15); L.all(id, "safari", 64)
            if os.getenv("PA_SHOTS") and i % 5 == 0 then L.shot(id .. "_safari" .. i) end
        end
    end
end

-- A whole battle with damaging moves both ways, to the faint, the experience and back on the map. Pictures and tables can all be right while a stub stands on
-- code the battle needs (ROWE 2, 2026-12-26: every damaging move crashed), so this one is played to its end, on the build without the feature too.
local function exp(mon)                    -- the experience, out of the encrypted block
    local pid = emu:read32(mon)
    local at = ({[0] = 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 2, 3, 1, 1, 2, 3, 2, 3, 1, 1, 2, 3, 2, 3})[pid % 24]
    return (emu:read32(mon + 32 + 12 * at + 4) ~ pid ~ emu:read32(mon + 4)) & 0x1FFFFF
end
function M.fight(L)
    local E = L.E
    local foe, us = E.gEnemyParty, E.gPlayerParty
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.call(E.LockPlayerFieldControls); L.cm(0); L.call(E.ScriptGiveMon, 1, 10, 0, 0, 0, 0); L.cm(id)      -- low: these games stop the experience at a level cap
        local before = exp(us)
        L.call(E.CreateScriptedWildMon, 79, 6, 0); L.call(E.StartScriptedWildBattle)
        local t, hits, taken, hp, own = 0, 0, 0, nil, emu:read16(us + 0x56)
        while not E.inBattle() do L.wait(1); t = t + 1; assert(t < 900, "no battle") end
        t = 0
        while E.inBattle() do
            if t % 24 == 0 then emu:addKey(K.A) elseif t % 24 == 6 then emu:clearKey(K.A) end
            emu:write16(E.gBattleMons + 12, 33)                        -- his first move is Tackle, whatever the learnset says
            L.wait(1); t = t + 1; assert(t < 12000, "the battle never ended")
            local h, o = emu:read16(foe + 0x56), emu:read16(us + 0x56)
            if emu:read16(foe + 0x58) > 0 then hp = hp or h; if h < hp then hits, hp = hits + 1, h end end
            if o < own then taken = taken + 1 end
            own = o
            if os.getenv("PA_SHOTS") and t % 60 == 0 then L.shot(string.format("%d_fight%05d", id, t)) end
        end
        emu:clearKey(K.A); L.wait(200)
        local out, gain = emu:read8(E.gBattleOutcome), exp(us) - before
        L.log(string.format("FIGHT %d frames %d hits %d taken %d foe %d outcome %d exp +%d map %s", id, t, hits, taken, hp or -1, out, gain, tostring(emu:read32(E.gMain + 4) & ~1 == E.CB2_Overworld)))
        assert(hits > 0 and hp == 0 and out == 1 and (gain > 0) == not E.NO_EXP and emu:read32(E.gMain + 4) & ~1 == E.CB2_Overworld, "not won")
    end
end
return M
