-- scripts_fr.lua for the CFRU hacks: they have no picker at "New Game", so the way to the first room is the hack's own.
-- PA_BOOT = lua file: function(L, K) that ends with the hero standing free in a room.
local HERE = os.getenv("PA_SCRIPTS"):match("^(.*)/[^/]*$")
local M = dofile(HERE .. "/scripts_fr.lua")
function M.boot(L)
    dofile(os.getenv("PA_BOOT"))(L, {A = 0, B = 1, SELECT = 2, START = 3, RIGHT = 4, LEFT = 5, UP = 6, DOWN = 7})
    L.shot("room")
    assert(emu:read32(L.E.gMain + 4) & ~1 == L.E.CB2_Overworld, "not on the map")
    assert(emu:saveStateFile(L.STATE, 31), "savestate")
end
return M
