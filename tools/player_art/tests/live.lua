-- Player art, live: drives the RELEASE rom by calling the game's own functions (no test ROM). Needs MGBA_HEADLESS_DEBUGGER=1.
-- PA_ENGINE  lua file with the engine's addresses (engine_fr.lua ..)   PA_MODE  boot | ow | battle | card | map | fame | mugshot
-- PA_STATE   savestate of the hero standing free (written by boot)     PA_CHARS character ids, comma separated (0 = Character Mode off)
-- PA_OUT     prefix for the pictures and <prefix>.bin (records read by check_live.py)
local E = dofile(os.getenv("PA_ENGINE"))
local MODE, OUT, STATE = os.getenv("PA_MODE"), os.getenv("PA_OUT"), os.getenv("PA_STATE")
local CHARS = {}
for x in (os.getenv("PA_CHARS") or ""):gmatch("%d+") do CHARS[#CHARS + 1] = tonumber(x) end
local L = {}
local frame, req, busy, saved, ret = 0, nil, false, nil, nil
local REGS = {"r0", "r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8", "r9", "r10", "r11", "r12", "sp", "lr"}
function L.log(...) console:log("PLAYERART " .. table.concat({...}, " ")) end
local function bp(a, fn)
    local id = emu:setBreakpoint(fn, a & ~1)
    assert(id and id >= 0, "no breakpoint: MGBA_HEADLESS_DEBUGGER=1?")
end
-- a call is slipped in where the main loop calls RunTasks; its return address is RunTasks itself, where it is caught again
bp(E.RunTasks, function()
    if busy then
        if emu:readRegister("sp") ~= saved.at then return end
        ret = emu:readRegister("r0")
        for _, r in ipairs(REGS) do emu:writeRegister(r, saved[r]) end
        emu:writeRegister("pc", E.RunTasks & ~1)
        busy = false
        return
    end
    if req then
        saved = {}
        for _, r in ipairs(REGS) do saved[r] = emu:readRegister(r) end
        for i = 0, 3 do emu:writeRegister("r" .. i, req[i + 2] or 0) end
        saved.at = saved.sp - 8 * (math.max(0, #req - 5) + 1 >> 1)       -- a fifth argument and more: on the stack
        for i = 6, #req do emu:write32(saved.at + 4 * (i - 6), req[i]) end
        emu:writeRegister("sp", saved.at)
        emu:writeRegister("lr", E.RunTasks | 1)
        emu:writeRegister("pc", req[1] & ~1)
        req, busy = nil, true
    end
end)
local co
function L.wait(n) for _ = 1, n do coroutine.yield() end end
function L.call(fn, ...)
    assert(fn, "no address")
    req = {fn, ...}
    local t = 0
    while req or busy do coroutine.yield(); t = t + 1; assert(t < 1200, string.format("call %x never came back", fn)) end
    return ret
end
function L.press(k, n) emu:addKey(k); L.wait(n or 6); emu:clearKey(k); L.wait(6) end
function L.shot(name) emu:screenshot(OUT .. "_" .. name .. ".png") end
local bin = MODE ~= "boot" and io.open(OUT .. ".bin", "wb") or nil
function L.vram(spr)
    local a0, a1, a2 = emu:read16(spr), emu:read16(spr + 2), emu:read16(spr + 4)
    return emu:readRange(0x06010000 + (a2 & 0x3FF) * 32, ({[0] = {[0] = 1, 4, 16, 64}, [1] = {[0] = 2, 4, 8, 32}, [2] = {[0] = 2, 4, 8, 32}})[a0 >> 14][a1 >> 14] * 32)
end
-- one record: id, label, sprite's oam words, 16 colours, tiles
function L.record(id, label, spr)
    local a0, a1, a2 = emu:read16(spr), emu:read16(spr + 2), emu:read16(spr + 4)
    local shape, size = a0 >> 14, a1 >> 14
    local tiles = ({[0] = {[0] = 1, 4, 16, 64}, [1] = {[0] = 2, 4, 8, 32}, [2] = {[0] = 2, 4, 8, 32}})[shape][size]
    local v = emu:readRange(0x06010000 + (a2 & 0x3FF) * 32, tiles * 32)
    local p = emu:readRange(0x05000200 + (a2 >> 12) * 32, 32)
    bin:write(string.pack("<I2 s1 I2 I2 I2 I2", id, label, a0, a1, a2, tiles), p, v); bin:flush()
end
function L.all(id, label, tiles)     -- every sprite in use of that many tiles (32 = 64x32: the upper half)
    for i = 0, 63 do
        local s = E.gSprites + i * 0x44
        if emu:read8(s + 0x3E) & 1 == 1 and #L.vram(s) == tiles * 32 then L.record(id, label, s) end
    end
end
function L.cm(id) E.setChar(id) end
function L.anim(spr, n) L.call(E.StartSpriteAnim, spr, n) end
L.E, L.CHARS, L.OUT, L.STATE, L.LINK = E, CHARS, OUT, STATE, os.getenv("PA_LINK") == "1"
-- a link battle, as far as the hero's own picture goes: the link bit is up while the game fetches it
L.drawn = false
if E.WAIT_DRAW and not L.LINK then bp(E.PlayerHandleDrawTrainerPic, function() L.drawn = true end) end
if L.LINK then
    local on
    bp(E.PlayerHandleDrawTrainerPic, function() L.drawn = true; if L.linkBattle then emu:write32(E.gBattleTypeFlags, emu:read32(E.gBattleTypeFlags) | 2); on = true end end)
    callbacks:add("frame", function() if on then on = false; emu:write32(E.gBattleTypeFlags, emu:read32(E.gBattleTypeFlags) & ~2) end end)
end
E.copyDone = tonumber(os.getenv("PA_COPYDONE") or "0"); if E.copyDone == 0 then E.copyDone = nil end
-- how late in the frame the copying of sprite pictures ends (scanline; 160..227 = inside the vertical blank)
L.late = {}
if E.copyDone then
    bp(E.copyDone, function()
        local v = emu:read16(0x04000006)
        if L.watch then L.late[#L.late + 1] = v; if v < 160 then L.over = (L.over or 0) + 1; L.worst = math.max(L.worst or 0, v) end; if v > (L.max or 0) or v < 160 then L.max = v end end
    end)
end
local main = dofile(os.getenv("PA_SCRIPTS"))[MODE]
assert(main, "no such mode")
co = coroutine.create(function() main(L); L.log("DONE"); os.exit(0) end)
callbacks:add("frame", function()
    frame = frame + 1; L.frame = frame
    if frame > (tonumber(os.getenv("PA_LIMIT") or "120000")) then L.log("TIMEOUT"); os.exit(3) end
    local ok, err = coroutine.resume(co)
    if not ok then L.log("ERROR " .. tostring(err)); os.exit(2) end
end)
