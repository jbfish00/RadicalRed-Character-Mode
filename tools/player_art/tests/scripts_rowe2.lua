-- ROWE 2 has Emerald's screens (scripts_em.lua). Its palettes are handed out as they are needed, so nothing is painted with the
-- hero's own colours; and the test starts from the savestate PA_SEED of the live suite (Littleroot, one Pokemon)
local M = dofile(os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$") .. "/scripts_em.lua")
function M.boot(L)
    assert(emu:loadStateFile(os.getenv("PA_SEED"), 29), "no savestate " .. tostring(os.getenv("PA_SEED")))
    L.wait(10); M.choose(L, 0); L.call(L.E.UnlockPlayerFieldControls); L.wait(10)
    L.shot("room")
    assert(emu:saveStateFile(L.STATE, 31), "savestate")
end

function M.safari(L)    -- a battle in the Safari Zone: ROWE picks the hero's picture there in a place of its own
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.call(E.LockPlayerFieldControls); L.cm(id); emu:write8(E.gNumSafariBalls, 30)
        L.call(E.CreateScriptedWildMon, 19, 3, 0); L.call(E.DoSafariBattle)
        local t = 0
        while not E.inBattle() do L.wait(1); t = t + 1; assert(t < 900, "no battle") end
        for i = 1, 20 do
            L.wait(15); L.all(id, "safari", 64)
            if os.getenv("PA_SHOTS") and i % 5 == 0 then L.shot(id .. "_safari" .. i) end
        end
    end
end

function M.painted(L)   -- pictures only: what stands beside the hero, his reflection, day and night
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); M.choose(L, id)
        local obj, arg = E.object(), E.gFieldEffectArguments
        local x, y = emu:read16(obj + 0x10), emu:read16(obj + 0x12)
        for _, st in ipairs(E.STATES) do
            for _, d in ipairs(E.DIRS) do
                L.call(E.SetPlayerAvatarTransitionFlags, st[2]); L.wait(4)
                L.call(E.ObjectEventTurn, obj, d[2]); L.wait(6)
                if st[1] == "surf" and d[2] == 1 then
                    emu:write32(arg, x - 7); emu:write32(arg + 4, y - 7); emu:write32(arg + 8, emu:read8(E.gPlayerAvatar + 5))
                    L.call(E.FldEff_SurfBlob); L.wait(6)
                end
                L.shot(id .. "_" .. st[1] .. d[1])
            end
        end
        M.load(L); M.choose(L, id); L.call(E.SetPlayerAvatarTransitionFlags, 1); L.wait(4)
        emu:write8(obj + 2, emu:read8(obj + 2) | 2); L.call(E.SetUpReflection, obj, E.player(), 1); L.wait(4); L.shot(id .. "_x1reflection")
        for i, f in ipairs({E.FldEff_ExclamationMarkIcon, E.FldEff_QuestionMarkIcon}) do
            emu:write32(arg, emu:read8(obj + 8)); emu:write32(arg + 4, emu:read8(obj + 9)); emu:write32(arg + 8, emu:read8(obj + 10))
            L.call(f); L.wait(8); L.shot(id .. "_x2emote" .. i); L.wait(60)
        end
        local n = L.call(E.CreateFlyBirdSprite); L.wait(12); L.shot(id .. "_x3bird"); if E.StartFlyBirdSwoopDown then L.call(E.StartFlyBirdSwoopDown, n); L.wait(20); L.shot(id .. "_x4bird") end
    end
end
return M
