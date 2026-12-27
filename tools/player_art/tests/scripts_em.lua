-- scripts_fr.lua for the Emerald-based hacks, and the screens only Emerald has
local M = dofile(os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$") .. "/scripts_fr.lua")

local function sprite(L, want)           -- the newest sprite made from this template (or with this function in front of it)
    for i = 63, 0, -1 do
        local s = L.E.gSprites + i * 0x44
        if emu:read8(s + 0x3E) & 1 == 1 and want(s) then return s end
    end
    error("no such sprite")
end
local function kill(L, s) L.call(L.E.DestroySprite, s) end

-- things the game paints with the hero's palette, and his reflection beside them
local function painted(L, id)
    local E, obj, arg = L.E, L.E.object(), L.E.gFieldEffectArguments
    local made = function(t) return sprite(L, function(s) return emu:read32(s + 0x14) == t end) end
    for i = 0, 63 do                                                 -- the states above left theirs behind; the game takes it away
        local s = E.gSprites + i * 0x44
        if emu:read8(s + 0x3E) & 1 == 1 and emu:read32(s + 0x14) == E.TEMPLATE.surf then kill(L, s) end
    end
    local x, y = emu:read16(obj + 0x10), emu:read16(obj + 0x12)
    emu:write8(obj + 2, emu:read8(obj + 2) | 2)                      -- hasReflection
    L.call(E.SetUpReflection, obj, E.player(), 1)
    local refl = sprite(L, function(s) return s ~= E.player() and emu:read32(s + 0x0C) == emu:read32(E.player() + 0x0C) end)
    L.wait(3); L.record(id, "refl", refl)
    emu:write32(arg, x - 7); emu:write32(arg + 4, y - 7); emu:write32(arg + 8, emu:read8(E.gPlayerAvatar + 5))
    L.call(E.FldEff_SurfBlob); L.wait(3)
    local s = made(E.TEMPLATE.surf); L.record(id, "hero-surf", s); L.record(id, "plain", refl)
    if os.getenv("PA_SHOTS") then L.shot(id .. "_blob") end
    kill(L, s); L.wait(3); L.record(id, "refl", refl)
    for i, f in ipairs({E.FldEff_ExclamationMarkIcon, E.FldEff_QuestionMarkIcon}) do
        emu:write32(arg, emu:read8(obj + 8)); emu:write32(arg + 4, emu:read8(obj + 9)); emu:write32(arg + 8, emu:read8(obj + 10))
        L.call(f); L.wait(8); L.record(id, "hero-emote", made(E.TEMPLATE.emote))
        if os.getenv("PA_SHOTS") then L.shot(id .. "_emote" .. i) end
        kill(L, made(E.TEMPLATE.emote))
    end
    L.wait(2); L.record(id, "refl", refl)
    emu:write8(obj + 2, emu:read8(obj + 2) & 0xFD); L.wait(2)
    local n = emu:read8(obj + 0x1B)
    L.call(E.ShowWarpArrowSprite, n, 1, x, y); L.wait(3); L.record(id, "hero-arrow", E.gSprites + n * 0x44)
    if os.getenv("PA_SHOTS") then L.shot(id .. "_arrow") end
    emu:write8(E.gSprites + n * 0x44 + 0x3E, emu:read8(E.gSprites + n * 0x44 + 0x3E) | 4)
    n = L.call(E.CreateFlyBirdSprite); L.wait(12); L.record(id, "hero-bird", E.gSprites + n * 0x44)
    L.call(E.StartFlyBirdSwoopDown, n); L.wait(20); L.record(id, "hero-bird", E.gSprites + n * 0x44)
    if os.getenv("PA_SHOTS") then L.shot(id .. "_bird") end
    kill(L, E.gSprites + n * 0x44)
    n = L.call(E.FldEff_NPCFlyOut); L.wait(6); L.record(id, "hero-bird", E.gSprites + n * 0x44); kill(L, E.gSprites + n * 0x44)
end

function M.ow_setup(L)
    L.E.more = function(_, id)
        local E = L.E
        if E.TEMPLATE then painted(L, id) end        -- (ROWE 2 paints nothing with the hero's palette)
        for _, gfx in ipairs({193}) do     -- decorating a Secret Base
            local n = L.call(E.CreateObjectGraphicsSprite, gfx, E.SpriteCallbackDummy | 1, 60, 60)
            L.wait(3); L.record(id, "deco.0.0", E.gSprites + n * 0x44); L.call(E.DestroySprite, E.gSprites + n * 0x44)
        end
    end
end
local ow = M.ow
function M.ow(L) M.ow_setup(L); ow(L) end

function M.newgame(L)   -- a new game over an old save with a character: the two heroes on "boy or girl?" are the original ones
    local E = L.E
    for r, roll in ipairs(E.NEWGAME_ROLLS or {0}) do
        local id = L.CHARS[1]
        M.load(L); L.cm(id); L.call(E.CleanupOverworldWindowsAndTilemaps)
        L.call(E.SetMainCallback2, E.CB2_InitMainMenu | 1); L.cm(id); L.wait(roll)
        for i = 1, E.NEWGAME_N or 60 do
            if i <= 8 then L.cm(id) end          -- as from the save: a menu that finds no save on the cartridge clears it
            L.press(i % 4 == 0 and not E.NEWGAME_A and 7 or 0, 6); L.wait(20); L.all(0, "newgame", 64)
            if os.getenv("PA_SHOTS") and i % 3 == 0 then L.shot(string.format("%d_new%02d%s", id, i, r > 1 and "_" .. roll or "")) end
        end
    end
end

function M.cable(L)     -- in the cable car, up and down
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        for way = 0, 1 do
            M.load(L); L.cm(id); emu:write16(E.gSpecialVar_0x8004, way)
            L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.SetMainCallback2, E.CB2_LoadCableCar | 1)
            L.wait(way == 0 and 200 or 120)
            L.all(id, "cable", 8); L.all(id, "cable", 16)
            if os.getenv("PA_SHOTS") then L.shot(id .. "_cable" .. way) end
        end
    end
end

function M.pass(L)      -- the map on the Frontier Pass: the head stands where the hero is
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.cm(id)
        local b = emu:read32(E.gSaveBlock1Ptr)
        -- the hack may have moved its frontier: for this test the map's header names the frontier again
        emu.memory.cart0:write8(emu:read32(emu:read32(E.gMapGroups + 4 * E.FRONTIER[1]) + 4 * E.FRONTIER[2]) - 0x08000000 + 0x14, E.FRONTIER_SEC or 58)
        emu:write8(b + 4, E.FRONTIER[1]); emu:write8(b + 5, E.FRONTIER[2]); emu:write16(b, 20); emu:write16(b + 2, 30)
        L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.ShowFrontierPass, E.CB2_ReturnToField | 1); L.wait(120)
        if E.ShowFrontierMap then L.call(E.ShowFrontierMap, E.CB2_ReturnToField | 1) else E.frontierMap(L) end
        L.wait(120); L.all(id, "pass", 4)
        if os.getenv("PA_SHOTS") then L.shot(id .. "_pass") end
    end
end

function M.tag(L)       -- a battle with a partner beside him: there the hero has his front picture
    local E, on = L.E, false
    emu:setBreakpoint(function()
        emu:write32(E.gBattleTypeFlags, emu:read32(E.gBattleTypeFlags) | 0x400000); emu:write16(E.gPartnerTrainerId, 1); on = true
    end, E.PlayerHandleDrawTrainerPic)
    callbacks:add("frame", function() if on then on = false; emu:write32(E.gBattleTypeFlags, emu:read32(E.gBattleTypeFlags) & ~0x400000) end end)
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.call(E.LockPlayerFieldControls); L.cm(0); M.mon(L); L.cm(id)
        L.call(E.CreateScriptedWildMon, 19, 3, 0); L.call(E.StartScriptedWildBattle)
        local t = 0
        while not E.inBattle() do L.wait(1); t = t + 1; assert(t < 900, "no battle") end
        for i = 1, 20 do L.wait(10); L.all(id, "tag", 64); if os.getenv("PA_SHOTS") and i % 5 == 0 then L.shot(id .. "_tag" .. i) end end
    end
end
return M
