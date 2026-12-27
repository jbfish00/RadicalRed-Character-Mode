-- the ports made from source have Emerald's screens (scripts_em.lua). What stands beside the hero brings its own colours, and a
-- reflection is worked out from the sprite's: both only as pictures (mode painted, from scripts_rowe2.lua)
local dir = os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$")
local M = dofile(dir .. "/scripts_em.lua")
M.painted = dofile(dir .. "/scripts_rowe2.lua").painted

function M.pass(L)      -- the map on the Frontier Pass; its opening is a static function: the pass is told that the map was chosen
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.cm(id)
        local b = emu:read32(E.gSaveBlock1Ptr)
        emu.memory.cart0:write16(emu:read32(emu:read32(E.gMapGroups + 4 * E.FRONTIER[1]) + 4 * E.FRONTIER[2]) - 0x08000000 + 0x14, E["@frontier_mapsec"])
        emu:write8(b + 4, E.FRONTIER[1]); emu:write8(b + 5, E.FRONTIER[2]); emu:write16(b, 20); emu:write16(b + 2, 30)
        L.call(E.CleanupOverworldWindowsAndTilemaps); L.call(E.ShowFrontierPass, E.CB2_ReturnToField | 1); L.wait(150)
        local p = emu:read32(E.sPassData) + E["@pass_area"]
        emu:write8(p, emu:read8(p) & 0xF1 | 1 << 1)
        L.call(E.SetMainCallback2, E.CB2_ShowFrontierPassFeature | 1)
        L.wait(200); L.all(id, "pass", 4)
        if os.getenv("PA_SHOTS") then L.shot(id .. "_pass") end
    end
end

function M.newgame(L)   -- a new game over an old save with a character: the two heroes on "boy or girl?" are the original ones
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.cm(id); L.call(E.CleanupOverworldWindowsAndTilemaps)
        L.call(E.SetMainCallback2, E.CB2_InitMainMenu | 1)
        for i = 1, 60 do L.press(i % 4 == 0 and 7 or 0, 6); L.wait(20); L.all(0, "newgame", 64); if os.getenv("PA_SHOTS") and i % 3 == 0 then L.shot(string.format("%d_new%02d", id, i)) end end
    end
end
function M.seed(L)      -- for pictures out of doors: PA_WARP=group,number,x,y from PA_FROM, the new savestate is PA_STATE
    local E, a = L.E, {}
    for x in os.getenv("PA_WARP"):gmatch("%d+") do a[#a + 1] = tonumber(x) end
    assert(emu:loadStateFile(os.getenv("PA_FROM"), 29), "PA_FROM"); L.wait(4)
    L.call(E.SetWarpDestination, a[1], a[2], 0xFF, a[3], a[4]); L.call(E.DoWarp)
    L.wait(400); L.shot("room"); assert(emu:saveStateFile(L.STATE, 31), "savestate")
end

function M.fight(L)     -- a whole battle: a damaging move, the other one faints, experience, back on the map
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.call(E.LockPlayerFieldControls); L.cm(0); M.mon(L); L.cm(id)
        local points = E.exp or function(mon) return emu:read32(mon + E["@exp"]) & 0xFFFFFF end
        local exp = points(E.gPlayerParty)
        L.call(E.CreateScriptedWildMon, 19, 3, 0); L.call(E.StartScriptedWildBattle)
        local t = 0
        while not E.inBattle() do L.wait(1); t = t + 1; assert(t < 900, "no battle") end
        while E.inBattle() or emu:read32(E.gMain + 4) & ~1 ~= E.CB2_Overworld do
            L.press(0, 4); L.wait(10); t = t + 20; assert(t < 12000, "the battle never ended")
            if os.getenv("PA_SHOTS") and t % 200 < 20 then L.shot(string.format("%d_fight%05d", id, t)) end
        end
        local won, more = emu:read8(E.gBattleOutcome), points(E.gPlayerParty) - exp
        L.log(string.format("FIGHT %d outcome %d experience +%d", id, won, more))
        assert(won == 1 and more > 0, "not won")
    end
end
return M
