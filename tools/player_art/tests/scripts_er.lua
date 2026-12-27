-- Elite Redux: Emerald's screens (scripts_em.lua); its new game has a screen of options, the picker and then the name
local dir = os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$")
local M, src = dofile(dir .. "/scripts_em.lua"), dofile(dir .. "/scripts_src.lua")
M.newgame, M.fight, M.seed = src.newgame, src.fight, src.seed
local A, START = 0, 3

local function toPicker(L)      -- from the title or the main menu
    local open
    emu:setBreakpoint(function() open = open or L.frame end, tonumber(os.getenv("PA_PICKER")) & ~1)
    while not open do
        L.press(A, 6); L.wait(6); L.press(START, 6); L.wait(6)
        assert(L.frame < 60000, "the picker never opened")
    end
    L.wait(120)
end

function M.boot(L)
    local E = L.E
    toPicker(L); L.press(A, 8); L.wait(200)         -- "No character"
    for i = 1, 200 do
        if emu:read32(E.gMain + 4) & ~1 == E.CB2_Overworld then break end
        L.press(START, 6); L.wait(10); L.press(A, 6); L.wait(10)
        assert(i < 200, "never on the map")
    end
    L.wait(600); L.shot("room")
    assert(emu:saveStateFile(L.STATE, 31), "savestate")
end

function M.naming(L)            -- the person beside the name: the character that was chosen a moment ago
    local E = L.E
    for _, id in ipairs(L.CHARS) do
        M.load(L); L.cm(id); L.call(E.CleanupOverworldWindowsAndTilemaps)
        L.call(E.DoNamingScreen, 0, emu:read32(E.gSaveBlock2Ptr), 0, 0, 0, E.CB2_ReturnToField | 1)
        L.wait(120); L.all(id, "naming", 8); L.all(id, "naming", 16)
        if os.getenv("PA_SHOTS") then L.shot(id .. "_naming") end
    end
end
return M
