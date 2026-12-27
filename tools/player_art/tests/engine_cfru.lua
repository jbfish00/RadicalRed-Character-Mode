-- The CFRU hacks (Radical Red, Unbound): FireRed's addresses, flags and variables where CFRU keeps its extra ones, and the
-- variables an activation writes with the character. PA_WORN = lua file: character id -> {{variable, value}, ..}, 0 = none.
local HERE = os.getenv("PA_ENGINE"):match("^(.*)/[^/]*$")
local E = dofile(HERE .. "/engine_fr.lua")
local FLAG, VAR = tonumber(os.getenv("PA_FLAG")), tonumber(os.getenv("PA_VAR"))
local FLAGS, VARS = 0x0203B174, 0x0203B374          -- CFRU gExpandedFlags (0x900..), gExpandedVars (0x5000..)
local worn = dofile(os.getenv("PA_WORN"))
E.redress = true
E.MUGTILES = tonumber(os.getenv("PA_MUGTILES"))      -- 64 if the picture before an Elite Four battle is a whole one
E.PlayerHandleDrawTrainerPic, E.WAIT_DRAW = tonumber(os.getenv("PA_DRAWPIC")), true     -- CFRU's own
function E.setVar(v, x) emu:write16(v < 0x5000 and emu:read32(E.gSaveBlock1Ptr) + 0x1000 + 2 * (v - 0x4000) or VARS + 2 * (v - 0x5000), x) end
function E.setCharHack(id)
    local a, bit = FLAGS + (FLAG - 0x900 >> 3), 1 << (FLAG & 7)
    local v = emu:read8(a)
    emu:write8(a, id > 0 and (v | bit) or (v & ~bit & 0xFF))
    E.setVar(VAR, id)
    emu:write16(0x020386AE, 410)        -- gTrainerBattleOpponent_A, Lorelei: without one CFRU shows the hero twice before a battle
    for _, x in ipairs(worn[0]) do E.setVar(x[1], x[2]) end                                         -- nothing worn ..
    if os.getenv("PA_UNWORN") ~= "1" then for _, x in ipairs(worn[id] or {}) do E.setVar(x[1], x[2]) end end    -- .. then his own
end
return E
